# Counterweights: outside sources as a second set of grades (development branch only)

> **Historical document.** This is the plan as approved on 5 December 2026, before any work started. What was built
> differs in places (counterweights are always on, with no header button; topics are weighted by importance), and it was
> released as 1.1 the same day. For what exists now, read [counterweights.md](counterweights.md).

**Status (2026-12-05): planned, not started.** Nothing in the project has been changed: no branch
created, no file written, no video downloaded. To pick this up: read "Decisions already taken", then
follow "Order of work". Appendices A-D hold the detail worked out during planning, so it does not have
to be rediscovered.

Started from `main` at `891b13c`.

## Context

Every grade on HuangJury today uses one kind of evidence: Jensen Huang's own words. A sworn statement
is graded against Huang's other statements, so a claim nobody outside believes can still grade B
("nothing found against it"). In the current data, "does not recall filling out his security-clearance
form" is B 83 and "never provided sensitive information to Alice Huang" is B 72.

The owner supplied 15 outside videos (6.6 hours; 9 predate the hearing, 6 are from hearing day or the
day after) as a bank of counter-opinion: CNBC, Bloomberg, the New York Times, The Atlantic, independent
commentators, explainer channels. They must not be poured into the existing corpus as if they were
Huang's words. They become a separate layer, **counterweights**, that can move every grade, behind a
toggle: **grades as is** / **grades with counterweights**. Questions are rated against the counterpoints
too, and clips that cut against Huang's account get red play buttons the way hearing clips get blue.

The owner's words: the videos "are not to be just added into the existing algorithms the same as
Jensen's words but need to be taken into consideration because although Jensen said some things that
may line up with what he said in the past, some of his claims were ridiculous, especially about what he
did with a security clearance and his relationship with Alice and in company affairs." Also: "just like
there is blue behind the video buttons right now you can use red consistently for videos with
adversarial points. also would like you to rate questions (adversarial or not) against the counter
points."

## Decisions already taken with the owner

- **Strength:** "Measured" is what the toggle shows. "Hard-line" and "Facts only" are computed alongside for comparison.
- **Commits:** allowed on a new branch, `feature/counterweights` ("you can commit and put on the branch. just never merge with main"). Not pushed unless the owner says so (the GitHub repo is public).
- **No deploy.** `publish_site.sh` is never run in this work. "This is a development task and we want to make sure production is not bothered. We will run locally."
- **Live bug found while planning** (small phones held sideways, about 667 px wide: the one-line grade strip on the Hearing page overlaps "Overall", and the card header wraps one word per line): the owner chose to leave production alone. It is fixed on the branch only.

## Guard rails (first, before any other work)

1. `git switch -c feature/counterweights` from `main`.
2. Production data is never rewritten: `app/data/data.json`, `data/analysis/*`, `data/videos/*`, the search-engine pages. Steps 05-13 are not re-run. All new data goes under `data/counter/`; the app reads one new overlay file, `app/data/counter.json`, tracked on the branch only (so it leaves the working tree when `main` is checked out).
3. `.gitignore` block for `data/counter/**` with an allowlist (Appendix C.6). Audio, transcripts, units, other people's voiceprints, raw extraction and queues are never committable. The same lines go into `.git/info/exclude` so they also hold on `main`.
4. On the branch, `publish_site.sh` refuses to run unless the current branch is `main`, and its sync gains `--exclude "data/counter*.json"`.
5. `pipeline/counter_validate.py --snapshot` records hashes of the production data before work starts; the final gate checks they are unchanged.
6. No API calls (no keys exist on this machine). Reading is done by helper agents following prompt files, and every output is checked by a script, as in the existing pipeline.

## What "with counterweights" means (Measured)

- Evidence is a **counterpoint**: one assertion by a named speaker in an outside video, quoted from the audio and timed. Its class comes from what the speaker bases it on:
  - **Reporting and records** (cites a record, own newsroom reporting, relayed named reporting)
  - **Analysis** (expert reasoning, inference from public facts)
  - **Opinion** (assertion or ridicule with no stated basis)
  - Rhetoric, prediction and speculation never count.
- A reviewer links each counterpoint to the statements it bears on: `contradicts`, `undermines`, `disputes`, `supports`, `context`, `echo`, `unrelated`, with directness and a written reason. Model scores only order the review queue.
- **Independence:** sources that retell the same original report count once (an origin registry). Two videos from one channel are one voice.
- **Rules of the Measured strength:**
  - one independent source costs at most one letter; two independent reports or records can cost two (B to D);
  - outside evidence alone cannot produce an F; an F still needs Huang's own record to conflict;
  - opinion alone never changes a letter, however many voices; it is shown and counted;
  - repetition by Huang stops lifting a statement that outside reporting contests (the self-corroboration credit is discounted);
  - outside support raises a grade on the same scale; Huang's own side (Huang, NVIDIA, lawyers) cannot count as outside support;
  - a "don't recall" can be undermined but not contradicted; positions and predictions cannot be contradicted by reporting unless they rest on a factual premise;
  - no link, no change: absence of outside coverage never lowers a grade.
- Replays of the hearing or of Huang's earlier appearances inside an outside video are detected and never count (an echo is not new evidence).

## Pipeline: new files (existing scripts are imported, not edited)

| Step | File | What it does | Reuses |
|---|---|---|---|
| | `pipeline/counter_common.py` | `COUNTER` registry (15 rows), paths under `data/counter/`, a write guard that refuses any path outside `data/counter/` and the overlay | `common.py` constants; `importlib.import_module("05_speakers")` etc. |
| 20 | `20_counter_fetch.py` | Audio and a seven-field `meta.public.json` (the full yt-dlp dump, which embeds a network address, is never written); 16 kHz mono WAV | yt-dlp/ffmpeg options from `01_download_audio.sh` |
| 21 | `21_counter_transcribe.py` | Whisper large-v3-turbo, word timestamps; language probe; low-confidence spans flagged | `03_transcribe_whisper.MODEL` and decode settings |
| 22 | `22_counter_units.py` | Sentence units; replay detection by text alignment against the five corpus transcripts (hard gate); Huang-voice probability as a hint; writes `units.review.txt` | `04.flat_words`, `04.build_units`; `05.detect_by_enrolment`, `05.viterbi`; `06.norm_tokens`, `06.Index._align` |
| read 1 | `prompts/counter_extract.md` (15 agents, one per video; pilot on 3 first) | Source card and counterpoints | pattern of `prompts/extract_statements.md` |
| 23 | `23_counter_verify.py` | Aligns every quote (>= 80), replaces it with the transcript's words, times it; drops replays, Huang's voice, low confidence; stable ids `<key>-pNNN` | `06` alignment |
| read 2 | `prompts/counter_origins.md` (1 agent) | Origin registry | |
| 24 | `24_counter_link.py` | Candidate links; NLI only orders; queue parts keyed by stable ids | model calls as in `07_semantic_compare.py`; BM25 as in `app_server.Corpus` |
| read 3 | `prompts/counter_adjudicate.md` (about 15 agents) | Statement links, question links, Judge links; second review of every reporting-class link | pattern of `prompts/adjudicate.md` |
| 25 | `25_counter_collect.py` | Folds answers into `data/counter/analysis/links.json` by stable key | pattern of `07b_collect_verdicts.py` |
| 26 | `26_counter_score.py` + `counter_scoring.py` | Scores under all three strengths, report, overlay | `09.weight`, `CONFLICT_BASE`, `SEV_FACTOR`, `SUPPORT_KINDS`; `08.grade_block`, `five`, `share`, `ANSWER_SCORE`; `app_server.rule_verdict` (regression only) |
| | `counter_selftest.py`, `counter_validate.py` | Synthetic fixtures; final gate | |

## Scoring in brief (full constants in Appendix C.3)

