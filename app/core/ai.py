"""What the AI is allowed to do: read a report and explain unknown tests by name. Nothing else.

Every answer is schema-validated; rows that don't validate are dropped, and every sentence the
AI writes for a user passes the Safety Guard before it is shown.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from app.llm.client import AIResult, Chain
from app.models import Explanation, ReportRow

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"
AI_SOURCE = "AI-written, checked by the Safety Guard"


class _Row(BaseModel):
    name: str = ""
    value: str = ""
    unit: str = ""
    range_text: str = ""
    flag: str = ""


class ReadRows(BaseModel):
    """What the reader model must return."""

    rows: list[_Row] = Field(default_factory=list)


class _Explained(BaseModel):
    name: str
    what: str
    why: str


class Explained(BaseModel):
    """What the explainer model must return."""

    items: list[_Explained] = Field(default_factory=list)


@lru_cache(maxsize=8)
def prompt(name: str) -> str:
    """A system prompt from the prompts folder."""
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8")


def block(tag: str, data: object) -> str:
    """User data as JSON inside a tag; < and > are escaped so it can never close the tag."""
    text = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e")
    return f"<{tag}>{text}</{tag}>"


def keep_valid(raw: list[_Row]) -> list[ReportRow]:
    """Turn model rows into strict report rows, silently dropping any that don't validate."""
    rows: list[ReportRow] = []
    for item in raw:
        try:
            rows.append(ReportRow(**item.model_dump()))
        except ValidationError:
            continue
    return rows


async def read_file(client: Chain, blob: bytes, mime: str) -> tuple[list[ReportRow], str]:
    """Ask a vision model to copy the report's rows; returns the rows and who read them."""
    result: AIResult[ReadRows] = await client.read(
        prompt("reader"), "Copy every test result row from this report.", blob, mime, ReadRows
    )
    return keep_valid(result.data.rows), result.provider


async def read_text(client: Chain, text: str) -> tuple[list[ReportRow], str]:
    """Ask a model to copy rows from report text that the code parser couldn't read."""
    result = await client.generate(prompt("reader"), block("report", text[:20_000]), ReadRows)
    return keep_valid(result.data.rows), result.provider


_TEST_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ().,/%+'-]{0,39}$")
MAX_NAME_WORDS = 6


def explainable(name: str) -> bool:
    """Only short, plain test names go to the AI: a sentence hidden in a name never does."""
    return bool(_TEST_NAME.match(name)) and len(name.split()) <= MAX_NAME_WORDS


async def explain_unknown(client: Chain, names: list[str]) -> tuple[dict[str, Explanation], str]:
    """Explanations for tests the glossary doesn't cover (checked by the guard when shown)."""
    result = await client.generate(prompt("explainer"), block("tests", names), Explained)
    wanted = set(names)
    found = {
        item.name: Explanation(what=item.what, why=item.why, source=AI_SOURCE, ai_written=True)
        for item in result.data.items
        if item.name in wanted and item.what.strip()
    }
    return found, result.provider
