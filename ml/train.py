"""Train the leaf model on field photos, lab photos and pasted leaves.

Usage: python ml/train.py --data DIR --weights efficientnet_b0.pth --out DIR
"""
from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path

import numpy as np
import timm
import torch
import torch.nn.functional as F
from PIL import Image, ImageFilter
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms as T
from torchvision.transforms import functional as TF

MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
SIDE = 224


def squeeze(img: Image.Image) -> Image.Image:
    """The exact picture the app gives the model: whole photo, short side 256, middle 224."""
    s = 256 / min(img.size)
    img = img.resize((round(img.width * s), round(img.height * s)), Image.BILINEAR)
    x, y = (img.width - SIDE) // 2, (img.height - SIDE) // 2
    return img.crop((x, y, x + SIDE, y + SIDE))


class Leaves(Dataset):
    def __init__(self, root: Path, split: str, per_epoch: int = 0, seed: int = 0):
        index = json.loads((root / "index.json").read_text())
        self.root, self.train = root, split == "train"
        self.rows = [r for r in index["rows"] if r["split"] == split]
        self.pool: dict[tuple[str, int], list[str]] = {}
        for r in self.rows:
            self.pool.setdefault((r["kind"], r["label"]), []).append(r["file"])
        self.labels = sorted({r["label"] for r in self.rows})
        self.n = per_epoch or len(self.rows)
        self.backs = [r["file"] for r in self.rows if r["kind"] == "field"]
        self.jitter = T.ColorJitter(0.35, 0.35, 0.3, 0.04)
        self.tensor = T.Compose([T.ToTensor(), T.Normalize(MEAN, STD)])
        self.erase = T.RandomErasing(0.25, (0.02, 0.12))

    def __len__(self) -> int:
        return self.n

    def pasted(self, label: int) -> Image.Image:
        back = Image.open(self.root / random.choice(self.backs)).convert("RGB")
        # A zoomed, blurred corner of a real photo: colour and light of a field, no readable leaf.
        c = int(min(back.size) * random.uniform(0.25, 0.6))
        x, y = random.randint(0, back.width - c), random.randint(0, back.height - c)
        back = back.crop((x, y, x + c, y + c)).resize((256, 256), Image.BILINEAR)
        back = back.filter(ImageFilter.GaussianBlur(random.uniform(1.0, 5.0)))
        for _ in range(random.choice((1, 1, 1, 2, 3))):
            leaf = Image.open(self.root / random.choice(self.pool[("cutout", label)])).convert("RGBA")
            size = int(256 * random.uniform(0.55, 1.15))
            leaf = leaf.resize((size, size), Image.BILINEAR).rotate(random.uniform(0, 360), expand=True)
            box = leaf.getbbox()
            if box:
                leaf = leaf.crop(box)
            pos = (random.randint(-leaf.width // 4, max(1, 256 - leaf.width * 3 // 4)),
                   random.randint(-leaf.height // 4, max(1, 256 - leaf.height * 3 // 4)))
            back.paste(leaf, pos, leaf)
        return back

    def __getitem__(self, i: int):
        if not self.train:
            r = self.rows[i]
            return self.tensor(squeeze(Image.open(self.root / r["file"]).convert("RGB"))), r["label"]
        label = self.labels[i % len(self.labels)]
        kinds = [k for k in ("field", "field", "field", "field", "pasted", "pasted", "lab")
                 if (("cutout" if k == "pasted" else k), label) in self.pool]
        kind = random.choice(kinds)
        img = self.pasted(label) if kind == "pasted" else Image.open(
            self.root / random.choice(self.pool[(kind, label)])).convert("RGB")
        lo = 0.35 if kind == "field" else 0.55
        img = TF.resized_crop(img, *T.RandomResizedCrop.get_params(img, (lo, 1.0), (0.75, 1.33)), (SIDE, SIDE))
        if random.random() < 0.5:
            img = TF.hflip(img)
        if random.random() < 0.3:
            img = TF.vflip(img)
        if random.random() < 0.5:
            img = TF.rotate(img, random.uniform(-25, 25), fill=(90, 100, 70))
        img = self.jitter(img)
        if random.random() < 0.2:
            img = img.filter(ImageFilter.GaussianBlur(random.uniform(0.4, 1.6)))
        return self.erase(self.tensor(img)), label


def seed_worker(_: int) -> None:
    s = torch.initial_seed() % 2**32
    random.seed(s)
    np.random.seed(s)


@torch.inference_mode()
def score(model, loader) -> tuple[torch.Tensor, torch.Tensor]:
    model.eval()
    out, y = [], []
    for x, t in loader:
        x = x.to(memory_format=torch.channels_last)
        with torch.autocast("cpu", dtype=torch.bfloat16):
            z = model(x)
        out.append(z.float())
        y.append(t)
    return torch.cat(out), torch.cat(y)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--weights", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--epochs", type=int, default=22)
    ap.add_argument("--per-epoch", type=int, default=2800)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=6e-4)
    # The box this trains on stops long-running jobs, so a run goes in stages.
    # --resume picks up exactly where the last stage left off, schedule included.
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--until", type=int, default=0, help="stop after this epoch (0 = run them all)")
    a = ap.parse_args()
    torch.manual_seed(7)
    random.seed(7)
    torch.set_num_threads(2)
    a.out.mkdir(parents=True, exist_ok=True)

    classes = json.loads((a.data / "index.json").read_text())["classes"]
    model = timm.create_model("efficientnet_b0", num_classes=len(classes), drop_rate=0.3, drop_path_rate=0.15)
    state = torch.load(a.weights, map_location="cpu", weights_only=True)
    state = {k: v for k, v in state.items() if not k.startswith("classifier")}
    print(model.load_state_dict(state, strict=False))
    model = model.to(memory_format=torch.channels_last)
    frozen = [model.conv_stem, model.bn1, model.blocks[0], model.blocks[1], model.blocks[2]]
    for m in frozen:
        for p in m.parameters():
            p.requires_grad = False
    head = list(model.classifier.parameters())
    ids = {id(p) for p in head}
    body = [p for p in model.parameters() if p.requires_grad and id(p) not in ids]
    opt = torch.optim.AdamW([{"params": body, "lr": a.lr}, {"params": head, "lr": a.lr * 4}], weight_decay=0.02)
    train = DataLoader(Leaves(a.data, "train", a.per_epoch), a.batch, shuffle=True, num_workers=2,
                       drop_last=True, worker_init_fn=seed_worker, persistent_workers=True)
    val = DataLoader(Leaves(a.data, "val"), 32)
    steps = a.epochs * len(train)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, [a.lr, a.lr * 4], total_steps=steps, pct_start=0.15)
    avg = torch.optim.swa_utils.AveragedModel(
        model, multi_avg_fn=torch.optim.swa_utils.get_ema_multi_avg_fn(0.995), use_buffers=True)
    best, first = 0.0, 0
    shelf = a.out / "stage.pt"
    if a.resume and shelf.exists():
        keep = torch.load(shelf, map_location="cpu", weights_only=False)
        model.load_state_dict(keep["model"])
        avg.load_state_dict(keep["avg"])
        opt.load_state_dict(keep["opt"])
        sched.load_state_dict(keep["sched"])
        best, first = keep["best"], keep["epoch"]
        random.setstate(keep["py_random"])
        torch.set_rng_state(keep["torch_random"])
        print(f"resumed after epoch {first}, best so far {best:.3f}", flush=True)

    stop = a.until or a.epochs
    for epoch in range(first, min(stop, a.epochs)):
        model.train()
        for m in frozen:
            m.eval()
        t0, total = time.time(), 0.0
        for x, y in train:
            x = x.to(memory_format=torch.channels_last)
            # Mixup keeps the model from being certain about noisy web labels.
            if random.random() < 0.5:
                lam = float(np.random.beta(0.3, 0.3))
                p = torch.randperm(len(x))
                x = lam * x + (1 - lam) * x[p]
            else:
                lam, p = 1.0, torch.arange(len(x))
            with torch.autocast("cpu", dtype=torch.bfloat16):
                z = model(x)
            z = z.float()
            loss = lam * F.cross_entropy(z, y, label_smoothing=0.08) + (1 - lam) * F.cross_entropy(z, y[p], label_smoothing=0.08)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.0)
            opt.step()
            sched.step()
            avg.update_parameters(model)
            total += loss.item()
        z, y = score(avg.module, val)
        acc = (z.argmax(1) == y).float().mean().item()
        print(f"epoch {epoch + 1:2d}  loss {total / len(train):.3f}  field val {acc:.3f}  {time.time() - t0:.0f}s", flush=True)
        if acc >= best:
            best = acc
            torch.save(avg.module.state_dict(), a.out / "best.pt")
        torch.save({"model": model.state_dict(), "avg": avg.state_dict(), "opt": opt.state_dict(),
                    "sched": sched.state_dict(), "best": best, "epoch": epoch + 1,
                    "py_random": random.getstate(), "torch_random": torch.get_rng_state()}, shelf)
    torch.save(avg.module.state_dict(), a.out / "last.pt")
    print("best", best, flush=True)


if __name__ == "__main__":
    main()
