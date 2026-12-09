"""Create lookups and list recent ones, at ``/api/lookups``."""

import uuid
from datetime import datetime
from typing import Any

from db.accessors import lookups as accessor
from db.models.lookup import Lookup
from env.workflows import env as workflows_env
from fastapi import APIRouter
from mistralai_capabilities.workflows.client import get_client
from pydantic import BaseModel, Field

router = APIRouter()


class LookupCreate(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    address: str | None = Field(default=None, max_length=300)


class LookupInput(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    address: str | None = Field(default=None, max_length=300)


class LookupRead(BaseModel):
    id: str
    company_name: str
    address: str | None
    status: str
    error: str | None
    result: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


def _read(lookup: Lookup) -> LookupRead:
    return LookupRead(
        id=lookup.id,
        company_name=lookup.company_name,
        address=lookup.address,
        status=lookup.status,
        error=lookup.error,
        result=lookup.result,
        created_at=lookup.created_at,
        updated_at=lookup.updated_at,
    )


@router.post("")
async def create_lookup(data: LookupCreate) -> LookupRead:
    lookup = await accessor.create(
        Lookup(
            id=uuid.uuid4().hex, company_name=data.company_name, address=data.address
        )
    )
    client = await get_client()
    await client.workflows.execute_workflow_async(
        workflow_identifier="leadership_lookup",
        input=LookupInput(
            company_name=data.company_name, address=data.address
        ).model_dump(mode="json"),
        execution_id=lookup.id,
        deployment_name=workflows_env.deployment_name,
    )
    lookup.status = "running"
    lookup.execution_id = lookup.id
    return _read(await accessor.update(lookup))


@router.get("")
async def list_lookups() -> list[LookupRead]:
    return [_read(lookup) for lookup in await accessor.list_recent()]
