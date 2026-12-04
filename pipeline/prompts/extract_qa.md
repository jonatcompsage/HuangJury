# Extraction brief B — question & answer catalog and interaction ratings

You are cataloguing **every question put to NVIDIA CEO Jensen Huang and how he answered it**,
and rating each interaction, for a public tool whose users (policymakers, investors,
business partners) need to see who pressed him, how hard, how he responded, and whether the
same question gets the same answer in different rooms. Every quote is machine-checked
against the transcript, so copy wording exactly.

## Input
One video's `transcript.md` (path given in your task). Paragraph format:

`**[1:02:11] Sen. Mark Warner** `senate-0311`: text…`

Read the WHOLE transcript in order. Also read `pipeline/prompts/topics.md`.

## Output 1 — the exchanges
One record per exchange = one question (or one tightly linked multi-part question, or an
accusation / statement that Huang is expected to respond to) plus Huang's response. Record
all of them, including rapid yes/no questions — in a hearing those are the important ones.
Skip only pure procedure ("the senator's time has expired") and small talk.

Write JSON arrays in files of **at most 50 exchanges each**, in order:
`extract.qa.1.json`, `extract.qa.2.json`, … in the video's folder.

```json
{
  "questioner": "Sen. Mark Warner",
  "q_pid": "senate-0311",
  "q_quote": "verbatim core of the question, ≤ 45 words, copied contiguously from one paragraph",
  "question": "plain restatement, ≤ 30 words, understandable without context",
  "a_pid": "senate-0312",
  "a_quote": "verbatim core of Huang's answer, ≤ 55 words, copied contiguously from one Huang paragraph",
  "answer": "plain restatement of what he actually answered, ≤ 40 words",
  "topic": "slug from topics.md",
  "q_type": "open | yes_no | leading | accusation | hypothetical | clarification | invitation",
  "q_tone": "hostile | adversarial | skeptical | neutral | friendly | admiring",
  "q_tone_score": -2,
  "q_challenge": 5,
  "q_quality": 4,
  "a_responsiveness": "direct | partial | deflect | no_recall | refusal | cut_off | none",
  "a_tone": "calm | contrite | defensive | combative | evasive | enthusiastic | humorous | emotional",
  "a_tone_score": 0,
  "notable": "optional — one sentence on why this exchange matters"
}
```

Rating scales (apply them the same way in every video so they can be compared)
- `q_tone_score`: −2 hostile (accuses, belittles, interrupts to score points) · −1 adversarial /
  skeptical · 0 neutral, businesslike · +1 friendly · +2 admiring / deferential.
- `q_challenge` 1–5: 1 = softball or an invitation to talk · 3 = a real question with some
  pushback · 5 = specific, evidence-based, hard to answer without conceding something
  (cites dates, documents, his own prior words).
- `q_quality` 1–5: how well-informed, precise and information-seeking the question is
  (a hostile speech with no real question is low quality even if it is tough; a sharp,
  fair, well-researched question is 5 whatever its tone).
- `a_responsiveness`: `direct` = answers the question asked · `partial` = answers part /
  a narrower version · `deflect` = reframes, answers a different question, runs the clock ·
  `no_recall` = does not recall / does not know / defers to staff · `refusal` = declines ·
  `cut_off` = interrupted before he could answer · `none` = no opportunity to respond.
- `a_tone_score`: −2 combative / cold · −1 defensive / tense · 0 neutral · +1 warm · +2 effusive.
- If Huang gives no real answer, still record the exchange (`a_quote` may be "" and `a_pid` null).

## Output 2 — interaction ratings
Write `extract.interactions.json`:

```json
{
  "questioners": [
    {
      "name": "Sen. Mark Warner",
      "role": "committee member | chair | ranking member | host | …",
      "affiliation": "party-state if stated or evident from the record, else null",
      "n_exchanges": 14,
      "start_pid": "senate-0301",
      "end_pid": "senate-0342",
      "overall_tone": "hostile | adversarial | skeptical | neutral | friendly | admiring",
      "tone_score": -1.2,
      "challenge": 4.3,
      "quality": 4.5,
      "style": "a few words: prosecutorial, forensic, grandstanding, supportive, philosophical, …",
      "focus": "what they pressed on",
      "what_they_got": "what Huang conceded, denied, or avoided in this interaction",
      "huang_demeanor": "how he behaved toward this questioner",
      "best_question": {"q_pid": "…", "why": "…"}
    }
  ],
  "overall": {
    "temperature": "one paragraph: how friendly or hostile the appearance was overall and how that changed over time",
    "friendliest": ["names"],
    "most_hostile": ["names"],
    "best_questions": [{"q_pid": "…", "questioner": "…", "question": "…", "why": "what made it a great / challenging question"}],
    "softest_questions": [{"q_pid": "…", "questioner": "…", "question": "…"}],
    "unanswered": [{"q_pid": "…", "questioner": "…", "question": "…", "how_avoided": "…"}],
    "patterns": ["observations, e.g. which topics drew 'I don't recall', where he was most direct, partisan split in tone if any"]
  }
}
```

- `best_questions`: up to 10, ranked. `unanswered`: the substantive questions he did not answer.
- Report tone and party patterns as observations of this transcript only.

## Standards
- Neutral and exact; you are not prosecuting or defending anyone. Senators and hosts are
  rated by the same yardstick as Huang.
- Never invent a quote; `q_quote` / `a_quote` must be contiguous text from the named paragraph.
- If a speaker label is clearly wrong (a question labelled as Huang or vice versa), use the
  correct speaker in your record and list the pid in your final message.
- Valid JSON only. Validate each file: `python3 -m json.tool <file> > /dev/null && echo ok`.
- Final message: counts per file, per-questioner table (name, n, tone, challenge), and any
  transcript problems. Do not paste the JSON.
