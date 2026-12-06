# Counter bank, brief B: which points trace to the same original source?

Fifteen outside videos about NVIDIA CEO Jensen Huang have been read and their assertions recorded as "points".
Many videos retell the same underlying reporting: one newspaper investigation can be repeated by a broadcaster,
two commentators and three explainer channels. Counted naively that looks like six independent confirmations. It
is one. Your job is to build the registry of **origins** so that each original report or record is counted once.

## Input

`data/counter/analysis/points_for_origins.json`: every verified point whose basis is `cites_record`,
`own_reporting` or `relayed_reporting`, as
`{pid, video, channel, date, speaker, point, quote, basis, basis_detail, context}`.

Also read each video's `source.json` (in `data/counter/videos/<folder>/`) for its `relies_on` list.

## What an origin is

- A specific piece of original reporting by a named outlet ("New York Times reporting on Megaspeed's Singapore
  filings"). Different stories by one outlet are different origins only if they rest on different reporting.
- A specific record: a filing, a letter, a court document, a regulation, an on-the-record official statement, a
  company announcement ("NVIDIA 8-K announcing a board review", "Senate Banking Committee letter to Commerce").
- A newsroom's own reporting in its own video is an origin of that newsroom.

Not an origin: a commentator's own reasoning, general knowledge, "reports say" with nothing that identifies the
report, and the hearing itself (what was said in the room is already in the record).

## Output: `data/counter/analysis/origins.json`

```json
{
  "origins": [
    {"id": "o01", "name": "New York Times reporting on Megaspeed's ownership and staffing", "type": "news_reporting | record | official_statement | company_statement | court_or_regulatory",
     "party": "independent | subject_side | questioner_side | government | other_interested", "first_seen": "2026-11-09", "evidence": "how you know these points share it"}
  ],
  "assign": {"nyt-p012": "o01", "atlas-p004": "o01", "cashco-p009": null}
}
```

Rules

- Every input point appears in `assign`. Use `null` when the point names no identifiable origin and you cannot
  tie it, from its content, to an origin other points clearly share.
- Assign two points to the same origin only when they rest on the same reporting or record: the same specific
  facts attributed to the same outlet or document, or facts so specific (the same figures, names and dates) that
  they plainly come from one source. Same topic is not enough.
- If a point cites one outlet for facts that another point's newsroom reported itself, they share that newsroom's
  origin.
- `party`: who stands behind the origin. A letter from senators is `questioner_side`; a company statement by
  NVIDIA is `subject_side`; a Commerce Department statement is `government`.
- Be conservative in both directions: do not merge distinct reporting, and do not split one story into several.

In your final message report the number of origins, the five origins shared by the most videos, and how many
points were left unassigned.
