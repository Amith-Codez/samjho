"""HTTP layer: every endpoint, validation, size and rate limits, headers and spoofing."""

from __future__ import annotations

import base64
from typing import Any

import pytest
from app.main import create_app
from app.security.middleware import HEADERS, RateLimiter
from fastapi.testclient import TestClient

from tests.pdfs import text_pdf


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def rows(n: int = 2) -> list[dict[str, str]]:
    base = [
        {
            "name": "Haemoglobin",
            "value": "11.2",
            "unit": "g/dL",
            "range_text": "12.0 - 15.5",
            "flag": "L",
        },
        {"name": "TSH", "value": "3.1", "unit": "µIU/mL", "range_text": "0.4 - 4.0", "flag": ""},
    ]
    return (base * n)[:n]


def test_health_about_and_sample(client: TestClient) -> None:
    assert client.get("/api/health").json() == {
        "status": "ok",
        "ai": False,
        "providers": [],
        "glossary_tests": 49,
        "safety_rules": 10,
    }
    about = client.get("/api/about").json()
    assert len(about["safety_rules"]) == 10 and about["glossary_tests"] == 49
    sample = client.get("/api/sample").json()
    assert sample["latest"]["taken_on"] == "2026-12-02" and sample["text"]


def test_sample_report_flows_through_explain_and_compare(client: TestClient) -> None:
    sample = client.get("/api/sample").json()
    result = client.post("/api/explain", json={"rows": sample["latest"]["rows"]}).json()
    assert result["summary"]["outside"] == 6 and result["safety"]["passed"]
    assert result["questions"] and result["terms"][0]["term"] == "Reference range"
    compared = client.post(
        "/api/compare", json={"earlier": sample["earlier"], "later": sample["latest"]}
    ).json()
    assert len(compared["changes"]) == 7


def test_read_text_and_pdf(client: TestClient) -> None:
    text = client.post(
        "/api/read", json={"kind": "text", "data": client.get("/api/sample").json()["text"]}
    ).json()
    assert text["method"] == "text" and len(text["rows"]) == 6
    pdf = text_pdf(
        ["Haemoglobin 11.2 g/dL 12.0 - 15.5", "TSH 3.1 uIU/mL 0.4 - 4.0", "HbA1c 5.8 % 4.0 - 5.6"]
    )
    body = {"kind": "pdf", "mime": "application/pdf", "data": base64.b64encode(pdf).decode()}
    assert client.post("/api/read", json=body).json()["method"] == "pdf-text"


@pytest.mark.parametrize(
    "body",
    [
        {"kind": "image", "mime": "image/png", "data": base64.b64encode(b"GIF89a").decode()},
        {"kind": "text", "data": "nothing useful here"},
    ],
)
def test_unreadable_reports_get_a_friendly_422(client: TestClient, body: dict[str, Any]) -> None:
    res = client.post("/api/read", json=body)
    assert res.status_code == 422 and res.json()["error"]["code"] == "unreadable"


@pytest.mark.parametrize(
    "body",
    [
        {"rows": []},
        {"rows": rows(81)},
        {"rows": [{"name": "", "value": "1"}]},
        {"rows": rows(1), "lang": "fr"},
        {"rows": rows(1), "extra": 1},
        {"rows": [{**rows(1)[0], "name": "x" * 81}]},
    ],
)
def test_bad_input_is_rejected(client: TestClient, body: dict[str, Any]) -> None:
    res = client.post("/api/explain", json=body)
    assert res.status_code == 422 and "error" in res.json()


def test_security_headers_on_every_response(client: TestClient) -> None:
    for res in (client.get("/api/health"), client.get("/"), client.post("/api/explain", json={})):
        for name, value in HEADERS.items():
            assert res.headers[name] == value


def test_body_limits_allow_uploads_but_not_huge_json(client: TestClient) -> None:
    big = {"content": b"x" * 70_000, "headers": {"content-type": "application/json"}}
    assert client.post("/api/explain", **big).status_code == 413
    assert client.post("/api/read", **big).status_code == 422
    huge = {"content": b"x" * (6 * 1024 * 1024), "headers": {"content-type": "application/json"}}
    assert client.post("/api/read", **huge).status_code == 413


def test_rate_limits(client: TestClient) -> None:
    body = {"kind": "text", "data": "Haemoglobin 11.2 g/dL 12 - 15"}
    codes = [client.post("/api/read", json=body).status_code for _ in range(11)]
    assert codes[:10] == [200] * 10 and codes[10] == 429


def test_spoofed_forwarded_for_cannot_dodge_the_rate_limit(client: TestClient) -> None:
    codes = {
        client.post("/api/compare", json={}, headers={"x-forwarded-for": f"10.0.0.{n}"}).status_code
        for n in range(70)
    }
    assert 429 in codes


def test_rate_limiter_window_slides() -> None:
    limiter = RateLimiter({"/x": 2}, window_s=60)
    assert limiter.allow("a", "/x", now=0) and limiter.allow("a", "/x", now=1)
    assert not limiter.allow("a", "/x", now=2)
    assert limiter.allow("b", "/x", now=2) and limiter.allow("a", "/x", now=62)


def test_docs_are_not_exposed_and_static_files_are_served(client: TestClient) -> None:
    assert client.get("/docs").status_code == 404
    page = client.get("/")
    assert page.status_code == 200 and "Samjho" in page.text
    assert client.get("/js/main.js").status_code == 200
