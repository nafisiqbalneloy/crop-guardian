"""Turn two opinions into one honest answer.

The two never see each other's answer. The rules below are the whole decision:

  not_leaf      there is no crop leaf in the photo
  retake        too dark, blurred or far away to judge
  wrong_crop    the leaf belongs to a different crop than the one picked
  agree         both name the same disease
  healthy       both see a healthy leaf
  disagree      they name different things, so the farmer sees both
  one_opinion   only one of them could answer
  unsure        nobody could answer

"unknown" is never turned into "healthy". Not finding a disease and finding a
healthy leaf are different things.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .guide import HEALTHY, UNKNOWN


@dataclass(frozen=True)
class Opinion:
    """What one of the two said. `answer` is a guide id, "healthy" or "unknown"."""

    by: str  # "model" or "gemini"
    answer: str
    score: float = 0.0
    others: tuple[str, ...] = ()
    seen: tuple[str, ...] = ()

    @property
    def spoke(self) -> bool:
        return self.answer != UNKNOWN


@dataclass(frozen=True)
class Verdict:
    status: str
    answer: str | None = None
    opinions: tuple[Opinion, ...] = ()
    detail: str | None = None
    missing: tuple[str, ...] = field(default=())


def decide(model: Opinion | None, gemini: Opinion | None) -> Verdict:
    opinions = tuple(o for o in (model, gemini) if o)
    missing = tuple(n for n, o in (("model", model), ("gemini", gemini)) if o is None)
    spoke = [o for o in opinions if o.spoke]
    if not spoke:
        return Verdict("unsure", None, opinions, missing=missing)
    if len(spoke) == 1:
        return Verdict("one_opinion", spoke[0].answer, opinions, missing=missing)
    a, b = spoke
    if a.answer != b.answer:
        return Verdict("disagree", None, opinions, missing=missing)
    return Verdict("healthy" if a.answer == HEALTHY else "agree", a.answer, opinions, missing=missing)
