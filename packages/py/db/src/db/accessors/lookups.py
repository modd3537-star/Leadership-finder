"""Reads and writes the `lookups` table. The hosts stay free of ORM queries."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlmodel import col

from db.engine import get_session_maker
from db.models.lookup import Lookup


async def create(lookup: Lookup) -> Lookup:
    async with get_session_maker()() as session:
        session.add(lookup)
        await session.commit()
        await session.refresh(lookup)
    return lookup


async def get(lookup_id: str) -> Lookup | None:
    async with get_session_maker()() as session:
        return await session.get(Lookup, lookup_id)


async def list_recent(limit: int = 50) -> list[Lookup]:
    async with get_session_maker()() as session:
        rows = await session.execute(select(Lookup).order_by(col(Lookup.created_at).desc()).limit(limit))
        return list(rows.scalars().all())


async def update(lookup: Lookup) -> Lookup:
    lookup.updated_at = datetime.now(UTC)
    async with get_session_maker()() as session:
        session.add(lookup)
        await session.commit()
        await session.refresh(lookup)
    return lookup
