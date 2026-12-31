"""Gemini, over plain HTTP. It is asked about the photo and is never told what the leaf model said."""
from __future__ import annotations

import base64
import json
import os
import random

import httpx

from .decide import Opinion
from .guide import CROPS, HEALTHY, UNKNOWN, by_id, ids_for

URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


# The light model read a close-up of rice brown spot as blast at 90% and more,
# describing grey eye-shaped marks the photo does not have. So the stronger
# Flash model goes first. Free-tier quota for it is smaller, so if it is busy
# or refuses, the light one answers rather than nobody.
MODELS = [m for m in (os.getenv("GEMINI_MODEL", "gemini-3.6-flash"), "gemini-3.5-flash-lite") if m]
MODELS = list(dict.fromkeys(MODELS))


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
    last: Exception = Unavailable("busy")
    for model in MODELS:
        try:
            r = httpx.post(URL.format(model=model), json=body, headers={"x-goog-api-key": key}, timeout=timeout)
            r.raise_for_status()
            return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as e:
            last = e
            print(json.dumps({"gemini_model_failed": model, "why": type(e).__name__}), flush=True)
    raise Unavailable(type(last).__name__)


def _describe(crop: str, order: list[str]) -> str:
    """Each condition, and the sign that separates it from the ones it looks like.

    The descriptions alone overlap: rice blast has 'a grey middle with a dark
    edge' and old brown spot has 'a pale middle with a brown edge'. What
    actually separates them is the shape, and that lives in the guide's
    lookalike lines, so those go in too.
    """
    index = by_id()
    lines = []
    for i in order:
        e = index[i]
        lines.append(f"- {i}: {e['name']['en']}. " + " ".join(x["en"] + "." for x in e["looks"]))
        for other in e["lookalikes"]:
            if other["id"] in order:
                lines.append(f"    telling it from {other['id']}: {other['tell']['en']}")
    return "\n".join(lines)


# Gemini writes the fields of its answer in this order. Without it, the plain
# HTTP API writes them alphabetically, which put "condition" first: the model
# named a disease before it had looked at whether the photo was usable or
# described a single mark, and then justified the name it had already chosen.
# So it looks, then describes, then decides.
ORDER = ["photo", "crop", "seen", "condition", "other_possible", "confidence"]


def schema_for(allowed: list[str]) -> dict:
    return {
        "type": "OBJECT",
        "properties": {
            "photo": {"type": "STRING", "enum": ["ok", "not_leaf", "dark", "blurry", "far"]},
            "crop": {"type": "STRING", "enum": [*CROPS, "other", "unclear"]},
            "seen": {"type": "ARRAY", "items": {"type": "STRING"}},
            "condition": {"type": "STRING", "enum": allowed},
            "other_possible": {"type": "ARRAY", "items": {"type": "STRING", "enum": allowed}},
            "confidence": {"type": "NUMBER"},
        },
        "required": ORDER,
        "propertyOrdering": ORDER,
    }


def shuffled(crop: str) -> list[str]:
    """The crop's diseases in a fresh order for each photo.

    A model leans toward whichever option it reads first. With a fixed list
    that was always rice blast — also the best-known rice disease, so the two
    pulls added up and nearly every rice leaf came back as blast.
    """
    ids = list(ids_for(crop))
    random.shuffle(ids)
    return ids


def look(jpeg: bytes, crop: str, lang: str = "en") -> tuple[str, Opinion]:
    """Returns (photo state, opinion). State is ok, not_leaf, dark, blurry, far or another crop's name."""
    tongue = "Bangla" if lang == "bn" else "simple English"
    order = shuffled(crop)
    prompt = f"""You are a careful plant pathologist looking at one photo from a farmer in Bangladesh.
The farmer says the crop is {crop}. Check that yourself.

Conditions you may name for {crop}, in no particular order:
{_describe(crop, order)}
- healthy: the leaf is clearly visible and has no signs of disease
- unknown: something is wrong but you cannot tell which, or it is not in this list

Work in this order:
1. photo: "not_leaf" unless a crop leaf is clearly visible. "dark", "blurry" or "far" if you cannot see the marks on it. Otherwise "ok".
2. crop: what you see, not what the farmer says. "other" for another plant, "unclear" if you cannot tell.
3. seen: up to 3 short, plain descriptions of the marks you can actually see, written in {tongue}. Use your own words, not the wording of the list above. Say whether the ends of the marks are pointed or rounded, how big they are, and what colour the middle and the edge are. Do not name a disease or a treatment here.
4. condition: now compare what you described against each condition above, and where two could fit, use the "telling it from" line to choose. Pick the one id it matches. Prefer "unknown" to a guess. Never answer "healthy" because you are unsure.
5. other_possible: up to 2 more ids that also fit what you described.
6. confidence: from 0 to 1, how sure you are of condition."""
    allowed = [*order, HEALTHY, UNKNOWN]
    schema = schema_for(allowed)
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
    # One line per photo, so a run of the same answer can be checked against
    # what the model was actually shown. Labels only: no photo, no address,
    # nothing about who sent it.
    print(json.dumps({"gemini": crop, "said": out.get("condition"), "kept": answer, "sure": score,
                      "also": list(others), "listed_first": order[0], "photo": state, "saw_crop": seen_crop,
                      "seen": list(seen)}, ensure_ascii=False), flush=True)
    if state == "ok" and seen_crop in (*CROPS, "other") and seen_crop != crop:
        state = seen_crop
    return state, Opinion("gemini", answer, round(score, 3), others, seen)
