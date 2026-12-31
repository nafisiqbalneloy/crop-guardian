"""Build the training set.

Three kinds of picture go in:

  field   real photos from PlantDoc (weeds, hands, shade, bad light)
  lab     PlantVillage leaves on a plain grey table
  pasted  PlantVillage leaves with the table removed, pasted onto real field
          backgrounds, so the model stops learning the grey table

Only *field* photos are used for validation and testing. That is the number
that matters: a model can score 99% on the grey table and still fail in a field.

Usage: python ml/prepare.py --plantdoc DIR --plantvillage DIR --out DIR
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

CLASSES = [
    "Potato___Early_blight", "Potato___Late_blight", "Potato___healthy",
    "Tomato___Bacterial_spot", "Tomato___Early_blight", "Tomato___Late_blight",
    "Tomato___Leaf_Mold", "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite", "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus", "Tomato___Tomato_mosaic_virus",
    "Tomato___healthy",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot", "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight", "Corn_(maize)___healthy",
    "Other___other_plant",
]
OTHER = len(CLASSES) - 1

PLANTDOC = {
    "Potato leaf early blight": 0, "Potato leaf late blight": 1,
    "Tomato leaf bacterial spot": 3, "Tomato Early blight leaf": 4,
    "Tomato leaf late blight": 5, "Tomato mold leaf": 6,
    "Tomato Septoria leaf spot": 7, "Tomato two spotted spider mites leaf": 8,
    "Tomato leaf yellow virus": 10, "Tomato leaf mosaic virus": 11,
    "Tomato leaf": 12,
    "Corn Gray leaf spot": 13, "Corn rust leaf": 14, "Corn leaf blight": 15,
}
SIDE = 288
SEED = 20261231


def load(path: Path, side: int = SIDE) -> Image.Image | None:
    try:
        img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    except Exception:
        return None
    if min(img.size) < 60:
        return None
    scale = side / min(img.size)
    return img.resize((max(side, round(img.width * scale)), max(side, round(img.height * scale))), Image.LANCZOS)


def fingerprint(img: Image.Image) -> int:
    """Difference hash, to keep near-identical photos in the same split."""
    a = np.asarray(img.convert("L").resize((9, 8), Image.BILINEAR), dtype=np.int16)
    return int("".join("1" if v else "0" for v in (a[:, 1:] > a[:, :-1]).ravel()), 2)


def groups(items: list[tuple[Path, int]]) -> list[list[int]]:
    parent = list(range(len(items)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(items)):
        for j in range(i):
            if bin(items[i][1] ^ items[j][1]).count("1") <= 6:
                parent[find(i)] = find(j)
    out = defaultdict(list)
    for i in range(len(items)):
        out[find(i)].append(i)
    return list(out.values())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plantdoc", type=Path, required=True)
    ap.add_argument("--plantvillage", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rnd = random.Random(SEED)
    a.out.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    def keep(img: Image.Image, label: int, split: str, kind: str, n: int, alpha: Image.Image | None = None) -> None:
        name = f"{split}_{kind}_{label:02d}_{n:05d}" + (".png" if alpha else ".jpg")
        if alpha:
            img = img.copy()
            img.putalpha(alpha)
            img.save(a.out / name)
        else:
            img.save(a.out / name, quality=92)
        rows.append({"file": name, "label": label, "split": split, "kind": kind})

    # Field photos -----------------------------------------------------------
    n = 0
    owners: dict[int, set[int]] = defaultdict(set)
    photos: list[tuple[Path, int, int]] = []
    for part in ("train", "test"):
        for folder in sorted((a.plantdoc / part).iterdir()):
            label = PLANTDOC.get(folder.name, OTHER)
            files = sorted(folder.iterdir())
            if label == OTHER:
                files = rnd.sample(files, min(26, len(files)))
            for f in files:
                img = load(f)
                if img is None:
                    continue
                h = fingerprint(img)
                owners[h].add(label)
                photos.append((f, h, label))
    # The same picture filed under two diseases cannot be right in both.
    photos = [p for p in photos if len(owners[p[1]]) == 1]
    g = groups([(p[0], p[1]) for p in photos])
    by_label = defaultdict(list)
    for members in g:
        by_label[photos[members[0]][2]].append(members)
    for label, sets in by_label.items():
        rnd.shuffle(sets)
        total = sum(map(len, sets))
        done = 0
        for members in sets:
            share = done / total
            split = "test" if share < 0.22 else "val" if share < 0.34 else "train"
            done += len(members)
            for k in members:
                if split != "train" and k != members[0]:
                    continue  # one copy is enough for scoring
                keep(load(photos[k][0]), photos[k][2], split, "field", n)
                n += 1

    # Lab photos and cut-outs --------------------------------------------------
    for label, name in enumerate(CLASSES[:OTHER]):
        for f in sorted((a.plantvillage / "raw/color" / name).glob("*"))[:110]:
            img = load(f, 256)
            if img:
                keep(img, label, "train", "lab", n)
                n += 1
    for folder in sorted((a.plantvillage / "raw/segmented").iterdir()):
        label = CLASSES.index(folder.name) if folder.name in CLASSES else OTHER
        for f in sorted(folder.glob("*")):
            img = load(f, 256)
            if img is None:
                continue
            arr = np.asarray(img)
            mask = (arr.max(axis=2) > 18).astype(np.uint8) * 255
            if not 0.08 < mask.mean() / 255 < 0.9:
                continue
            from PIL import ImageFilter
            alpha = Image.fromarray(mask).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(0.8))
            keep(img, label, "train", "cutout", n, alpha)
            n += 1

    (a.out / "index.json").write_text(json.dumps({"classes": CLASSES, "rows": rows}))
    for key, c in sorted(Counter((r["split"], r["kind"], r["label"]) for r in rows).items()):
        print(*key, c)


if __name__ == "__main__":
    main()
