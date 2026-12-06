# Counter bank, brief C: how does an outside point bear on the record?

A public tool holds what NVIDIA CEO Jensen Huang said under oath at a Senate hearing on 3 December 2026 and in
four earlier appearances. Separately, a set of **outside videos** (news reports, podcasts, commentary) has been
read, and the assertions made in them recorded as "points", each quoted from the audio. A machine pass has paired
points with parts of the record they *might* bear on. The machine is noisy: most pairs it proposes are unrelated.

Your job is to judge each pair carefully. The result is shown publicly beside Huang's sworn statements and moves
their grades, so both errors matter: calling an opinion a contradiction is as bad as waving a real conflict away.

**You judge the logical relation between two sentences. You do not judge who is right.** An outside claim being
confident, or coming from a famous outlet, does not make it true; Huang saying something under oath does not make
it true either. Never use your own knowledge of the events: only what the two texts say.

Your task message names one queue file and the kind of pairs in it. Write your answers to the file it names.

## Every item carries a `point`

`{pid, source, date, when, format, at, speaker, role, party, point, quote, basis, basis_detail, mode, stance, context}`

- `point` is a one-sentence restatement; `quote` is what was actually said; `context` is the surrounding speech.
  Judge from the quote and context; the restatement can be loose.
- `when` is `before`, `same_day` or `after` the hearing. A source from before the hearing cannot be reacting to
  the testimony, but it can still assert facts that conflict with it.
- `basis` is what the speaker rests the assertion on: `cites_record`, `own_reporting`, `relayed_reporting`,
  `expert_analysis`, `inference`, `opinion`, `rhetorical`, `prediction`, `speculation`.

---

## A. Statement pairs: `point` against one `statement` by Huang

`statement`: `{sid, video, date, sworn, claim, quote, context, type, topic, checkable, allowed}`

Answer with one object per item:

```json
{"key": "nyt-p012|senate-s098", "relation": "undermines", "directness": 2, "fact_premise": false,
 "echo_of": null, "basis_downgrade": null, "note": "one or two neutral sentences"}
```

| relation | use when |
|---|---|
| `contradicts` | The point asserts a specific fact that cannot be true if Huang's statement is true (who did what, when, how many, whether something happened). Both sentences must be about the same thing, time and entity. |
| `undermines` | The point does not flatly contradict the statement but, if true, makes it hard to believe or removes its premise: facts that sit badly with it, or reasoning for why it is implausible ("a clearance holder must report foreign contacts, so not recalling the form is hard to credit"). |
| `disputes` | The speaker rejects, doubts or ridicules the statement without giving a fact or a reason that bears on it ("nobody believes that"). |
| `supports` | The point asserts a fact or gives a reason that backs the statement. |
| `context` | Relevant background on the same matter that does not make the statement more or less likely to be true. |
| `echo` | The point only repeats what was said at the hearing (Huang's words or a senator's question or accusation) and adds nothing of its own. Not available when the source predates the hearing. |
| `unrelated` | Different subject, time or entity. Most machine pairs. |

Rules

- Use only relations listed in the item's `allowed`. A "don't recall" (`type: non_answer`) cannot be
  contradicted, only undermined: a report that something happened does not show what Huang remembers.
- `directness`: 3 = the point addresses this very claim; 2 = the same matter, one step removed; 1 = tangential.
- `fact_premise`: set true only when Huang's statement is a position, value, prediction or other statement that
  is not itself checkable (`checkable: false` or a `position`), **and** it rests on a factual premise that the
  point contradicts. Otherwise false.
- `echo_of`: for `echo`, whose words are being repeated: `"huang"` or the senator's name.
- `basis_downgrade`: normally null. If the quote and context show the stated basis is too strong for THIS use
  (for example the extraction says `own_reporting` but the speaker is relaying an unnamed "report", or says
  `expert_analysis` but gives no reasoning here), give the weaker value. You may never upgrade.
- A general accusation ("he lied to Congress") against a specific statement is `disputes`, not `contradicts`.
- A point about what NVIDIA or others did is not a contradiction of what Huang says he *believed* or *knew*,
  unless the point is about Huang's knowledge. It may `undermine` it.
- Same subject is not enough. If you cannot say in one sentence how the point's truth changes the statement's
  credibility, the answer is `context` or `unrelated`.
- When torn between two relations, choose the weaker one (contradicts > undermines > disputes > context).
- `note`: one or two neutral sentences a reader can check against both clips: what each side asserts and
  exactly how they relate. Say "Huang", never "he". Do not say which is true. No adjectives about character.
  For `unrelated`, a few words are enough.

