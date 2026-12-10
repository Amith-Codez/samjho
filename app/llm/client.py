"""The AI boundary: small protocols, two provider adapters and a fail-over chain."""

from __future__ import annotations

import asyncio
import json
import os
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol, TypeVar, cast

import httpx
from google import genai
from google.genai import types
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)
DEFAULT_MODEL = "gemini-3.5-flash-lite"
GROQ_MODEL = "openai/gpt-oss-120b"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
CALL_TIMEOUT_S = 15.0
READ_TIMEOUT_S = 25.0
TRIP_AFTER = 2
COOL_DOWN_S = 30.0


class AIUnavailableError(RuntimeError):
    """The model could not answer in time or in the right shape."""


@dataclass(frozen=True)
class AIResult[M: BaseModel]:
    """A schema-validated model answer, what it cost and who answered."""

    data: M
    tokens: int
    provider: str = "AI"


class LLMClient(Protocol):
    """Anything that can turn a system prompt and user data into a validated schema."""

    async def generate(self, system: str, user: str, schema: type[T]) -> AIResult[T]:
        """Return the model's answer parsed into ``schema``, or raise AIUnavailableError."""
        ...


class FileReader(Protocol):
    """A provider that can also read a PDF or photo (only Gemini, here)."""

    async def read(
        self, system: str, user: str, blob: bytes, mime: str, schema: type[T]
    ) -> AIResult[T]:
        """Return what the model read from the file, parsed into ``schema``."""
        ...


class Chain(Protocol):
    """What the app needs from a provider chain; tests pass a scripted fake."""

    @property
    def can_read_files(self) -> bool:
        """Whether some provider can read PDFs and photos."""
        ...

    async def generate(self, system: str, user: str, schema: type[T]) -> AIResult[T]:
        """A schema-validated text answer."""
        ...

    async def read(
        self, system: str, user: str, blob: bytes, mime: str, schema: type[T]
    ) -> AIResult[T]:
        """A schema-validated answer about a file."""
        ...


class GeminiClient:
    """Gemini via the official google-genai SDK with JSON-schema output and a hard timeout."""

    def __init__(
        self, api_key: str, model: str = DEFAULT_MODEL, timeout_s: float = CALL_TIMEOUT_S
    ) -> None:
        self._client = genai.Client(api_key=api_key)
        self._model = model
        self._timeout_s = timeout_s

    async def generate(
        self, system: str, user: str, schema: type[T]
    ) -> AIResult[T]:  # pragma: no cover - live network call, covered by the chain tests
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.4,
        )
        try:
            resp = await asyncio.wait_for(
                self._client.aio.models.generate_content(
                    model=self._model, contents=user, config=config
                ),
                timeout=self._timeout_s,
            )
            data = schema.model_validate_json(resp.text or "")
        except Exception as exc:  # any SDK, network, timeout or parse failure means "no AI"
            raise AIUnavailableError(type(exc).__name__) from exc
        usage = resp.usage_metadata
        tokens = int(getattr(usage, "total_token_count", 0) or 0)
        return AIResult(data=data, tokens=tokens, provider="Gemini")

    async def read(
        self, system: str, user: str, blob: bytes, mime: str, schema: type[T]
    ) -> AIResult[T]:  # pragma: no cover - live network call, covered by the chain tests
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.0,
        )
        parts = [types.Part.from_bytes(data=blob, mime_type=mime), user]
        try:
            resp = await asyncio.wait_for(
                self._client.aio.models.generate_content(
                    model=self._model, contents=parts, config=config
                ),
                timeout=READ_TIMEOUT_S,
            )
            data = schema.model_validate_json(resp.text or "")
        except Exception as exc:  # any SDK, network, timeout or parse failure means "no AI"
            raise AIUnavailableError(type(exc).__name__) from exc
        tokens = int(getattr(resp.usage_metadata, "total_token_count", 0) or 0)
        return AIResult(data=data, tokens=tokens, provider="Gemini")


