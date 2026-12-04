# HuangJury dataset — Jensen Under Oath

Built 2026-12-03 19:29. Everything catalogued from five public appearances by NVIDIA CEO Jensen Huang,
anchored on his sworn testimony to the U.S. Senate Banking Committee on 2026-12-03.

- 704 statements, each with a verbatim quote, the second it starts and a link to it
- 507 question-and-answer exchanges
- 788 pairs of statements read side by side and labelled, and 140 pairs of repeated questions
- the full transcript of the sworn hearing: 754 paragraphs with speaker labels, and 29,030 word timings

## Files

| File | Rows | What it is |
|---|---:|---|
| `appearances.csv` | 5 | One row per recording: date, venue, weights, counts, summaries and the grades for its questions and answers. |
| `statements.csv` | 704 | Every major statement Huang made, with its verbatim quote, the second it starts, and every label: kind, topic, certainty, consistency score and grade, and for sworn statements how it stands against the rest of the record. |
| `statement_pairs.csv` | 788 | Pairs of statements that were read side by side and labelled contradiction, reversal, shift, tension, refinement, consistent or unrelated, with the reviewer's reasoning and the machine scores for the same pair. |
| `statement_relations.csv` | 690 | For each statement, every other statement that supports it or conflicts with it. This is what the consistency score is computed from. |
| `conflicts.csv` | 90 | The contradictions, reversals, shifts and tensions shown in the app, with both statements and the explanation. |
| `questions_answers.csv` | 507 | Every exchange: who asked, the question and answer with verbatim quotes and timecodes, tone, difficulty, quality, how Huang answered, and the grades. |
| `question_pairs.csv` | 140 | Pairs of exchanges that ask the same thing, labelled for whether Huang's answers agree. |
| `question_groups.csv` | 11 | Questions Huang was asked more than once, with the verdict on whether the answers agree. |
| `questioners.csv` | 26 | One row per questioner per appearance: tone, difficulty, quality, and the three interaction grades. |
| `topics.csv` | 23 | The topic vocabulary, with Huang's position on each and how it moved. |
| `topic_positions.csv` | 75 | For each topic in each appearance: what Huang said, how many statements, and the range of sentiment. |
| `threads.csv` | 41 | Lines of thought Huang repeats across appearances. |
| `profile_findings.csv` | 56 | The findings of the profile, each with the statements it cites. |
| `transcript_paragraphs.csv` | 754 | Every paragraph of the sworn Senate hearing with its speaker and timecode. Full transcripts of the other four recordings are not published; their statements carry verbatim quotes and links to the second. |
| `speakers.csv` | 41 | How long each person spoke in each recording. |
| `machine_pairs.csv` | 6,977 | Every pair of statements the similarity and NLI models scored, before any review. |
| `word_timings.csv` | 29,030 | Every transcribed word of the sworn Senate hearing with start and end time. |
| `labels.csv` | | Every label value and what it means (90 values). |
| `data_dictionary.csv` | | Every column of every table: type and meaning (315 columns). |
| `huang_record.json` | | The app's complete data in one JSON file, for developers. |
| `profile.json` | | The character evaluation, policy beliefs and philosophies, nested. |
| `benchmark.json` | | How the retrieval and NLI models score against the reviewers' labels. |
| `method.json` | | The pipeline steps, weights and scoring formula. |
| `transcripts/` | | Each video's transcript as a readable text file: timecode, speaker, words. |
| `judge/` | | The Judge's saved rulings on the prepared claims, one JSON file per claim. |
| `datapackage.json` | | The schema of every table in Frictionless Data format. |
| `json/` | | The same tables as JSON arrays (all except word timings). |

CSV files are UTF-8 with a header row. Empty cells mean "not applicable" or "not recorded".
Lists inside a cell are separated by "; ". Tables join on `sid` (statements), `qid`
(exchanges), `video` / `key` (appearances), `topic` / `slug` (topics) and `pid` (transcript
paragraphs).

## How the labels were made

1. **Transcripts**: Whisper large-v3-turbo, with word timings. Expect misheard names.
2. **Speakers**: voiceprint clustering proposed who spoke; a line-by-line review of the
   language then had the final say on every recording.
3. **Statements and exchanges**: extracted by language-model reviewers following written
   rubrics (`pipeline/prompts/` in the project). Every quote was then machine-checked
   against the transcript, and anything that did not match was thrown away.
4. **Relations between statements**: an embedding model proposed which statements are about
   the same thing; a reviewer read each proposed pair in context and labelled it. The NLI
   model's scores are included, but they are a weak signal and were never used as labels.
5. **Scores and grades**: computed by fixed rules from those labels (`method.json`,
   `labels.csv`).

## What to keep in mind

- **The grades measure consistency, not truth.** A statement graded A is one he has repeated
  and never contradicted. It may still be false. A statement graded F cannot stand alongside
  something else he said. This dataset cannot say which of the two is wrong.
- **The labels are judgments.** They were made by language-model reviewers under written
  rubrics and have not been independently checked by human annotators. The `note` columns
  give the reasoning so that each label can be checked against the quotes.
- **124 of the 211 sworn statements** cover
  ground he had not discussed in the earlier appearances, so there is nothing earlier to
  test them against.
- **Five appearances are a sample**, not everything he has said.

## Sources and rights

The recordings are public videos on YouTube; `appearances.csv` lists each one, and every row
links to the second it refers to. The words belong to the speakers and the recordings to
their publishers. Audio is not included. The full transcript is published for the sworn Senate
hearing only; for the three podcasts and the keynote only the quoted statements are included. The labels, scores and notes are this project's
analysis. Check the publishers' terms before republishing transcripts in full.
