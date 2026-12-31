"""The leaf model: a small EfficientNet that also runs in the phone's browser."""
from __future__ import annotations

import json
from functools import lru_cache

import numpy as np
from PIL import Image

from .decide import Opinion
from .guide import ROOT, UNKNOWN

MEAN = np.array((0.485, 0.456, 0.406), dtype=np.float32)
STD = np.array((0.229, 0.224, 0.225), dtype=np.float32)


NO_MODEL = {"version": "none", "classes": [], "crops": [], "temperature": 1.0,
            "sure_from": 1.0, "min_crop_share": 1.0}


@lru_cache
def card() -> dict:
    """The model card, or an empty one.

    A build without the model file still has to serve: the app then runs on
    Gemini alone and says on screen that only one check ran. It must not 500.
    """
    try:
        return json.loads((ROOT / "model" / "leaf.json").read_text())
    except (OSError, ValueError):
        return dict(NO_MODEL)


@lru_cache
def session():
    import onnxruntime as ort

    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    return ort.InferenceSession(str(ROOT / "model" / "leaf.onnx"), options, providers=["CPUExecutionProvider"])


def supports(crop: str) -> bool:
    return crop in card()["crops"]


def tensor(img: Image.Image) -> np.ndarray:
    """Whole photo, short side 256, middle 224. web/src/lib/leaf.ts does the same."""
    s = 256 / min(img.size)
    img = img.convert("RGB").resize((round(img.width * s), round(img.height * s)), Image.BILINEAR)
    x, y = (img.width - 224) // 2, (img.height - 224) // 2
    a = np.asarray(img.crop((x, y, x + 224, y + 224)), dtype=np.float32) / 255
    return ((a - MEAN) / STD).transpose(2, 0, 1)[None]


def probabilities(img: Image.Image) -> np.ndarray:
    z = session().run(None, {"image": tensor(img)})[0][0] / card()["temperature"]
    e = np.exp(z - z.max())
    return e / e.sum()


def judge(p: np.ndarray, crop: str) -> Opinion:
    """Read the scores for one crop. Below the threshold the model says it does not know."""
    c = card()
    own = [i for i, k in enumerate(c["classes"]) if k["crop"] == crop]
    # How much of the score sits on this crop at all. A mango leaf should not get a tomato disease.
    share = float(sum(p[i] for i in own))
    order = sorted(own, key=lambda i: -p[i])
    best = order[0]
    score = float(p[best] / share) if share > 0 else 0.0
    sure = share >= c["min_crop_share"] and score >= c["sure_from"]
    names = tuple(c["classes"][i]["id"] for i in order[:3])
    return Opinion("model", names[0] if sure else UNKNOWN, round(score, 3), names if not sure else names[1:])


def look(img: Image.Image, crop: str) -> Opinion | None:
    return judge(probabilities(img), crop) if supports(crop) else None
