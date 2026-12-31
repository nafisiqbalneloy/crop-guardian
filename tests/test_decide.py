"""The honesty rules.

Every test here is a bug the old app shipped, written down so it cannot come back.
"""
from __future__ import annotations

from guardian.decide import Opinion, decide

MODEL = "model"
GEMINI = "gemini"


def op(by: str, answer: str, score: float = 0.8, **kw: object) -> Opinion:
    return Opinion(by=by, answer=answer, score=score, **kw)  # type: ignore[arg-type]


def test_unknown_is_never_called_healthy() -> None:
    """The old app told the farmer "healthy" whenever neither side could answer.

    A leaf nobody recognised is not a leaf anybody checked.
    """
    v = decide(op(MODEL, "unknown", 0.2), op(GEMINI, "unknown", 0.0))
    assert v.status == "unsure"
    assert v.answer is None


def test_one_unknown_does_not_drag_the_other_down() -> None:
    v = decide(op(MODEL, "unknown", 0.2), op(GEMINI, "tomato-late-blight"))
    assert v.status == "one_opinion"
    assert v.answer == "tomato-late-blight"


def test_healthy_needs_both() -> None:
    """Saying a plant is fine is an answer, so it takes two."""
    both = decide(op(MODEL, "healthy"), op(GEMINI, "healthy"))
    assert both.status == "healthy"

    alone = decide(op(MODEL, "healthy"), op(GEMINI, "unknown", 0.1))
    assert alone.status == "one_opinion"
    assert alone.answer == "healthy"


def test_healthy_against_a_disease_is_a_disagreement() -> None:
    v = decide(op(MODEL, "healthy"), op(GEMINI, "rice-blast"))
    assert v.status == "disagree"
    assert v.answer is None
    assert {o.answer for o in v.opinions} == {"healthy", "rice-blast"}


def test_agreement_keeps_both_opinions_for_the_screen() -> None:
    v = decide(op(MODEL, "potato-late-blight", 0.9), op(GEMINI, "potato-late-blight", 0.7))
    assert v.status == "agree"
    assert v.answer == "potato-late-blight"
    assert len(v.opinions) == 2


def test_a_missing_side_is_named() -> None:
    """When Gemini is down the farmer should be told the second check never ran."""
    v = decide(op(MODEL, "potato-early-blight"), None)
    assert v.status == "one_opinion"
    assert v.missing == ("gemini",)

    neither = decide(None, None)
    assert neither.status == "unsure"
    assert neither.missing == ("model", "gemini")


def test_a_high_score_cannot_turn_a_disagreement_into_an_answer() -> None:
    """Confidence is not agreement. 0.99 against 0.51 is still two answers."""
    v = decide(op(MODEL, "tomato-early-blight", 0.99), op(GEMINI, "tomato-septoria", 0.51))
    assert v.status == "disagree"
    assert v.answer is None
