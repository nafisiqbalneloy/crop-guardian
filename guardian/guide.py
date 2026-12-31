"""The disease guide. Every fact the app tells a farmer comes from this one file."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CROPS = ("rice", "potato", "tomato", "maize", "brinjal", "chilli", "jute", "wheat", "mango")
HEALTHY, UNKNOWN = "healthy", "unknown"


@lru_cache
def entries() -> tuple[dict, ...]:
    return tuple(json.loads((ROOT / "guide" / "diseases.json").read_text(encoding="utf-8")))


@lru_cache
def by_id() -> dict[str, dict]:
    return {e["id"]: e for e in entries()}


def ids_for(crop: str) -> list[str]:
    return [e["id"] for e in entries() if e["crop"] == crop]
