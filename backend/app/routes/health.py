from __future__ import annotations

from fastapi import APIRouter

from app.config import get_settings

router = APIRouter(tags=["meta"])


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    s = get_settings()
    return {
        "status": "ok",
        "env": s.app_env,
        "gateway": f"{s.sify_gateway_provider}:{s.sify_gateway_model}",
    }
