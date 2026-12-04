# HuangJury: Jensen Under Oath - You be the Judge!

**Live site:** https://huangjury.ai

What NVIDIA CEO Jensen Huang said under oath to the U.S. Senate Banking Committee on 3 December 2026,
set against four earlier public appearances: every statement with its verbatim quote and a link to the
second, graded for consistency with the rest, with the questions, the answers and the conflicts.

- The site is static: the `app/` folder is everything it needs. It is hosted on AWS: a private S3 bucket (`huangjury-ai-site`) behind CloudFront, with the domain and HTTPS certificate managed in Route 53 and ACM. `./publish_site.sh` uploads `app/` and refreshes CloudFront. The dataset folder (`app/data/dataset/`) is not uploaded.
- `pipeline/13_seo_pages.py` writes the pages search engines read: `app/senate-testimony.html` (the hearing in summary), one page per senator under `app/senators/`, `sitemap.xml`, `robots.txt`, and the description, structured data, loading text and footer links in `app/index.html`. Everything on them comes from `app/data/data.json`; run it again after the data changes, then publish.
- No keys are stored in this repository. Two optional steps need one: step 02 (`SUPADATA_API_KEY`) and
  step 12, the Judge's rulings (`ANTHROPIC_API_KEY`). Everything else runs locally.
- Full transcripts are published for the sworn hearing only. For the three podcasts and the keynote the
  repository holds the quoted statements, each with a link to the second, but not the full text; a
  fresh clone must run steps 02–05 to rebuild those transcripts before re-running later steps on them.
- Audio and the downloaded models are not in the repository (step 01 and step 03 fetch them).

What NVIDIA CEO Jensen Huang said across five recordings, verified to the second, compared
against his own record — with the sworn Senate hearing of 3 December 2026 as the anchor.

```
./run_app.sh            # then open http://localhost:8777
```

To open it on a phone on the same Wi-Fi, start it with `./run_app.sh --lan` and use the
address it prints (anyone on that network can then reach the app; nothing in it uses your
Anthropic API key, since the Judge page shows saved rulings).

`run_app.sh` starts `app_server.py`: the static app plus the Judge API. The Judge needs an
Anthropic API key in `.ant-api` (or `ANTHROPIC_API_KEY`); without one it still returns the
retrieved evidence and the machine entailment scores, just no written ruling. A full-bench
ruling is three `claude-opus-5-5` calls (roughly 30k tokens read); single-judge mode is one.

## The app's views

