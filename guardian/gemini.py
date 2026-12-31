"""Gemini, over plain HTTP. It is asked about the photo and is never told what the leaf model said."""
from __future__ import annotations

import base64
import json
import os

import httpx

from .decide import Opinion
from .guide import CROPS, HEALTHY, UNKNOWN, by_id, ids_for

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


class Unavailable(Exception):
    """No key, no network, or a reply that cannot be used."""


def ready() -> bool:
    return bool(os.getenv("GEMINI_API_KEY"))


def call(parts: list[dict], schema: dict, timeout: float = 25) -> dict:
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise Unavailable("no key")
    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"responseMimeType": "application/json", "responseSchema": schema, "temperature": 0.1},
    }
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    for last in (False, True):
        try:
            r = httpx.post(URL.format(model=model), json=body, headers={"x-goog-api-key": key}, timeout=timeout)
            if r.status_code in (429, 500, 502, 503) and not last:
                continue
            r.raise_for_status()
            return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as e:
            if last:
                raise Unavailable(type(e).__name__) from e
    raise Unavailable("busy")


def _describe(crop: str) -> str:
    lines = []
    for i in ids_for(crop):
        e = by_id()[i]
        lines.append(f"- {i}: {e['name']['en']}. " + " ".join(x["en"] + "." for x in e["looks"]))
    return "\n".join(lines)


def look(jpeg: bytes, crop: str, lang: str = "en") -> tuple[str, Opinion]:
    """Returns (photo state, opinion). State is ok, not_leaf, dark, blurry, far or another crop's name."""
    tongue = "Bangla" if lang == "bn" else "simple English"
    prompt = f"""You are a careful plant pathologist looking at one photo from a farmer in Bangladesh.
The farmer says the crop is {crop}. Check that yourself.

Conditions you may name for {crop}:
{_describe(crop)}
- healthy: the leaf is clearly visible and has no signs of disease
- unknown: something is wrong but you cannot tell which, or it is not in this list

Rules:
1. photo is "not_leaf" unless a crop leaf is clearly visible. Use "dark", "blurry" or "far" if you cannot see the marks on the leaf. Otherwise "ok".
2. crop is what you see, not what the farmer says. Use "other" if it is another plant and "unclear" if you cannot tell.
3. condition: one id from the list. Prefer "unknown" to a guess. Never answer "healthy" because you are unsure.
4. other_possible: up to 2 more ids that also fit.
5. seen: up to 3 short, plain descriptions of marks you can see, written in {tongue}. Do not name treatments."""
    allowed = [*ids_for(crop), HEALTHY, UNKNOWN]
    schema = {
        "type": "OBJECT",
        "properties": {
            "photo": {"type": "STRING", "enum": ["ok", "not_leaf", "dark", "blurry", "far"]},
            "crop": {"type": "STRING", "enum": [*CROPS, "other", "unclear"]},
            "condition": {"type": "STRING", "enum": allowed},
            "confidence": {"type": "NUMBER"},
            "other_possible": {"type": "ARRAY", "items": {"type": "STRING", "enum": allowed}},
            "seen": {"type": "ARRAY", "items": {"type": "STRING"}},
        },
        "required": ["photo", "crop", "condition", "confidence", "other_possible", "seen"],
    }
    out = call([{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(jpeg).decode()}}, {"text": prompt}], schema)
    answer = out.get("condition") if out.get("condition") in allowed else UNKNOWN
    try:
        score = min(1.0, max(0.0, float(out.get("confidence", 0))))
    except (TypeError, ValueError):
        score = 0.0
    if score < 0.5:
        answer = UNKNOWN
    others = tuple(o for o in out.get("other_possible") or [] if o in allowed and o not in (answer, UNKNOWN))[:2]
    seen = tuple(str(s)[:140] for s in (out.get("seen") or [])[:3])
    state = out.get("photo", "ok")
    seen_crop = out.get("crop")
    if state == "ok" and seen_crop in (*CROPS, "other") and seen_crop != crop:
        state = seen_crop
    return state, Opinion("gemini", answer, round(score, 3), others, seen)
