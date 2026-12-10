"""The lookup workflow's research steps parse model answers and label contacts."""

import pytest
from pydantic import ValidationError
from worker.workflows import leadership_lookup as ll


def test_extract_json_reads_a_fenced_block() -> None:
    content = 'Sure.\n```json\n{"company_name": "Acme", "summary": "s", "people": []}\n```'
    assert ll.extract_json(content)["company_name"] == "Acme"


def test_extract_json_reads_the_outermost_braces() -> None:
    content = 'Here: {"a": {"b": 1}} hope that helps'
    assert ll.extract_json(content) == {"a": {"b": 1}}


def test_extract_json_rejects_prose_without_json() -> None:
    with pytest.raises(ValueError, match="no JSON object"):
        ll.extract_json("I could not find anything.")


async def test_research_leadership_parses_the_model_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_research(instructions: str, question: str) -> dict:
        return {
            "company_name": "Acme Corp",
            "summary": "The Delaware tools maker.",
            "people": [{"name": "J. Smith", "title": "CEO", "role_category": "ceo"}],
        }

    monkeypatch.setattr(ll, "_research", fake_research)
    research = await ll.research_leadership("acme", "12 Main St")
    assert research.company_name == "Acme Corp"
    assert research.people[0].role_category == "ceo"


async def test_research_contact_defaults_to_not_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_research(instructions: str, question: str) -> dict:
        return {"email": "", "phone": None, "notes": "nothing public"}

    monkeypatch.setattr(ll, "_research", fake_research)
    person = ll.Person(name="J. Smith", title="CEO", role_category="ceo")
    contact = await ll.research_contact("acme", person)
    assert contact.email_status == "not_found"
    assert contact.phone_status == "not_found"
    assert contact.email is None
    assert contact.notes == "nothing public"


def test_contact_result_rejects_an_unknown_role_category() -> None:
    with pytest.raises(ValidationError):
        ll.ContactResult.model_validate({"name": "X", "title": "CTO", "role_category": "intern"})
