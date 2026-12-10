"""What the AI is allowed to do: read a report, explain unknown tests, translate. Nothing else.

Every answer is schema-validated; rows that don't validate are dropped, and every sentence the
AI writes for a user passes the Safety Guard before it is shown.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError

from app.core.safety import Guard
from app.llm.client import AIResult, AIUnavailableError, Chain
from app.models import Explanation, Lang, ReportRow

PROMPTS = Path(__file__).resolve().parents[2] / "prompts"
LANG_NAMES = {Lang.HI: "Hindi", Lang.TE: "Telugu"}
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


class Translated(BaseModel):
    """What the translator model must return."""

    texts: list[str] = Field(default_factory=list)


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


async def explain_unknown(
    client: Chain, names: list[str], guard: Guard
) -> tuple[dict[str, Explanation], str]:
    """Explanations for tests the glossary doesn't cover, each sentence safety-checked."""
    result = await client.generate(prompt("explainer"), block("tests", names), Explained)
    wanted = set(names)
    found = {
        item.name: Explanation(
            what=guard.clean(item.what),
            why=guard.clean(item.why),
            source=AI_SOURCE,
            ai_written=True,
        )
        for item in result.data.items
        if item.name in wanted
    }
    return found, result.provider


async def translate(client: Chain, texts: list[str], lang: Lang) -> list[str]:
    """Translate texts in one call; raise if the answer doesn't line up one-to-one."""
    payload = block("texts", {"language": LANG_NAMES[lang], "texts": texts})
    result = await client.generate(prompt("translator"), payload, Translated)
    if len(result.data.texts) != len(texts) or not all(t.strip() for t in result.data.texts):
        raise AIUnavailableError("translation did not line up")
    return result.data.texts
