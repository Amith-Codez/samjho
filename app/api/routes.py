"""HTTP endpoints. Thin on purpose: validate, call the core, return one error shape."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.core import glossary, samples, service
from app.core.compare import compare as compare_reports
from app.core.files import FileRejectedError
from app.core.safety import demo, rule_labels
from app.llm.client import client_from_env, provider_names
from app.models import CompareRequest, CompareResult, ExplainRequest, ExplainResult, ReadRequest
from app.security.middleware import error

router = APIRouter(prefix="/api")


@router.get("/health")
async def health() -> dict[str, Any]:
    """Liveness plus what is available. Never reveals a key."""
    names = provider_names()
    return {
        "status": "ok",
        "ai": bool(names),
        "providers": names,
        "glossary_tests": len(glossary.entries()),
        "safety_rules": len(rule_labels()),
    }


@router.get("/about")
async def about() -> dict[str, Any]:
    """The Safety Guard rules and glossary size, for the How it works section."""
    rules = [{"id": i, "label": label} for i, label in rule_labels()]
    return {"safety_rules": rules, "glossary_tests": len(glossary.entries()), "demo": demo()}


@router.get("/sample")
async def sample() -> dict[str, Any]:
    """Two dated sample reports and some sample report text. Nothing personal."""
    return {
        "latest": samples.LATEST.model_dump(mode="json"),
        "earlier": samples.EARLIER.model_dump(mode="json"),
        "text": samples.PASTE,
    }


@router.post("/read", response_model=None)
async def read(req: ReadRequest) -> dict[str, Any] | JSONResponse:
    """Turn a PDF, photo or text into rows for the user to check. Nothing is stored."""
    try:
        result = await service.read(req, client_from_env())
    except (FileRejectedError, service.UnreadableReportError) as exc:
        return error(422, "unreadable", str(exc))
    return result.model_dump(mode="json")


@router.post("/explain")
async def explain(req: ExplainRequest) -> ExplainResult:
    """Check every value against the report's ranges and explain it in plain language."""
    return await service.explain(req, client_from_env())


@router.post("/compare")
async def compare(req: CompareRequest) -> CompareResult:
    """Compare two reports by test name and unit. Pure code, no AI."""
    return compare_reports(req)
