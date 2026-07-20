import asyncio
import logging
from datetime import timedelta
from hashlib import sha256
from typing import Any

from celery import Celery
from langgraph.types import Command
from sqlalchemy import select

from sentinelops.agent.budget import AgentBudget
from sentinelops.agent.graph import GraphRuntime
from sentinelops.application.events import EventPublisher
from sentinelops.core.config import Settings
from sentinelops.core.pricing import estimate_llm_cost, normalize_llm_usage
from sentinelops.core.time import now_local
from sentinelops.domain.enums import IncidentStatus
from sentinelops.infrastructure.db.database import Database
from sentinelops.infrastructure.db.models import (
    ActionExecution,
    ActionPlan,
    Evidence,
    Incident,
    WorkflowRun,
)
from sentinelops.observability import span

logger = logging.getLogger(__name__)

NODE_LABELS = {
    "normalize": "Alert normalized",
    "gather_evidence": "Operational evidence collected in parallel",
    "hypothesize": "Evidence-grounded root cause generated",
    "plan": "Controlled remediation plan created",
    "policy_gate": "Deterministic policy evaluated",
    "approval": "Human approval applied",
    "execute": "Approved simulated action executed",
    "verify": "Recovery verification completed",
    "postmortem": "Postmortem draft generated",
}


