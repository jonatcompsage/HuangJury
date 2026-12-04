---
name: hearing-record
description: Build a graded, video-linked record of one witness's testimony at a hearing, set against that person's earlier interviews and speeches (the HuangJury method). Use when asked to analyse a Senate or House hearing, deposition or other long sworn appearance for one person - transcribe it, work out who is speaking, extract and verify every statement, compare with prior appearances, grade consistency, and publish it as a static site.
---

# Hearing record

Turn one long hearing and a handful of the witness's earlier appearances into a record where every
statement is quoted from the audio, timed to the second, graded for consistency with the rest of the
witness's own words, and published as a static site. This repository is the worked example
(Jensen Huang, Senate Banking Committee, 3 December 2026). Reuse its scripts; do not rewrite them.

## What the user must give you

- **The anchor**: a YouTube URL of the full hearing. Everything is compared against it.
- **The witness**: full name, and how the site should refer to them.
- **Three to six earlier appearances** by the same person, as YouTube URLs. Mix venues: a friendly
  interview, a challenging one, a scripted speech. More than six adds cost faster than insight.
- **Where it will be published**, if anywhere, and what may be public.

Ask for these once, up front. Then work through the steps without stopping for confirmation, except
before anything is published.

## Rules that are not negotiable

1. **Never show a quote that was not found in the audio.** A model writes the extraction; step 06
   replaces every quote with the transcript's own words and drops what it cannot find.
2. **Never call something a contradiction on a model's score.** The NLI model was right about 5% of
   the time it said "contradiction" on this kind of speech. It only orders the review queue. Every
   conflict shown has been read in context and given a written reason.
3. **Grades measure consistency, not truth.** Say so on the site. Never state or imply guilt. Pose
   "is X guilty?" only as a question and answer that a hearing is not a trial.
4. **Rate the witness's answers for responsiveness, not honesty**: direct, partial, deflected,
   did not recall, declined, cut off, no chance to answer.
5. **Publish full transcripts for the hearing only.** For other publishers' recordings, publish the
   quoted statements with links to the second, not the whole text.
6. **No keys, personal file paths, logs or download metadata in anything public.** yt-dlp's metadata
   dump embeds the downloader's network address in stream links; keep a trimmed copy instead.

## Setting up for a new person and hearing

Things in this repository that are specific to the worked example and must be changed:

| File | What to change |
|---|---|
| `videos.txt` | the URLs, hearing last |
| `pipeline/common.py` | `VIDEOS` (key, id, date, label, venue, `venue_weight`, host), `ANCHOR`, `FULL_TRANSCRIPTS` |
| `pipeline/prompts/*.md` | the witness's name, the hearing, the committee; keep the rubrics |
| `pipeline/05_speakers.py`, `06_align_quotes.py` | the witness's name and the enrolment span (a stretch where only the witness speaks, such as the sworn opening statement) |
| `pipeline/senate_speaker_review_build.py` | replace: it is this hearing's speaker review written out as data. Write a new one from the review of the new hearing |
| `pipeline/profile_build_profile.py` | replace: it is this witness's profile text. Keep `profile_validate_profile.py`, which checks every id and number the profile cites |
| `pipeline/13_seo_pages.py` | site name and address, the fixed sentences, the questions and answers |
| `app/app.js`, `app/mobile.js`, `app/index.html` | the witness's name in labels and headings, the title, the share picture |
| `data/judge/claims.json` | new claims, agreed with the user |

Venue weights used here: sworn testimony 1.0, challenging interview 0.9, friendly interview 0.8,
scripted keynote 0.6. Recency halves every 270 days counted back from the hearing.

## The steps

Run the numbered scripts in `pipeline/` in order. Each is restartable and documents its technique in
its header; read the header before running it.

### 1. Audio and words (steps 01 to 03)

- 01 downloads audio and makes a 16 kHz mono copy. 02 fetches captions as a reference only.
- 03 runs Whisper large-v3-turbo locally for a timestamp on every word. A just-finished live stream
  has no captions at all, so do not depend on step 02.

### 2. Who is speaking (steps 04 and 05, plus a reading pass)

- 04 cuts the transcript into sentence-sized units and takes a voiceprint of each.
- 05 with `--review-only` builds a detector for the **one known voice** and writes a review file.
- Then a **reading pass**: one helper agent per recording, following
  `pipeline/prompts/speaker_review.md`, reads every line and corrects who is speaking, splits
  sentences that contain two speakers, and names each questioner. The reading has the final say.
