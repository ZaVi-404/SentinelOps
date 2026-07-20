import hashlib
import hmac
import json
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from sentinelops.core.config import get_settings
from sentinelops.core.redaction import redact_value
from sentinelops.infrastructure.db.models import AuditEvent, IncidentEvent


class EventPublisher:
    async def publish(
        self,
        session: AsyncSession,
        incident_id: str,
        event_type: str,
        data: dict[str, Any],
        *,
        actor: str = "system",
    ) -> IncidentEvent:
        sequence = await session.scalar(
            select(func.coalesce(func.max(AuditEvent.sequence), 0) + 1).where(
                AuditEvent.incident_id == incident_id
            )
        )
        previous = await session.scalar(
            select(AuditEvent)
            .where(AuditEvent.incident_id == incident_id)
            .order_by(AuditEvent.sequence.desc())
        )
        safe_payload = redact_value(data)
        prev_hash = previous.event_hash if previous is not None else None
        canonical = json.dumps(
            {
                "incident_id": incident_id,
                "sequence": int(sequence or 1),
                "event_type": event_type,
                "actor": actor,
                "payload": safe_payload,
                "prev_hash": prev_hash,
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        settings = get_settings()
        key = (
            settings.audit_hmac_key.get_secret_value().encode()
            if settings.audit_hmac_key is not None
            else b"sentinelops-development-audit"
        )
        event_hash = hmac.new(key, canonical, hashlib.sha256).hexdigest()
        event = IncidentEvent(incident_id=incident_id, event_type=event_type, data=safe_payload)
        session.add(event)
        session.add(
            AuditEvent(
                incident_id=incident_id,
                sequence=int(sequence or 1),
                event_type=event_type,
                actor=actor,
                payload=safe_payload,
                prev_hash=prev_hash,
                event_hash=event_hash,
            )
        )
        await session.flush()
        return event
