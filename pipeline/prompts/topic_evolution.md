# Brief — how each of Jensen Huang's positions moved over time

You are writing the "Positions over time" section of a public tool about NVIDIA CEO Jensen
Huang's statements across five recordings. For each topic you get every verified statement
he made on it, in date order. Describe his position at each appearance and say whether and
how it moved. The Senate hearing (2026-12-03, sworn) is the anchor: readers want to know
whether what he said under oath matches what he said earlier in friendlier rooms.

## Input
`data/analysis/topic_digest.json`
`{topics: [{slug, label, statements: [{sid, video, date, claim, type, importance, certainty, quote}]}], conflicts: [{a, b, relation, severity, note}]}`

`conflicts` are already-adjudicated conflicts between pairs of statements (by `sid`); use
them — do not contradict them without reason.

Videos (key → appearance): `jre` Joe Rogan Experience 2025-12-03 · `gtc` GTC keynote
2026-03-16 · `lex` Lex Fridman 2026-03-23 · `dwarkesh` Dwarkesh Patel 2026-04-15 ·
`senate` Senate hearing 2026-12-03 (sworn).

## Output
Write `data/analysis/topic_evolution.json`:

```json
[
  {
    "slug": "china-chip-sales",
    "headline": "One sentence: his position on this topic and whether it moved.",
    "drift": "stable | hardened | softened | shifted | reversed | new-in-hearing | single-appearance",
    "timeline": [
      {"video": "jre", "stance": "1–2 sentences: what he said on this topic in this appearance, concretely.", "sids": ["jre-s012", "jre-s040"]}
    ],
    "current": "1–2 sentences: his position as of the most recent, most heavily weighted statement (sworn testimony where it exists)."
  }
]
```

Rules
- One entry per topic in the input that has at least 2 statements. `timeline` has one row
  per appearance in which he addressed the topic, in date order (jre, gtc, lex, dwarkesh, senate).
- `sids`: the 2–4 statements that best evidence that row's stance (they become playable clips).
  Use only sids present in the input.
- `drift` definitions: `stable` same position throughout · `hardened` / `softened` same
  direction but stronger / weaker over time · `shifted` materially different emphasis,
  justification or degree of certainty · `reversed` later position opposes the earlier ·
  `new-in-hearing` only (or almost only) addressed in the hearing · `single-appearance` only
  in one non-hearing appearance.
- Neutral and concrete. Describe what he said, not what you think of it. Quote sparingly
  (a few words) and never invent wording. Where his account under oath differs from an
  earlier friendly-room account, say exactly how.
- Validate the JSON (`python3 -m json.tool <file> > /dev/null && echo ok`). Final message:
  one line per topic with its drift label. Do not paste the JSON.