- 05 again applies the review and writes the final transcript.

What does not work, so do not try it: off-the-shelf diarization of a three-hour hearing; clustering
all voices unsupervised (it splits the witness into several people and merges questioners); one
similarity threshold across recordings (the microphone matters more than the voice). Use the
detector plus cohort voting, then read every line. Expect the reading to change hundreds of labels
on a two-person podcast.

### 3. What was said (reading passes)

One helper agent per recording, in parallel:

- `prompts/extract_statements.md`: every statement the witness makes, as a normalised claim with a
  verbatim quote, kind (admission, denial, non-answer, factual claim, position, commitment), topic,
  certainty.
- `prompts/extract_qa.md`: every question and its answer, with tone, difficulty and quality of the
  question and responsiveness of the answer. Split a long hearing in two halves, one agent each.
- `prompts/topics.md`: one shared topic list across all recordings.

Give the hearing agent the most care and the most budget. Tell every agent to cite the paragraph id
each quote came from.

### 4. Verify (step 06)

Run 06. It aligns every quote to the transcript, replaces it with the transcript's words, times it,
and checks whose voice is in that span. Read `alignment_report.json`. Anything dropped is gone; do
not put it back by hand.

### 5. Compare and review (steps 07, 07b, plus a reading pass)

- 07 embeds every claim, pairs each hearing statement with its nearest statements from every earlier
  recording and from the hearing itself, scores the pairs with NLI, and writes a review queue split
  into parts.
- **Reading pass**: one helper agent per part, following `prompts/adjudicate.md`, labels each pair
  contradiction, reversal, shift, tension, refinement, consistent or unrelated, with severity and a
  written reason. One more agent reviews questions that were asked more than once.
- 07b folds the answers into `verdicts.json` keyed by stable ids. Run it before re-running 07.

### 6. Score and build (steps 08 to 10)

- 08: rhetoric metrics, sentiment, and the three rule-based grades for each exchange.
- Reading passes for `prompts/topic_evolution.md` (how each position moved) and `prompts/profile.md`.
  Run `profile_validate_profile.py`; fix every problem it reports.
- 09: consistency grades, the sworn ledger, conflicts, topic map; writes `app/data/data.json`.
- 10: benchmark the machine signals against the reviewed labels and report it on the Method page.

### 7. The site (steps 11 to 13)

- The app in `app/` is static and reads `app/data/data.json`. Run it with `./run_app.sh`.
- 11 exports the dataset. 12 runs the agreed claims through the Judge (three API calls per claim)
  and saves the rulings; the Judge page never calls an API. 13 writes the summary page, one page per
  questioner, the sitemap and structured data.
- Test in a real browser at phone-upright, phone-sideways and laptop sizes before publishing.

### 8. Publishing

Confirm with the user before anything goes public. Before every publish, scan what will be uploaded
for key patterns, the home directory path, names and addresses. `publish_site.sh` shows the AWS
arrangement used here (private S3 bucket, CloudFront, HTTPS); any static host works.

## Working with helper agents

- One agent per recording per task; give each the prompt file and the exact files to read and write.
- Have each write its output to a file in the recording's folder, and check the file, not the report.
- Run the five speaker reviews in parallel, then the five extractions in parallel. Review waves can
  run in parallel too; they write separate files that 07b merges.
- After any reading pass, run the script that validates it before moving on.

## What it costs

For the worked example (12.2 hours of audio, five recordings, 704 statements):

- About 11 million new input tokens and 4 million output tokens across the build, about $370 at API
  list prices. About $205 of that is the reading passes; the rest is building and revising the app,
  which a second project mostly reuses.
- The Judge: about $0.26 per claim for a bench of three.
- Everything else runs on a laptop. Whisper is about 14 times faster than real time on an M1 Pro.

Tell the user the expected cost before starting the reading passes.

## Done means

- Every statement on the site plays from its own words in the video.
- `alignment_report.json` shows what was verified and what was dropped.
- Every conflict has a reviewed label and a written reason.
- The Method page states the limits: consistency is not truth; a handful of recordings is a sample;
  transcripts and speaker labels are automatic and then reviewed.
- Nothing public contains keys, personal paths, logs, or full transcripts other than the hearing's.
