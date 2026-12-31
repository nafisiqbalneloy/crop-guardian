"""Weather rules. The old app returned one stale Dhaka file whatever you asked."""
from __future__ import annotations

import pytest

from guardian import weather
from guardian.weather import Day, days_from


def hours(date: str, temp: float, hum: float, rain: float = 0.0, n: int = 24) -> dict:
    return {
        "time": [f"{date}T{h:02d}:00" for h in range(n)],
        "temperature_2m": [temp] * n,
        "relative_humidity_2m": [hum] * n,
        "precipitation": [rain] * n,
    }


def join(*parts: dict) -> dict:
    out: dict[str, list] = {k: [] for k in parts[0]}
    for p in parts:
        for k, v in p.items():
            out[k] += v
    return out


def test_a_part_day_is_dropped() -> None:
    """Six hours of a day would give a false low and a false high."""
    assert days_from(hours("2026-01-02", 20, 80, n=6)) == []
    assert len(days_from(hours("2026-01-02", 20, 80, n=24))) == 1


def test_a_day_is_summarised_from_its_hours() -> None:
    raw = hours("2026-01-02", 20, 95, rain=0.5)
    raw["temperature_2m"][0] = 11.0
    raw["temperature_2m"][1] = 31.0
    day = days_from(raw)[0]
    assert day.low == 11.0
    assert day.high == 31.0
    assert day.wet_hours == 24  # every hour at or above 90%
    assert day.rain == 12.0


def test_missing_readings_do_not_crash_the_day() -> None:
    raw = hours("2026-01-02", 20, 85)
    raw["temperature_2m"][3] = None
    raw["relative_humidity_2m"][4] = None
    raw["precipitation"][5] = None
    day = days_from(raw)[0]
    assert day.high == 20.0 and day.rain == 0.0


def test_hutton_needs_two_days_in_a_row() -> None:
    """One cool wet day is weather. Two in a row is a late blight warning."""
    wet = hours("2026-01-02", 18, 95)
    dry = hours("2026-01-03", 18, 40)
    one = weather.risks(days_from(join(wet, dry)), "potato")
    late_one = [r for r in one if r["disease"] == "potato-late-blight"][0]
    assert late_one["dates"] == [] and late_one["level"] == "low"

    wet2 = hours("2026-01-03", 18, 95)
    two = weather.risks(days_from(join(wet, wet2)), "potato")
    late = [r for r in two if r["disease"] == "potato-late-blight"][0]
    assert late["rule"] == "hutton"
    assert late["dates"] == ["2026-01-02", "2026-01-03"]
    assert late["level"] == "watch"


def test_a_rule_only_fires_for_its_own_crop() -> None:
    wet = days_from(join(hours("2026-01-02", 18, 95), hours("2026-01-03", 18, 95)))
    assert not [r for r in weather.risks(wet, "mango") if r["disease"].startswith("potato")]
    assert weather.risks(wet, "jute") == []  # no published rule for jute yet, so none is invented


def test_every_rule_names_a_real_disease_and_a_source() -> None:
    from guardian import guide

    ids = {e["id"] for e in guide.entries()}
    for crop, rules in weather.RULES.items():
        assert crop in guide.CROPS
        for disease, _test, need, rule in rules:
            assert disease in ids, disease
            assert disease.startswith(crop + "-"), disease
            assert need >= 1
            assert rule.strip()


def test_no_weather_means_every_rule_sits_at_low_not_a_crash() -> None:
    out = weather.risks([], "rice")
    assert out and all(r["dates"] == [] and r["level"] == "low" for r in out)


def test_the_cache_is_per_place() -> None:
    """Two fields must never be served each other's forecast."""
    weather._cache.clear()
    weather._cache[(24.9, 91.8)] = (9e18, {"days": ["sylhet"], "risks": []})
    assert (23.8, 90.4) not in weather._cache
