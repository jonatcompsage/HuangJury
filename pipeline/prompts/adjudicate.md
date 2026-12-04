# Adjudication brief — do two of Jensen Huang's own statements actually conflict?

A machine pass (sentence embeddings + a natural-language-inference model) has proposed pairs
of statements by NVIDIA CEO Jensen Huang that are about the same thing and *might*
contradict each other. The model is noisy. Your job is to give each pair a careful verdict,
because the result is shown publicly as "where he contradicts himself" and feeds a
consistency grade on every statement. A false accusation of contradiction is worse than a
missed one. So is a whitewash. Be exact and neutral.

## Input
`data/analysis/adjudication_queue.json`
- `statement_pairs[]`: `{n, nli_contradiction, similarity, a:{sid, video, date, venue, claim, quote, context, type, topic}, b:{…}}`
- `qa_pairs[]`: `{n, q_similarity, nli_contradiction, a:{qid, video, questioner, question, answer, a_quote, a_responsiveness}, b:{…}}`

Your task message tells you which array and which range of `n` to handle.

The five sources, in date order (later and sworn = heavier):
`Joe Rogan Experience` 2025-12-03 (friendly interview) · `GTC 2026 keynote` 2026-03-16 (scripted) ·
`Lex Fridman Podcast` 2026-03-23 (friendly interview) · `Dwarkesh Patel interview` 2026-04-15
(challenging interview) · `U.S. Senate hearing testimony` 2026-12-03 (sworn, adversarial).

Judge from `claim` + `quote` + `context`. When that is not enough to be sure, open the
transcript and read around the statement: transcripts are at
`data/videos/<folder>/transcript.md` (folders:
`2025-12-03_jre_3hptKYix4X8`, `2026-03-16_gtc_jIviHI7fqyc`, `2026-03-23_lex_vif8NQcjVf0`,
`2026-04-15_dwarkesh_Hrbq66XqtCo`, `2026-12-03_senate_WB6H2CXILKw`); grep for a distinctive
phrase of the quote.

## Verdicts for statement pairs
| relation | use when |
|---|---|
| `contradiction` | Both cannot be true, or cannot both be sincerely held, and timing does not explain it (includes factual discrepancies: dates, numbers, who knew what, whether something happened). |
| `reversal` | The later statement takes the opposite position to the earlier one — he changed his position or his account. |
| `shift` | Not opposite, but materially different over time or between audiences: a claim that was absolute becomes hedged, a strong position is softened / hardened, the emphasis or justification changes in a way a careful listener would notice. |
| `tension` | They pull against each other but can be reconciled with a charitable reading (e.g. "we are 30 days from going out of business" vs "our moat is unassailable"). |
| `refinement` | The later statement narrows or clarifies the earlier one consistently. |
| `consistent` | Same position restated, or mutually supporting. |
| `unrelated` | Different subjects that only look similar (the pair is noise). |

- `severity` (only for contradiction / reversal / shift / tension): 3 = material to a policy,
  legal or investment judgment and hard to reconcile · 2 = clear but narrower or partly
  explicable · 1 = minor or mostly rhetorical.
- `note`: one or two neutral sentences a reader can check against the clips. Say what each
  statement asserts and exactly where they diverge; for reversal / shift give the direction
  and dates ("In April he said X; under oath in December he said Y"). No adjectives about
  his character. Do not assert which statement is true.
- A statement being self-serving, evasive or implausible is NOT a contradiction. Two
  statements about different time periods, different entities or different senses of a
  word are not a contradiction. "I don't recall X" vs an earlier confident statement about
  X is a `shift` (or `contradiction` if he earlier claimed personal knowledge of the exact fact).
- When two hearing statements conflict because he corrected himself under questioning,
  that is a `reversal` within the hearing — say so.

## Verdicts for Q&A pairs (same question asked twice)
`verdict`: `consistent` (same substantive answer) · `evolved` (answer changed in emphasis,
candour or detail, explain how) · `inconsistent` (answers conflict) · `different_question`
(not really the same question — noise). Give `label` (the shared question in ≤ 12 plain
words) and `note` (one or two sentences comparing the answers, mentioning which room each
came from).

## Output
Write a JSON array to the file named in your task message. One object per pair, same `n`:

Statement pairs: `{"n": 17, "relation": "shift", "severity": 2, "note": "…"}`
Q&A pairs: `{"n": 4, "verdict": "evolved", "label": "…", "note": "…"}`

Every `n` in your range must appear exactly once. Validate with
`python3 -m json.tool <file> > /dev/null && echo ok`. Final message: counts per relation and
the five most serious items by `n` with one line each. Do not paste the JSON.