class AnalysisRunner:
    def __init__(self, database: Database, graph_runtime: GraphRuntime, settings: Settings) -> None:
        self._database = database
        self._graph_runtime = graph_runtime
        self._settings = settings
        self._events = EventPublisher(settings)

    async def run(self, incident_id: str) -> None:
        initial_state = await self._mark_started(incident_id)
        if initial_state is not None:
            await self._drive(incident_id, initial_state)

    async def resume(self, incident_id: str, decision: dict[str, str]) -> None:
        if not await self._mark_resuming(incident_id, decision["decision"]):
            return
        await self._drive(incident_id, Command(resume=decision))

    async def _drive(self, incident_id: str, graph_input: Any) -> None:
        config = {"configurable": {"thread_id": incident_id}}
        budget = AgentBudget(
            max_steps=self._settings.agent_max_steps,
            max_tokens=self._settings.agent_token_budget,
        )
        try:
            async for update in self._graph_runtime.graph.astream(
                graph_input,
                config,
                stream_mode="updates",
            ):
                for node_name, node_output in update.items():
                    if node_name == "__interrupt__" or not isinstance(node_output, dict):
                        continue
                    usage = normalize_llm_usage(node_output.get("usage", {}))
                    budget.record(
                        input_tokens=int(usage.get("input_tokens", 0)),
                        output_tokens=int(usage.get("output_tokens", 0)),
                    )
                    with span("sentinelops.graph.node", {"graph.node": node_name}):
                        await self._persist_node_result(incident_id, node_name, node_output)
                    if self._settings.analysis_delay_ms:
                        await asyncio.sleep(self._settings.analysis_delay_ms / 1000)
            snapshot = await self._graph_runtime.graph.aget_state(config)
            state = dict(snapshot.values)
            if snapshot.next:
                await self._mark_waiting(incident_id, state)
            else:
                await self._mark_completed(incident_id, state)
        except Exception as exc:
            logger.exception("Incident workflow failed", extra={"incident_id": incident_id})
            await self._mark_failed(incident_id, exc)

    async def _mark_started(self, incident_id: str) -> dict[str, Any] | None:
        async with self._database.session_factory() as session:
            incident = await session.get(Incident, incident_id)
            if incident is None or incident.status != IncidentStatus.OPEN.value:
                return None
            incident.status = IncidentStatus.ANALYZING.value
            workflow = WorkflowRun(
                incident_id=incident_id,
                thread_id=incident_id,
                status="running",
            )
            session.add(workflow)
            await session.flush()
            await self._events.publish(
                session,
                incident_id,
                "incident.status_changed",
                {"status": IncidentStatus.ANALYZING.value, "label": "Analysis started"},
            )
            await session.commit()
            return {
                "incident_id": incident.id,
                "scenario_id": incident.scenario_id,
                "alert": {
                    "title": incident.title,
                    "service": incident.service,
                    "severity": incident.severity,
                },
                "status": "started",
                "correlation_id": workflow.correlation_id,
            }

    async def _mark_resuming(self, incident_id: str, decision: str) -> bool:
        async with self._database.session_factory() as session:
            incident = await session.get(Incident, incident_id)
            if incident is None or incident.status != IncidentStatus.WAITING_APPROVAL.value:
                return False
            incident.status = (
                IncidentStatus.EXECUTING.value
                if decision == "approved"
                else IncidentStatus.ANALYZING.value
            )
            workflow = await session.scalar(
                select(WorkflowRun).where(WorkflowRun.incident_id == incident_id)
            )
            if workflow is not None:
                workflow.status = "running"
            await self._events.publish(
                session,
                incident_id,
                "incident.status_changed",
                {"status": incident.status, "label": "Workflow resumed after approval"},
            )
            await session.commit()
            return True

    async def _persist_node_result(
        self,
        incident_id: str,
        node_name: str,
        output: dict[str, Any],
    ) -> None:
        async with self._database.session_factory() as session:
            workflow = await session.scalar(
                select(WorkflowRun).where(WorkflowRun.incident_id == incident_id)
            )
            if workflow is not None:
                workflow.last_node = node_name
                usage = output.get("usage")
                if isinstance(usage, dict):
                    normalized_usage = normalize_llm_usage(usage)
                    workflow.llm_input_tokens += normalized_usage["input_tokens"]
                    workflow.llm_cached_input_tokens += normalized_usage["cached_input_tokens"]
                    workflow.llm_output_tokens += normalized_usage["output_tokens"]
                    workflow.estimated_cost += estimate_llm_cost(
                        normalized_usage,
                        input_price_per_1m=self._settings.llm_input_price_per_1m,
                        output_price_per_1m=self._settings.llm_output_price_per_1m,
                        cached_input_price_per_1m=self._settings.llm_cached_input_price_per_1m,
                    )

            if node_name == "gather_evidence":
                if workflow is not None and any(
                    item.get("metadata", {}).get("degraded") for item in output.get("evidence", [])
                ):
                    workflow.degradation = "partial_evidence"
                for item in output.get("evidence", []):
                    content_hash = sha256(str(item["content"]).encode()).hexdigest()
                    existing = await session.scalar(
                        select(Evidence).where(
                            Evidence.incident_id == incident_id,
                            Evidence.content_hash == content_hash,
                        )
                    )
                    if existing is not None:
                        continue
                    session.add(
                        Evidence(
                            incident_id=incident_id,
                            kind=str(item["kind"]),
                            source=str(item["source"]),
                            title=str(item["title"]),
                            content=str(item["content"]),
                            content_hash=content_hash,
                            metadata_json=dict(item.get("metadata", {})),
                        )
                    )
                    await self._events.publish(
                        session,
                        incident_id,
                        "evidence.collected",
                        {"kind": item["kind"], "source": item["source"], "title": item["title"]},
                    )
            elif node_name == "hypothesize":
                await self._events.publish(
                    session, incident_id, "hypothesis.updated", output["hypothesis"]
                )
            elif node_name == "plan":
                existing_plan = await session.scalar(
                    select(ActionPlan).where(ActionPlan.incident_id == incident_id)
                )
                if existing_plan is None:
                    plan = output["action_plan"]
                    session.add(
                        ActionPlan(
                            incident_id=incident_id,
                            tool_name=plan["tool_name"],
                            arguments=plan["arguments"],
                            risk=plan["risk"],
                            rationale=plan["rationale"],
                            rollback=plan["rollback"],
                            verification=plan["verification"],
                            plan_hash=output["plan_hash"],
                            expires_at=now_local() + timedelta(minutes=15),
                        )
                    )
                await self._events.publish(
                    session,
                    incident_id,
                    "plan.created",
                    {**output["action_plan"], "plan_hash": output["plan_hash"]},
                )
            elif node_name == "policy_gate":
                await self._events.publish(
                    session, incident_id, "policy.evaluated", output["policy_decision"]
                )
            elif node_name == "execute":
                plan = await session.scalar(
                    select(ActionPlan).where(ActionPlan.incident_id == incident_id)
                )
                existing_execution = await session.scalar(
                    select(ActionExecution).where(
                        ActionExecution.idempotency_key == output["idempotency_key"]
                    )
                )
                if plan is not None and existing_execution is None:
                    session.add(
                        ActionExecution(
                            incident_id=incident_id,
                            plan_id=plan.id,
                            idempotency_key=output["idempotency_key"],
                            tool_name=plan.tool_name,
                            request=plan.arguments,
                            result=output["action_result"],
                            status="completed",
                            completed_at=now_local(),
                        )
                    )
                    plan.status = "executed"
                incident = await session.get(Incident, incident_id)
                if incident is not None:
                    incident.status = IncidentStatus.VERIFYING.value
                await self._events.publish(
                    session, incident_id, "action.completed", output["action_result"]
                )
            elif node_name == "verify":
                await self._events.publish(
                    session, incident_id, "verification.completed", output["verification"]
                )

            await self._events.publish(
                session,
                incident_id,
                "workflow.node_completed",
                {
                    "node": node_name,
                    "label": NODE_LABELS.get(node_name, node_name),
                    "status": output.get("status"),
                },
            )
            await session.commit()

    async def _mark_waiting(self, incident_id: str, state: dict[str, Any]) -> None:
        async with self._database.session_factory() as session:
            incident = await session.get(Incident, incident_id)
            if incident is None:
                return
            incident.status = IncidentStatus.WAITING_APPROVAL.value
            workflow = await session.scalar(
                select(WorkflowRun).where(WorkflowRun.incident_id == incident_id)
            )
            if workflow is not None:
                workflow.status = "waiting"
                workflow.last_node = "approval"
            await self._events.publish(
                session,
                incident_id,
                "approval.requested",
                {"plan_hash": state["plan_hash"], "label": "Human approval required"},
            )
            await self._events.publish(
                session,
                incident_id,
                "incident.status_changed",
                {"status": incident.status, "label": "Waiting for human approval"},
            )
            await session.commit()

    async def _mark_completed(self, incident_id: str, state: dict[str, Any]) -> None:
        async with self._database.session_factory() as session:
            incident = await session.get(Incident, incident_id)
            if incident is None:
                return
            approval = state.get("approval", {})
            verification = state.get("verification", {})
            if approval.get("decision") == "rejected":
                terminal = IncidentStatus.REJECTED
            elif verification.get("recovered"):
                terminal = IncidentStatus.RESOLVED
            else:
                terminal = IncidentStatus.MANUAL_HANDOFF
            incident.summary = str(state["hypothesis"]["statement"])
            incident.postmortem = str(state["postmortem"])
            incident.status = terminal.value
            workflow = await session.scalar(
                select(WorkflowRun).where(WorkflowRun.incident_id == incident_id)
            )
            if workflow is not None:
                workflow.status = "completed"
            await self._events.publish(
                session,
                incident_id,
                "incident.status_changed",
                {"status": terminal.value, "label": f"Workflow ended: {terminal.value}"},
            )
            await session.commit()

    async def _mark_failed(self, incident_id: str, exc: Exception) -> None:
        async with self._database.session_factory() as session:
            incident = await session.get(Incident, incident_id)
            if incident is None:
                return
            incident.status = IncidentStatus.FAILED.value
            workflow = await session.scalar(
                select(WorkflowRun).where(WorkflowRun.incident_id == incident_id)
            )
            if workflow is not None:
                workflow.status = "failed"
                workflow.error = type(exc).__name__
                workflow.degradation = "workflow_failed"
            await self._events.publish(
                session,
                incident_id,
                "workflow.failed",
                {"code": "WORKFLOW_FAILED", "message": str(exc), "retryable": False},
            )
            await session.commit()


class AnalysisDispatcher:
    def __init__(self, runner: AnalysisRunner | None, settings: Settings) -> None:
        self._runner = runner
        self._settings = settings
        self._tasks: set[asyncio.Task[None]] = set()

    def dispatch(self, incident_id: str) -> None:
        self._submit("sentinelops.analyze_incident", incident_id)

    def resume(self, incident_id: str, decision: dict[str, str]) -> None:
        if self._settings.execution_mode == "celery":
            Celery(broker=self._settings.redis_url).send_task(
                "sentinelops.resume_incident", args=[incident_id, decision]
            )
            return
        if self._runner is None:
            raise RuntimeError("inline execution requires an analysis runner")
        task = asyncio.create_task(self._runner.resume(incident_id, decision))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def _submit(self, task_name: str, incident_id: str) -> None:
        if self._settings.execution_mode == "celery":
            Celery(broker=self._settings.redis_url).send_task(task_name, args=[incident_id])
            return
        if self._runner is None:
            raise RuntimeError("inline execution requires an analysis runner")
        task = asyncio.create_task(self._runner.run(incident_id))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def shutdown(self) -> None:
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
