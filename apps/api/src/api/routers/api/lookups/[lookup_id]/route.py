"""One lookup, at ``/api/lookups/{lookup_id}``: its stored state, synced with its run.

While the run is live the platform is asked for its state: once it finishes, the
result is stored and the row goes terminal, so later reads answer from the database.
"""

from typing import Any

from db.accessors import lookups as accessor
from db.models.lookup import Lookup
from fastapi import APIRouter, HTTPException
from mistralai.client.models import WorkflowExecutionResponse
from mistralai_capabilities.workflows.client import get_client

from api.routers.api.lookups.route import LookupRead

router = APIRouter()

_TERMINAL = {"completed", "failed"}
_FAILED_RUNS = {"FAILED", "CANCELED", "TERMINATED", "TIMED_OUT"}


async def _sync(lookup: Lookup) -> Lookup:
    if lookup.status in _TERMINAL or not lookup.execution_id:
        return lookup
    client = await get_client()
    execution: WorkflowExecutionResponse = (
        await client.workflows.executions.get_workflow_execution_async(
            execution_id=lookup.execution_id
        )
    )
    status = str(execution.status)
    if status == "COMPLETED":
        result = execution.result
        lookup.result = result if isinstance(result, dict) else {"raw": result}
        lookup.status = "completed"
        lookup.error = None
    elif status in _FAILED_RUNS:
        lookup.status = "failed"
        lookup.error = f"The research run ended with status {status}."
    else:
        lookup.status = "running"
    return await accessor.update(lookup)


@router.get("")
async def get_lookup(lookup_id: str) -> LookupRead:
    lookup = await accessor.get(lookup_id)
    if lookup is None:
        raise HTTPException(status_code=404, detail="Lookup not found")
    result: dict[str, Any] | None = (await _sync(lookup)).result
    return LookupRead(
        id=lookup.id,
        company_name=lookup.company_name,
        address=lookup.address,
        status=lookup.status,
        error=lookup.error,
        result=result,
        created_at=lookup.created_at,
        updated_at=lookup.updated_at,
    )
