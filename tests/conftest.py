"""Shared fixtures. Tests never reach a real AI provider, even if keys are set in the shell."""

from __future__ import annotations

import pytest
from app.core import service
from app.llm import client as llm_client


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    """No keys, an empty provider cache and an empty explanation cache for every test."""
    for key in ("GEMINI_API_KEY", "GROQ_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    llm_client._chain.cache_clear()
    service._explained.clear()
