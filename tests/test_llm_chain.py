"""The provider chain: Groq adapter, fail-over order and the circuit breaker."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx
import pytest
from app.llm import client as llm_client
from app.llm.client import AIResult, AIUnavailableError, ChainClient, GroqClient
from pydantic import BaseModel


class Answer(BaseModel):
    value: int


class Scripted:
    """A provider that fails a set number of times, then answers."""

    def __init__(self, fail_times: int = 0) -> None:
        self.fail_times = fail_times
        self.calls = 0

    async def generate(self, system: str, user: str, schema: type[Any]) -> AIResult[Any]:
        self.calls += 1
        if self.calls <= self.fail_times:
            raise AIUnavailableError("503")
        return AIResult(data=schema(value=self.calls), tokens=7)


def ask(chain: ChainClient) -> AIResult[Answer]:
    return asyncio.run(chain.generate("sys", "user", Answer))


def groq(handler: Any) -> GroqClient:
    return GroqClient(api_key="test-key", transport=httpx.MockTransport(handler))


def test_first_healthy_provider_answers_and_is_named() -> None:
    first, second = Scripted(), Scripted()
    result = ask(ChainClient([("Gemini", first), ("Groq", second)]))
    assert result.provider == "Gemini" and result.tokens == 7
    assert second.calls == 0


def test_failure_falls_over_to_the_next_provider() -> None:
    first, second = Scripted(fail_times=1), Scripted()
    result = ask(ChainClient([("Gemini", first), ("Groq", second)]))
    assert result.provider == "Groq"


def test_breaker_rests_a_failing_provider_then_retries_it() -> None:
    now = [0.0]
    first, second = Scripted(fail_times=2), Scripted()
    chain = ChainClient([("Gemini", first), ("Groq", second)], cool_down_s=30, clock=lambda: now[0])
    ask(chain)
    ask(chain)
    assert first.calls == 2
    assert ask(chain).provider == "Groq"
    assert first.calls == 2, "a resting provider is skipped, not called"
    now[0] = 31.0
    assert ask(chain).provider == "Gemini"


def test_all_providers_down_raises_with_every_reason() -> None:
    chain = ChainClient([("Gemini", Scripted(fail_times=9)), ("Groq", Scripted(fail_times=9))])
    with pytest.raises(AIUnavailableError, match="Gemini 503; Groq 503"):
        ask(chain)
    assert chain.names == ["Gemini", "Groq"]


def test_groq_sends_schema_and_parses_json_mode_answer() -> None:
    seen: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(json.loads(request.content))
        seen["auth"] = request.headers["Authorization"]
        answer = {"message": {"content": '{"value": 5}'}}
        body = {"choices": [answer], "usage": {"total_tokens": 42}}
        return httpx.Response(200, json=body)

    result = asyncio.run(groq(handler).generate("sys", "user", Answer))
    assert result == AIResult(data=Answer(value=5), tokens=42, provider="Groq")
    assert seen["response_format"] == {"type": "json_object"}
    assert '"value"' in seen["messages"][0]["content"]
    assert seen["auth"] == "Bearer test-key"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(503, json={"error": "busy"}),
        httpx.Response(200, json={"choices": [{"message": {"content": "not json"}}]}),
        httpx.Response(200, json={"choices": [{"message": {"content": '{"value": "x"}'}}]}),
        httpx.Response(200, json={"unexpected": True}),
    ],
)
def test_groq_failures_become_ai_unavailable(response: httpx.Response) -> None:
    with pytest.raises(AIUnavailableError):
        asyncio.run(groq(lambda _: response).generate("sys", "user", Answer))


def test_env_builds_one_shared_chain_without_exposing_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "g-test")
    monkeypatch.setenv("GROQ_API_KEY", "q-test")
    chain = llm_client.client_from_env()
    assert chain is not None and chain.names == ["Gemini", "Groq"]
    assert llm_client.client_from_env() is chain
    assert llm_client.provider_names() == ["Gemini", "Groq"]
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.delenv("GROQ_API_KEY")
    assert llm_client.client_from_env() is None
    assert llm_client.provider_names() == []


def test_groq_reuses_one_connection_pool_per_event_loop() -> None:
    client = GroqClient("k", transport=httpx.MockTransport(lambda _r: httpx.Response(503)))

    async def pools() -> tuple[httpx.AsyncClient, httpx.AsyncClient]:
        return client._client(), client._client()

    first, again = asyncio.run(pools())
    assert first is again
    assert asyncio.run(pools())[0] is not first  # a new loop gets a fresh pool


class Reader(Scripted):
    """A provider that can also read files."""

    async def read(
        self, system: str, user: str, blob: bytes, mime: str, schema: type[Any]
    ) -> AIResult[Any]:
        return await self.generate(system, user, schema)


def test_files_go_only_to_providers_that_can_read_them() -> None:
    text_only, reader = Scripted(), Reader()
    chain = ChainClient([("Groq", text_only), ("Gemini", reader)])
    assert chain.can_read_files
    result = asyncio.run(chain.read("sys", "user", b"%PDF-", "application/pdf", Answer))
    assert result.provider == "Gemini" and text_only.calls == 0
    assert not ChainClient([("Groq", Scripted())]).can_read_files
