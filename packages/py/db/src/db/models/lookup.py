"""One leadership lookup: the company requested, its run state, and its result."""

from datetime import UTC, datetime

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(UTC)


class Lookup(SQLModel, table=True):
    __tablename__ = "lookups"

    id: str = Field(primary_key=True)
    company_name: str
    address: str | None = None
    # pending: accepted, run not started; running: the workflow is researching;
    # completed / failed: terminal.
    status: str = Field(default="pending", index=True)
    execution_id: str | None = None
    error: str | None = None
    # The workflow's LookupOutput, stored whole once the run completes.
    result: dict | None = Field(default=None, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
