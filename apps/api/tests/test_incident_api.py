import asyncio
from typing import Any

import pytest
from asgi_lifespan import LifespanManager
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient


async def wait_for_status(
    client: AsyncClient,
    incident_id: str,
    statuses: set[str],
) -> dict[str, Any]:
    for _ in range(250):
        response = await client.get(f"/api/v1/incidents/{incident_id}")
        assert response.status_code == 200
        incident = response.json()
        if incident["status"] in statuses:
            return incident
        await asyncio.sleep(0.02)
    raise AssertionError(f"incident did not reach one of {statuses}")


async def approve(client: AsyncClient, incident_id: str) -> dict[str, Any]:
    response = await client.post(
        f"/api/v1/incidents/{incident_id}/approval",
        json={
            "decision": "approved",
            "actor": "integration-approver",
            "reason": "Evidence, rollback and verification criteria reviewed.",
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.integration
async def test_health_approval_execution_and_recovery(app: FastAPI) -> None:
    async with (
        LifespanManager(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        health = await client.get("/api/v1/health/ready")
        assert health.status_code == 200
        assert health.json()["dependencies"] == {"database": "ok"}
        assert health.headers["x-content-type-options"] == "nosniff"
        assert health.headers["x-frame-options"] == "DENY"

        scenarios = await client.get("/api/v1/scenarios")
        assert len(scenarios.json()) == 3
        runbooks = await client.get("/api/v1/runbooks")
        assert len(runbooks.json()) == 3

        created = await client.post(
            "/api/v1/incidents",
            json={"scenario_id": "checkout-deployment-regression"},
        )
        incident_id = created.json()["id"]
        waiting = await wait_for_status(client, incident_id, {"waiting_approval", "failed"})
        assert waiting["status"] == "waiting_approval"
        assert waiting["action_plan"]["tool_name"] == "simulate_restore_db_pool"
        assert waiting["action_plan"]["expires_at"].endswith("+08:00")
        assert len(waiting["evidence"]) == 4

        first_approval = await approve(client, incident_id)
        duplicate_approval = await approve(client, incident_id)
        assert duplicate_approval["id"] == first_approval["id"]

        incident = await wait_for_status(
            client,
            incident_id,
            {"resolved", "manual_handoff", "failed"},
        )
        assert incident["status"] == "resolved"
        assert len(incident["executions"]) == 1
        assert incident["executions"][0]["status"] == "completed"
        assert incident["created_at"].endswith("+08:00")
        event_types = [item["event_type"] for item in incident["events"]]
        for required in {
            "plan.created",
            "policy.evaluated",
            "approval.requested",
            "approval.decided",
            "action.completed",
            "verification.completed",
        }:
            assert required in event_types


@pytest.mark.integration
async def test_rejection_never_executes_action(app: FastAPI) -> None:
    async with (
        LifespanManager(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        created = await client.post(
            "/api/v1/incidents",
            json={"scenario_id": "catalog-memory-pressure"},
        )
        incident_id = created.json()["id"]
        await wait_for_status(client, incident_id, {"waiting_approval"})
        rejected = await client.post(
            f"/api/v1/incidents/{incident_id}/approval",
            json={
                "decision": "rejected",
                "actor": "risk-owner",
                "reason": "Change window is closed.",
            },
        )
        assert rejected.status_code == 200
        incident = await wait_for_status(client, incident_id, {"rejected", "failed"})
        assert incident["status"] == "rejected"
        assert incident["executions"] == []


@pytest.mark.integration
async def test_deduplication_returns_existing_incident(app: FastAPI) -> None:
    async with (
        LifespanManager(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        payload = {
            "scenario_id": "catalog-memory-pressure",
            "dedup_key": "catalog:oom:test-window",
        }
        first = await client.post("/api/v1/incidents", json=payload)
        second = await client.post("/api/v1/incidents", json=payload)
        assert first.json()["id"] == second.json()["id"]
        await wait_for_status(client, first.json()["id"], {"waiting_approval"})


@pytest.mark.integration
async def test_sse_replays_persisted_events_and_closes(app: FastAPI) -> None:
    async with (
        LifespanManager(app),
        AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
    ):
        created = await client.post(
            "/api/v1/incidents",
            json={"scenario_id": "payments-downstream-timeout"},
        )
        incident_id = created.json()["id"]
        await wait_for_status(client, incident_id, {"waiting_approval"})
        await approve(client, incident_id)
        await wait_for_status(client, incident_id, {"resolved", "failed"})

        async with client.stream("GET", f"/api/v1/incidents/{incident_id}/events") as stream:
            body = "".join([chunk async for chunk in stream.aiter_text()])
        assert stream.status_code == 200
        assert "event: approval.requested" in body
        assert "event: verification.completed" in body
        assert "event: stream.closed" in body
        assert "+08:00" in body
