# Counterweights

A second set of grades that weighs in what outside videos say. The site is **always counterweighted** (owner's
decision, 5 December 2026: "take the counterweights button off but let it always be counterweighted. leave the backend
functionality. may change later"). There is no button in the header; a first visit gets a one-time notice. Every grade
takes the outside record into account, a small badge shows the grade as is wherever a letter changed, and each
statement shows the outside points behind its grade, with red play buttons for clips that cut against Huang's
account, green for clips that back it and grey for background.

**The switch is still there, turned off.** `CW_SWITCH` near the top of `app/app.js` is `false`. Set it to `true` and the
scales button returns to the header, the browser remembers the reader's choice (on for a first visit), the guide and
notices talk about switching again, and with the button off the app is exactly what is live. Both sets of grades are
loaded either way (`S.cw.base`, `S.cw.alt`) and `cwSet()` still swaps them. The header rules that make room for the
button apply only when it is shown (`:root[data-cwsw]`), so without it the header is laid out exactly as in production.

Built on the branch `feature/counterweights` and released as 1.1 on 5 December 2026: merged into `main`, pushed and
published to huangjury.ai at the owner's request. `publish_site.sh` still refuses to run from any branch but `main`.

## Run it

```sh
./run_app.sh            # http://localhost:8777; every grade is counterweighted
```

The app reads one extra file, `app/data/counter.json`. Without it (or with a broken or stale one) the app is exactly
what is live.

## Help inside the app

- **The guide** is at `#help`, under the Counterpoints tab (Analyze › Counterpoints › "Guide: how to use
  counterweights"). It covers a quick start, what changes on every page, how to read an outside point, the colours, how
  a grade moves with a worked example from the data, questions, the Judge, every term, the three strengths, limits and
  common questions. Its numbers come from the overlay, so it stays right after a rebuild.
- **Tooltips**: hover, or on a phone tap, any coloured chip (the link between a point and a statement, the source, the
  speaker's basis, how a statement stands, question labels, Judge elements), a grade with a "was" badge, a segment of
  the outside-record bar. One glossary (`CW_HELP` in `app/app.js`) feeds both the tooltips and
  the guide.
- **A short notice** appears once, on a first visit, saying the grades are counterweighted and linking to the guide.
  (With `CW_SWITCH` on, a notice also follows each press of the scales button; its ✕ keeps later ones to one line.)
- **Marking outside voices**: every outside point starts with a solid tag carrying the scales sign and a word
  (Counterpoint in red, Backs Huang in green, Outside background in grey); its play button is solid in the same colour
  and names the outlet, where Huang's own clips keep an outlined button with a blue dot. The evidence player and the
  pop-up player show the same tag while an outside clip plays.
- **Finding them**: the Counterpoints tab is red. On the Analyze pages
  (statement cards, each side of a contradiction, each row of a position, question cards and question groups) a count
  beside the chips says how many outside points are set against that statement or question: solid when at least one
  carries weight there, outlined when all are background to that card. It links to the statement or question.
- **In the player**: the Category menu under the hearing video gains "Disputed" (sworn statements disputed by
  reporting, by analysis, with sources split, in commentary only, or not disputed) and "Vs. outside sources" (the full
  standing, backed as well as disputed). Either colours the bar under the video and can be used to pick statements.
- Small **?** marks beside "What outside voices say", "Against the outside record" and the Judge panel open the
  matching part of the guide.

## What "with counterweights" means

- A **counterpoint** is one assertion by a named speaker in an outside video, quoted from the audio and timed.
  Its class comes from what the speaker rests it on: **reporting and records**, **analysis**, or **opinion**.
- A reviewer set each counterpoint against the statements it bears on: contradicts, undermines, disputes,
  supports, background, echo, unrelated. Every reporting-class link was reviewed twice; the weaker label is kept.
  A pair first judged "background" although the point is directly about the statement got a blind second opinion,
  and counts only if two independent reviewers agreed it cuts the same way.
- **Background counts lightly.** A pair whose settled label is "background" although the point is about the very matter
  the statement addresses went to two more readers, who said independently which way the point leans on *that
  statement*: against it, with it, or neither. Where both put it on the same side it counts as analysis at the weight
  of a dispute, never as reporting, and background alone costs at most one letter. It works both ways.
  `BACKGROUND_RULE = False` in `pipeline/counter_scoring.py` turns this off.
- An interested party's account (a lawmaker who questioned Huang, a short seller) counts as analysis at most, never as
  reporting; NVIDIA's own statements cannot count as outside support.
- Sources that retell one original report count once. Replays of the hearing inside a video count for nothing.
- Strength "Measured" (what the site shows): one independent source costs at most one letter; two independent
  reports or records can cost two; outside evidence alone cannot produce an F; opinion alone never changes a
  letter; repetition by Huang stops lifting a statement that outside reporting contests; outside support raises a
  grade the same way; a "don't recall" can be undermined but not contradicted. "Hard-line" and "Facts only" are
  computed for comparison and shown on the Counterpoints page.
- Questions are rated against the outside record three ways: whether the question puts a counterpoint to Huang,
  whether outside reporting backs or contradicts its premise (this moves the question's grade), and whether a
  senator pressed or passed after an answer that sources from before the hearing contest (counted, not scored).
- **Overall is worked out again, and topics count by importance.** With counterweights on, the hearing's Overall is the
  average of six grades (the sixth is the outside record), and within each grade a sworn statement or an exchange counts
  three times, twice or once according to its topic: counter-intelligence, national security, smuggling and China most;
  politics at home, the AI race and the board next; the company and personal background least. The ranking is the
  owner's and lives in `IMPORTANCE` in `pipeline/counter_scoring.py` (`IMPORTANCE_RULE = False` turns it off). It
  changes the report card only, never a single statement's or question's grade. The report card shows the number
  behind the letter ("2.62 of 4 · was 2.80").
- The Judge's saved verdicts do not change; each gains a panel saying what outside sources assert about each element.

The constants and rules are in `pipeline/counter_scoring.py`; `pipeline/counter_selftest.py` checks them.

## Rebuild

```sh
.venv/bin/python pipeline/counter_selftest.py              # scoring rules; reproduces every as-is grade with no links
.venv/bin/python pipeline/20_counter_fetch.py all          # audio and public metadata
.venv/bin/python pipeline/21_counter_transcribe.py all     # Whisper, word timestamps
.venv/bin/python pipeline/22_counter_units.py all          # sentence units, replay and voice hints
#   reading pass: pipeline/prompts/counter_extract.md, one reader per video -> source.json, extract.points.N.json
.venv/bin/python pipeline/23_counter_verify.py all         # every quote checked against the audio -> points.json
.venv/bin/python pipeline/24_counter_link.py origins       # input for the origin registry
#   reading pass: pipeline/prompts/counter_origins.md -> data/counter/analysis/origins.json
.venv/bin/python pipeline/24_counter_link.py statements    # review queue
#   reading pass: pipeline/prompts/counter_adjudicate.md (A) -> data/counter/analysis/review/*.json
.venv/bin/python pipeline/25_counter_collect.py
.venv/bin/python pipeline/24_counter_link.py questions && .venv/bin/python pipeline/24_counter_link.py judge
#   reading pass: counter_adjudicate.md (B and C); then 25 again
.venv/bin/python pipeline/25_counter_collect.py --borderline        # blind second opinion on direct "background" calls; then 25
.venv/bin/python pipeline/25_counter_collect.py --tiebreak          # third opinion where the first two disagree; then 25
.venv/bin/python pipeline/25_counter_collect.py --second            # second review of reporting-class statement links; then 25
.venv/bin/python pipeline/25_counter_collect.py --second-questions  # the same for question links; then 25
.venv/bin/python pipeline/25_counter_collect.py --bearing           # two readers each: which way direct background leans (brief D); then 25
#   a supplementary reading adds extract.points.2.json to a video; then 23 for it, and 24 <stage> --new for the new points only
#   data/counter/analysis/wording.json: reviewed rewordings so shown text says "Huang", never "he" or "his"
.venv/bin/python pipeline/26_counter_score.py              # report only
.venv/bin/python pipeline/26_counter_score.py --write      # writes app/data/counter.json
.venv/bin/python pipeline/counter_validate.py              # production data untouched; overlay sound
.venv/bin/python pipeline/13_seo_pages.py                  # the static pages state the counterweighted grades too
```

Nothing here writes to `app/data/data.json`, `data/analysis/` or `data/videos/`; step 13 reads the overlay when it
rewrites the static pages. Audio, transcripts, units and
voiceprints of the outside videos stay on this machine (`.gitignore`); only source cards, verified points with
short quotes, the review answers, the links and the overlay are committed.

## Limits

- Counterweights show how a statement stands once these fifteen videos are weighed in. They are not findings of
  fact: a report can be wrong, and a statement nobody has contradicted can be untrue.
- The fifteen videos were chosen as counter-opinion, so the outside record leans against Huang by construction.
- Whether a counterpoint contradicts or merely disputes a statement is a reviewer's judgment; each link shows its
  reason and its clip.
- Outside transcripts are automatic; names in particular are often misheard. Play the clip before relying on a quote.

## What the first full run found (5 December 2026)

463 points from 15 videos; 1,059 statement pairs, 370 question pairs and 193 Judge pairs reviewed. Of the statement
pairs, 505 were unrelated, 441 background, 42 support a statement, 23 undermine one, 25 dispute one, 23 only echo the
hearing, and none contradicts one. At Measured strength 9 of 211 sworn statements change letter and the overall
grade stays B−. The outside videos mostly report what happened around Huang, or express disbelief; they seldom
assert a fact that conflicts with a sworn statement, and they say almost nothing about the security clearance
(three sentences, all in one broadcast). `data/counter/analysis/score_report.json` has the comparisons.

### The background rule, tested (5 December 2026)

A first estimate assumed that any direct "background" point from reporting or analysis whose general stance is
adverse sits against the statement it was paired with. Scored that way, 17 or 18 letters would change instead of 9.
Reading the links showed the assumption is wrong: a point about disclosure duties lowered "Huang has received a
security clearance", which the point takes as given. So the 158 such pairs went to two independent readers each.
Both readers said "neither" on 148; they agreed on a side for 4 (three against, one with) and split on 6. With the
rule on, those 4 links move three scores by a few points and no letter: the count stays at 9 at Measured and
Hard-line, 3 at Facts only. The rule stays on because it is the more complete reading, and the Counterpoints page
shows the result without it.

### Importance of the topic, tested (5 December 2026)

Overall as is: B−, 2.80. With counterweights and every topic counted once: B−, 2.62. With the 3/2/1 weighting: still
2.62, every one of the six grades unchanged, because 156 of the 211 sworn statements (and 205 of 287 exchanges) are
already in the top tier, so there is little lesser material to weigh down. Top tier counted 5 or 10 times: 2.50
(consistency falls to C+, the earlier-record grade to B−). Top tier alone: C+, 2.38 (the outside-record grade falls to
D). The Counterpoints page shows this table and a topic-by-topic one. What holds the Overall up is not the mix of
topics: it is an average of six letters, one of which grades the senators' questions (B+), not Huang.
