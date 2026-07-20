from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from sentinelops.agent.schemas import ApprovalDecision
from sentinelops.application.events import EventPublisher
from sentinelops.core.config import Settings
from sentinelops.core.time import ensure_local, now_local
from sentinelops.infrastructure.db.database import Database
from sentinelops.infrastructure.db.models import ActionPlan, Approval, Incident


class ApprovalConflictError(RuntimeError):
    pass


class ApprovalExpiredError(RuntimeError):
    pass


class ApprovalService:
    def __init__(self, database: Database, settings: Settings) -> None:
        self._database = database
        self._events = EventPublisher(settings)

    async def decide(
        self,
        incident_id: str,
        *,
        decision: str,
        actor: str,
        reason: str,
    ) -> tuple[Approval, bool]:
        async with self._database.session_factory() as session:
            plan = await session.scalar(
                select(ActionPlan).where(ActionPlan.incident_id == incident_id).with_for_update()
            )
            if plan is None:
                raise ApprovalConflictError("No action plan is waiting for approval")
            existing = await session.scalar(select(Approval).where(Approval.plan_id == plan.id))
            if existing is not None:
                return existing, False
            incident = await session.get(Incident, incident_id)
            if incident is None or incident.status != "waiting_approval":
                raise ApprovalConflictError("Incident is not waiting for approval")
            if ensure_local(plan.expires_at) <= now_local():
                plan.status = "expired"
                await session.commit()
                raise ApprovalExpiredError("Action plan approval window has expired")

            approval = Approval(
                incident_id=incident_id,
                plan_id=plan.id,
                decision=decision,
                actor=actor,
                reason=reason,
                plan_hash=plan.plan_hash,
            )
            session.add(approval)
            plan.status = decision
            plan_id = plan.id
            try:
                await session.flush()
            except IntegrityError:
                await session.rollback()
                existing = await session.scalar(select(Approval).where(Approval.plan_id == plan_id))
                if existing is None:
                    raise
                return existing, False
            await self._events.publish(
                session,
                incident_id,
                "approval.decided",
                {"decision": decision, "actor": actor, "reason": reason},
                actor=actor,
            )
            await session.commit()
            await session.refresh(approval)
            return approval, True

    @staticmethod
    def graph_decision(approval: Approval) -> dict[str, str]:
        return ApprovalDecision(
            decision=approval.decision,
            actor=approval.actor,
            reason=approval.reason,
            plan_hash=approval.plan_hash,
        ).model_dump()
