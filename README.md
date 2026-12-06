# HuangJury: Jensen Under Oath - You be the Judge!

**Live site:** https://huangjury.ai

On 3 December 2026 NVIDIA CEO Jensen Huang testified under oath to the U.S. Senate Banking Committee
for 3 hours 16 minutes. HuangJury breaks that testimony into 211 sworn statements and 287 exchanges
with 23 senators, plays each one from the exact second of the video, grades it, and sets it against
what Huang said in four earlier public appearances. Since release 1.1 every grade is also
**counterweighted**: it weighs in what fifteen outside videos (news reports, analysis, commentary)
assert about the same matters.

> **What this is not.** A grade here measures whether a statement agrees with the rest of Huang's own
> recorded words and how it stands against what those outside videos report and argue. It is not a
> finding of truth, and nothing on the site is a finding of guilt or innocence. A hearing is not a trial.

This repository holds everything: the pipeline that built the data, the prompts, the reviewed labels,
the web app, and the scripts that publish it. The whole project, from the first download to the public
site, was built in one working session with Claude Code on 3–4 December 2026.

## Contents

1. [What is on the site](#1-what-is-on-the-site)
2. [How it works](#2-how-it-works)
3. [The five sources](#3-the-five-sources)
4. [How to get the data](#4-how-to-get-the-data)
5. [Source tree](#5-source-tree)
6. [Methods and models](#6-methods-and-models)
7. [Claude: models, token counts and estimated cost](#7-claude-models-token-counts-and-estimated-cost)
8. [What was done, in order](#8-what-was-done-in-order)
9. [Features that were removed](#9-features-that-were-removed)
10. [Hosting and publishing](#10-hosting-and-publishing)
11. [What the grades mean, and their limits](#11-what-the-grades-mean-and-their-limits)
12. [Do this for another hearing: the skill](#12-do-this-for-another-hearing-the-skill)
13. [Licence](#13-licence)

---

## 1. What is on the site

| Part | For | What is in it |
|---|---|---|
| **Hearing** (front page) | everyone, on any screen | The hearing video beside every sworn statement as a card. One timeline bar with two dropdowns: the category it is drawn in (senators, question grades, Huang's answers, statement grades, statement kinds, against recent podcasts, against Huang's record, topics) and the values to show. Three progress bars across the top track Huang's answers, statements and record as the video plays. Tapping a card opens a page with everything about that statement. Three layouts: phone upright, phone on its side, laptop. |
| **Analyze** | people who want the evidence | Overview and sworn ledger, the hearing statement by statement, contradictions, positions over time, topic map, all 704 statements, the question-and-answer catalogue, interaction grades, the five talk summaries, the hearing transcript, the profile, and the method with its benchmark. |
| **Counterpoints** (a tab in Analyze) | people who want the other side | The outside record: 237 points from 15 outside videos, each quoted from the audio, timed and set against the statements, questions and Judge claims it bears on. Red play buttons cut against Huang's account, green back it, grey is background. A guide explains every term. |
| **Judge** | people with a claim to test | Ten prepared claims about Huang, NVIDIA and China, each ruled on once by a bench of three and saved. A dropdown loads the ruling; the page makes no API call. |
| **Static pages** | search engines and readers who want text | [`/senate-testimony.html`](https://huangjury.ai/senate-testimony.html) (the hearing in summary) and one page per senator under `/senators/`, listing every question that senator asked and how Huang answered. |

The ten Judge claims and how they were ruled:

| Id | Theme | Claim (short title) | Ruling |
|---|---|---|---|
| c01 | The China threat | Huang's view of the China threat, taken as a whole | conflicted |
| c02 | Huang's own conduct | Do the "don't recall" answers show culpability? | not established |
| c03 | Huang's own conduct | Did Huang recall more than he said? | not established |
| c04 | Huang's own conduct | Did the relationship with Alice Huang harm U.S. security? | not established |
| c05 | National security and export controls | Do chip sales to China serve U.S. security? | conflicted |
| c06 | National security and export controls | Can NVIDIA tell where its chips end up? | conflicted |
| c07 | National security and export controls | Did NVIDIA sell to a customer it believed was diverting? | sustained |
| c08 | National security and export controls | Has NVIDIA always complied with export controls? | conflicted |
| c09 | NVIDIA against global competition | Is NVIDIA's lead secure? | not established |
| c10 | NVIDIA against global competition | Did export controls hand China's market to Huawei? | sustained |

A ruling says whether Huang's own recorded words support the claim as worded. "Sustained" on c07, for
example, means the record supports the claim as it is written in `data/judge/claims.json`; read the
full wording there before quoting a ruling.

---

## 2. How it works

### 2.1 From video to data

Rectangles are scripts that run on a laptop with no API. Hexagons are reading passes done by Claude
from the prompts in `pipeline/prompts/`. Nothing a model wrote is shown as a quote until step 06 has
found those words in the audio.

```mermaid
flowchart TD
  YT["Five YouTube recordings<br/>videos.txt"] --> S01["01 Download audio<br/>yt-dlp, ffmpeg, 16 kHz mono"]
  YT --> S02["02 Captions from Supadata<br/>reference copy only"]
  S01 --> S03["03 Whisper large-v3-turbo<br/>a timestamp for every word"]
  S03 --> S04["04 Sentence-sized units<br/>one voiceprint each (WeSpeaker)"]
  S04 --> S05a["05 Voice detector<br/>enrolment, cohort vote, smoothing"]
  S05a --> R1{{"Claude: line-by-line<br/>speaker review"}}
  R1 --> S05b["05 Final transcript<br/>named speakers, word timings"]
  S05b --> R2{{"Claude: extract statements,<br/>questions and answers, summaries"}}
  R2 --> S06["06 Check every quote against the audio<br/>fuzzy alignment, exact times, voice check"]
  S06 --> S07["07 Compare every statement with the rest<br/>BGE embeddings, then DeBERTa NLI"]
  S07 --> R3{{"Claude: review each queued pair<br/>in context, with a written reason"}}
  R3 --> S07b["07b Verdict store<br/>keyed by stable ids"]
  S06 --> S08["08 Rhetoric metrics, sentiment,<br/>interaction grades"]
  S07b --> S09["09 Consistency grades, sworn ledger,<br/>conflicts, topic map, threads"]
  S08 --> S09
  R4{{"Claude: positions over time,<br/>profile"}} --> S09
  S09 --> DATA[("app/data/data.json")]
  S07b --> S10["10 Benchmark of the machine signals<br/>against the reviewed labels"]
  S10 --> DATA
  DATA --> APP["The web app"]
  DATA --> S11["11 Dataset export<br/>CSV, JSON, codebook"]
  DATA --> S12["12 Judge rulings<br/>Claude Opus 5.5 through the API"]
  DATA --> S13["13 Search-engine pages<br/>summary, senators, sitemap"]
  S12 --> APP
  S13 --> APP
```

### 2.2 How a statement gets its grade

Every statement starts at 72 out of 100 ("nothing found against it"). Support raises it, conflict
lowers it, and both are weighted by where and when the other statement was made.

```
weight of an appearance = recency (halves every 270 days back from the hearing) x venue
                          sworn testimony 1.0, challenging interview 0.9,
                          friendly interview 0.8, scripted keynote 0.6

support_i  = sum over supporting statements j of  w_j x (0.5 if same appearance) x (0.6 if refinement)
conflict_i = sum over conflicting statements j of base(kind) x severity x 2*w_j / (w_i + w_j)
score_i    = 72 + 26 x (1 - exp(-support / 0.9)) - 55 x (1 - exp(-conflict))
```

A statement contradicted by a later or sworn statement loses much more than a sworn statement
contradicted by an old podcast remark. The result across all 704 statements: 98 graded A, 540 B,
61 C, 4 D, 1 F. The constants are in `pipeline/09_score_and_build.py`.

Each exchange also gets three rule-based grades (no model involved), in `pipeline/08_metrics_sentiment.py`:

| Grade | Rule |
|---|---|
| The question | insight = 0.65 x quality + 0.35 x difficulty (both rated 1 to 5) |
| Huang's answer | direct 1.0, partial 0.6, deflected 0.2, "don't recall" 0.2, declined 0; cut-offs and speeches with no question are left out |
| The interaction | sqrt(insight / 5 x answer score) per turn, averaged |

### 2.3 The Judge

Huang's statements are the premises and the claim is the hypothesis. The design follows the
legal-case-entailment literature: retrieve, score entailment, then rule element by element.

```mermaid
flowchart LR
  C["Claim"] --> RET["Hybrid retrieval<br/>BM25 + BGE embeddings<br/>rank fusion 3:1 toward embeddings"]
  RET --> NLI["DeBERTa NLI score per statement<br/>shown, never decides"]
  NLI --> B1["Ruling 1<br/>full, element by element"]
  NLI --> B2["Ruling 2<br/>legal syllogism"]
  NLI --> B3["Ruling 3<br/>on the negated claim"]
  B1 --> V["Majority vote and<br/>rule-based check of the verdict"]
  B2 --> V
  B3 --> V
  V --> G["Guards<br/>quotes checked word for word,<br/>unknown evidence ids dropped"]
  G --> F[("app/data/judge/cNN.json")]
  F --> UI["Judge page<br/>dropdown, no API call"]
```

The ruling on the negated claim doubles as a logical consistency test: a bench that sustains both a
claim and its negation is reported as split and its confidence is lowered. The code is in
`app_server.py` (`judge()`); `pipeline/12_judge_claims.py` runs it over `data/judge/claims.json`.

### 2.4 The app and where it is served from

The app is a static single page: plain JavaScript, no framework, no build step.

```mermaid
flowchart LR
  U["Browser"] -->|"huangjury.ai"| R53["Route 53"]
  R53 --> CF["CloudFront<br/>HTTPS, ACM certificate"]
  CF -->|"origin access control"| S3[("Private S3 bucket<br/>copy of app/")]
  U -->|"plays the video"| YTB["YouTube player"]
  DEV["publish_site.sh"] -->|"sync app/"| S3
  DEV -->|"refresh"| CF
```

```mermaid
flowchart TD
  IDX["index.html"] --> AJS["app.js<br/>routing, player, Analyze, Judge"]
  IDX --> MJS["mobile.js<br/>the Hearing view"]
  IDX --> CSS["styles.css"]
  AJS --> D1[("data/data.json<br/>statements, exchanges, grades, profile")]
  MJS --> D1
  AJS --> D2[("data/transcripts/senate.json")]
  AJS --> D3[("data/judge/index.json and cNN.json")]
  SEO["senate-testimony.html<br/>senators/*.html"] -.->|"links into"| IDX
```

### 2.5 Counterweights: the outside record

Consistency alone is generous to a claim nobody outside believes: a statement Huang never contradicted
grades B however implausible outside sources find it. Release 1.1 adds a second kind of evidence, kept
apart from Huang's own words: 15 outside videos chosen by the owner as counter-opinion (so the outside
record leans against Huang by construction, and the site says so).

- A **counterpoint** is one assertion by a named speaker, quoted from the audio and timed. What it rests
  on sets its class: reporting and records, analysis, or opinion.
- A reviewer set each point against the statements it bears on (contradicts, undermines, disputes,
  supports, background, echo, unrelated). Reporting-class links were reviewed twice and the weaker label
  kept. Sources retelling one original report count once; replays of the hearing count for nothing.
- At the strength shown ("Measured"), one independent source costs at most one letter, two independent
  reports can cost two, outside evidence alone cannot produce an F, and opinion alone never changes a
  letter. Outside support raises a grade the same way.
- Questions are rated against the outside record too, the hearing's report card gains a sixth grade, and
  within the report card topics count by importance (counter-intelligence, national security, smuggling
  and China most). The Judge's saved rulings do not change; each gains a panel on what outside sources say.
- The grade "as is" (Huang's own record only) stays visible as a small badge wherever a letter changed.
  9 of the 211 sworn statements change letter; the hearing's overall grade stays B− (2.62 of 4, from 2.80).

The outside layer is one extra file, `app/data/counter.json`, written by steps 20 to 26; it never
rewrites `data.json`. The rules, the rebuild steps and what the first run found are in
[docs/counterweights.md](docs/counterweights.md).

---

## 3. The five sources

| Key | Date | Appearance | Length | Statements | Exchanges | Venue weight |
|---|---|---|---|---:|---:|---|
| `jre` | 2025-12-03 | Joe Rogan Experience #2422 | 2h28m | 130 | 81 | 0.8 friendly interview |
| `gtc` | 2026-03-16 | GTC 2026 keynote | 2h20m | 90 | 0 | 0.6 scripted keynote |
| `lex` | 2026-03-23 | Lex Fridman Podcast #494 | 2h25m | 131 | 68 | 0.8 friendly interview |
| `dwarkesh` | 2026-04-15 | Dwarkesh Patel interview | 1h43m | 142 | 71 | 0.9 challenging interview |
| `senate` | 2026-12-03 | U.S. Senate Banking Committee hearing | 3h16m | 211 | 287 | 1.0 sworn testimony, the **anchor** |

Totals: 12.2 hours, 704 statements, 507 exchanges, 6,977 statement pairs scored by machine, 788 pairs
reviewed in context, 90 conflicts kept (84 tensions, 3 shifts, 2 reversals, 1 contradiction),
23 topics in 8 themes, 41 recurring threads.

---

## 4. How to get the data

### 4.1 What is already in the repository

Cloning gives you the finished data. Nothing needs to be run to read it.

| Where | What |
|---|---|
| `app/data/data.json` | Everything the app shows: statements, exchanges, grades, conflicts, topics, profile, method. |
| `app/data/dataset/` | The same data as flat tables (CSV and JSON), with a codebook (`labels.csv`), a data dictionary and a Frictionless `datapackage.json`. Start with its `README.md`. |
| `app/data/judge/` | The ten saved rulings, with the evidence each one used. |
| `app/data/transcripts/senate.json` | The speaker-attributed hearing transcript. |
| `data/videos/<date>_<key>_<id>/` | Per-recording files: verified statements and exchanges, the raw extraction, speaker review, voiceprints, alignment report. |
| `data/analysis/` | Cross-recording results: embeddings, scored pairs, the review queue, every reviewed verdict with its reason, metrics, profile. |

Main dataset tables: `statements.csv` (704 rows), `questions_answers.csv`, `statement_pairs.csv`
(the 788 reviewed pairs with label, severity, reasoning and machine scores), `conflicts.csv`,
`machine_pairs.csv` (all 6,977 scored pairs), `questioners.csv`, `topics.csv`, `topic_positions.csv`,
`threads.csv`, `appearances.csv`, `profile_findings.csv`, `transcript_paragraphs.csv`, `speakers.csv`,
`word_timings.csv`.

**Not in the repository:**

- **Audio.** It stays on YouTube; every row links to the second.
- **Full transcripts of the three podcasts and the keynote.** Only the sworn hearing's transcript is
  published. For the other four recordings the repository holds the quoted statements, each timed and
  linked, but not the whole text.
- **Downloaded model files** and the Python environment.
- **API keys.** None are stored here, in any commit.

### 4.2 Rebuilding it from the videos

Requirements: macOS on Apple Silicon (step 03 uses Apple MLX), Python 3.11, `yt-dlp`, `ffmpeg`, `uv`.

```sh
uv venv .venv --python 3.11
uv pip install --python .venv/bin/python mlx-whisper sherpa-onnx sentence-transformers \
    scikit-learn numpy scipy soundfile rapidfuzz requests tqdm anthropic
```

| Step | Command | Needs |
|---|---|---|
| 01 | `pipeline/01_download_audio.sh` | network |
| 02 | `.venv/bin/python pipeline/02_fetch_transcripts_supadata.py` | `SUPADATA_API_KEY` (optional step: captions are a reference copy) |
| 03 | `.venv/bin/python pipeline/03_transcribe_whisper.py <key> ...` | downloads Whisper on first run |
| 04 | `.venv/bin/python pipeline/04_voice_embeddings.py` | the WeSpeaker model in `models/` |
| 05 | `.venv/bin/python pipeline/05_speakers.py --review-only`, the speaker review, then `05_speakers.py` | a reading pass (see below) |
| — | extraction prompts on each `transcript.md` | a reading pass |
| 06 | `.venv/bin/python pipeline/06_align_quotes.py` | — |
| 07 | `.venv/bin/python pipeline/07_semantic_compare.py` | downloads BGE and the NLI model on first run |
| — | adjudication prompt on the queue, then `07b_collect_verdicts.py` | a reading pass |
| 08 | `.venv/bin/python pipeline/08_metrics_sentiment.py` | downloads two small classifiers |
| 09 | `.venv/bin/python pipeline/09_score_and_build.py` | — |
| 10 | `.venv/bin/python pipeline/10_entailment_benchmark.py` | — |
| 11 | `.venv/bin/python pipeline/11_export_dataset.py` | — |
| 12 | `.venv/bin/python pipeline/12_judge_claims.py` | `ANTHROPIC_API_KEY` (three calls per claim) |
| 13 | `.venv/bin/python pipeline/13_seo_pages.py` | — |

**The reading passes are not scripted.** Speaker review, extraction, pair review, positions over time
and the profile were done by Claude Code helper agents, each given one of the prompts in
`pipeline/prompts/` and the files it names. To reproduce them, give the same prompt and files to a
capable model and save its output where the prompt says. Their outputs are in the repository
(`speakers.manual.json`, `extract.*.json`, `data/analysis/reviewed/`, `profile.json`), so steps 06
onward can be re-run without repeating them.

Keys are read from the environment (`SUPADATA_API_KEY`, `ANTHROPIC_API_KEY`), or from git-ignored
files `.sd-api` and `.ant-api` if you create them.

To view the app locally: `./run_app.sh`, then open http://localhost:8777.

### 4.3 Adding a sixth recording

1. Add the URL to `videos.txt` and an entry to `VIDEOS` in `pipeline/common.py`.
2. Run 01 to 04, `05 --review-only`, the speaker review, `05`, the extraction prompts, then 06, 07,
   the adjudication prompt on the new queue, 07b, 08, 09, 11 and 13.

---

## 5. Source tree

```
README.md                  this file
videos.txt                 the five source URLs
run_app.sh                 start the local server
app_server.py              local static server; also holds judge(), the Judge's pipeline, used by step 12
publish_site.sh            upload app/ to S3 and refresh CloudFront
.gitignore                 keys, audio, models, logs, non-hearing transcripts

app/                       THE WEBSITE (static; this folder is what gets published)
  index.html               page shell, share-card and search-engine tags, structured data
  app.js                   routing, YouTube player, Analyze pages, Judge page
  mobile.js                the Hearing view: cards, timeline, dropdowns, progress bars, panels
  styles.css               all styles; three layouts chosen by media queries
  share.jpg                the picture shown when the link is shared
  senate-testimony.html    static summary of the hearing            (written by step 13)
  senators/*.html          one static page per senator, 23 in all   (written by step 13)
  sitemap.xml, robots.txt                                           (written by step 13)
  data/data.json           everything the app shows                 (written by step 09)
  data/counter.json        the outside record and the counterweighted grades (written by step 26)
  data/transcripts/        the hearing transcript
  data/judge/              the ten saved rulings                    (written by step 12)
  data/dataset/            the flat-table dataset                   (written by step 11; not uploaded to the site)

pipeline/                  EVERY SCRIPT AND PROMPT, IN ORDER
  common.py                paths and the video registry (dates, venue weights, which transcripts are public)
  01_download_audio.sh     yt-dlp and ffmpeg
  02_fetch_transcripts_supadata.py
  03_transcribe_whisper.py
  04_voice_embeddings.py
  05_speakers.py           voice detector, then applies the speaker review
  06_align_quotes.py       verifies and times every quote
  07_semantic_compare.py   embeddings, nearest neighbours, NLI, review queue
  07b_collect_verdicts.py  folds reviewed verdicts into one store
  08_metrics_sentiment.py  rhetoric metrics, sentiment, interaction grades
  09_score_and_build.py    grades, ledger, conflicts, topic map; writes app/data/
  10_entailment_benchmark.py
  11_export_dataset.py
  12_judge_claims.py
  13_seo_pages.py
  alt_diarize_sherpa.py    an abandoned approach, kept for the record
  senate_speaker_review_build.py   the hearing's speaker review as data, with its checks
  profile_build_profile.py, profile_validate_profile.py   the profile text and the checks on every id and number in it
  prompts/                 the instructions the reading passes followed
    speaker_review.md  extract_statements.md  extract_qa.md  topics.md
    adjudicate.md  topic_evolution.md  profile.md

data/
  judge/claims.json        the ten claims put to the Judge
  counter/                 THE OUTSIDE RECORD (steps 20 to 26; see docs/counterweights.md)
    videos/<date>_<key>_<id>/   source card, verified points with short quotes, public metadata
    analysis/                origins, review answers, links, score report
  videos/<date>_<key>_<id>/   ONE FOLDER PER RECORDING
    meta.public.json         title, channel, date, duration
    voice_embeddings.npy     a 256-number voiceprint for every sentence
    speakers.json, speakers.manual.json, voice_labels.review.json, speaker_hints.json
    extract.*.json           raw extraction, before verification
    statements.json, qa.json verified, timed and speaker-checked
    summary.json, interactions.json, alignment_report.json
    (hearing only) transcript.json, transcript.md, transcript.whisper.json, words.json, units.json
  analysis/                CROSS-RECORDING RESULTS
    embeddings.npy, pairs.json, adjudication_queue.json, queue/, reviewed/, verdicts.json
    scored_statements.json, qa_scored.json, conflicts.json, threads.json, metrics.json
    topic_digest.json, topic_evolution.*.json, profile.json, entailment_benchmark.json
```

Statement ids (`senate-s042`) and question ids (`senate-q118`) are positions in the extraction files,
so they do not change when a later step is re-run.

---

## 6. Methods and models

### 6.1 Models downloaded and run locally

| Model | Used for | Step | Source |
|---|---|---|---|
| Whisper large-v3-turbo, MLX build | speech to text with a timestamp for every word | 03 | [`mlx-community/whisper-large-v3-turbo`](https://huggingface.co/mlx-community/whisper-large-v3-turbo); Radford et al., *Robust Speech Recognition via Large-Scale Weak Supervision* (2022) |
| WeSpeaker ResNet34-LM, trained on VoxCeleb (ONNX, 26 MB) | a voiceprint for every sentence | 04, 05 | `wespeaker_en_voxceleb_resnet34_LM.onnx`, run with [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx); Wang et al., *WeSpeaker* (2023); Nagrani et al., *VoxCeleb* (2017) |
| `BAAI/bge-base-en-v1.5` | sentence embeddings: which statements are about the same thing; the Judge's dense retrieval; the topic map | 07, 09, Judge | [Hugging Face](https://huggingface.co/BAAI/bge-base-en-v1.5); Xiao et al., *C-Pack* (2023) |
| `cross-encoder/nli-deberta-v3-base` | natural-language inference: does B contradict or entail A? | 07, 10, Judge | [Hugging Face](https://huggingface.co/cross-encoder/nli-deberta-v3-base); He et al., *DeBERTaV3* (2021); Reimers and Gurevych, *Sentence-BERT* (2019) |
| `cardiffnlp/twitter-roberta-base-sentiment-latest` | sentiment of every question, answer and statement | 08 | [Hugging Face](https://huggingface.co/cardiffnlp/twitter-roberta-base-sentiment-latest); Loureiro et al., *TimeLMs* (2022) |
| `j-hartmann/emotion-english-distilroberta-base` | emotion (anger in particular) in questions | 08 | [Hugging Face](https://huggingface.co/j-hartmann/emotion-english-distilroberta-base) |
| pyannote segmentation 3.0 (ONNX) | off-the-shelf diarization; **tried and abandoned** | `alt_diarize_sherpa.py` | sherpa-onnx build of [pyannote](https://github.com/pyannote/pyannote-audio) |
| NVIDIA TitaNet-Large (ONNX, 101 MB) | a second speaker-embedding model; downloaded, **not used** by any script in the final pipeline | — | `nemo_en_titanet_large.onnx` |

### 6.2 Methods

| Method | Where | Reference |
|---|---|---|
| Fuzzy alignment of each quote to the transcript (partial-ratio on normalised tokens) | 06 | [rapidfuzz](https://github.com/rapidfuzz/RapidFuzz) |
| Single-voice detector: enrolment from the sworn opening statement, centring, cohort voting ("is Huang the nearest of 15 known voices?"), logistic regression, Viterbi smoothing | 05 | described in the script's header |
| BM25 keyword retrieval | 09, 10, Judge | Robertson and Zaragoza, *The Probabilistic Relevance Framework: BM25 and Beyond* (2009) |
| Reciprocal rank fusion of keyword and embedding rankings | Judge | Cormack, Clarke and Büttcher (SIGIR 2009) |
| Retrieve-then-entail evaluation (P@1, recall@k, MRR; precision, recall, F1) | 10 | the COLIEE legal case entailment task |
| t-SNE layout of the topic map | 09 | van der Maaten and Hinton (2008), via scikit-learn |
| Agglomerative clustering of restated propositions (mean cosine similarity at least 0.78) | 09 | scikit-learn |

### 6.3 What the benchmark found

Step 10 scores the machine signals against the 788 reviewed pairs (523 unrelated, 226 support,
39 conflict).

| Retrieval method | P@1 | Recall@5 | Recall@10 | Recall@26 | MRR |
|---|---:|---:|---:|---:|---:|
| Keyword (BM25) | 14% | 36% | 49% | 65% | 0.26 |
| Sentence embeddings (BGE) | 31% | 65% | 79% | 90% | 0.46 |
| Equal-weight fusion | 25% | 54% | 69% | 83% | 0.38 |
| Embedding-weighted fusion 3:1 (used by the Judge) | 28% | 62% | 78% | 91% | 0.43 |

The NLI model's "contradiction" flag had 5% precision against reviewed conflicts (61% recall), and its
three-way accuracy (48%) was below always guessing "unrelated" (68%). This is why **no conflict on the
site rests on the model's word**: the model only orders the review queue, and every conflict shown was
read in context and given a written reason.

### 6.4 Tried and abandoned

- **Off-the-shelf diarization** (pyannote recipe): 0.4x realtime and no access to the embeddings.
- **Unsupervised clustering of all voices in the hearing**: split Huang's voice into five clusters and merged several senators. Replaced by a detector for one known voice plus the hearing's formal structure.
- **A raw voiceprint-similarity threshold across recordings**: channel effects dominate (Rogan's voice scored closer to Huang's hearing voiceprint than Huang's own podcast voice). Replaced by cohort voting.
- **Forcing two speakers on the Rogan episode**: the first split was two modes of Huang's own voice. Fixed by over-clustering and deciding each cluster by cohort vote.
- **Voice alone on the interviews**: first-pass labels were wrong for about 18% of quoted statements on the Rogan episode. Fixed by a line-by-line reading of every recording. Corrections made by that reading: Rogan 269, Fridman 169, Dwarkesh 41, keynote 34, hearing 109 plus 60 split sentences.
- **Trusting the NLI model's "contradiction" label**: see 6.3.

---

## 7. Claude: models, token counts and estimated cost

### 7.1 Models used

| Model | Id | What it did |
|---|---|---|
| Claude Fable 5.2 | `claude-fable-5-2` | Claude Code: wrote the pipeline and the app, ran and tested every step, published the site. Also the 23 helper agents that did the reading passes (speaker review, extraction, pair review, positions over time, profile). |
| Claude Opus 5.5 | `claude-opus-5-5` | The Judge's rulings, through the Anthropic API (`app_server.py`): 10 claims x 3 rulings. |
| Claude Haiku 5.5 | `claude-haiku-5-5` | Two web look-ups (the Supadata API documentation; the wording of news coverage). |

### 7.2 Token counts

Counted from the Claude Code session logs (one main session and 25 helper-agent logs) and from the
`usage` field saved with each Judge ruling, up to the writing of this file on 4 December 2026.
"New input" is input the model had not seen before in that conversation (uncached input plus cache
writes). "Cached input re-read" is earlier conversation re-read from the prompt cache on later turns;
it is large because a long session re-reads its history on every request, and it is billed at a small
fraction of the normal rate.

| Work | Model | Requests | New input tokens | Cached input re-read | Output tokens | At API list price |
|---|---|---:|---:|---:|---:|---:|
| Main session: building the pipeline and the app, every revision, testing, publishing | `claude-fable-5-2` | 537 | 2,906,568 | 287,578,595 | 1,356,715 | $158.28 |
| Speaker review, line by line (5 agents, one per recording) | `claude-fable-5-2` | 123 | 1,765,919 | 24,271,817 | 483,129 | $41.84 |
| Statement extraction (5 agents, one per recording) | `claude-fable-5-2` | 130 | 2,362,748 | 22,990,829 | 912,116 | $64.71 |
| Question-and-answer catalogue of the hearing (2 agents, one per half) | `claude-fable-5-2` | 50 | 544,269 | 6,967,212 | 286,531 | $18.30 |
| Review of statement pairs for conflict (7 agents) | `claude-fable-5-2` | 235 | 1,551,316 | 31,057,006 | 543,851 | $43.48 |
| Review of repeated questions (1 agent) | `claude-fable-5-2` | 30 | 429,396 | 3,547,101 | 102,737 | $9.11 |
| Positions over time (2 agents) | `claude-fable-5-2` | 23 | 444,644 | 1,395,809 | 117,602 | $9.43 |
| Profile (1 agent) | `claude-fable-5-2` | 52 | 874,670 | 15,556,983 | 162,481 | $18.36 |
| Web look-ups (2 agents) | `claude-haiku-5-5` | 7 | 60,700 | 85,529 | 18,345 | $0.02 |
| The Judge: ten claims, three rulings each | `claude-opus-5-5` | 30 | 404,303 | 0 | 51,349 | $2.64 |
| **Total** | | **1,217** | **11,344,533** | **393,450,881** | **4,034,856** | **$366.16** |

### 7.3 How the cost was estimated

The dollar column prices each token count at the API list price per million tokens:

| Model | Input | Output | Cache read | Cache write (5 minutes / 1 hour) |
|---|---:|---:|---:|---:|
| Claude Fable 5.2 | $8 | $40 | $0.20 | $10 / $16 |
| Claude Opus 5.5 | $4 | $20 | $0.20 | not used |
| Claude Haiku 5.5 | $0.10 | $0.50 | about $0.01 | about $0.125 |

Read the total as an estimate, for these reasons:

- **It is a list-price equivalent, not a bill.** Claude Code may be paid for through a subscription rather than per token, in which case the amount actually charged is different.
- **Only the Judge is direct API spend: $2.64.** Each full-bench ruling reads about 13,500 tokens per call and writes about 1,700.
- **The Judge figure covers the ten saved rulings only.** Test calls made while the Judge was being built were not logged and are not included.
- **The main session was still running when this was written,** so its row slightly undercounts.
- **Not Claude:** Supadata charges 1 credit per recording for native captions. Every other step runs on the laptop at no charge.

---

## 8. What was done, in order

1. **Collected the sources.** Downloaded the audio of five recordings and converted it to 16 kHz mono; fetched YouTube captions as a reference copy. The hearing was a live stream with no captions.
2. **Transcribed locally.** Whisper large-v3-turbo with a timestamp for every word, so a quote can be played from its first word to its last.
3. **Worked out who is speaking.** Cut each transcript into sentence-sized units, took a voiceprint of each, and built a detector for Huang's voice from the sworn opening statement. Then a line-by-line reading of every recording corrected the labels (622 corrections across the five) and named each senator.
4. **Extracted the content.** For each recording: Huang's statements (claim, kind, topic, certainty, a verbatim quote), every question and answer with ratings for tone, difficulty, quality and responsiveness, and a summary.
5. **Verified every quote against the audio.** Each quote was aligned to the transcript, replaced by the transcript's own words, timed, and checked for whose voice it is. All 704 extracted statements passed.
6. **Compared every statement with the rest.** Embeddings found related statements; an NLI model scored 6,977 pairs; the 788 closest were reviewed in context and labelled, each with a written reason.
7. **Scored and built.** Consistency grades weighted by recency and venue, the sworn ledger, 90 conflicts, positions over time for 23 topics, 41 recurring threads, the profile, and a benchmark of the machine signals.
8. **Built the app.** First the Analyze pages and a Watch view; then the Hearing view, redesigned many times from feedback: one timeline with two dropdowns, cards that follow the video, a statement page, three progress bars, panels for senators and exchanges, one play/pause button everywhere.
9. **Graded each interaction three ways** (the question, the answer, the interaction), by fixed rules.
10. **Exported the dataset**: 17 tables with a codebook and data dictionary.
11. **Moved the Judge offline.** Ten claims were chosen with the owner, run once through the API, and saved; the page now only loads files.
12. **Prepared it for the public.** Removed both API key files from disk, removed every personal file path from the code, excluded logs and the download metadata that contained a network address, and limited full transcripts to the sworn hearing.
13. **Published.** First to GitHub Pages, then (after the repository was made private) to the owner's own domain on AWS: a private S3 bucket behind CloudFront with HTTPS.
14. **Made it work on phones.** Upright: the cards fill the space under the video and nothing scrolls beneath it. On its side: the video and the cards lock in two columns. Tooltips can be closed on touch screens.
15. **Made it findable.** A share picture and link-preview tags; a summary page, 23 senator pages, a sitemap and structured data.
16. **Added counterweights (release 1.1, 5 December 2026).** 15 outside videos were transcribed locally, read for what each speaker asserts and on what basis, checked quote by quote against the audio, and set against the statements, questions and Judge claims they bear on. Every grade now weighs that outside record; the grade as is stays visible beside it.

---

## 9. Features that were removed

Each of these was built, used, and then taken out at the owner's request.

| Feature | What it did | What replaced it |
|---|---|---|
| **Ask** | Free-text questions about the record, answered live by Claude. | Removed. Old `#ask` links go to the Judge. |
| **Live Judge** | Type any claim; the server called Claude and returned a ruling. | Ten prepared rulings loaded from files. The server's API route now returns 404; `judge()` remains for step 12. |
| **Watch tab** | The video with a live tracker for all five recordings. | The Hearing view. "What Huang has talked about" survives as the megaphone overlay on the video. The old view's code is still in `app.js` but unreachable. |
| **Header search** | One search box over every statement and answer. | The search boxes inside Analyze (statements, questions and answers, transcript). |
| **Download dataset button** | On every page: this page's rows, or the whole dataset, as CSV or JSON. | Removed from the site. The dataset is still built by step 11 and is in this repository. |
| **Per-statement buttons** | "Download this statement's data" and "Open on YouTube" on the statement page. | Removed. |
| **Card counter** | "Card 12 of 211" above the cards. | The progress bars across the top. |
| **Ranked and sorted card decks** | Tabs to order the cards by importance or conflict. | One deck, in the order of the hearing. |
| **Follow button** | Toggled whether the cards followed the video. | The cards always follow the video. |
| **Several stacked timelines** | One bar per category. | One bar and two dropdowns. |
| **Multi-select categories** | Several categories combined on the bar at once. | One category at a time; any number of its values. |
| **Grade colours on the timeline, grade chips** | The bar coloured by statement grade. | The bar shows Huang's answers; the counts moved to the progress bars. |
| **Collapsible sub-grades** | An expander under the overall grade. | The five sub-grades always shown; the (i) button opens the explanation. |
| **Separate "play the exchange" and "play the statement" buttons** | Two buttons per card. | One button that turns into pause while playing. |
| **"So far" line and timeline caption** | Running text under the timeline. | Removed to save space. |
| **Feedback popup** | A small dialog with the address to write to. | A plain email link. |
| **Full transcripts of the podcasts and keynote** | Shown in Analyze and included in the dataset. | Only the sworn hearing's transcript is published. |
| **GitHub Pages hosting** | The site served from a `gh-pages` branch. | AWS (section 10). |

---

## 10. Hosting and publishing

- **Site:** a private S3 bucket holds a copy of `app/`; CloudFront is the only thing allowed to read it and serves it over HTTPS at `huangjury.ai` and `www.huangjury.ai`; the certificate is from AWS Certificate Manager and the DNS is in Route 53.
- **To publish a change:** `./publish_site.sh` (needs the AWS command line tool, signed in to the owning account). It uploads `app/`, leaves out `app/data/dataset/`, and refreshes CloudFront. The page itself is always re-checked by browsers; scripts and styles carry a version stamp.
- **After the data changes:** re-run steps 09, 11, 26 (`--write`; the outside layer is tied to one build of `data.json` and the app ignores it otherwise) and 13, then publish.
- **Rules for what may be public:** no API keys, no personal file paths, no logs, no download metadata (it contains a network address), full transcripts for the sworn hearing only. The feedback address in the page header is the one deliberate exception.

---

## 11. What the grades mean, and their limits

| Grade | Meaning |
|---|---|
| A | Repeated or corroborated elsewhere in the record, with nothing against it. |
| B | Nothing found against it; little or no independent repetition. |
| C | Pulls against something else Huang said, or has shifted over time. |
| D | In conflict with several other statements, or with one that carries more weight (later or sworn). |
| F | Directly contradicted by another statement, or in conflict with many. |

- **Consistency is not truth.** A statement repeated five times can be false; a statement contradicted once can be the true one.
- **Counterweights are not findings of fact either.** The table above describes a grade as is. The grade shown also weighs the outside videos, which were chosen as counter-opinion: a report can be wrong, whether a point undermines a statement is a reviewer's judgment, and each link shows its reason and its clip so a reader can judge it.
- **Five recordings are a sample**, not Huang's whole public record. "Nothing found against it" means nothing in these five.
- **Transcripts are automatic.** Names and numbers are sometimes misheard; play the clip before relying on a quote.
- **Speaker identification** is automatic and then reviewed by reading. Each statement shows a voice-match figure; low values deserve a listen.
- **Ratings of tone, difficulty and quality are judgments** applied with one fixed rubric; sentiment-model scores are shown alongside as an independent check.
- **The profile describes patterns in public speech.** It is not a psychological assessment, and it draws no conclusion about facts in dispute before Congress or regulators.
- **The recordings belong to their publishers.** This repository stores no audio or video; every quote links to its source.

---

## 12. Do this for another hearing: the skill

[`.claude/skills/hearing-record/SKILL.md`](.claude/skills/hearing-record/SKILL.md) is a Claude skill
that captures the method for any witness and any hearing: what to ask for, which files in this
repository are specific to this example and must be changed, each step and reading pass in order, the
approaches that failed, the rules that keep the result honest, and what it costs.

- **In this repository:** open the folder in Claude Code and ask for a hearing record; the skill is picked up from `.claude/skills/`.
- **Anywhere else:** copy the `hearing-record` folder into `~/.claude/skills/`, and point Claude at a clone of this repository for the scripts.

---

## 13. Licence

[The Unlicense](LICENSE): everything the authors of this repository made is dedicated to the public
domain. Copy it, change it, publish it, sell it, with or without credit, for any purpose.

That covers the code, the prompts, the skill, the labels, grades and reviews, the dataset tables and
this documentation. It cannot cover what is not ours to give:

- **The recordings and the words spoken in them** belong to their speakers and publishers. The repository holds no audio or video; quotes link to their source.
- **`app/share.jpg`** is a frame from a news agency's footage of the hearing and carries that agency's mark.
- **The models** in section 6 each have their own licence; none of their files are in this repository.
