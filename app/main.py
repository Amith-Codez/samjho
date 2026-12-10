"""FastAPI application: API routes, validation errors, security, and the static frontend locally."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.security.middleware import SecurityMiddleware, error

PUBLIC = Path(__file__).resolve().parents[1] / "public"


def _field(loc: tuple[object, ...]) -> str:
    return ".".join(str(p) for p in loc if p != "body") or "body"


def create_app(serve_static: bool = True) -> FastAPI:
    """Build the app. On Vercel the CDN serves ``public/`` so static serving is off."""
    app = FastAPI(title="Samjho", version="1.0.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(SecurityMiddleware)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {"loc": (), "msg": "Invalid input"}
        message = f"{_field(tuple(first.get('loc', ())))}: {first.get('msg', 'Invalid input')}"
        return error(422, "invalid_input", message[:200])

    app.include_router(router)
    if serve_static and PUBLIC.exists():
        app.mount("/", StaticFiles(directory=PUBLIC, html=True), name="static")
    return app


app = create_app()
