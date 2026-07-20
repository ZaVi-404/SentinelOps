import hashlib
import hmac
import json
from typing import Any

from sqlalchemy import select

from sentinelops.core.config import Settings
from sentinelops.infrastructure.db.database import Database
from sentinelops.infrastructure.db.models import AuditEvent


class AuditChain:
    def __init__(self, database: Database, settings: Settings) -> None:
        self._database = database
        self._settings = settings

    def _hash(self, event: AuditEvent) -> str | None:
        if self._settings.audit_hmac_key is None:
            return None
        canonical = json.dumps(
            {
                "incident_id": event.incident_id,
                "sequence": event.sequence,
                "event_type": event.event_type,
                "actor": event.actor,
                "payload": event.payload,
                "prev_hash": event.prev_hash,
            },
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        return hmac.new(
            self._settings.audit_hmac_key.get_secret_value().encode(),
            canonical,
            hashlib.sha256,
        ).hexdigest()

    async def verify(self, incident_id: str) -> dict[str, Any]:
        async with self._database.session_factory() as session:
            events = list(
                (
                    await session.scalars(
                        select(AuditEvent)
                        .where(AuditEvent.incident_id == incident_id)
                        .order_by(AuditEvent.sequence)
                    )
                ).all()
            )
        previous_hash: str | None = None
        checked = 0
        for event in events:
            if event.event_hash is None:
                previous_hash = event.event_hash
                continue
            if event.prev_hash != previous_hash or not hmac.compare_digest(
                event.event_hash, self._hash(event) or ""
            ):
                return {"valid": False, "checked": checked, "failed_sequence": event.sequence}
            previous_hash = event.event_hash
            checked += 1
        return {"valid": True, "checked": checked, "legacy_events": len(events) - checked}
