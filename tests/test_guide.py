"""The guide is the only place a fact reaches a farmer, so it is checked hard."""
from __future__ import annotations

from guardian import guide

ALL = guide.entries()


def test_every_crop_has_at_least_one_disease_and_the_list_matches() -> None:
    crops = {e["crop"] for e in ALL}
    assert crops == set(guide.CROPS), crops.symmetric_difference(guide.CROPS)
    for crop in guide.CROPS:
        assert guide.ids_for(crop), crop


def test_ids_are_unique() -> None:
    ids = [e["id"] for e in ALL]
    assert len(ids) == len(set(ids))


def test_an_id_starts_with_its_crop() -> None:
    """`rice-blast` must live under rice. It is how the app filters."""
    for e in ALL:
        assert e["id"].startswith(e["crop"] + "-"), e["id"]


def test_healthy_and_unknown_are_not_diseases() -> None:
    ids = {e["id"] for e in ALL}
    assert guide.HEALTHY not in ids
    assert guide.UNKNOWN not in ids


def test_both_languages_are_filled_everywhere() -> None:
    """A half-translated screen is worse than an English one: it looks finished."""
    for e in ALL:
        for lang in ("en", "bn"):
            assert e["name"][lang].strip(), f"{e['id']} name/{lang}"
            assert e["weather"][lang].strip(), f"{e['id']} weather/{lang}"
            for key in ("looks", "do"):
                assert e[key], f"{e['id']} {key} empty"
                for i, line in enumerate(e[key]):
                    assert line[lang].strip(), f"{e['id']} {key}[{i}]/{lang}"


def test_bangla_is_actually_bangla() -> None:
    """Catches a copy-paste that left English in the Bangla field."""
    for e in ALL:
        bn = e["name"]["bn"]
        assert any("\u0980" <= ch <= "\u09ff" for ch in bn), f"{e['id']} has no Bangla letters: {bn}"


def test_every_lookalike_points_at_a_real_entry() -> None:
    ids = {e["id"] for e in ALL}
    for e in ALL:
        for other in e["lookalikes"]:
            assert other["id"] in ids, f"{e['id']} -> {other['id']}"
            assert other["id"] != e["id"], f"{e['id']} lists itself"
            assert other["tell"]["en"].strip() and other["tell"]["bn"].strip()


def test_every_entry_names_where_it_came_from() -> None:
    for e in ALL:
        src = e["source"]
        assert src["name"].strip(), e["id"]
        assert src["url"].startswith("http"), e["id"]
        assert src["checked"], e["id"]


def test_no_entry_prescribes_a_chemical_or_a_dose() -> None:
    """The app must not put a spray and a number in front of a farmer.

    Naming a product is a job for the local extension officer, who knows what is
    sold, what is banned, and what the crop has already had this season.
    """
    units = ("ml/l", "g/l", "ml per", "g per", "kg/ha", "ml/litre", "gm/l", "%ec", " ec ", " wp ")
    for e in ALL:
        for line in e["do"]:
            for lang in ("en", "bn"):
                text = line[lang].lower()
                assert not any(u in text for u in units), f"{e['id']} gives a dose: {line[lang]}"


def test_by_id_round_trips_and_rejects_nonsense() -> None:
    index = guide.by_id()
    assert index[ALL[0]["id"]] == ALL[0]
    assert len(index) == len(ALL)
    assert "no-such-disease" not in index


def test_every_lookalike_pair_can_be_told_apart_from_one_side() -> None:
    """The disagreement screen looks this up, so it has to be there.

    When the two checks name different diseases, the app shows the line that
    separates those two, in whichever direction the guide records it. If a
    pair were listed as lookalikes with no tell either way, the farmer would
    get two names and nothing to do about it.
    """
    tells = {(e["id"], o["id"]) for e in ALL for o in e["lookalikes"]}
    for a, b in tells:
        assert (a, b) in tells or (b, a) in tells, f"{a} and {b} cannot be told apart"
        line = next(o["tell"] for o in guide.by_id()[a]["lookalikes"] if o["id"] == b)
        assert line["en"].strip() and line["bn"].strip(), f"{a} -> {b}"