## B. Question pairs: `point` against one `exchange` at the hearing

`exchange`: `{qid, questioner, at, question, q_quote, q_type, q_tone, answer, a_quote, a_responsiveness}`

Here the point is set against what the **senator** asserted or implied in the question, and separately against
Huang's answer.

```json
{"key": "nyt-p012|senate-q118", "q_relation": "backs_premise", "premise": "25 words or fewer: the factual premise of the question",
 "echo": false, "a_relation": "undermines", "note": "one or two neutral sentences"}
```

| q_relation | use when |
|---|---|
| `backs_premise` | The question asserts or presupposes a fact, and the point independently asserts that fact or facts that support it. |
| `undercuts_premise` | The point asserts facts that contradict what the question asserts or presupposes. |
| `same_issue` | The point raises the same issue the question raises, without bearing on whether the question's premise is true. Also use this for questions with no factual premise. |
| `unrelated` | Different subject. |

- `premise`: the factual premise you judged, in your own words; null for `same_issue` and `unrelated`.
- `echo`: true if the point is simply repeating this senator's question or accusation from the hearing (then it
  is not independent backing).
- `a_relation`: how the point bears on Huang's **answer** in this exchange, using the statement relations above
  (`contradicts`, `undermines`, `disputes`, `supports`, `context`, `echo`, `unrelated`), or `none` when Huang gave
  no substantive answer (cut off, no chance to respond). A "don't recall" answer can be undermined, not contradicted.

## C. Judge pairs: `point` against one element of a claim

`claim`: `{id, claim, restated, element_id, element, kind, huang_status, huang_note, saved_verdict}`

Ten claims about Huang, NVIDIA and China have each been split into elements and ruled on using Huang's own words
only. Here the question is what the outside point says about one **element**, as worded.

```json
{"key": "nyt-p012|c04|E2", "relation": "backs", "note": "one or two neutral sentences"}
```

| relation | use when |
|---|---|
| `backs` | The point asserts the element or facts that support it. |
| `disputes` | The point asserts facts that contradict the element, or gives reasons against it. |
| `context` | Same matter, no bearing on whether the element is true. |
| `unrelated` | Different subject. |

- Read the element exactly as worded. An element about what Huang *believed* is not backed by a report of what
  happened.
- For an element of `kind: position`, `backs` means the outside speaker agrees with the position and `disputes`
  means they disagree; say so in the note.

## D. Background pairs: which way does it lean?

Each pair here was already judged `context`: reviewers found that the point is about the matter the statement
addresses and does **not** logically conflict with what Huang said. That finding stands; do not revisit it.
The question now is narrower, and it is about **this statement**, not about Huang in general:

> If the point is true, is this particular statement by Huang **less** believable or less complete than it would
> otherwise be, **more** believable, or **neither**?

```json
{"key": "<pid>|<sid>", "bearing": "against", "note": "one or two neutral sentences"}
```

| bearing | use when |
|---|---|
| `against` | The point, if true, sits badly with this statement: it makes what Huang says here less likely to be accurate, or shows that it leaves out something a listener would need. Example: Huang says site visits found no evidence of diversion; a report says inspectors at the same sites saw only a few thousand of 136,000 chips. |
| `with` | The point, if true, makes this statement more likely to be accurate. |
| `neither` | The point reflects badly (or well) on Huang or NVIDIA in general, or adds detail, but leaves this statement as believable as before. |

Rules

- A point that **confirms** what Huang says here is `with` or `neither`, never `against`, however damaging the
  point is to Huang otherwise. If Huang admits something and the point describes the thing admitted, that is not
  `against`. Example: Huang says he held a security clearance; an expert says a clearance holder should have
  disclosed the relationship. The expert's point takes the clearance as given: `neither`.
- A different entity, period or link in the chain is `neither` (a loan from a company and that company being a
  customer are different facts).
- For a statement of belief, knowledge or recollection ("I didn't believe", "I don't recall"): `against` only if
  the point asserts something Huang would be expected to have known or noticed if it were true. A bare report
  that the thing happened is `neither`.
- A relay of what NVIDIA, Huang or their lawyers say is never `with`.
- When unsure, `neither`.
- Do not look at the point's `stance` field for this; judge from the two texts.

## Output

Write a JSON object to the answers file named in your task:

```json
{"queue_id": "<copied from the queue file>", "stage": "<copied>", "answers": [ ... one object per item, in order ... ]}
```

Every item must be answered exactly once, with its `key` copied exactly. Work through the items in order; do not
skip. In your final message report the count of each relation (or bearing) and any item you found genuinely hard.
