import math
import re
from hashlib import sha256
from typing import Any

from sqlalchemy import select

from ops_simulator import OpsSimulator
from sentinelops.infrastructure.db.database import Database
from sentinelops.infrastructure.db.models import Runbook, RunbookChunk

EMBEDDING_DIMENSIONS = 64


def deterministic_embedding(text: str) -> list[float]:
    """Create a stable local embedding so tests and demos need no embedding API."""
    vector = [0.0] * EMBEDDING_DIMENSIONS
    for token in re.findall(r"[\w.-]+", text.lower()):
        digest = sha256(token.encode()).digest()
        index = int.from_bytes(digest[:2], "big") % EMBEDDING_DIMENSIONS
        vector[index] += 1.0 if digest[2] % 2 else -1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def chunk_text(content: str, *, max_chars: int = 700) -> list[str]:
    paragraphs = [part.strip() for part in content.split("\n\n") if part.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs or [content.strip()]:
        candidate = f"{current}\n\n{paragraph}".strip()
        if current and len(candidate) > max_chars:
            chunks.append(current)
            current = paragraph
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


class RunbookService:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def import_runbook(
        self,
        *,
        service: str,
        title: str,
        content: str,
        source_key: str,
        version: int = 1,
    ) -> Runbook:
        async with self._database.session_factory() as session:
            existing = await session.scalar(select(Runbook).where(Runbook.source_key == source_key))
            if existing is not None:
                return existing
            runbook = Runbook(
                service=service,
                title=title,
                content=content,
                source_key=source_key,
                version=version,
            )
            session.add(runbook)
            await session.flush()
            for position, chunk in enumerate(chunk_text(content)):
                session.add(
                    RunbookChunk(
                        runbook_id=runbook.id,
                        position=position,
                        content=chunk,
                        embedding=deterministic_embedding(chunk),
                        metadata_json={"source_key": source_key, "title": title},
                    )
                )
            await session.commit()
            await session.refresh(runbook)
            return runbook

    async def seed_from_simulator(self, simulator: OpsSimulator) -> None:
        for scenario in simulator.list_scenarios():
            item = simulator.collect_kind(scenario.id, "runbook")
            metadata = dict(item["metadata"])
            await self.import_runbook(
                service=scenario.service,
                title=str(item["title"]),
                content=str(item["content"]),
                source_key=str(metadata["runbook"]),
                version=int(metadata["version"]),
            )

    async def list_runbooks(self) -> list[Runbook]:
        async with self._database.session_factory() as session:
            return list((await session.scalars(select(Runbook).order_by(Runbook.service))).all())

    async def search(self, query: str, *, service: str, top_k: int = 3) -> list[dict[str, Any]]:
        query_vector = deterministic_embedding(query)
        async with self._database.session_factory() as session:
            dialect = session.bind.dialect.name if session.bind is not None else "sqlite"
            statement = select(RunbookChunk).join(Runbook).where(Runbook.service == service)
            if dialect == "postgresql":
                statement = statement.order_by(RunbookChunk.embedding.cosine_distance(query_vector))
                chunks = list((await session.scalars(statement.limit(top_k))).all())
                scores: list[float | None] = [None] * len(chunks)
            else:
                chunks = list((await session.scalars(statement)).all())
                scored = sorted(
                    (
                        sum(a * b for a, b in zip(query_vector, chunk.embedding, strict=True)),
                        chunk,
                    )
                    for chunk in chunks
                )
                scored.reverse()
                chunks = [chunk for _, chunk in scored[:top_k]]
                scores = [score for score, _ in scored[:top_k]]
            return [
                {
                    "key": f"runbook:{chunk.id}",
                    "kind": "runbook",
                    "source": "pgvector-runbook-index",
                    "title": str(chunk.metadata_json.get("title", "Runbook match")),
                    "content": chunk.content,
                    "metadata": {
                        **chunk.metadata_json,
                        "chunk_id": chunk.id,
                        "position": chunk.position,
                        "score": score,
                    },
                }
                for chunk, score in zip(chunks, scores, strict=True)
            ]
