# Crop Guardian

A farmer photographs one sick leaf and gets a careful answer, in Bangla or English.

Two checks look at the photo without seeing each other's answer: a small leaf
model that runs on the server, and Google Gemini. Crop Guardian shows the
farmer what each one said. When they disagree it shows both and says so. When
neither can tell, it says so. It never turns *I don't know* into *your plant is
fine*.

It does not name a pesticide or a dose. That is the local agriculture
officer's job, who knows what is sold, what is banned, and what this field has
already had this season.

---

## What it does

| | |
|---|---|
| **Check a leaf** | Pick the crop, take one photo. Two opinions, side by side, with what each one saw. |
| **Disease guide** | 31 diseases across 9 crops, in both languages, each with a link to where its facts came from and what it is easily mistaken for. |
| **My field** | Today's weather for your own coordinates, and which diseases that weather is helping. Weather never says a plant is sick — only that the conditions suit a disease. |
| **Ask** | A question box that searches the guide and answers only from what it found. If the guide does not cover it, it says so instead of guessing. |

Crops: rice, potato, tomato, maize, brinjal, chilli, jute, wheat, mango.

---

## How honest the leaf model is

| measured on 392 held-out **field** photos | this rebuild | the first version |
|---|---|---|
| top-1 over all 18 classes | **70.9%** | 30.2% |

That is the plain score. What the app actually does is narrower, because the
model is allowed to say nothing. On the 285 of those photos whose crop the model
covers, with the thresholds it ships with:

| | |
|---|---|
| it gives an answer | **78.6%** of the time |
| it is right when it does | **77.2%** |
| so it is right overall | 60.7% |

The rest of the time it says *unknown*, and the farmer sees Gemini's opinion
alone, labelled as one opinion. Being quiet is not a failure mode here; it is
the feature that makes the number above mean something.

The two thresholds were picked on **validation** by asking for the widest
coverage that still answered correctly 85.0% of the time, then measured once on
test. On validation that pair answered 72.1% of the time and was right
85.6% of the time; on test it was right 77.2%. That drop is the
honest cost of fitting on one set and reporting on another, and it is why the
test figures are the ones printed above.

<details>
<summary>Per class, on the same held-out field photos</summary>

| class | photos | top-1 |
|---|---|---|
| `tomato-spider-mites` | 1 | 100.0% |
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

Bacterial spot and early blight are the weak ones. Both are small brown spots
on a leaf, which is also what a dozen other things look like in a phone photo.
This is exactly the case the second opinion and the *lookalikes* section of the
guide exist for.

</details>

**The model only covers potato, tomato and maize.** For the other six crops the
app runs on Gemini alone, and the screen says plainly that only one check ran.
That is a data problem, not a design choice: there is no open field-photo
dataset of Bangladeshi rice, brinjal or jute leaves that this project can reach.

Three things about these numbers:

- They are measured on **field photos only** — leaves in real soil, real light,
  held in a real hand. Lab photos of a cut leaf on a grey sheet are in training
  only, never in validation or test.
- Near-duplicate photos are grouped before splitting, so a photo and its copy
  can never land on both sides of the split and flatter the score.
- The thresholds below which the model says *unknown* were fitted on
  validation and then measured once on test. They are in
  [`model/leaf.json`](model/leaf.json) with the numbers above, so anyone can
  check them.

The first version of this project reported **99.5%**. That was measured on
PlantVillage lab photos, where every leaf is cut, cleaned and shot against a
plain background. The same weights scored **30.2%** on real field photos. The
number was not fabricated — it was measured on the wrong thing, which is easy
to do and worth saying out loud.

---

## Running it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
GEMINI_API_KEY=... uvicorn api.index:app --reload     # http://127.0.0.1:8000

cd web && npm install && npm run dev                  # http://127.0.0.1:5173
```

Without `GEMINI_API_KEY` the app still runs on the leaf model alone, and says
so on screen. Without `model/leaf.onnx` it still runs on Gemini alone. Neither
is an error state; both are shown to the farmer.

```bash
python -m pytest tests -q     # 55 tests
cd web && npx tsc --noEmit && npm run build
```

### Training the leaf model

```bash
python ml/prepare.py --plantdoc PATH --plantvillage PATH --out set
python ml/train.py   --data set --weights b0.pth --out run
python ml/finish.py  --data set --run run --out model
```

`finish.py` is the only script that touches the test split. It fits the
temperature and the two *unknown* thresholds on validation, measures once on
test, and writes `model/leaf.json` and `model/leaf.onnx`.

---

## How it is put together

```
api/index.py        the four endpoints
guardian/
  decide.py         two opinions -> one honest verdict. The whole rule set, in 60 lines.
  vision.py         the ONNX leaf model, and when it should say nothing
  gemini.py         the second opinion, which never sees the first one's answer
  guide.py          loads the guide
  weather.py        Open-Meteo, and the published rules per disease
  ask.py            BM25 over the guide, in Bangla and English
guide/diseases.json every fact the app shows a farmer, with its source
ml/                 prepare, train, finish
web/                React + Vite, hand-written CSS, no component library
tests/              55 tests, most of them a bug this project used to have
```

No database, no accounts, no stored photos. A photo is read, answered and
dropped. Before it goes to Gemini it is re-encoded as JPEG, which strips the
GPS tag and the camera details the phone wrote into it.

### Decisions worth knowing about

**The two opinions are kept apart.** Gemini is never told what the leaf model
said. If it were, it would agree, and two agreeing checks would be worth one.

**`unknown` is a verdict, not a gap.** The old version rendered it as
"healthy", which is the most dangerous thing a crop app can do. There is now a
test named after that bug.

**The guide is the only source of facts on screen.** Gemini may rewrite a
retrieved passage and must cite which ones it used; if it cites none, the
farmer sees the passages themselves. It cannot answer from its own knowledge.

**Weather suggests, never confirms.** Each rule is named after where its
numbers come from — Hutton criteria, BAMIS, the Agricultural Information
Service, University of Nebraska-Lincoln — so an extension officer can go and
check them. Jute has no rule, because no published one was found, and none was
invented.

---

## Data

- [PlantDoc](https://github.com/pratikkayal/PlantDoc-Dataset) — field photos, CC BY 4.0
- [PlantVillage](https://github.com/spMohanty/PlantVillage-Dataset) — lab photos, training only
- [Open-Meteo](https://open-meteo.com) — forecasts, no key needed

Guide sources are named per entry in `guide/diseases.json`: DAE and BARI
material, the Bangladesh Agro-Meteorological Information Service, the
Agricultural Information Service, extension publications from the University
of Minnesota and the University of Nebraska-Lincoln, and India's National
Horticulture Board.

---

## Honest limits

- Six of the nine crops have one opinion, not two.
- One photo of one leaf is not a field survey. A scout walking the rows sees
  things a photo cannot.
- The weather rules were published for other countries' growing conditions as
  often as for Bangladesh's. They are a prompt to go and look, nothing more.
- Nothing here replaces the upazila agriculture officer.

Built for a hackathon, left unfinished, and rebuilt properly afterwards.
