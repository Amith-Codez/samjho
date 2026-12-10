"""A scripted stand-in for the provider chain: fast, offline and deterministic."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

from app.llm.client import AIResult, AIUnavailableError
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)
Reply = dict[str, Any] | Exception | Callable[[str], dict[str, Any]]


class FakeChain:
    """Answers each schema from scripted replies and records every call."""

    def __init__(self, replies: dict[str, Reply], can_read: bool = True) -> None:
        self.replies = replies
        self.calls: list[tuple[str, str]] = []
        self.can_read_files = can_read

    def _answer(self, schema: type[T], user: str) -> AIResult[T]:
        self.calls.append((schema.__name__, user))
        reply = self.replies.get(schema.__name__, AIUnavailableError("no scripted reply"))
        if isinstance(reply, Exception):
            raise reply
        data = reply(user) if callable(reply) else reply
        return AIResult(data=schema.model_validate(data), tokens=10, provider="Fake")

    async def generate(self, system: str, user: str, schema: type[T]) -> AIResult[T]:
        """A text answer."""
        return self._answer(schema, user)

    async def read(
        self, system: str, user: str, blob: bytes, mime: str, schema: type[T]
    ) -> AIResult[T]:
        """A file answer."""
        return self._answer(schema, f"<file {mime} {len(blob)}>")
