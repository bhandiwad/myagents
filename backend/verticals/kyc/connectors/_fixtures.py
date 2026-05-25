"""Shared fixture loader for mock connectors. Single source of truth."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

FIXTURE_PATH = Path(__file__).resolve().parents[4] / "seeds" / "kyc" / "connector_fixtures.json"


@lru_cache(maxsize=1)
def load_fixtures() -> dict[str, Any]:
    if not FIXTURE_PATH.exists():
        return {}
    with FIXTURE_PATH.open() as f:
        return json.load(f)


def fixture(connector: str, key: str, default: Any = None) -> Any:
    return load_fixtures().get(connector, {}).get(key, default)
