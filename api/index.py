"""The Crop Guardian API. No accounts, no database: photos are read, answered and dropped."""
from __future__ import annotations

import io
import sys
import time
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
from typing import Literal

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402
from PIL import Image, ImageOps, UnidentifiedImageError  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from guardian import ask as asking  # noqa: E402
from guardian import gemini, vision, weather  # noqa: E402
from guardian.decide import Verdict, decide  # noqa: E402

Crop = Literal["rice", "potato", "tomato", "maize", "brinjal", "chilli", "jute", "wheat", "mango"]
MAX_BYTES = 4 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 40_000_000

app = FastAPI(title="Crop Guardian", version="2.0", docs_url="/api/docs", openapi_url="/api/openapi.json")
_seen: dict[tuple[str, str], list[float]] = defaultdict(list)


def limit(request: Request, what: str, most: int, seconds: int = 600, crowd: int = 0) -> None:
    """A light brake for one server. It protects the free Gemini quota, not secrets.

    Counting by IP alone does not work for the people this app is for. Mobile
    operators in Bangladesh put very large numbers of subscribers behind one
    address, so a per-IP cap of a dozen photos would let a handful of users on
    one network lock out everyone else on it.

    So the per-person count is keyed on an id the browser keeps for itself,
    and the IP only carries a much larger ceiling, as a guard against one
    machine draining the quota. A browser id is trivially reset, which is
    fine: this is politeness about a shared quota, not a security control, and
    the IP ceiling is what actually holds.
    """
    now = time.time()
    if len(_seen) > 20000:
        _seen.clear()

    who = request.headers.get("x-cg-visitor", "")
    if not (8 <= len(who) <= 64 and who.isalnum()):
        who = ""  # missing or malformed: fall back to the address
    ip = request.headers.get("x-real-ip") or (request.client.host if request.client else "?")

    counts = [(f"v:{who or ip}", most)]
    if crowd and who:
        counts.append((f"i:{ip}", crowd))

    for key, cap in counts:
        at = (key, what)
        _seen[at] = [t for t in _seen[at] if now - t < seconds]
        if len(_seen[at]) >= cap:
            raise HTTPException(429, "too_many")
    for key, _cap in counts:
        _seen[(key, what)].append(now)


@app.exception_handler(HTTPException)
async def plain_error(_: Request, e: HTTPException) -> JSONResponse:
    return JSONResponse({"error": e.detail}, e.status_code)


def show(v: Verdict) -> dict:
    return {**asdict(v)}


def open_photo(data: bytes) -> Image.Image:
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in {"JPEG", "PNG", "WEBP"}:
            raise HTTPException(415, "not_a_photo")
        img = ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError) as e:
        raise HTTPException(415, "not_a_photo") from e
    if min(img.size) < 120:
        raise HTTPException(422, "too_small")
    return img


@app.get("/api/health")
def health(deep: bool = False) -> dict:
    """Is this server up, and is each part of it actually working?

    `?deep=1` runs the leaf model once on a blank image. The model file is
    16 MB and loads lazily, so a plain health check cannot tell you whether it
    will load at all in the environment it was deployed to. This can.
    """
    out = {"ok": True, "gemini": gemini.ready(), "model": vision.card()["version"],
           "crops": vision.card()["crops"]}
    if deep:
        began = time.perf_counter()
        try:
            vision.look(Image.new("RGB", (640, 480), (90, 130, 70)), "potato")
            out["model_runs"] = True
        except Exception as e:  # noqa: BLE001 - a health check reports, it does not raise
            out["ok"] = False
            out["model_runs"] = False
            out["model_error"] = f"{type(e).__name__}: {e}"[:200]
        out["model_ms"] = round(1000 * (time.perf_counter() - began))
    return out


# A plain def, so FastAPI runs it in a worker thread and one slow photo does not hold up everyone else.
@app.post("/api/look")
def look(request: Request, photo: UploadFile = File(...), crop: Crop = Form(...), lang: Literal["en", "bn"] = Form("en")) -> dict:
    limit(request, "look", 12, crowd=250)
    data = photo.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "too_big")
    img = open_photo(data)
    mine = vision.look(img, crop)
    theirs = None
    small = img.copy()
    small.thumbnail((1024, 1024))
    buf = io.BytesIO()
    small.save(buf, "JPEG", quality=88)  # re-encoded, so location and camera details never leave
    try:
        state, theirs = gemini.look(buf.getvalue(), crop, lang)
    except gemini.Unavailable:
        state = "ok"
    if state == "not_leaf":
        return show(Verdict("not_leaf"))
    if state in {"dark", "blurry", "far"}:
        return show(Verdict("retake", detail=state))
    if state != "ok":
        return show(Verdict("wrong_crop", detail=state))
    return show(decide(mine, theirs))


@app.get("/api/weather")
def field_weather(request: Request, crop: Crop, lat: float = Query(ge=20.3, le=26.8), lon: float = Query(ge=87.9, le=92.8)) -> dict:
    limit(request, "weather", 60)
    try:
        days = weather.forecast(lat, lon)
    except weather.WeatherDown as e:
        raise HTTPException(502, "weather_down") from e
    return {"days": [asdict(d) for d in days], "risks": weather.risks(days, crop)}


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=300)
    lang: Literal["en", "bn"] = "en"
    crop: Crop | None = None


@app.post("/api/ask")
def ask(request: Request, q: Question) -> dict:
    limit(request, "ask", 20, crowd=400)
    return asking.answer(q.question.strip(), q.lang, q.crop)
