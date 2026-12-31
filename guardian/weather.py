"""Weather for one field, and which diseases that weather helps.

Nothing is stored: each request asks Open-Meteo for the coordinates it was given.
Every rule names where its numbers come from. Weather never confirms a disease.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import httpx

URL = "https://api.open-meteo.com/v1/forecast"
_cache: dict[tuple[float, float], tuple[float, dict]] = {}


class WeatherDown(Exception):
    pass


@dataclass(frozen=True)
class Day:
    date: str
    low: float
    high: float
    mean: float
    humidity: float
    wet_hours: int  # hours at 90% humidity or more, a stand-in for wet leaves
    rain: float


def days_from(hourly: dict) -> list[Day]:
    groups: dict[str, list[tuple[float, float, float]]] = {}
    for t, c, h, r in zip(hourly["time"], hourly["temperature_2m"], hourly["relative_humidity_2m"], hourly["precipitation"]):
        if c is not None and h is not None:
            groups.setdefault(t[:10], []).append((c, h, r or 0.0))
    out = []
    for date, rows in groups.items():
        if len(rows) < 20:
            continue  # a part of a day would give a false low or high
        temps, hums, rain = zip(*rows)
        out.append(Day(date, min(temps), max(temps), round(sum(temps) / len(temps), 1), round(sum(hums) / len(hums)),
                       sum(h >= 90 for h in hums), round(sum(rain), 1)))
    return out


def _runs(days: list[Day], good, need: int) -> list[str]:
    """Dates that belong to a run of at least `need` good days in a row."""
    hit: list[str] = []
    run: list[str] = []
    for d in [*days, None]:
        if d and good(d):
            run.append(d.date)
            continue
        if len(run) >= need:
            hit += run
        run = []
    return hit


# (disease, test for one day, days in a row, rule name)
RULES = {
    "potato": [
        ("potato-late-blight", lambda d: d.low >= 10 and d.wet_hours >= 6 and d.mean <= 25, 2, "hutton"),
        ("potato-early-blight", lambda d: 24 <= d.mean <= 28 and d.humidity > 80, 2, "ais"),
    ],
    "tomato": [
        ("tomato-late-blight", lambda d: d.low >= 10 and d.wet_hours >= 6 and d.mean <= 25, 2, "hutton"),
        ("tomato-early-blight", lambda d: 24 <= d.mean <= 28 and d.humidity > 80, 2, "ais"),
    ],
    "rice": [
        ("rice-blast", lambda d: 20 <= d.mean <= 25 and d.wet_hours >= 10, 2, "yoshino"),
        ("rice-bacterial-blight", lambda d: 26 <= d.mean <= 30 and d.humidity > 70 and d.rain >= 10, 1, "ais"),
    ],
    "brinjal": [("brinjal-bacterial-wilt", lambda d: d.high >= 30, 3, "ais")],
    "jute": [],
    "maize": [("maize-leaf-blight", lambda d: 22 <= d.mean <= 32 and d.humidity > 90, 2, "bamis"),
              ("maize-gray-leaf-spot", lambda d: d.wet_hours >= 12 and d.mean >= 22, 2, "unl")],
    "wheat": [("wheat-blast", lambda d: 18 <= d.mean <= 30 and d.wet_hours >= 10 and d.rain > 0, 2, "literature")],
    "chilli": [("chilli-anthracnose", lambda d: d.high >= 28 and d.low >= 22 and d.humidity >= 80, 2, "bamis")],
    "mango": [("mango-anthracnose", lambda d: d.humidity >= 85 and d.rain >= 2, 2, "nhb"),
              ("mango-powdery-mildew", lambda d: d.low <= 20 and d.humidity >= 80, 2, "nhb")],
}


def risks(days: list[Day], crop: str) -> list[dict]:
    out = []
    for disease, good, need, rule in RULES[crop]:
        dates = _runs(days, good, need)
        out.append({"disease": disease, "dates": dates, "rule": rule, "level": "high" if len(dates) >= 3 else "watch" if dates else "low"})
    return out


def forecast(lat: float, lon: float, get=httpx.get) -> list[Day]:
    key = (round(lat, 1), round(lon, 1))
    hit = _cache.get(key)
    if not hit or time.time() - hit[0] > 3600:
        try:
            r = get(URL, params={"latitude": key[0], "longitude": key[1], "timezone": "Asia/Dhaka", "past_days": 1,
                                 "forecast_days": 7, "hourly": "temperature_2m,relative_humidity_2m,precipitation"}, timeout=12)
            r.raise_for_status()
            data = r.json()["hourly"]
        except (httpx.HTTPError, KeyError, ValueError) as e:
            raise WeatherDown(type(e).__name__) from e
        if len(_cache) > 500:
            _cache.clear()
        hit = _cache[key] = (time.time(), data)
    return days_from(hit[1])
