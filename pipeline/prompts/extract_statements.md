# Extraction brief A — statements and talk summary

You are building the evidence base for a public tool that lets policymakers, investors and
business partners examine what NVIDIA CEO **Jensen Huang** has actually said, with every
item traceable to the second in the source video. Accuracy and exact quotation matter more
than anything else: every quote you record will be machine-checked against the transcript
and thrown away if it does not match.

## Input
One video's `transcript.md` (path given in your task). Each paragraph looks like:

`**[1:02:11] Jensen Huang** `senate-0312`: text…`

- `[h:mm:ss]` start time, speaker name (from voiceprint + review), paragraph id (`pid`).
- The text is automatic speech recognition: expect misheard names and missing punctuation.
- Read the WHOLE transcript, in order, before writing. Do not sample.
- Also read `pipeline/prompts/topics.md` (topic vocabulary).

## Output 1 — statements
Record **every major statement made by Jensen Huang himself**: policy positions, company
positions, moral / values claims, personal claims, factual claims, predictions,
commitments, denials, admissions, and substantive non-answers ("I don't recall…").
Push past marketing: product specs and routine sales talk are NOT wanted unless they carry
a strategic, market-size, competitive or policy claim (mark those `promotion`).

Target volume: Senate hearing 140–200 · interviews 90–130 · keynote 60–90. Cover the whole
running time evenly — do not thin out toward the end.

Write them as JSON arrays in files of **at most 45 statements each**, in transcript order:
`extract.statements.1.json`, `extract.statements.2.json`, … in the video's folder.

```json
{
  "pid": "senate-0312",
  "quote": "verbatim words, copied exactly and contiguously from that paragraph",
  "claim": "Huang says NVIDIA found no evidence that Megaspeed diverted chips to China after its site visits.",
  "domain": "policy | company | moral | personal | technology | economy | geopolitics | conduct",
  "topic": "slug from topics.md",
  "type": "position | factual_claim | prediction | commitment | value | denial | admission | non_answer | self_description | promotion",
  "importance": 4,
  "certainty": "absolute | confident | hedged | uncertain",
  "self_interest": "aligned | neutral | against",
  "checkable": true,
  "context": "what prompted it, in a few words (who asked what)"
}
```

Field rules
- `quote`: 12–60 words, copied character-for-character from ONE paragraph spoken by Jensen
  Huang (keep the transcript's own wording even where the grammar is rough; do not fix,
  trim the middle, or stitch). Pick the most quotable core of the statement.
- `claim`: ONE self-contained sentence in third person, present tense, that a reader could
  understand with no context and that could be compared against his statements in other
  talks. Name the subject explicitly (not "they", "it", "that deal"). Keep his meaning —
  do not strengthen or soften it. For non-answers: "Huang says he does not recall whether…".
- `importance`: 5 = defining position or sworn claim with legal / policy / investment
  consequences; 3 = substantive; 1 = colour.
- `self_interest`: is the stated position aligned with NVIDIA's commercial interest or his
  personal interest (`aligned`), unrelated (`neutral`), or does it cut against them (`against`)?
- `checkable`: true if it is a factual assertion an outsider could verify against records.
- If a paragraph labelled Jensen Huang clearly contains someone else's words (attribution
  error), do not quote those words; list the pid under `attribution_issues` in the summary.

## Output 2 — summary
Write `extract.summary.json` in the same folder:

```json
{
  "one_line": "≤ 25 words",
  "abstract": "150–220 words, neutral, concrete: what was said, not how impressive it was",
  "setting": "format, who is in the room, mood, what Huang needed from this appearance",
  "categories": [{"name": "broad category", "share_pct": 25, "what": "one sentence"}],
  "marketing_pct": 30,
  "reference_for": ["5–8 bullets: 'Best source for his position on …', what a researcher should cite this talk for"],
  "chapters": [{"title": "…", "start_pid": "senate-0010", "summary": "1–2 sentences"}],
  "internal_tensions": [
    {"a_pid": "…", "a_quote": "verbatim", "b_pid": "…", "b_quote": "verbatim",
     "explanation": "why these two statements from THIS video pull against each other",
     "severity": "minor | moderate | major"}
  ],
  "character_notes": [
    {"observation": "evidence-based note on how he reasons, persuades, deflects, what he returns to unprompted, what visibly moves or irritates him", "pids": ["…"]}
  ],
  "notable_quotes": [{"pid": "…", "quote": "verbatim", "why": "…"}],
  "attribution_issues": ["pids where the speaker label looks wrong"]
}
```

- `categories`: 4–8 broad buckets covering Huang's airtime, shares summing to ~100.
- `marketing_pct`: your estimate of the share of his words that are product / company
  promotion rather than substantive positions.
- `chapters`: 8–20, in order.
- `internal_tensions`: only real ones — places where he contradicts, walks back, or
  materially shifts something he said earlier in the same video, or where a questioner
  confronts him with his own earlier words and his answer does not reconcile them.
  An empty list is a valid answer.
- `character_notes`: 6–12 notes. Describe observable behaviour in the transcript; no
  diagnosis, no speculation about his private life beyond what he says himself.

## Standards
- Neutral and exact. You are not prosecuting or defending him. Record denials and
  exculpatory statements as carefully as damaging ones.
- Never invent a quote. If you are unsure of the wording, re-read the paragraph.
- Valid JSON only (double quotes, no trailing commas, escape inner quotes). After writing,
  validate every file with `python3 -m json.tool <file> > /dev/null && echo ok`.
- Final message: counts per file, any new topic slugs, and anything about the transcript
  that I should know (bad attribution stretches, garbled sections). Do not paste the JSON.
