"""Score the trained model on held-out field photos, set its thresholds, export ONNX.

Everything here is measured on photos the model never saw, and only on real field
photos. The numbers that go in the README come out of this script.

Usage: python ml/finish.py --data DIR --weights DIR/best.pt --out model/
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
import timm
import torch
from torch.utils.data import DataLoader

from train import Leaves  # same picture preparation as training

# Guide ids, in the model's class order. "other" means "not one of these crops".
CLASS_ID = [
    "potato-early-blight", "potato-late-blight", "potato-healthy",
    "tomato-bacterial-spot", "tomato-early-blight", "tomato-late-blight",
    "tomato-leaf-mold", "tomato-septoria", "tomato-spider-mites", "tomato-target-spot",
    "tomato-leaf-curl", "tomato-mosaic", "tomato-healthy",
    "maize-gray-leaf-spot", "maize-common-rust", "maize-leaf-blight", "maize-healthy",
    "other",
]


def crop_of(class_id: str) -> str:
    return "other" if class_id == "other" else class_id.split("-", 1)[0]


@torch.inference_mode()
def logits_for(model, loader) -> tuple[np.ndarray, np.ndarray]:
    out, y = [], []
    for x, t in loader:
        with torch.autocast("cpu", dtype=torch.bfloat16):
            z = model(x.to(memory_format=torch.channels_last))
        out.append(z.float().numpy())
        y.append(t.numpy())
    return np.concatenate(out), np.concatenate(y)


def softmax(z: np.ndarray) -> np.ndarray:
    e = np.exp(z - z.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def temperature(z: np.ndarray, y: np.ndarray) -> float:
    """One number that makes the scores mean what they say. Picked on validation only."""
    best, best_loss = 1.0, 1e9
    for t in np.arange(0.5, 6.01, 0.05):
        p = softmax(z / t)[np.arange(len(y)), y]
        loss = -np.log(np.clip(p, 1e-9, 1)).mean()
        if loss < best_loss:
            best, best_loss = float(t), loss
    return round(best, 2)


def report(p: np.ndarray, y: np.ndarray, classes: list[str], sure_from: float, min_share: float) -> dict:
    """How the app would actually behave, including when it says it does not know."""
    crops = [crop_of(c) for c in classes]
    own = {c: [i for i, k in enumerate(crops) if k == c] for c in set(crops) if c != "other"}
    spoke = answered = right = 0
    true_crop_known = 0
    for row, label in zip(p, y):
        crop = crops[label]
        if crop == "other":
            continue
        true_crop_known += 1
        index = own[crop]
        share = row[index].sum()
        best = index[int(np.argmax(row[index]))]
        score = row[best] / share if share > 0 else 0
        if share >= min_share and score >= sure_from:
            spoke += 1
            answered += 1
            right += int(best == label)
    return {
        "photos": true_crop_known,
        "answered": spoke,
        "answered_pct": round(100 * spoke / max(1, true_crop_known), 1),
        "right_when_answered_pct": round(100 * right / max(1, answered), 1),
        "right_overall_pct": round(100 * right / max(1, true_crop_known), 1),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--weights", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--version", default="2.0")
    # A farmer may act on what the model says, so being right matters more than
    # answering often. The model stays quiet unless it clears this bar on validation.
    ap.add_argument("--least-right", type=float, default=85.0)
    ap.add_argument("--least-answered", type=float, default=45.0)
    a = ap.parse_args()
    torch.set_num_threads(2)
    a.out.mkdir(parents=True, exist_ok=True)

    classes_long = json.loads((a.data / "index.json").read_text())["classes"]
    assert len(classes_long) == len(CLASS_ID), f"{len(classes_long)} folders vs {len(CLASS_ID)} ids"
    model = timm.create_model("efficientnet_b0", num_classes=len(CLASS_ID))
    model.load_state_dict(torch.load(a.weights, map_location="cpu", weights_only=True))
    model.eval().to(memory_format=torch.channels_last)

    zv, yv = logits_for(model, DataLoader(Leaves(a.data, "val"), 32))
    zt, yt = logits_for(model, DataLoader(Leaves(a.data, "test"), 32))
    temp = temperature(zv, yv)
    pv, pt = softmax(zv / temp), softmax(zt / temp)

    # Thresholds are chosen on validation, then reported once on test.
    # Of every pair that is right often enough, take the one that answers most.
    best = (0.60, 0.30, -1.0)
    for sure in np.arange(0.40, 0.91, 0.05):
        for share in np.arange(0.30, 0.91, 0.05):
            r = report(pv, yv, CLASS_ID, sure, share)
            if r["right_when_answered_pct"] >= a.least_right and r["answered_pct"] >= a.least_answered:
                if r["answered_pct"] > best[2]:
                    best = (round(float(sure), 2), round(float(share), 2), r["answered_pct"])
    assert best[2] > 0, "no threshold pair is both right enough and useful enough"
    sure_from, min_share = best[0], best[1]
    fitted_on_val = report(pv, yv, CLASS_ID, sure_from, min_share)

    held_out = report(pt, yt, CLASS_ID, sure_from, min_share)
    plain_top1 = float((pt.argmax(1) == yt).mean())
    per_class = {}
    counts = Counter(yt.tolist())
    for i, cid in enumerate(CLASS_ID):
        n = counts.get(i, 0)
        if n:
            hit = int(((pt.argmax(1) == i) & (yt == i)).sum())
            per_class[cid] = {"photos": n, "top1_pct": round(100 * hit / n, 1)}

    card = {
        "version": a.version,
        "arch": "efficientnet_b0",
        "input": {"short_side": 256, "crop": 224, "mean": [0.485, 0.456, 0.406], "std": [0.229, 0.224, 0.225]},
        "classes": [{"id": c, "crop": crop_of(c)} for c in CLASS_ID],
        "crops": sorted({crop_of(c) for c in CLASS_ID} - {"other"}),
        "temperature": temp,
        "sure_from": sure_from,
        "min_crop_share": min_share,
        "chosen_on_validation": {"least_right_pct": a.least_right, "least_answered_pct": a.least_answered, **fitted_on_val},
        "held_out_field_photos": held_out,
        "plain_top1_pct_all_classes": round(100 * plain_top1, 1),
        "per_class_top1": per_class,
        "measured_on": "PlantDoc field photographs the model never saw; lab photographs are training only",
        "trained_on": "PlantDoc (CC BY 4.0) field photographs, PlantVillage lab photographs, and PlantVillage leaf cut-outs pasted onto field backgrounds",
    }
    (a.out / "leaf.json").write_text(json.dumps(card, indent=1))

    torch.onnx.export(
        model, torch.randn(1, 3, 224, 224), str(a.out / "leaf.onnx"),
        input_names=["image"], output_names=["score"],
        dynamic_axes={"image": {0: "n"}, "score": {0: "n"}},
        external_data=False,  # one file, so a deploy cannot lose the weights
    )
    print(json.dumps({k: card[k] for k in ("temperature", "sure_from", "min_crop_share", "held_out_field_photos", "plain_top1_pct_all_classes")}, indent=1))
    for cid, row in sorted(per_class.items(), key=lambda kv: kv[1]["top1_pct"]):
        print(f"  {row['top1_pct']:5.1f}%  {row['photos']:3d}  {cid}")


if __name__ == "__main__":
    main()