class GroqClient:
    """Groq's OpenAI-compatible chat API in JSON mode, validated against the same schema."""

    def __init__(
        self,
        api_key: str,
        model: str = GROQ_MODEL,
        timeout_s: float = CALL_TIMEOUT_S,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._key = api_key
        self._model = model
        self._timeout_s = timeout_s
        self._transport = transport
        self._http: httpx.AsyncClient | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    def _client(self) -> httpx.AsyncClient:
        """One pooled client per event loop, so the three parallel Workhorse calls share a
        warm TLS connection instead of each opening its own."""
        loop = asyncio.get_running_loop()
        if self._http is None or self._loop is not loop:
            self._http = httpx.AsyncClient(transport=self._transport, timeout=self._timeout_s)
            self._loop = loop
        return self._http

    def _payload(self, system: str, user: str, schema: type[BaseModel]) -> dict[str, object]:
        shape = json.dumps(schema.model_json_schema(), separators=(",", ":"))
        return {
            "model": self._model,
            "temperature": 0.4,
            "reasoning_effort": "low",
            "response_format": {"type": "json_object"},
            "messages": [
                {
                    "role": "system",
                    "content": f"{system}\n\nReply with one JSON object matching this schema:\n"
                    f"{shape}",
                },
                {"role": "user", "content": user},
            ],
        }

    async def generate(self, system: str, user: str, schema: type[T]) -> AIResult[T]:
        """Ask Groq and parse the answer, or raise AIUnavailableError."""
        headers = {"Authorization": f"Bearer {self._key}"}
        try:
            resp = await self._client().post(
                GROQ_URL, json=self._payload(system, user, schema), headers=headers
            )
            resp.raise_for_status()
            body = resp.json()
            data = schema.model_validate_json(body["choices"][0]["message"]["content"])
        except Exception as exc:  # network, HTTP status, shape or parse failure means "no AI"
            raise AIUnavailableError(type(exc).__name__) from exc
        tokens = int(body.get("usage", {}).get("total_tokens", 0) or 0)
        return AIResult(data=data, tokens=tokens, provider="Groq")


@dataclass
class _Link:
    name: str
    client: LLMClient
    failures: int = 0
    open_until: float = 0.0


class ChainClient:
    """Try providers in order; a provider that fails twice in a row rests for a while.

    The resting period (a circuit breaker) means one provider's outage costs one slow call,
    not one per agent step. Every answer says which provider gave it.
    """

    def __init__(
        self,
        providers: list[tuple[str, LLMClient]],
        cool_down_s: float = COOL_DOWN_S,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._links = [_Link(name, client) for name, client in providers]
        self._cool_down_s = cool_down_s
        self._clock = clock

    @property
    def names(self) -> list[str]:
        """Provider names in the order they are tried."""
        return [link.name for link in self._links]

    @property
    def can_read_files(self) -> bool:
        """Whether any provider in the chain can read a PDF or photo."""
        return any(hasattr(link.client, "read") for link in self._links)

    async def generate(self, system: str, user: str, schema: type[T]) -> AIResult[T]:
        """Return the first provider's valid answer, or raise with every reason."""
        return await self._run(lambda c: c.generate(system, user, schema), self._links)

    async def read(
        self, system: str, user: str, blob: bytes, mime: str, schema: type[T]
    ) -> AIResult[T]:
        """Read a file with the first provider that can, or raise with every reason."""
        readers = [link for link in self._links if hasattr(link.client, "read")]
        return await self._run(
            lambda c: cast(FileReader, c).read(system, user, blob, mime, schema), readers
        )

    async def _run(
        self, call: Callable[[LLMClient], Awaitable[AIResult[T]]], links: list[_Link]
    ) -> AIResult[T]:
        reasons: list[str] = []
        for link in links:
            if self._clock() < link.open_until:
                reasons.append(f"{link.name} resting")
                continue
            try:
                result = await call(link.client)
            except AIUnavailableError as exc:
                self._fail(link)
                reasons.append(f"{link.name} {exc}")
                continue
            link.failures = 0
            return AIResult(data=result.data, tokens=result.tokens, provider=link.name)
        raise AIUnavailableError("; ".join(reasons) or "no AI provider")

    def _fail(self, link: _Link) -> None:
        link.failures += 1
        if link.failures >= TRIP_AFTER:
            link.open_until = self._clock() + self._cool_down_s
            link.failures = 0


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


def provider_names() -> list[str]:
    """Which AI providers are configured, in fail-over order (never reveals a key)."""
    return [n for n, key in (("Gemini", "GEMINI_API_KEY"), ("Groq", "GROQ_API_KEY")) if _env(key)]


@lru_cache(maxsize=4)
def _chain(gemini: tuple[str, str], groq: tuple[str, str]) -> ChainClient | None:
    providers: list[tuple[str, LLMClient]] = []
    if gemini[0]:
        providers.append(("Gemini", GeminiClient(api_key=gemini[0], model=gemini[1])))
    if groq[0]:
        providers.append(("Groq", GroqClient(api_key=groq[0], model=groq[1])))
    return ChainClient(providers) if providers else None


def client_from_env() -> ChainClient | None:
    """The shared provider chain from the environment, or None to run on curated data only.

    It is built once per configuration, so the circuit breaker remembers across requests.
    """
    return _chain(
        (_env("GEMINI_API_KEY"), _env("GEMINI_MODEL", DEFAULT_MODEL)),
        (_env("GROQ_API_KEY"), _env("GROQ_MODEL", GROQ_MODEL)),
    )