| mode | for | what is in it |
|---|---|---|
| **Watch** | people who want to watch the hearing | the video with a live tracker: a timeline of speakers and statements with a moving playhead, the exchange in progress, each statement as he makes it with what he said before, running totals; speaker and topic selectors that jump the video (works for all five recordings) |
| **Analyze** | people who want the evidence behind what he said | overview and sworn ledger, the hearing statement by statement, contradictions, positions over time (trend lines, tone candlesticks, recurring threads), topic map, all statements, the Q&A catalog, interaction ratings, the five talk summaries with transcripts, the profile (character evaluation, policy beliefs, philosophies), method and benchmark |
| **Judge** | people with a claim to test | ten prepared claims (the China threat, Huang's own conduct, national security and export controls, NVIDIA against global competition), each tested once against Huang's own recorded statements by a bench of three and ruled sustained, contradicted, conflicted or not established, element by element, with the clips. A dropdown loads the saved ruling; the page makes no API calls. The claims are in `data/judge/claims.json`; `pipeline/12_judge_claims.py` runs them and saves `app/data/judge/<id>.json` |

| **Hearing** (`#mobile`, the front page) | everyone, on any screen | the hearing only. A graded report card whose five sub-grades fold away (the ⓘ opens the summary, best questions and grading rules). One sticky video with a compact card under it: who is speaking, the time, one timeline bar and **two dropdowns**: the category the bar is drawn in (one at a time: senators, question grades, Huang's answers, statement grades, statement kinds, vs. recent podcasts, against Huang's record, topics) and any number of that category's values, ticked; the value list is the bar's colour legend (Republicans red, Democrats blue). Ticks narrow the cards below (ticking a senator also jumps to their questions) and ticks in different categories combine; a tap on the bar jumps the video to exactly that point without changing the filters. The card flips to running totals with one button that stays in the top right corner. Below: a grade filter (tick any of A–F) and **Huang's statements as cards in order**, all the same size (longer ones are cut off with a fade and a "Show the rest" button), which always follow the video (a swipe is left alone for a few seconds). **Tapping a card opens that statement's own page** (`#mobile/<sid>`): the question and how Huang answered, why it has its grade, every statement in conflict with or in support of it, the same answer's other statements, the topic, labels and the transcript around it. It lays itself out by the shape of the screen: upright (video on top, cards swiped sideways), a phone on its side (video left, cards stacked on the right), or a laptop (the graded title in a band across the top, the video at up to two-thirds of the width with the timeline and dropdowns under it, and the cards in a scrolling column on the right, shown in full; everything fits one screen). Reference clips open in a pop-up player. Code: `app/mobile.js` |

Every chart segment, dot and timecode clicks through to the statements and the seconds of
video behind it.

## What is here

```
videos.txt                     the five source URLs
app/                           the web app (static: index.html, app.js, styles.css, data/)
pipeline/                      every script and prompt used to build the data, in order
data/videos/<date>_<key>_<id>/ ONE FOLDER PER VIDEO with all of its underlying files
data/analysis/                 cross-video results (pairs, verdicts, grades, metrics, profile)
models/                        speaker-ID models (downloaded, git-ignored)
app_server.py                  local server: static app + POST /api/judge
.sd-api                        Supadata API key, if you create one (git-ignored; or set SUPADATA_API_KEY)
.ant-api                       Anthropic API key, if you create one (git-ignored; or set ANTHROPIC_API_KEY)
```

Per-video folder contents:

| file | what it is |
|---|---|
| `meta.youtube.json` | full yt-dlp metadata |
| `audio.m4a`, `audio.wav` | source audio and a 16 kHz mono copy |
| `transcript.supadata.json` | YouTube captions via the Supadata API (reference copy) |
| `transcript.whisper.json` | local Whisper transcript, a timestamp for every word |
| `words.json`, `units.json` | flat word list; sentence-sized units |
| `voice_embeddings.npy` | a 256-d voiceprint for every sentence |
| `speakers.json` | speaker totals and voice-detector diagnostics |
| `speakers.manual.json` | (hearing) senator blocks, corrections and sentence splits from the review pass |
| `transcript.json`, `transcript.md` | FINAL speaker-attributed transcript |
| `extract.*.json` | raw language-model extraction (statements, Q&A, summary, interactions) |
| `statements.json`, `qa.json` | extraction after every quote was verified against the audio and timed |
| `summary.json`, `interactions.json` | talk summary and interaction ratings |
| `alignment_report.json` | what was verified and what was dropped, and why |

## The five sources

| key | date | appearance | venue weight |
|---|---|---|---|
| `jre` | 2025-12-03 | Joe Rogan Experience #2422 | 0.8 friendly interview |
| `gtc` | 2026-03-16 | GTC 2026 keynote | 0.6 scripted keynote |
| `lex` | 2026-03-23 | Lex Fridman Podcast #494 | 0.8 friendly interview |
| `dwarkesh` | 2026-04-15 | Dwarkesh Patel interview | 0.9 challenging interview |
| `senate` | 2026-12-03 | U.S. Senate Banking Committee hearing | 1.0 sworn testimony — **anchor** |

Statements are weighted by recency (half-life 270 days counted back from the hearing) times
venue weight. Change `HALF_LIFE` in `pipeline/09_score_and_build.py` or `venue_weight` in
`pipeline/common.py` and re-run step 09 to re-grade everything.

## Pipeline (run in order; each step is restartable)

| step | script / prompt | technique |
|---|---|---|
| 01 | `01_download_audio.sh` | yt-dlp audio and metadata → 16 kHz mono WAV (ffmpeg) |
| 02 | `02_fetch_transcripts_supadata.py` | Supadata `/v1/transcript` (native captions, 1 credit; `--generate <id>` = AI transcription at 2 credits/min) |
| 03 | `03_transcribe_whisper.py` | Whisper large-v3-turbo on Apple MLX, a timestamp for every word (~14× realtime on an M1 Pro) |
| 04 | `04_voice_embeddings.py` | sentence-sized units from word timings; a WeSpeaker ResNet34-LM voiceprint per unit (sherpa-onnx) |
| 05 | `05_speakers.py --review-only` | voice pass: Jensen's enrolment voiceprint from his sworn opening statement; clustering; cohort voting; logistic-regression detector; Viterbi smoothing → `units.review.txt` |
| — | `prompts/speaker_review.md` | **language pass**: a line-by-line reading of every sentence (who asks, who answers, who is addressed, who is recognized by the chair) → `speakers.manual.json` with corrections and sentence splits (2-way and multi-part). The reading has the final say. |
| 05 | `05_speakers.py` | applies the review → `transcript.json` / `transcript.md` with named speakers |
| — | `prompts/extract_statements.md`, `prompts/extract_qa.md`, `prompts/topics.md` | a language model reads each full transcript: statements, Q&A catalog, interaction ratings, summaries, internal tensions |
| 06 | `06_align_quotes.py` | every extracted quote fuzzy-aligned to the transcript (rapidfuzz), replaced by the transcript's own words, timed from word timestamps, speaker-checked; failures dropped. Also writes `speaker_hints.json` (content-derived labels that step 05 can use as extra training data) |
| 07 | `07_semantic_compare.py` | BGE sentence embeddings → nearest neighbours (hearing-anchored) → DeBERTa-v3 NLI → review queue; same-question matching |
| — | `prompts/adjudicate.md` | contextual review of each queued pair: contradiction / reversal / shift / tension / refinement / consistent / unrelated, with a written reason |
| 07b | `07b_collect_verdicts.py` | folds the reviewers' answers into `data/analysis/verdicts.json`, keyed by stable statement ids |
| 08 | `08_metrics_sentiment.py` | hedges, absolutes, I : we, non-recall, speaking rate, answer latency; RoBERTa sentiment + DistilRoBERTa emotion on every question, answer and statement |
| 09 | `09_score_and_build.py` | recency- and venue-weighted consistency grades; the sworn ledger; conflict list; topic-tone candles; recurring threads; t-SNE topic map; writes `app/data/` |
| — | `prompts/topic_evolution.md`, `prompts/profile.md` | how each position moved across the five dates; character evaluation, policy beliefs, philosophies |
| 10 | `10_entailment_benchmark.py` | benchmark of the machine signals against the reviewers' labels: retrieval P@1 / recall@k / MRR for BM25, embeddings and their fusion; NLI precision / recall / F1. `--llm N` runs paid self-consistency probes through the Judge |
| 11 | `11_export_dataset.py` | the downloadable dataset: every table as CSV and JSON, a codebook of every label, a data dictionary, a Frictionless `datapackage.json` and one zip, in `app/data/dataset/`. **Re-run it whenever step 09 has been re-run**, or the downloads go stale (the app warns when they have) |
| 12 | `12_judge_claims.py` | puts each claim in `data/judge/claims.json` to the Judge's full bench (three API calls a claim, Anthropic key needed) and saves the rulings the Judge page shows. Skips claims already ruled on with the same wording; `--only c03` re-runs one, `--list` shows what is saved without calling the API |

### The Judge (legal-case-entailment pipeline, `app_server.py`)
His statements are the premises, the typed claim is the hypothesis.
1. **Hybrid retrieval** — BM25 over restatement + quote, dense BGE embeddings, reciprocal-rank
   fusion weighted 3:1 toward embeddings (the weighting was chosen on the benchmark), plus
   expansion with statements reviewers marked as conflicting with a retrieved one.
2. **Paragraph-level entailment** — DeBERTa-v3 NLI cross-encoder scores each retrieved
   statement against the claim (shown per statement; never decides the verdict).
3. **Claim decomposition** — Claude splits the claim into elements (fact, state of mind,
   timing, quantity, obligation, position), flags negation / temporal / numeric / modal
   qualifiers, and gives each element a finding with evidence ids.
4. **Rule-based verdict** — a fixed rule over the element findings; disagreement with the
   judge's own verdict is reported and lowers confidence.
5. **Bench of three** — full ruling, a legal-syllogism second opinion, and a ruling on the
   negated claim, in parallel; majority vote; the negation ruling doubles as a logical
   consistency test.
6. **Guards** — quoted fragments are checked word-for-word against the evidence; unknown
   evidence ids are dropped; dates and figures are extracted by rule and handed to the judge,
   who must return a dated timeline.
Verdicts are about his own words (sustained / contradicted / conflicted / not established),
never findings of fact or guilt.

Environment: `uv venv .venv --python 3.11 && uv pip install --python .venv/bin/python mlx-whisper sherpa-onnx sentence-transformers scikit-learn numpy scipy soundfile rapidfuzz requests tqdm anthropic`.

Statement ids (`senate-s042`) and question ids (`senate-q118`) are positions in the extraction
files, so they never change when a later step is re-run.

### Adding a sixth video
1. Add the URL to `videos.txt` and an entry to `VIDEOS` in `pipeline/common.py`.
2. Run 01–04, `05 --review-only`, the speaker review, `05`, the two extraction prompts on its
   `transcript.md`, then 06, 07, the adjudication prompt on the new queue, 07b, 08, 09.

### What the app shows that is computed, not written
- **Sworn ledger** — each hearing statement binned by its reviewed relations: contradicts /
  shifted from an earlier statement, conflicts with other testimony the same day, matches
  what he said before, or nothing earlier to compare.
- **Tone candles** — per topic and appearance: open / close = sentiment score of his first /
  last statement on the topic there, high / low = the range. Tone, not truth.
- **Topic map** — t-SNE of the claim embeddings with a light pull toward topic labels.
- **Threads** — agglomerative clusters (mean cosine similarity ≥ 0.78) of the same proposition
  restated in at least two appearances.

## Things that were tried and did not work (kept for the record)
- **Off-the-shelf diarization** (`alt_diarize_sherpa.py`, pyannote recipe): 0.4× realtime and no access to embeddings.
- **Unsupervised clustering of all voices in the hearing**: split Jensen's voice into five clusters and merged several senators. Replaced by a single-voice detector plus the hearing's formal structure.
- **A raw voiceprint-similarity threshold across recordings**: channel effects dominate (Rogan's voice scored closer to Jensen's hearing voiceprint than Jensen's own podcast voice). Replaced by cohort voting: "is Jensen the nearest of 15 known voices?" per sentence.
- **Forcing two speakers on the Rogan episode**: the first split was two modes of Jensen's own voice, not Jensen vs Rogan. Fixed by over-clustering (k = 6) and deciding each cluster by cohort vote.
- **Voice alone on the interviews**: even after that, the Rogan episode's first-pass labels were wrong for ~18 % of his quoted statements (a whole cluster of Jensen's voice was called Rogan). Two fixes, both kept: content-derived hints from the extraction as extra classifier training labels, and then a full line-by-line language review of every recording (Rogan: 269 corrections; Fridman: 169; Dwarkesh: 41; keynote: 34; hearing: 109 plus 60 split sentences).
- **Trusting the NLI model's "contradiction" label**: on these claims it flags roughly one in five merely *related* pairs with high confidence. It is used only to order the review queue and for entailment (corroboration); nothing is shown as a conflict without a contextual review.

## What the grades mean
A consistency grade says how well a statement holds up against the rest of *his own* record
in these five recordings. It is not a finding of truth or falsity. See the app's Method tab.

## Interaction grades

Step 08 turns the per-exchange ratings into three letter grades, by fixed rules (no model
involved), for every exchange, every questioner and every appearance:

| Grade | Rule |
|---|---|
| **Their questions** | insight = 0.65 × quality + 0.35 × difficulty (both 1–5): 4.5+ A, 4.2 A−, 3.7 B+, 3.4 B, 3.1 B−, 2.8 C+, 2.5 C, 2.2 C−, 1.8 D |
| **His answers** | direct 1.0, partial 0.6, deflected 0.2, "don't recall" 0.2, declined 0, averaged with hard questions weighted more: 85%+ A, 78% B+, 70% B, 62% B−, 55% C+, 48% C, 40% C−, 30% D. Turns where he was cut off or given nothing to answer are left out |
| **The interaction** | what it produced: sqrt(insight ÷ 5 × answer score) per turn, averaged, with speeches and cut-offs counting as zero; same letter scale |

The thresholds are judgment calls made in `pipeline/08_metrics_sentiment.py`
(`ANSWER_SCORE`, `five()`, `share()`); change them there and re-run steps 08 and 09. They are
shown in the Interactions tab, on each Q&A card and on the mobile report card.

## Downloading the data

Every page has a **Download dataset** button in the header. It offers:

- **This page**: the rows behind what is on screen, with the filters that are set, as CSV or
  JSON (for example the 39 sworn denials, or one senator's exchanges). These are cut from the
  same tables as the full dataset, so the columns and labels are identical. A view registers
  what it shows with `pageSet(...)` in `app/app.js`.
- **Everything**: `app/data/dataset/huang-record-dataset.zip` (about 4 MB), the five video transcripts on their own (`huang-record-transcripts.zip`), or any single file.

What step 11 writes to `app/data/dataset/`:

| File | What it is |
|---|---|
| `README.md` | dataset card: contents, how the labels were made, caveats, sources and rights |
| `labels.csv` | the codebook: every label value, its definition and how often it occurs |
| `data_dictionary.csv`, `datapackage.json` | every column of every table: type and meaning |
| `statements.csv` | 704 statements: quote, timecode, link, kind, topic, certainty, score, grade, sworn ledger |
| `statement_pairs.csv` | 788 reviewed pairs with relation label, severity, reasoning and machine scores |
| `statement_relations.csv`, `conflicts.csv` | the relations the scores are computed from; the 90 conflicts |
| `questions_answers.csv`, `question_pairs.csv`, `question_groups.csv`, `questioners.csv` | every exchange with tone, difficulty, quality, responsiveness and grades; repeated questions; per-questioner grades |
| `appearances.csv`, `topics.csv`, `topic_positions.csv`, `threads.csv`, `profile_findings.csv` | the five sources, positions over time, recurring threads, the profile |
| `transcripts/<date>_<key>.txt` | each video's full transcript as a readable document: timecode, speaker, words |
| `transcript_paragraphs.csv`, `speakers.csv`, `word_timings.csv` | the same transcripts as tables, and word timings |
| `machine_pairs.csv` | all 6,977 machine-scored pairs, before review |
| `json/`, `huang_record.json`, `profile.json`, `benchmark.json`, `method.json` | the same tables as JSON, and the nested originals |

Audio is not exported; every row links to the second on YouTube.
