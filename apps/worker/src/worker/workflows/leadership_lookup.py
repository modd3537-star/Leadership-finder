"""Leadership lookup: identify a company's C-suite and owners, then find their direct contacts.

Two research steps, each a durable agent session with the built-in web search tool:

1. The identifier names the company (the optional address disambiguates same-named
   ones) and lists its C-suite, founders and owners.
2. The contact researcher hunts one person's direct email and phone. Every address or
   number is labeled `verified` (published by an authoritative source) or `inferred`
   (guessed from an email pattern), so the app never presents a guess as fact.
"""

import asyncio
import json
import re
from datetime import timedelta
from typing import Literal

import mistralai.client.models
import mistralai.workflows.plugins.mistralai as workflows_mistralai
from mistralai import workflows
from mistralai.client.models import WebSearchTool
from pydantic import BaseModel, Field

MODEL = "mistral-medium-latest"
# A company rarely has more C-suite principals than this; the cap keeps one run bounded.
MAX_PEOPLE = 8
# The agent loop's turn budget: enough to search, open a page and answer.
MAX_TURNS = 8

ContactStatus = Literal["verified", "inferred", "not_found"]
RoleCategory = Literal["ceo", "cfo", "coo", "cto", "founder", "owner", "other_executive"]

IDENTIFY_PROMPT = (
    """You are a business researcher. Identify the company the user names, then list \
its current C-suite executives, founders and owners.

Rules:
- If several companies share the name, use the address the user gave to pick the right one, and say \
in `summary` which one you picked.
"""
    + f"- List at most the {MAX_PEOPLE} most senior people: CEO, CFO, COO, CTO, founders, owners. \
Leave out advisory boards, non-executive directors and mid-level managers.\n"
    + """- `role_category` is exactly one of: ceo, cfo, coo, cto, founder, owner, other_executive. A \
founder who is also CEO takes "ceo".
- For private companies with identifiable owners (proprietors, majority shareholders), list them \
with role_category "owner".
- Answer with JSON only, no prose around it: \
{"company_name": str, "summary": str, "people": [{"name": str, "title": str, "role_category": one \
of the categories}]}
"""
)

CONTACT_PROMPT = """You are a business-contact researcher. Find the direct professional contact \
details of one person at one company, using public sources only: the company's site, official \
bios, press releases, conference pages, filings and public directories.

Rules:
- A direct email means the person's own address, not a generic info@ or contact@ inbox, unless the \
person is the owner of a small business and the public listing shows that address as theirs.
- `email_status` / `phone_status`: "verified" when an authoritative source shows exactly that \
address or number for the person; "inferred" when you constructed it from a published email \
pattern; "not_found" otherwise. Never present an inferred value as verified.
- `source_url` is the single best page backing the result; a status other than not_found without a \
source backing it is not allowed.
- Leave out anything you cannot back: an empty field beats an invented one.
- Answer with JSON only: {"email": str, "email_status": str, "phone": str, "phone_status": str, \
"linkedin_url": str, "source_url": str, "notes": str}
"""


class Person(BaseModel):
    name: str
    title: str
    role_category: RoleCategory


class LeadershipResearch(BaseModel):
    company_name: str
    summary: str
    people: list[Person]


class ContactResult(BaseModel):
    name: str
    title: str
    role_category: RoleCategory
    email: str | None = None
    email_status: ContactStatus = "not_found"
    phone: str | None = None
    phone_status: ContactStatus = "not_found"
    linkedin_url: str | None = None
    source_url: str | None = None
    notes: str | None = None


class LookupInput(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    address: str | None = Field(default=None, max_length=300)


class LookupOutput(BaseModel):
    company_name: str
    summary: str
    contacts: list[ContactResult]


def extract_json(content: str) -> dict:
    """The JSON object in a model answer: fenced block first, else the outermost braces."""
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", content, re.DOTALL)
    text = fenced.group(1) if fenced else content
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError(f"no JSON object in the answer: {content[:200]!r}")
    parsed = json.loads(text[start : end + 1])
    if not isinstance(parsed, dict):
        raise TypeError("the answer is not a JSON object")
    return parsed


async def _research(instructions: str, question: str) -> dict:
    """Run one research agent session and return the JSON object in its final answer."""
    agent = workflows_mistralai.Agent(
        model=MODEL,
        name="leadership-researcher",
        description="Finds company leadership and their public direct contact details.",
        instructions=instructions,
        tools=[WebSearchTool()],
    )
    outputs = await workflows_mistralai.Runner.run(
        agent=agent,
        inputs=question,
        session=workflows_mistralai.RemoteSession(),
        max_turns=MAX_TURNS,
    )
    answer = "\n".join(output.text for output in outputs if isinstance(output, mistralai.client.models.TextChunk))
    return extract_json(answer)


@workflows.activity(
    start_to_close_timeout=timedelta(minutes=15),
    retry_policy_max_attempts=3,
)
async def research_leadership(company_name: str, address: str | None) -> LeadershipResearch:
    location = f"\nCompany address (use it to disambiguate): {address}" if address else ""
    return LeadershipResearch.model_validate(
        await _research(
            IDENTIFY_PROMPT,
            f"Company: {company_name}{location}\nList the leadership.",
        )
    )


@workflows.activity(
    start_to_close_timeout=timedelta(minutes=15),
    retry_policy_max_attempts=3,
)
async def research_contact(company_name: str, person: Person) -> ContactResult:
    answer = await _research(
        CONTACT_PROMPT,
        f"Company: {company_name}\nPerson: {person.name} — {person.title}",
    )
    return ContactResult(
        name=person.name,
        title=person.title,
        role_category=person.role_category,
        email=answer.get("email") or None,
        email_status=answer.get("email_status") or "not_found",
        phone=answer.get("phone") or None,
        phone_status=answer.get("phone_status") or "not_found",
        linkedin_url=answer.get("linkedin_url") or None,
        source_url=answer.get("source_url") or None,
        notes=answer.get("notes") or None,
    )


@workflows.workflow.define(name="leadership_lookup")
class LeadershipLookup:
    @workflows.workflow.entrypoint
    async def run(self, data: LookupInput) -> LookupOutput:
        research = await research_leadership(data.company_name, data.address)
        people = research.people[:MAX_PEOPLE]
        contacts = await asyncio.gather(*[research_contact(research.company_name, person) for person in people])
        return LookupOutput(
            company_name=research.company_name,
            summary=research.summary,
            contacts=list(contacts),
        )