- **Statements:** `score = 72 + self-corroboration x (1 - 0.75 c) - self-conflict - outside penalty + outside bonus`, same letter cut-offs (86/66/48/30). Each statement also gets an outside standing and a `fragile` flag.
- **Questions (hearing):** a label against the bank (puts a counterpoint to Huang / a point in Huang's favour / neither); a premise check that moves the insight score (`+0.5 x backed - 1.0 x undercut`); tags that are counted but not scored (grounded / off base / unchecked; drew a contested answer; pressed or passed); and a list of **unasked** counterpoints.
- **Answers:** `a_score x (1 - 0.5 x c)`. Exchange, per-senator and per-appearance grades recomputed with the existing `grade_block`.
- **Report card:** tiles 1-3 recomputed; a sixth tile "Against the outside record" counts toward Overall when on.
- **Judge:** saved verdicts never change; each ruling gains an outside-record status per element and one templated line.
- **Regression gate:** with zero links the overlay reproduces every stored grade and aggregate exactly.

## App in brief (full edit list in Appendix D)

- Overlay loaded in `boot()` beside `data.json`; a missing, stale or broken file hides the feature completely.
- Toggle `#cw` in the header; `localStorage` key `cw-v1`; default off.
- Swap values in place from snapshots (`cwApply()`), reset caches, redraw without touching the player.
- Outside sources live in `S.CV`, never in `S.d.videos`; `vidOf(key)` replaces five direct `S.V[...]` lookups.
- Red (`--adv`), green (`--sup`) and grey (`--ctx`) follow the point's stance toward Huang's account, everywhere.
- When on: counter grades with "was B" badges, "What outside voices say" on statement pages, question ratings, an "Outside record" lens and progress bar, a sixth tile, a Judge panel, a new Analyze tab **Counterpoints**, Method wording.

## Order of work

1. Guard rails; `counter_selftest.py` and the regression gate first (they need no videos).
2. Steps 20-22 for all 15 videos (about 45 minutes of local compute, in the background).
3. App plumbing against a fixture overlay while that runs: `vidOf`, toggle, `cwApply`, header fit, toggle-off equivalence tests.
4. Extraction pilot on three videos (one reporting, one commentary with hearing clips, one explainer); adjust the prompt; then all 15; step 23.
5. Origin registry; step 24 (statement stage); review waves; focus sweeps; step 25; then step 24 for the question and Judge stages (they use the reviewed statement links); review; second review of reporting-class links; step 25.
6. Step 26 with all three strengths (`--dry` first). **Checkpoint: show the owner the comparison and the 30 biggest movers before the toggle's numbers are treated as settled.**
7. App features that need real data; `counter_validate.py`; commits on the branch along the way.

## Verification

- **Pipeline:** each script asserts its own outputs (Appendix C.7); `counter_selftest.py`; the zero-link regression; `counter_validate.py`.
- **App, with puppeteer** (Appendix D.9): toggle off equals production on every route at three screen sizes; off-on-off leaves `JSON.stringify(S.d)` unchanged; toggling while playing makes no player calls; header on one row at 320-1920 px; the three Hearing layouts measured on and off; a red clip plays in the popup and returns to the hearing; missing, corrupt and stale overlay cases; light and dark.
- **By hand:** `./run_app.sh`, open http://localhost:8777, flip the toggle on the Hearing page, a statement page, Analyze > Counterpoints and the Judge.

## Cost and time

About 34 helper agents for the reading; roughly $150-200 at API list prices, plus the main session. No API key is used. Local compute: Whisper about 27 minutes, voiceprints about 9, everything else under 5; about 1.2 GB of disk (47 GB free). About half a working day end to end.

## Choices made here that are easy to change afterwards

- Sources are weighted by format, not by a ranking of outlets.
- Passing on a contested answer is tagged and counted per senator but does not lower the question's grade.
- The sixth report-card tile counts toward Overall (the bank was hand-picked as counter-opinion, and the Method page will say so). One design review advised showing counts only, with no letter.
- Standalone allegations about other named people are not graded and not shown; only points linked to Huang's statements, questions or the ten claims appear.
- Strength, caps and guards are constants: re-scoring takes seconds and needs no new review.

---

# Appendix A: the 15 sources

Use bare YouTube ids. The links the owner pasted carried `si=` share-tracking parameters; never store or send those.

| Key | YouTube id | Length | Date | Channel | Title | Provisional format |
|---|---|---|---|---|---|---|
| `miller` | `3yIEoyP9pu4` | 32:03 | 2026-12-04 | Rod Miller | Trump, Nvidia, and the China Connection | commentary |
| `cnbc` | `Yx2lgDruVaI` | 19:37 | 2026-11-13 | CNBC | Nvidia In Crisis: The Rise Of Jensen Huang's Empire At The Center Of The AI Boom | documentary |
| `defrancohearing` | `6SzPVpLXdIs` | 32:43 | 2026-12-03 | Philip DeFranco | The Jensen Huang Nvidia Hearing Was Crazy | commentary |
| `defrancomeltdown` | `vDxM1ElUFGQ` | 33:03 | 2026-11-12 | Philip DeFranco | The Jensen Huang Nvidia Meltdown is Worse Than You Think | commentary |
| `bloomberg` | `5DYD8a6sG-Q` | 50:55 | 2026-12-04 | Bloomberg Television | Nvidia's Board To Probe Jensen Huang, Delays 10-Q Filing | news_broadcast |
| `nyt` | `Ub7dHQ8aCPM` | 24:38 | 2026-12-03 | New York Times Podcasts | The Woman at the Center of the Nvidia Spy Saga | news_report |
| `regan` | `SJrRLKUPPqE` | 8:46 | 2026-12-04 | Trish Regan | Marco Rubio Warned Trump TWICE About Alice Wong... Then It LEAKED...2028 Power Play?! | commentary |
| `cashco` | `yiG8xkDF250` | 10:01 | 2026-11-09 | Cash and Companies | MegaSpeed and Nvidia Explained: The Black Market for Nvidia Chips | explainer |
| `atlas` | `ZBoaTe9NNuY` | 10:39 | 2026-11-16 | Atlas Napkin | MEGASPEED: Nvidia's $4.8 Billion Customer Has 2 Employees | explainer |
| `asianbossai` | `MIudp4xv7Io` | 42:38 | 2026-04-14 | Asian Boss | Why Chinese AI Is Suddenly So Good (ft. DeepSeek, SeeDance 2.0) | explainer |
| `asianbosshuawei` | `Jbq4wrZn-DI` | 48:45 | 2026-09-01 | Asian Boss | How Huawei Became China's Nvidia | explainer |
| `impulse` | `pQLW_LcAjmg` | 16:58 | 2026-09-23 | global impulse | Jensen Huang Just Explained Why China Will WIN the AI Race! | commentary |
| `tomorrow` | `AxsgfTeylQg` | 23:27 | 2026-09-24 | Tomorrow Engineered | How Huawei Quietly Became China's Nvidia | explainer |
| `voidzilla` | `_6UIbNGhGAU` | 15:22 | 2026-11-09 | voidzilla | nvidia ceo destroyed by chinese model | commentary |
| `atlantic` | `LARDNhKdQ14` | 28:48 | 2026-12-04 | The Atlantic | The Humiliation of Jensen Huang | to confirm from the video |

- Formats are provisional until each source card confirms them; on disagreement, stop and decide, do not override silently.
- Registry rules: keys match `^[a-z0-9]+$`, never contain "senate", never collide with corpus keys (`jre`, `gtc`, `lex`, `dwarkesh`, `senate`) or Judge ids (`c01`-`c10`). Never parse folder names: one id starts with an underscore and two contain hyphens.
- One title says "Alice Wong"; the hearing record and CNBC say "Alice Huang". Do not "correct" names in outside transcripts.

# Appendix B: facts verified during planning

**Machine and repository**
- No `SUPADATA_API_KEY` or `ANTHROPIC_API_KEY` in the environment and no key files on disk. 48 GB free.
- All five corpus recordings have `words.json`, `transcript.json`, `units.json` and `voice_embeddings.npy` locally; only the hearing's text files are tracked in git.
- `yt-dlp` prints a Python 3.10 deprecation line on stderr; send stderr to a log.
- The earlier puppeteer tests lived in a session scratch folder that will not exist in a new session. Tests need `puppeteer-core` installed afresh in a scratch folder; Chrome is at `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`.
- `profile_validate_profile.py` already fails here (`FileNotFoundError` on `app/data/transcripts/jre.json`); it cannot be used as a guard.

**Grading code (`pipeline/`)**
- `09_score_and_build.py`, inline in `main()` (lines about 252-266): `score = 72 + 26*(1-exp(-sup/0.9)) - 55*(1-exp(-con))`, rounded and clamped 0-100; letters A >= 86, B >= 66, C >= 48, D >= 30, else F. `sup += w_j * (0.5 if same appearance) * (0.6 if refinement)`; `con += CONFLICT_BASE[kind] * SEV_FACTOR[sev] * 2*w_j/(w_i+w_j)`. `CONFLICT_BASE = {contradiction 1.0, reversal 0.8, shift 0.5, tension 0.35}`, `SEV_FACTOR = {1: 0.6, 2: 0.85, 3: 1.1}`, `SUPPORT_KINDS = {consistent, support, refinement}`, `HALF_LIFE = 270`. Appearance weight from `weight(key)` (lines 140-144).
- Sworn ledger (lines 283-300), first match wins: `contradicts_prior`, `conflict_within`, `shifted_prior`, `tension_within`, `matches_prior`, `no_prior`. Current counts 0 / 2 / 19 / 47 / 19 / 124.
- `08_metrics_sentiment.py`: `ANSWER_SCORE = {direct 1.0, partial 0.6, deflect 0.2, no_recall 0.2, refusal 0.0}` (cut_off/none: no score); `five()` and `share()` letter scales; `grade_exchange` (insight = 0.65*q_quality + 0.35*q_challenge; x_score = sqrt(insight/5 * a_score)); `grade_block` (questions, answers, interaction, counts). All top-level and importable.
- Every numbered script 02-12 has an `if __name__ == "__main__"` guard and imports with `importlib.import_module("05_speakers")` without side effects. Never import `13_seo_pages.py`, `profile_build_profile.py`, `profile_validate_profile.py` or `senate_speaker_review_build.py` (no guard; two of them write files at import).
- `07_semantic_compare.py` embeds the statement's `claim` only and the exchange's `question` restatement, with `BAAI/bge-base-en-v1.5`, normalised, no query prefix. Re-encoding stored rows on this machine reproduces them exactly. A prefixed claim has cosine 0.944 to its own stored vector, so do not use the prefix.
- A similarity threshold alone is useless here: a hearing claim has on average 214 of 704 claims above 0.58. In the 760 reviewed pairs the share judged related was 3% at 0.65-0.70, 16% at 0.70-0.75, 36% at 0.75-0.80, 65% at 0.80-0.85. A statement's own question ranks in the dense top 5 of 287 only 56% of the time.
- Recomputing scores with the rounded `rel[].w` reproduces 692 of 704; with exact weights from `09.weight(key)[2]` all 704. Read `rel` from `app/data/data.json`.
- Ported report card today: B+, B−, C+, B−, B; overall B− (GPA 2.80). Letters use U+2212 ("B−"), not an ASCII hyphen.
- Hearing grades today: A 38, B 145, C 25, D 2, F 1. Focus areas by keyword: security clearance/briefings 9 statements (A 1, B 7, D 1); Alice Huang/relationship 39 (A 4, B 31, C 3, D 1); board/company affairs/disclosure 28 (A 3, B 21, C 3, D 1); Megaspeed/diversion 54 (A 17, B 29, C 7, F 1).

**Statement-to-exchange map** (port of `app/mobile.js` `mData()`): answer window `a_start-2 <= s.start <= a_end+2`, else the latest question within 150 s before. Hearing: 191 of 211 statements map (168 by window, 23 by fallback); 20 unmapped (19 from the opening statement plus `senate-s037`); 173 of 287 exchanges hold a statement; 10 statements fall in more than one window (take the earliest, as the app does). Only 171 of the 245 answerable hearing exchanges contain a statement.

**Voice and replays**
- Rebuilding the hearing cohort in memory from tracked files (`05_speakers.py` lines 236-251, without the two `np.save` calls) gives 2,328 units, 57 seed units, 19 clusters, 5 of them Huang's, cohort (14, 256); the centring mean and enrolment vector equal the saved `.npy` files exactly.
- "Huang is nearest of 15 hearing voices" on Huang's own sentences: hearing 0.98, GTC 0.87, Rogan 0.69, Dwarkesh 0.68, Fridman 0.58; on other speakers: Rogan 0.21, GTC narration 0.09, others about 0. So voice cannot gate.
- Text alignment of the same audio transcribed twice: `partial_ratio >= 80` for 94% of 18-token windows; against a different recording of the same speaker 0 of 800 (maximum 76). 800 whole-transcript alignments take 0.7 s. So text gates.

**App**
- `boot()` (`app.js` about 1269-1286) fetches `data/data.json` with no version stamp and fills `S.V`, `S.ST`, `S.QA`, `S.T`. The `?v=` stamps in `index.html` (lines 35, 77, 78) are bumped by hand.
- Precomputed values the app reads as stored, not derived: `v.grades`, `v.metrics.grades`, `v.metrics.by_questioner[*].grades`, `meta.ledger[].n`. `gtc` has no `metrics.grades`. `x_score` is not read anywhere in the app.
- Two YouTube players: `Player` (`#yt`) and the Hearing view's `Popup` (`#yt2`). Both look a clip's video up in `S.V` and throw on an unknown key.
- Many Analyze pages iterate `S.d.videos` (overview table, candles, trend chart, method table, podcast lens colours); adding videos there would change them.
- Header: `styles.css:425` (`.mode b { font: 700 14.5px }`) overrides the 13px and 12px set at lines 1130 and 1133, so the narrow font rules are inert. Free space today is 13px at 320 and 21px at 360.
- Phone-on-its-side grade strip is over capacity in production: at 850x400 five sub-grades need 136px and have about 117px; at 667x375 they overlap "Overall".
- `publish_site.sh` runs `aws s3 sync app/ ... --delete`, which uploads whatever is in `app/`, tracked or not.
- Existing red tokens: `--neg #b3261e`, `--gF #b3261e`, `--rep #d92d2d` (Republican senators on the timeline). `.play` buttons are blue through `--accent #1c3f94`; the play glyph is hard-coded white (`styles.css:237`).

# Appendix C: back-end design

## C.1 Reuse and traps

| Need | Import unchanged | Copy or rewrite |
|---|---|---|
| Transcribe | `m03.MODEL` | Body of `transcribe()` (bound to `resolve`/`vdir`) |
| Units | `m04.flat_words`, `m04.build_units`, `m04.EMB_MODEL`, `m04.SR` | Embedding loop (inline in `main()`) |
| Voice | `m05.norm`, `m05.cluster`, `m05.detect_by_enrolment`, `m05.viterbi`, `SEED_START`, `SEED_END`, `JENSEN_CLUSTER_SIM` | Lines 236-251 of `main()`, without the `np.save` calls |
| Alignment | `m06.norm_tokens`, `m06.Index._align` (by subclassing), `MIN_SCORE`, `PAD_BEFORE`, `PAD_AFTER`; `m06.Index(key)` as is for the five corpus recordings | `locate()` (uses paragraph ids and the broad `fix_names`) |
| Embeddings, NLI | Nothing from 07 (all inline) | The two model lines and the `encode`/`predict` calls |
| Collect | Nothing | Rewrite 07b keyed by stable ids |
| Base score | `m09.weight`, `HALF_LIFE`, `CONFLICT_BASE`, `SEV_FACTOR`, `SUPPORT_KINDS` | The 12-line scoring loop and the ledger rule |
| Interaction grades | `m08.grade_block`, `five`, `share`, `ANSWER_SCORE` | A counterweighted `grade_exchange` (5 lines) |
| Judge | `app_server.rule_verdict` (import does not load `anthropic`) | Nothing else; never call `judge()` or `ask()` |

```python
# pipeline/counter_common.py
import importlib, os, sys, pathlib
os.environ.setdefault("HF_HUB_OFFLINE", "1")      # models are already cached; no network outside step 20
PIPE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(PIPE))
import common
from common import ROOT, DATA, VIDEOS_DIR, ANALYSIS, MODELS, ANCHOR, BY_KEY, VIDEOS, fmt_ts
mod = importlib.import_module                      # m05 = mod("05_speakers"), etc.
```

Traps:
- Do not call `common.vdir`, `load` or `save` for counter work: `vdir` creates folders under `data/videos`. All writes go through one guard that raises unless the path is under `data/counter/` or is `app/data/counter.json`.
- `common.fix_names` rewrites any "Mr. Wang/Wong/Hong/Wall" to "Mr. Huang". Use a narrow `fix_names_counter` (only "Jensen Wong/Hwang/Wang").
- Step 03 forces `language="en"`; non-English interview audio (likely in the two Asian Boss videos) would come out as invented English. Probe the language every five minutes and skip non-English spans.
- The Whisper prompt only conditions the first 30 seconds (mlx-whisper 0.4.3 with `condition_on_previous_text=False`), so keep the same decode settings.
- Reject quote spans whose mean word probability is below 0.75 (the corpus's 1st percentile for 15-word spans is 0.82-0.88).
- `detect_by_enrolment` assumes Huang holds much of the floor. Feed it replay-derived labels through `hint_labels`, use `switch_cost=0.4`, reduce `k` when there are few anchors. A span with mean `p_huang >= 0.8` that the reader attributes to someone else is held for a check, not dropped.
- Replay gate: reject a point when at least half its span aligns at 80 or more to any corpus transcript. Step 22 records which corpus transcripts it used and fails if one is missing.
- Never put outside videos under `data/videos`, and never write the full yt-dlp dump: run `yt-dlp --skip-download -J -- <url>` in a subprocess, keep seven fields in memory, assert the result contains no `ip=` or `googlevideo`. Logs go to `data/logs/` (already ignored).

## C.2 Reading passes

**Extraction (`counter_extract.md`), one agent per video.** Given `units.review.txt` (unit index, time, text, replay and voice hints) and the registry row. Writes:
- `source.json`: `format`, `speakers[{label, name?, role, id_basis}]`, `relies_on[]`, `segments[{u0,u1,kind}]`, `mentions_hearing`, `huang_clips[]`.
- `extract.points.N.json`: about one point per minute of relevant talk, at most 40 per video. The one-sentence `point` is written like a corpus `claim` (full names, self-contained, no "X reports that" lead-in) because that sentence is what gets embedded.
- The reader records what is asserted and on what basis; it does not judge who is right.

**Origins (`counter_origins.md`), one agent.** Builds `data/counter/analysis/origins.json`: each original report or record, and which points trace to it. Own-voice analysis and opinion group by channel (two DeFranco and two Asian Boss videos are one voice each). Unattributed assertions inherit their cluster's origin or fall to opinion.

**Linking review (`counter_adjudicate.md`).** The reviewer judges the logical relation between a point and a statement, not the truth of either; uses `disputes` for disbelief without facts or reasoning; marks `echo` when the point only repeats the hearing (impossible when the source predates the hearing); may downgrade a point's basis but never upgrade it; when unsure, takes the weaker label. Every reporting-class link goes to a second reviewer briefed to find the non-conflicting reading; the weaker label wins.

Candidates for the queue are a union: dense top 3 per point over all 704 statements plus top 2 among hearing statements; BM25 top 2 (names and numbers); clip adjacency (a point that follows a replayed clip is a candidate for that clip's statement or question); a complete sweep of the three focus areas (71 hearing statements by keyword), written as leads files. Cap wave 1 at about 900 by priority; after 300 reviews print yield by similarity bucket and source and cut where yield falls below 10%.

## C.3 Scoring constants (`pipeline/counter_scoring.py`, pure functions)

```python
REL_W    = {"contradicts": 1.0, "undermines": 0.6, "disputes": 0.35, "supports": 1.0}
DIRECT_W = {3: 1.0, 2: 0.8, 1: 0.5}     # contradicts/supports only; contradicts at 1 is stored as undermines
BASIS    = {"cites_record": ("H", 1.0), "own_reporting": ("H", 0.85), "relayed_reporting": ("H", 0.6),
            "expert_analysis": ("R", 0.8), "inference": ("R", 0.5), "opinion": ("V", 1.0),
            "rhetorical": ("N", 0), "prediction": ("N", 0), "speculation": ("N", 0)}
FORMAT_W = {"news_report": 1.0, "news_broadcast": 1.0, "documentary": 0.9, "explainer": 0.7, "commentary": 0.6}
MODE_W   = {"asserts": 1.0, "reports": 1.0, "alleges": 0.8}          # speculates, asks: class N
# demotions: own_reporting from a non-reporting format -> R; relayed without a registered origin -> V;
#            "disputes" never enters H; soft or uncheckable statement: H -> R unless fact_premise
K, PEN, V_SAT, PEN_CAP = 0.8, {"H": 32, "R": 14, "V": 4}, 1.5, 40
BON, BON_CAP, SELF_DISCOUNT = {"H": 16, "R": 6}, 18, 0.75

w    = REL_W * DIRECT_W * basis_w * FORMAT_W * MODE_W        # per link; mass = sum over origin groups of max(w)
c    = 1 - exp(-(H + 0.5 * R) / K)
pen  = min(PEN_CAP, 32*(1-exp(-H/K)) + 14*(1-exp(-R/K)) + 4*(1-exp(-V/V_SAT)))
bon  = min(BON_CAP, 16*(1-exp(-Hs/K)) + 6*(1-exp(-Rs/K)))
raw  = 72 + 26*(1-exp(-sup/0.9))*(1 - SELF_DISCOUNT*c) - 55*(1-exp(-con)) - pen + bon
```

Guards (Measured):
- **G1.** With only opinion-class evidence, the letter must equal the as-is letter.
- **G2.** With fewer than two independent substantive origins against, the score may not fall below the floor of the letter one step under `72 - 55*(1-exp(-con))`.
- Outside-only floor of 30.

Eligibility and fairness:
- A `non_answer` cannot be contradicted, only undermined. Positions, values, predictions and `checkable: false` statements cannot take the reporting class unless the reviewer marks a factual premise.
- Huang-side sources (Huang, NVIDIA, lawyers, spokespeople) can conflict but never support. Senators speaking outside the room count as opinion.
- Echoes come in three kinds, all weight zero: replayed audio, paraphrase of Huang, repetition of a senator's premise. For post-hearing points, flag similarity of 0.80 or more to a hearing question.
- `when` (before/after the hearing) is computed per link from dates; no recency decay.

Presets: `measured` as above. `hard_line`: `PEN = {H: 44, R: 24, V: 10}`, cap 55, opinion may cost at most one letter, G2 and the outside-only floor off. `facts_only`: analysis and opinion contribute nothing to penalty or bonus.

Worked values, also the mutation-test fixtures on `senate-s014` (72) and `senate-s098` (83):

| Case | Measured result |
|---|---|
| One reported contradiction on a B 72 | 49 to 51 C |
| One report undermining the "don't recall the form" answer (83) | 64 C |
| Two independent reporting origins | 43 D |
| Everything saturated, outside evidence only | 32 D |
| Opinion from several channels | 68 B (unchanged letter) |
| One expert analysis undermining | 66 B |
| One reporting support / two | 82 B / 86 A |
| A 89 by self-repetition, one reported contradiction | 57 C |
| C 58 (one self-tension) plus two reporting origins | 29 F |

Calibration: one outside reporting link costs about what one reviewed self-tension of severity 2 costs (14 points); a direct record-citing contradiction costs 23, less than a self-contradiction (31.5).

Outside standing per statement, first match wins: `mixed`, `reporting_contradicts`, `reporting_undermines`, `analysis_disputes`, `reporting_backs`, `analysis_backs`, `commentary_only`, `echo_only`, `none`.

**Questions.** Review output per (point, exchange): `q_relation` (`backs_premise`, `undercuts_premise`, `same_issue`, `unrelated`), `premise` (25 words or fewer), `a_relation` (the point against the answer).
- `p_adj = +0.5*B - 1.0*U`; `B` and `U` are origin-grouped saturations `1 - exp(-mass/0.8)`, reporting class at full weight, analysis at half, opinion at zero.
- Backing counts sources published before the hearing, plus later `cites_record` or `own_reporting` points that are not echoes. Undercutting counts independent sources from any date. Huang-side sources and the questioner's own later remarks never count.
- `insight_cw = clamp(0.65*q_quality + 0.35*q_challenge + p_adj, 1, 5)`; `q_grade = five(insight_cw)`.
- Label against the bank from the reviewed links: puts a counterpoint to Huang / a point in Huang's favour / neither.
- Tags and counts, not scored: `grounded`, `off_base`, `unchecked`; `elicited_contested`; `pressed` or `passed` (decided on the senator's following turns in the same run, 24 runs with a median of 14 turns, pre-hearing evidence only); `softball_on_contested`; materiality (independent origins raising the issue, before and after).
- "Unasked": adverse points of importance 4 or more with no linked question.

**Answers.** `a_score_cw = a_score * (1 - 0.5 * c_ans)`, where `c_ans` is the maximum `c` over the answer's statements and the direct answer links (never the sum). Nulls stay null. `x_score_cw = sqrt(insight_cw/5 * a_score_cw)`. Aggregates through the imported `grade_block`. Question links cover the hearing's 287 exchanges; the answer discount applies to all four appearances with exchanges.

**Report card.** The pipeline supplies the sixth tile's grade and rule text: of sworn statements that reporting or analysis addresses, the share that stands, on the existing share scale, with the counts in its line.

**Judge.** Link points to the 33 elements of the ten rulings. Candidates: points already linked to an element's evidence statements, plus dense top 4 on "restated claim. element". Element status: `backed`, `disputed`, `mixed`, `voiced`, `silent`, with class "reported" or "argued". For `state_of_mind` elements only `cites_record` counts as reporting; for `position` elements the label reads "outside sources agree or disagree with the position". Claim status: `backs` only if every element is backed; `disputes` if any element is disputed by reporting; `mixed`, `partial` or `silent` otherwise; claims with a state-of-mind element (c02, c03, c07) reach at most `partial`.

| Saved verdict | Outside backs | Outside disputes | Mixed | Silent |
|---|---|---|---|---|
| sustained | Affirmed by Huang; outside reporting agrees | Affirmed by Huang; disputed outside. Rests on Huang's account | Affirmed by Huang; outside sources split | unchanged |
| contradicted | Huang says the opposite; outside reporting asserts it | Rejected by Huang and by outside sources | Huang says the opposite; outside sources split | unchanged |
| conflicted | Huang's record is split; outside reporting sides with the claim | Huang's record is split; outside reporting sides against it | Split on both sides | unchanged |
| not_established | Huang's words do not settle it; reported outside, not established | Huang's words do not settle it; disputed outside | Not settled; outside sources split | unchanged |

Generated lines never use "proved", "false", "lied" or "guilty". The focus-area digests are generated by script from the scored output, not written by a model.

## C.4 Report printed by `26_counter_score.py`

- Regression block; hard fail on any mismatch.
- Coverage by video, basis, stance, origin and topic.
- Letter transition matrix (hearing and all 704) and the top 30 movers with quotes and timestamps for a human read.
- Ablations as letter changes against the full model: no discount; reporting class only; no opinion class; no bonus; no penalty; format weights all 1; no origin grouping; pre-hearing sources only; post-hearing only; no eligibility rules; G2 off.
- Sensitivity: leave one video out; leave one origin out; each cap and scale at plus or minus 25%; 200 seeded draws moving each label one notch with probability 0.15. Statements whose letter holds in under 80% of draws get `fragile: true`.
- The report card under variants: statements only; plus answers; plus premises; all. And all three strengths side by side.

## C.5 Schemas

**Per-video folder** `data/counter/videos/<date>_<key>_<id>/`:

| File | Content | Committable |
|---|---|---|
| `audio.*`, `transcript.whisper.json`, `words.json`, `units.json`, `units.review.txt`, `voice_embeddings.npy`, `voice.json`, `replay.json`, `extract.*.json`, `points.full.json` | Raw and full-text material; third-party voiceprints | No |
| `meta.public.json` | `id, title, channel, uploader, duration, upload_date, webpage_url` | Yes |
| `source.json` | Source card | Yes |
| `points.json` | Verified points, quotes capped | Yes |
| `verify_report.json` | Counts and drop reasons | Yes |

**Point** (id `<key>-pNNN` by extraction order, plus a content hash `ph`):

```json
{"pid":"nyt-p012","ph":"9f2c1e","u0":211,"u1":214,"start":512.4,"end":528.9,"match":96.2,
 "speaker":"reporter","party":"independent|subject_side|questioner_side|government|other_interested",
 "point":"one self-contained sentence","quote":"10-40 verbatim words",
 "basis":"cites_record|own_reporting|relayed_reporting|expert_analysis|inference|opinion|rhetorical|prediction|speculation",
 "mode":"asserts|reports|alleges|speculates|asks","origin":"o03","stance":"adverse|favourable|neutral",
 "topic":"slug","importance":4,"time_ref":"March 2025","clip_ref":[198,205],"replay_share":0.0,"p_huang":0.02,"word_p":0.96}
```

**Queue item:**

```json
{"n":17,"key":"nyt-p012|senate-s098","why":["knn","clip"],"similarity":0.71,"nli_contradiction":0.83,
 "point":{"...point fields, source, date, when, 80 words of context"},
 "statement":{"sid":"...","claim":"...","quote":"...","context":"...","type":"non_answer","checkable":true,
              "allowed":["undermines","disputes","supports","context","echo","unrelated"]}}
```

**Review answers** carry the stable `key` and the part's `queue_id`; collection never relies on `n`.
- Statement: `{n, key, relation, directness, fact_premise, echo_of, basis_downgrade, note}`
- Question: `{n, key, q_relation, premise, a_relation, note}`
- Judge: `{n, key: "pid|c04|E2", relation: backs|disputes|context|unrelated, note}`

**Links store** `data/counter/analysis/links.json`: `{statement: [...], question: [...], judge: [...], rejected: [...]}`; each row holds the answer plus `src` (queue, lead, clip), `wave`, `file`, `second{}`, `final`, `auto[]` (logged downgrades). Append-only.

**Overlay** `app/data/counter.json` (only linked or changed items appear; everything else falls back to `data.json`; expect 350-500 KB):

```json
{"meta":{"schema":1,"base":{"data_built":"2026-12-03 19:29","data_sha256":"...","statements":704,"qa":507},
         "regression":"ok","strength":"measured",
         "bank":{"videos":15,"selection":"chosen by the owner as counter-opinion; not a sample of coverage","stance":{},"before":9,"after":6},
         "constants":{},"labels":{}},
 "sources":[{"k":"nyt","id":"Ub7dHQ8aCPM","date":"2026-12-03","channel":"...","title":"...","label":"40 characters or fewer","short":"...","format":"news_report","when":"after","embed":true}],
 "origins":[{"id":"o03","name":"...","type":"news_reporting","party":"independent"}],
 "points":{"nyt-p012":{"v":"nyt","t":[512.4,528.9],"sp":"reporter","pt":"...","q":"30 words or absent","basis":"own_reporting","origin":"o03","stance":"adverse"}},
 "links":{"st":{"senate-s098":[{"p":"nyt-p012","r":"undermines","d":2,"cls":"H","w":0.51,"when":"after","note":"240 chars max"}]},
          "qa":{"senate-q118":[{"p":"...","q":"backs_premise","a":"none","premise":"...","note":"..."}]},
          "judge":{"c04":{"E2":[{"p":"...","r":"backs","cls":"R","note":"..."}]}}},
 "statements":{"senate-s098":{"score":64,"grade":"C","standing":"reporting_undermines",
               "parts":[{"label":"...","delta":-15.1}],"origins":1,"videos":2,"fragile":true,"why":"templated; explains only the counterweight change"}},
 "qa":{"senate-q118":{"insight":4.1,"q_grade":"B+","a_score":0.5,"x_score":0.64,"bank":"puts_counterpoint","premise":"backed","tags":["grounded","pressed"],"mat":[2,3],"adj":[{"label":"...","delta":0.4,"why":"..."}]}},
 "ex":{"senate-s098":"senate-q118"},
 "agg":{"videos":{"senate":{"metrics":{},"by_questioner":{},"outside_ledger":[]}},"report_card":{"as_is":{},"counter":{},"variants":{}},"sixth_tile":{"grade":"...","line":"...","rule":"..."}},
 "judge":{"c04":{"outside":"partial","elements":{"E2":{"his":"not_addressed","outside":"backed","cls":"R"}},"line":"..."}},
 "digest":{"focus":[],"top_contested":[],"unasked":[]},
 "strengths":{"hard_line":{"statements":{},"qa":{},"agg":{}},"facts_only":{"statements":{},"qa":{},"agg":{}}}}
```

Publication rules for the overlay: a point appears only if it has a non-unrelated link; quotes are at most 30 words; per video, published quote words are at most 10% of its spoken words and at most 600 (beyond that the point shows its restatement and timestamp without the quote); `why` and `line` strings are templated, not model-written; text says "Huang", not "he".

## C.6 Ignore rules (tested against 26 sample paths with `git check-ignore`)

```gitignore
# counter bank: local by default; only derived files with short quotes may be committed
data/counter/**
!data/counter/**/
!data/counter/videos/*/meta.public.json
!data/counter/videos/*/source.json
!data/counter/videos/*/points.json
!data/counter/videos/*/verify_report.json
!data/counter/analysis/origins.json
!data/counter/analysis/links.json
!data/counter/analysis/leads.*.json
!data/counter/analysis/reviewed/*.json
!data/counter/analysis/score_report.json
```

The overlay `app/data/counter.json` is tracked on the feature branch (not ignored), so it is removed from the working tree when `main` is checked out. Do not commit `voice_embeddings.npy` for the bank: these are other people's voices.

## C.7 What each script asserts

| Script | Asserts |
|---|---|
| `20_counter_fetch.py` | Registry sanity; id, channel and date match the registry; duration within 2%; WAV is 16 kHz mono; `meta.public.json` has only the allowed keys; no dump or `.info.json` present |
| `21_counter_transcribe.py` | Words per minute between 80 and 260; no repetition loops; language probe recorded; low-confidence spans flagged |
| `22_counter_units.py` | Units equal embedding rows; rebuilt hearing voices equal the saved files; cohort is (14, 256); matcher self-test (hearing units found, cross-recording false matches under 0.5%); corpus transcripts used are listed |
| `23_counter_verify.py` | Field vocabulary; alignment at least 80; quote replaced by transcript words; drop reasons `not_found`, `replay`, `huang_voice`, `low_confidence`, `short`; speaker in roster; verified share at least 70% per video, else re-extract |
| `24_counter_link.py` | Re-encodes 20 stored claims and requires cosine of at least 0.9999; no duplicate keys; reviewed keys not re-queued; refuses to run over uncollected reviews; prints similarity distribution and candidates by source |
| `25_counter_collect.py` | `queue_id` matches; every key answered once; vocabulary; eligibility downgrades logged; echo impossible when the source is earlier; second review merged to the weaker label; point hash matches |
| `26_counter_score.py` | Zero-link regression; G1 and G2; echo, context and unrelated have zero effect; outside-only floor; no `contradicts` on a `non_answer`; Huang-side never supports; deterministic bytes; private-string scan; quote budget |

`counter_validate.py` (final gate): `git status --porcelain` empty for tracked production paths; hash manifest of the ignored production files unchanged since `--snapshot`; `data.json` hash equals `meta.base`; nothing private from `data/counter` tracked; overlay schema and ids valid; every published quote found in that video's words inside its time span, not a replay, within budget; scores recomputed from `links.json` equal the overlay; banned-word scan of generated text; the publish guard and exclude are present in `publish_site.sh`.

`counter_selftest.py` (synthetic fixtures): a link against never raises a score and a support never lowers one; ten relays of one origin equal one; caps and guards hold; the C.3 fixtures reproduce; every cell of the Judge table.

Expected volume: about 60-70 thousand words and 5,000 units; about 300 points extracted (220-380), about 260 verified, 150-190 linked; 700-900 statement links in wave 1, 250-300 question links, 150-200 Judge links, 100-150 second reviews, plus three focus sweeps. Agents: 15 extraction, 1 origins, 7 statement-link, 3 question-link, 2 Judge-link, 3 focus sweeps, 2 second review, 1 optional headline pass.

# Appendix D: front-end design

## D.1 Three rules that keep the toggle-off page identical to production

- Every insertion is `${cwOn() ? ... : ""}` on an existing line (a new line inside a template literal adds a whitespace text node).
- Class suffixes are conditional (`class="play${tone ? " " + tone : ""}"`).
- Add no positional parameters to functions passed bare to `.map` (they would receive the index): `qaCard` (`app.js:632`), `conflictCard`, `threadCard`, `mCard` (`mobile.js:378`), `mRelItem`, `mStRow`, `mExRow`, `mini`, `mLens` (`mobile.js:422`).

## D.2 Swap in place

- One idempotent `cwApply()` assigns from snapshots; it never exchanges values.
- Snapshots live in side maps (`S.cw.base`, `S.cw.alt`), not as properties on the objects, so `JSON.stringify(S.d)` stays identical to production when off.
- Do not swap `why`; render an extra paragraph when on. Swap `grade` and `score` on statements, and `insight`, `q_grade`, `a_score`, `x_score` on exchanges where the overlay supplies them.
- Swap aggregates by reference after merging with base: `Object.assign({}, base.grades, overlay.grades)` built once at load (a partial object would throw at `app.js:655` and `mobile.js:625-627`).
- Derive `v.grades` in the browser by counting statement grades per video (this reproduces all five stored objects).
- Normalise letters to U+2212; `M_GP` (`mobile.js:49`) is keyed on "B−".
- Hide the feature when `meta.base.data_built` differs from `S.d.meta.built`, or a source key collides with `S.V`.

What must be reset or handled on toggle:

| Item | Where | Action |
|---|---|---|
| `S.m.data` (copies grades into `attr`; holds `lens` and `trk`) | `mobile.js:32-45` | Set to `null` |
| `#m-trk` ready flag | `mobile.js:506-507` | Change the guard to `if (!el \|\| (el.dataset.ready && D.trk)) return;` so it self-heals |
| Lens and pick that exist only when on (`outside`) | `S.m.lenses`, `S.m.pick` | On switching off: drop from both, fall back to `["senator"]` |
| Picks whose value vanished | `S.m.pick.grade`, `.qgrade` | Prune vanished values only |
| `S.m.nowCat` | `mobile.js:741` | `undefined` |
| Card in view | `mBindDeck` snaps to video time (`mobile.js:839`) | Before `render()`, set `S.m.backSid` to the card in view if it differs from `S.m.cur` |
| Statement page pane | `mAfterRender` sets `.md` `scrollTop = 0` (`mobile.js:869`) | Save and restore `.md` `scrollTop` and `window.scrollY` |
| Side sheet `#mseg` | Outside `#view`; `render()` resets `S.clips`, so its clip buttons would play the wrong clip | Record `Seg.re = () => mTurnSheet(x)` in each sheet function; on toggle close, render, reopen, restore scroll |
| Info sheet `#minfo` | Modal | If open, call `Info.open()` again |
| `TIP` | `app.js:366` | `TIP.hidden = true` |
| Filters that exist only when on (`h_out`, `s_out`, `q_out`) | `S.f` | Keep, but guard predicates with `cwOn()` |
| Route `counter` while off | `go()` | Redirect to `overview` |
| DOM-only state in Analyze | `#trq`, `#trj`, open `<details>` | Do not redraw `talks` or `profile` (no grades there); restore `<details open>` by index elsewhere |

Call sequence, `cwSet(on)`: set `S.cw.on` and persist to `cw-v1`; `cwApply()` (data writes, `html[data-cw]`, `aria-pressed`); `mCwReset()` (the mobile rows above); `cwRedraw()`.
- Hearing (`mCwRedraw()`): save `scrollY`, `.md` `scrollTop`, the card in view, `Seg.re` and its scroll; `Seg.close()`; `render()` (which runs `mAfterRender`: `mRenderNow`, `mTrackInit`, `mFit`, `mTrackFit`, `mFitCards`, `mBindDeck`, `mTick(true)`); restore the scrolls; reopen the sheet. Only `getPlayerState` and `getCurrentTime` are called on the player.
- Analyze and Judge: if the route is `counter` and the toggle is now off, change the hash and stop; if the route is `talks` or `profile`, call `paintNav()` only; otherwise `y = scrollY; render(); scrollTo(0, y)`.

## D.3 Outside clips

Route through `vidOf(key) = S.V[key] || S.CV[key] || null`: `app.js:63` (`Player.play`, add `if (!v) return;` before any state change), `app.js:89-90` (`Player.cue`), `app.js:133` (`ytLink`), `app.js:140` (`renderNow`, also guard `fmtDate`), `mobile.js:891` (`Popup.play`). Do not route `srcChips` (`app.js:159`); write `cwSrcChip(p)` linking to `#counter/<key>`.
- Normalise sources at load so existing code finds `label`, `short` and `date`.
- A clip's `who` must never be empty: `clip.who || "Jensen Huang"` at `app.js:144` and `mobile.js:893` would attribute an outside speaker's words to Huang.
- Outside clips carry no `pid`, so "In transcript" disappears by itself.
- Add an `onError` to the popup player (`mobile.js:901` has none); news clips often disallow embedding.

## D.4 Header

Insert `<button class="cw-btn" id="cw" type="button" hidden aria-pressed="false">` between `nav#modes` and `#theme` (`index.html:43`), with no `order`. It takes over `margin-left: auto`; `#theme` loses its own. No inline script in `<head>`. All fit rules are scoped to `:root[data-cw]`, which is set only when the overlay loads.

```css
.cw-btn { flex: none; margin-left: auto; display: inline-flex; align-items: center; justify-content: center; gap: 6px; height: 34px; padding: 0 11px; border: 1px solid var(--line); border-radius: 8px; background: var(--surface); color: var(--ink-2); font: 600 13px/1 var(--sans); cursor: pointer; }
.cw-btn[aria-pressed="true"] { background: var(--adv-soft); border-color: var(--adv); color: var(--adv); }
:root[data-cw] .theme-btn { margin-left: 0; }
:root[data-cw] .top-in { flex-wrap: nowrap; }   /* guard: never two rows */
:root[data-cw] .top-in .mode { flex-shrink: 1; min-width: 0; overflow: hidden; white-space: nowrap; }
@media (max-width: 1760px) { :root[data-cw] .mode span { display: none; } }
@media (max-width: 999px) { .cw-btn { width: 36px; padding: 0; } .cw-btn span { display: none; } }
@media (max-width: 480px) {
  :root[data-cw] .top-in { column-gap: 4px; } :root[data-cw] .top-in .modes { gap: 3px; }
  :root[data-cw] .top-in .mode { padding: 7px 6px; }
  :root[data-cw] .top-in .theme-btn, :root[data-cw] .top-in .fb-btn, :root[data-cw] .top-in .cw-btn { width: 32px; } }
@media (max-width: 389px) {
  :root[data-cw] .top-in { column-gap: 3px; } :root[data-cw] .top-in .modes { gap: 2px; }
  :root[data-cw] .top-in .mode { padding: 7px 4px; } :root[data-cw] .top-in .mode b { font-size: 13px; }
  :root[data-cw] .top-in .theme-btn, :root[data-cw] .top-in .fb-btn, :root[data-cw] .top-in .cw-btn { width: 30px; } }
@media (max-width: 345px) {
  :root[data-cw] .top-in .mode { padding: 7px 3px; } :root[data-cw] .top-in .mode b { font-size: 12px; }
  :root[data-cw] .top-in .theme-btn, :root[data-cw] .top-in .fb-btn, :root[data-cw] .top-in .cw-btn { width: 28px; } }
```

Computed fit (content width is the viewport minus 32): slack 11px at 320, 36 at 345, 27 at 360, 42 at 375, 25 at 400, 55 at 430, 24 at 481. The 999px and 1760px cut-offs are estimates to confirm in the header sweep; the `nowrap` guard means a wrong estimate scrolls the pills rather than growing the header to 92px.

## D.5 Layout risks in the Hearing view

- **Sixth tile, phone on its side:** give the strip a class when it holds six (`m-sub-strip six`) and, in that media query, use 20px boxes with 3px gaps (six then take 135px, today's five-tile footprint). The same rule set fixes the existing overlap on small phones.
- **Sixth tile, upright phone:** the report card is not part of the fill computation (`styles.css:1005`); measure `.m-report` height on and off at 320-430.
- **Sixth tile, laptop:** the summary may wrap one more line and `mFit` shrinks the video; measure band height and `--m-avail` on and off from 1024 to 1920; lever: `:root[data-cw="on"] body.mview .m-oneline { flex-basis: 200px }`.
- **Card headers:** do not lengthen the header row. "was B" is an absolutely positioned badge on the grade box (`.grade[data-was]::after`); the standing chip goes beside `.mcard-flag` inside `.mcard-clip`; a count goes in the `.mcard-open` footer. Measure `.mcard` height identical on and off, and the footer inside the card, for all 211 cards at 320x568, 400x850, 850x400 and 667x375.
- **Statement page section:** place it directly after "Why it has this grade"; measure `.md` `scrollWidth === clientWidth` at 320 and in the 269px column.
- **Tracker:** replace the third bar (a fourth would wrap the grid); keep its `about` text under 70 characters; measure `#m-trk` height and the dock's sticky top on and off.

## D.6 Colour tokens (add to all three theme blocks: `styles.css:3`, `:38`, `:69`)

| Token | Light | Dark |
|---|---|---|
| `--adv` / `--adv-soft` / `--adv-fill` | `#b3261e` / `#f6d9d6` / `#c62828` | `#f2726a` / `#431a17` / `#d6453d` |
| `--sup` / `--sup-soft` / `--sup-fill` | `#157a55` / `#d9f0e6` / `#157a55` | `#4fc796` / `#11382a` / `#1f8f66` |
| `--ctx` / `--ctx-soft` / `--ctx-fill` | `#445063` / `#e4e9f0` / `#5b6678` | `#aab4c5` / `#1d2634` / `#6f7b8f` |

- Computed contrast is 4.4 or better for text pairs except `--sup` on its soft in light (4.45, the same as today's `.chip.pos`).
- Red and green fills have near-equal luminance, so every point row must also carry its relation in words.
- Standing scale for the bar and lens: contradicted `var(--adv)`; undermined `color-mix(in srgb, var(--adv) 70%, var(--surface-2))`; disputed the same at 45%; mixed `var(--gC)`; backed `var(--sup)`; none `var(--s8)`.
- Selectors: `.play.adv::before`, `.play.sup::before`, `.play.ctx::before` (and their `:hover`, `.is-playing`, `.on` states); `.mplay.adv`; `.chip.adv`, `.chip.sup`, `.chip.ctx`; `.rel-kind.contradicts/.undermines/.disputes/.context/.supports`; `.cw-btn[aria-pressed="true"]`; `.rel-item.cw` and `.mrel-item.cw` left border; `.card.src-card[data-lean]`; `.mcard[data-out]::before`; `.grade.out`; `#popup[data-tone] .popup-card` and `#now[data-tone]` (inset shadows so nothing moves); inline `--c` for the tracker and lens.
- Colour comes from the point's stance toward Huang's account, not from the link: a point that backs a senator's adversarial premise is red.

## D.7 Edits per file

**`app/app.js`**
- Line 18: add `S.CV = {}`, `S.CP = {}`, `S.cw = { ready, on, d, base: {st, qa, v}, alt: {st, qa, v} }`.
- Lines 23-25: add `["counter", "Counterpoints"]` after Contradictions; filter it out unless `cwOn()`.
- New core block: `cwOn()`, `vidOf(key)`, `cwFetch()` (never rejects; `{ cache: "no-cache" }`), `cwInit(o)`, `cwApply()`, `cwSet(on)`, `cwRedraw()`, `cwSt(s)`, `cwQa(x)`, `cwWas(s)`, `cwWasQ(x)`, `cwStanding(s)`, `cwLinks(sid)`, `cwQLinks(qid)`, `cwTone(p)`, `cwClip(p)`, `cwPlay(p, label)`, `cwSrcChip(p)`, `cwItems(s, max)`, `cwQBlock(x)`, `cwJudgePanel(id)`.
- `Player.play`, `Player.cue`, `ytLink`, `renderNow`: as D.3.
- `clipBtn(c, label, tone)`, `gradeBox(g, sm, was)`, `letterBox(g, title, sm, was)`; switch the `gradeBox` title text when on.
- `stmtCard` (183-209): was badge, standing chip, `cwItems` after `relItems`. `sideHtml` (422): was badge. `qaCard` (591): was badge and `cwQBlock`.
- `Views.hearing`, `Views.statements`, `Views.qa`: an outside filter when on.
- `Views.overview` (after 264): outside ledger panel; caveat at 274.
- `judgeResult` (after 1002): the outside-record panel; mark challenged rows at 1020; caveat at 1051.
- `Views.method`: a counterweights section. `Views.s` (1096): extended why and the full outside list.
- `render()` (1107-1111): extract `paintNav()`. `go()` (1126): the `counter` redirect.
- After 1182: the `#cw` click handler. `boot()` (1271): start `cwFetch()` in parallel, then `cwInit(await ...)` in its own try/catch, before `go()`.

**`app/mobile.js`**
- `mData` attr (35-40): add `outside` when on.
- `hearingGrades(asBase)` (56-77): sixth tile when on; `asBase` reads the snapshot so the base Overall is available for "was".
- `mReport` (87): the `six` class. `Info.open` (102): caveat paragraph when on. Caveat at 185.
- `mCard` (140-155) and `mDetail` (178-189): as D.5, plus the question ratings and linked points.
- `M_LENSES` becomes `mLensDefs()` (used at 261, 310, 433); add an `outside` branch in `mLens` before the theme fallback at 256.
- `M_TRK` becomes `mTrkDefs()`; fix the guard at 506.
- `Seg` (595-610): add `re`; set it in `mSenatorSheet`, `mTurnSheet`, `mOpeningSheet`. `mStRow`, `mExRow`: was badges.
- New: `mCardInView()`, `mCwReset()`, `mCwRedraw()`.
- `Popup.play` (891): `vidOf`, the tone attribute, `onError`.

**`app/index.html`**: the `#cw` button at line 43 (outside the search-engine markers, so `13_seo_pages.py` leaves it alone); bump the stamps at 35, 77, 78.

**`app/styles.css`**: tokens in the three theme blocks; the D.4 block; the D.6 selectors; the phone-on-its-side strip rule.

## D.8 The Analyze tab

Route `counter`, with `counter/<sourceKey>` for one source (mirrors `Views.talks` and `talkDetail`). Filters use the unused `x_` prefix so the generic `data-f`, `data-setf` and `data-more` handlers work unchanged. Sections: header with counts and the caveat that outside claims are reporting and argument, not findings; outside ledger bar (markup as `app.js:262-263`); the three focus digests; most contested statements (`stmtCard(S.ST[sid], { rel: false })`); questions against the outside record (`qaCard`) and the unasked list; the 15 source cards; all points, filterable and paged; method and limits.

## D.9 Tests (puppeteer)

Serve a fixture overlay through request interception, so the missing, corrupt and stale cases are just different responses. Baseline: `git archive main app | tar -x -C <scratch>/base`, served on a second port.

1. **Off equals production, overlay absent:** for every route and three viewports compare the strings from `Views[name](a, b)`, `mReport()`, `mDeck()`, `mDetail(...)`; the `innerHTML` of `#view`, `#tabs`, `#modes`, `#now`, `#m-trk`, `#minfo-body`, `#mseg-body`, `#m-menu`; bounding boxes and screenshots. Allowed differences: the hidden `#cw` element and the phone-on-its-side strip fix. Block YouTube and stub the player identically on both sides.
2. **Off with overlay present:** as above, allowing the visible button and `html[data-cw="off"]`.
3. **Round trip:** off, on, off leaves the hash of `JSON.stringify(S.d)` and all view strings unchanged.
4. **Player continuity:** stub with a call log at t=5092, playing; after toggling, zero `seekTo`, `loadVideoById`, `cueVideoById`, `playVideo` or `pauseVideo` calls; same `.mcard.cur`; a swiped-to card stays in view; picks, lens, flip and expanded cards unchanged.
5. **Header sweep** at 320, 345, 346, 360, 375, 389, 390, 400, 420, 421, 430, 456, 480, 481, 700, 701, 999, 1000, 1440, 1501, 1512, 1536, 1728, 1760, 1761, 1920: one row, no overlap, height 48; repeat with web fonts blocked.
6. **Layouts:** the D.5 measurements at 400x850, 320x568, 850x400, 667x375, 1366x768, 1440x900, on and off.
7. **Popup:** stub `Popup.yt`; click a red button on a statement page; the source id is loaded, the title shows speaker and outlet, the link carries the id and time, "Back to the hearing" calls `Player.yt.playVideo` with `loadedId` unchanged.
8. **Dock:** the same from `#s/<sid>`; no "In transcript" link; returning to `#mobile` cues the hearing id.
9. **Persistence:** on, reload: the first draw is already on; off, reload; also with `localStorage` throwing.
10. **Missing overlay:** 404, HTML with status 200, bad JSON, wrong base, key collision, stale "on" in storage; each must match production with no errors.
11. **Sheets and routes:** a turn sheet open across a toggle, then its play button; `#counter` while off; switching off on `#counter`; switching off with the outside lens picked.
12. **Themes:** screenshots of the red, green and grey variants in light and dark.

Ordered edits: (1) test harness and baseline; (2) plumbing with no visible change (`vidOf`, the `clipBtn`/`gradeBox`/`letterBox` parameters, `paintNav`, `mLensDefs`, `mTrkDefs`, the `mTrackInit` guard, `Seg.re`), rerun test 1; (3) tokens, header CSS, the `#cw` button, `cwFetch`/`cwInit`/`cwApply`/`cwSet`/`cwRedraw`/`mCwReset`/`mCwRedraw`, boot; tests 1-5, 9, 10; (4) Hearing view when on; test 6; (5) Analyze and Judge when on; (6) outside clips in the popup and dock; tests 7, 8; (7) caveat wording when on; (8) bump the three stamps.
