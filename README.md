<div align="center">

<img src="brand/mark.svg" width="110" alt="">

# Crop Guardian

**Photograph a sick leaf. Get a careful answer.**
For farmers in Bangladesh, in Bangla and English.

[**crop-guardian-three.vercel.app**](https://crop-guardian-three.vercel.app)

</div>

---

Two checks look at the photo without seeing each other's answer: a small leaf
model on the server, and Google Gemini. The farmer is shown what each one
said. When they disagree, both are shown and the app says so. When neither can
tell, it says that too. It never turns *I don't know* into *your plant is fine*.

It never names a pesticide or a dose. That is the upazila agriculture
officer's call — they know what is sold, what is banned, and what this field
has already had this season.

<table>
<tr>
<td width="33%"><img src="docs/phone-check.png" alt="Choosing a crop and taking a photo"></td>
<td width="33%"><img src="docs/phone-agree.png" alt="Both checks agree on potato late blight"></td>
<td width="33%"><img src="docs/phone-disagree.png" alt="The two checks disagree, and both are shown"></td>
</tr>
<tr>
<td align="center"><sub>Pick a crop, take one photo</sub></td>
<td align="center"><sub>Both agreed</sub></td>
<td align="center"><sub>They didn't &mdash; so you see both</sub></td>
</tr>
</table>

## What it does

|  |  |
|---|---|
| **Check a leaf** | One photo, two opinions side by side, with what each one saw. |
| **Disease guide** | 31 diseases, 9 crops, both languages. Every entry links to the source its facts came from, and lists what it is easily mistaken for. |
| **My field** | Your own coordinates, today's weather, and which diseases that weather is helping. Weather never says a plant is sick &mdash; only that conditions suit a disease. |
| **Ask** | Searches the guide and answers only from what it finds. If the guide doesn't cover it, it says so instead of guessing. |

Rice · potato · tomato · maize · brinjal · chilli · jute · wheat · mango

## How good is it, really

Measured on **392 held-out field photographs** — leaves in real soil, real
light, held in a real hand:

| | this rebuild | the first version |
|---|---|---|
| top-1 over 18 classes | **70.9%** | 30.2% |

That's the plain score. What the app does is narrower, because the model is
allowed to say nothing:

| of the 285 photos whose crop it covers | |
|---|---|
| it answers | **78.6%** of the time |
| it is right when it does | **77.2%** |

The rest of the time it says *unknown* and the farmer sees Gemini's opinion
alone, labelled as one opinion. Staying quiet isn't a failure here — it is what
makes the number above mean anything.

> The first version of this project reported **99.5%**. That was PlantVillage:
> a cut leaf, cleaned, on a plain grey sheet. The same weights scored **30.2%**
> on real field photographs. Nothing was fabricated — it was measured on the
> wrong thing, which is easy to do and worth saying out loud.

<details>
<summary><b>How the numbers were produced, and per-class results</b></summary>

<br>

- Validation and test are **field photographs only**. Lab photographs and
  cut-outs pasted onto field backgrounds are training material, never
  measurement material.
- Near-duplicates are grouped with a perceptual hash **before** the split, so a
  photo and its copy cannot sit on both sides and flatter the score.
- The two thresholds below which the model refuses to answer were fitted on
  validation by taking the widest coverage still right 85% of the time, then
  measured **once** on test. On validation that pair answered 72.1% of the time
  and was right 85.6%; on test it was right 77.2%. That drop is the honest cost
  of fitting on one set and reporting on another, and it is why the test
  figures are the ones above. Both live in [`model/leaf.json`](model/leaf.json).

| class | photos | top-1 |
|---|---|---|
| `tomato-leaf-curl` | 17 | 94.1% |
| `maize-gray-leaf-spot` | 15 | 93.3% |
| `maize-common-rust` | 26 | 88.5% |
| `maize-leaf-blight` | 41 | 85.4% |
| `other` | 107 | 85.0% |
| `potato-late-blight` | 22 | 77.3% |
| `tomato-late-blight` | 22 | 72.7% |
| `tomato-healthy` | 14 | 71.4% |
| `tomato-septoria` | 31 | 67.7% |
| `tomato-leaf-mold` | 20 | 55.0% |
| `tomato-mosaic` | 13 | 46.2% |
| `tomato-early-blight` | 17 | 41.2% |
| `potato-early-blight` | 23 | 26.1% |
| `tomato-bacterial-spot` | 23 | 17.4% |

Bacterial spot and early blight are the weak ones. Both are small brown spots,
which is also what a dozen other things look like in a phone photo — exactly
the case the second opinion and the *lookalikes* section exist for.

</details>

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
GEMINI_API_KEY=... uvicorn api.index:app --reload   # :8000

cd web && npm install && npm run dev                # :5173
```

Without `GEMINI_API_KEY` it runs on the leaf model alone. Without
`model/leaf.onnx` it runs on Gemini alone. Neither is an error — both are shown
on screen.

```bash
python -m pytest tests -q                     # 57 tests
cd web && npx tsc --noEmit && npm run build
curl 'localhost:8000/api/health?deep=1'       # proves the model really loads
```

<details>
<summary><b>Training the leaf model</b></summary>

<br>

```bash
python ml/prepare.py --plantdoc PATH --plantvillage PATH --out set
python ml/train.py   --data set --weights b0.pth --out run   # --resume to continue
python ml/finish.py  --data set --weights run/best.pt --out model
```

`finish.py` is the only script that touches the test split. It fits the
temperature and the two *unknown* thresholds on validation, measures once on
test, and writes `model/leaf.json` and `model/leaf.onnx`.

</details>

## How it is built

```
api/index.py          four endpoints
guardian/
  decide.py           two opinions -> one honest verdict. The whole rule set, in 60 lines.
  vision.py           the ONNX leaf model, and when it should say nothing
  gemini.py           the second opinion, which never sees the first one's answer
  weather.py          Open-Meteo, and the published rule per disease
  ask.py              BM25 over the guide, in Bangla and English
guide/diseases.json   every fact the app shows a farmer, with its source
web/                  React + Vite, hand-written CSS, no component library
brand/                the mark, and the script that draws it
tests/                57 tests, most named after a bug this project used to have
```

No database, no accounts, no stored photos. A photo is read, answered and
dropped. It is re-encoded in the browser before it is ever sent, which strips
the GPS tag and camera details the phone wrote into it.

**Four decisions worth knowing about**

- **The two opinions are kept apart.** Gemini is never told what the model
  said. If it were, it would agree, and two agreeing checks would be worth one.
- **`unknown` is a verdict, not a gap.** The old version rendered it as
  "healthy" — the most dangerous thing a crop app can do. There is now a test
  named after that bug.
- **The guide is the only source of facts on screen.** Gemini may rewrite a
  retrieved passage and must cite which ones it used; if it cites none, the
  farmer sees the passages themselves. It cannot answer from its own knowledge.
- **Weather suggests, never confirms.** Each rule is named for where its
  numbers come from — Hutton criteria, BAMIS, AIS, Nebraska-Lincoln — so an
  extension officer can check them. Jute has no rule, because no published one
  was found, and none was invented.

## Data

- [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) — field photographs, CC BY 4.0
- [PlantVillage](https://github.com/spMohanty/PlantVillage-Dataset) — lab photographs, training only
- [Open-Meteo](https://open-meteo.com) — forecasts, no key needed

Guide sources are named per entry in `guide/diseases.json`: DAE and BARI
material, BAMIS, the Agricultural Information Service, extension publications
from Minnesota and Nebraska-Lincoln, and India's National Horticulture Board.
Each entry records the date its source was opened and read.

## Honest limits

- **The leaf model only covers potato, tomato and maize.** The other six crops
  run on Gemini alone, and the screen says so every time. That is a data
  problem, not a design choice: there is no reachable open dataset of
  Bangladeshi field photographs for rice, brinjal or jute.
- One photo of one leaf is not a field survey. Someone walking the rows sees
  what a photo cannot.
- Several weather rules were published for other countries' conditions. They
  are a prompt to go and look, nothing more.
- None of this replaces the upazila agriculture officer.

<div align="center">
<br>
<sub>Built for a hackathon, left unfinished, and rebuilt properly afterwards.</sub>
</div>
