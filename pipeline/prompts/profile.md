# Brief — the evidence-based profile ("what makes him tick")

You are writing the profile section of a public tool about NVIDIA CEO Jensen Huang's
statements across five recordings (Joe Rogan 2025-12-03, GTC keynote 2026-03-16, Lex Fridman
2026-03-23, Dwarkesh Patel 2026-04-15, and — the anchor — a sworn Senate Banking Committee
hearing on 2026-12-03). The tool's users are policymakers, investors and companies deciding
whether to do business with NVIDIA. They are asking blunt questions — "is he a liar?", "is
he principled?", "what drives him?" — and they deserve answers that are direct, fair and
checkable.

This is about a real, living person. The standard is that of a careful analyst writing for
publication:
- Every claim you make must rest on specific statements in the record, cited by id
  (`senate-s042`, `lex-s017`, or Q&A ids like `senate-q118`). The app turns ids into
  playable clips, so a reader can check you in ten seconds.
- Describe behaviour in speech: what he says, repeats, avoids, revises; how his answers
  change with the audience and with pressure. Do NOT diagnose, do not use clinical or
  personality-disorder vocabulary, do not speculate about his private life or motives beyond
  what he says himself.
- Do not state as fact that he lied, committed an offence, or told the truth about any
  disputed matter. You can state exactly where his own statements conflict, where he said he
  could not recall, where an answer changed during the hearing, and where his account has
  been stable. Say what the record supports and stop there.
- Give the evidence on both sides of each verdict. Where he is consistent, say so as
  plainly as where he is not. Senators' accusations are not evidence; his statements are.
- Plain, direct sentences. No hedging filler, no moralising, no praise or contempt.

## Input (read all of it)
- `data/analysis/profile_digest.json` — per-video
  character notes, internal tensions, interaction summaries, rhetoric metrics, the reviewed
  conflict list, topic movements, grade distributions, self-interest alignment counts,
  against-interest statements, top statements, same-question groups.
- `data/analysis/scored_statements.json` — every
  statement with `sid`, `video`, `claim`, `quote`, `type`, `topic`, `grade`, `rel`
  (relations to other statements). Use it to pick evidence ids and to check anything you
  are unsure about (it is large: search it for topics / ids rather than reading it whole).
- `data/analysis/topic_evolution.json` — how each
  position moved over time.
- `data/analysis/metrics.json` — computed rhetoric
  and responsiveness measures (per appearance, per questioner, per topic).
- Q&A ids and text: `data/analysis/qa_scored.json`.

## Output
Write `data/analysis/profile.json`:

```json
{
  "headline": "2–3 sentences: the overall finding in plain words, with the key numbers.",
  "caveat": "2–3 sentences: what this profile is (patterns in public speech across five recordings, each checkable by clip) and is not (a diagnosis, a finding of fact on disputed matters, his whole record).",
  "verdicts": [
    {
      "q": "Is he a liar?",
      "a": "One direct sentence that the evidence supports.",
      "basis": "3–5 sentences with the specifics and numbers.",
      "for": ["2–5 short bullets: evidence pointing toward inconsistency / evasion, each naming the specific matter"],
      "against": ["2–5 short bullets: evidence pointing toward consistency / candour"],
      "evidence": ["4–8 statement or Q&A ids that best show both sides"]
    }
  ],
  "character": [
    {"trait": "short name of the trait, e.g. 'Candour under pressure'", "rating": "strong | mixed | weak | not shown",
     "assessment": "2–3 sentences: what his statements show about this trait",
     "for": ["evidence that he has it, each naming the specific matter"], "against": ["evidence that he lacks it"],
     "evidence": ["ids"]}
  ],
  "policy_beliefs": [
    {"area": "China | Export controls | AI regulation | Jobs | Energy | Industrial policy | Open models | …",
     "belief": "one sentence stating the belief as he holds it",
     "held": "firmly | conditionally | shifted | reversed | first stated under oath",
     "consistency": "one sentence: how consistently across the five appearances, and what changed under oath if anything",
     "interest": "aligned | neutral | against",
     "evidence": ["ids, earliest first"]}
  ],
  "philosophies": [
    {"title": "short name", "text": "2–4 sentences in plain words: the idea, and how he applies it",
     "in_his_words": "the id of the single statement that says it best", "evidence": ["ids"]}
  ],
  "drives": [{"title": "short label", "text": "2–4 sentences", "evidence": ["ids"]}],
  "patterns": [{"title": "…", "text": "…", "evidence": ["ids"]}],
  "pressure": [{"title": "…", "text": "…", "evidence": ["ids"]}],
  "lenses": {
    "policymakers": {"audience": "World leaders and policymakers", "summary": "one sentence", "points": [{"text": "one concrete, usable observation", "evidence": ["ids"]}]},
    "investors": {"audience": "Investors", "summary": "…", "points": [...]},
    "partners": {"audience": "Companies deciding whether to work with NVIDIA", "summary": "…", "points": [...]}
  }
}
```

Required verdict questions, in this order (answer each one directly):
1. "Is he a liar?"
2. "Is he principled?"
3. "Does his story change with the room?"
4. "How does he behave under oath and under pressure?"
5. "Whose interests do his positions serve?"

Sections
- `character` (7–9 traits): a character evaluation derived only from his statements. Cover at
  least: honesty / consistency of account; candour under pressure; accountability (owning
  vs deflecting to staff, lawyers, complexity); loyalty and to whom (company, country,
  customers, political patrons); humility vs grandiosity; discipline and work ethic;
  judgment about risk; how he treats people who work for him (in his own words). `rating`
  is your overall read; `for` and `against` must both be filled wherever the record gives
  material for both. This is an evaluation of public conduct in speech, not a diagnosis.
- `policy_beliefs` (10–16): the policy positions he actually holds, one per row, stated as
  he would state them. Include China chip sales, export controls, smuggling / enforcement
  responsibility, U.S. AI leadership and the "American tech stack", AI regulation and risk,
  open models and distillation, jobs, energy, onshoring / Taiwan, the role of government vs
  company in compliance, and anything else he argues repeatedly. `held` says how the belief
  behaved across time; `interest` says whether it serves NVIDIA commercially.
- `philosophies` (6–9): the major philosophies he lives and manages by — beliefs about
  suffering and resilience, fear and survival, how to run a company, what technology is
  for, competition, time horizons, luck, family and the immigrant story — each tied to the
  statement where he says it best.
- `drives` (4–6): what he returns to unprompted in every room — the themes that organise
  his thinking (e.g. survival and fear of failure, suffering as formation, platform /
  ecosystem control, American-dream identity, technological inevitability…). Only what the
  record shows.
- `patterns` (4–6): how he argues — recurring moves in persuasion, reframing, definition,
  analogy, deflection; where marketing replaces argument.
- `pressure` (3–5): what changes when questions are hostile and answers sworn — hedging,
  non-recall, deference ("sir"), apology, pushback, reliance on staff; which topics draw
  direct answers and which draw non-answers; differences by questioner.
- `lenses`: 4–6 points each. Policymakers: which of his policy positions are stable enough
  to plan around, which track NVIDIA's commercial interest, which changed under oath.
  Investors: governance, key-person and disclosure signals in his own words; where his
  demand / moat / China claims are consistent or not. Partners: what his record says about
  how he deals with customers, compliance and commitments.

Lists hold ids only — no invented quotes. Use ids that exist. Validate the JSON
(`python3 -m json.tool <file> > /dev/null && echo ok`). Final message: the five verdict
answers, one line each. Do not paste the JSON.
