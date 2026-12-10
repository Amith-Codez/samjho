"""Vercel entry point: the FastAPI app without static serving (the CDN serves public/)."""

from app.main import create_app

app = create_app(serve_static=False)
