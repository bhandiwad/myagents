"""Sify Agentic Blueprint — backend entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import init_db
from .routes import audit, cases, checkpoints, documents, health


@asynccontextmanager
async def lifespan(app: FastAPI):  # noqa: ARG001
    await init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Sify Agentic Blueprint",
        version="0.1.0",
        description="Backend for the Sify KYC Analyst Agent (and future Tender / Credit verticals).",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router)
    app.include_router(cases.router)
    app.include_router(checkpoints.router)
    app.include_router(audit.router)
    app.include_router(documents.router)
    return app


app = create_app()
