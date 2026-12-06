# Counter bank, brief A: source card and counterpoints for one outside video

You are reading one video that is **about** NVIDIA CEO Jensen Huang, NVIDIA, the sworn Senate Banking Committee
hearing of 3 December 2026, or the matters around it (Megaspeed, chip diversion, export controls, a security
clearance, the relationship with Alice Huang, NVIDIA's board and disclosures, China and Huawei). It is not one of
Huang's own appearances. A public tool already holds what Huang said under oath and in four earlier appearances.
Your job is to record what **outside voices** in this video assert, so that it can later be set against Huang's
own statements.

You are a careful, neutral recorder. You do not decide who is right. You record what is asserted, by whom, and on
what stated basis. Every quote you write will be machine-checked against the transcript and thrown away if it does
not match, so exact quotation matters more than anything else.

## Input

`units.review.txt` in the video's folder (path given in your task). One line per sentence-sized unit:

`[u0123] 0:12:34  text   {hints}`

- The text is automatic speech recognition: expect misheard names, missing punctuation and no speaker labels.
  Do not "correct" a name in a quote. One source says "Alice Wong" where others say "Alice Huang": copy what the
  transcript shows.
- Hints are automatic and can be wrong:
  - `REPLAY of <recording> at <time>, speaker there: <name>`: these words match a recording already in the record
    (the hearing or one of Huang's earlier appearances). A replayed clip is **not** an outside voice.
  - `voice resembles Huang`: possibly a clip of Huang from somewhere else. Treat as a clip unless the content
    makes clear it is someone else.
  - `low transcription confidence`, `stretch may not be English`: do not quote from these.
- Hints miss things. A clip of Huang from a recording that is not in the record carries no REPLAY hint, and inside
  a replayed exchange the "speaker there" can name the senator on a line that is Huang's answer. Decide from the
  content: first-person statements about running NVIDIA are Huang.
- Words are sometimes lost where the video cuts between a clip and the host.
- Read the WHOLE file, in order, before writing. Do not sample.
- Also read `pipeline/prompts/topics.md` (the topic vocabulary).

For judging `stance` you need to know what Huang's account is. Under oath on 3 December 2026 Huang said, in short:
NVIDIA never sold restricted chips to a customer it believed was diverting them to China; site visits to its
customer Megaspeed found no evidence of diversion; chips are being smuggled, but downstream of NVIDIA's direct
customers, where no chip company can know its end users; NVIDIA stopped shipping to Megaspeed after it refused an
inspection, a decision Huang attributes to general counsel Tim Teeter and says he learned of later; Huang had a
sexual relationship with Megaspeed executive Alice Huang from late 2024 to about early 2026 and an affair with a
senior employee, gave her no sensitive information, device access or commercial favours, and did not believe she
was a spy; Huang does not recall filling out a security-clearance form or several things about what he knew and
when; there was no deal with President Trump. On policy, in the hearing and earlier interviews: export controls
have not slowed China, which already has the computing power it needs; older chips should be sold worldwide;
controls hand the Chinese market to Huawei; NVIDIA's lead rests on its software platform.

## Output 1: `source.json`

```json
{
  "format": "news_report | news_broadcast | documentary | explainer | commentary",
  "format_reason": "one sentence",
  "summary": "three sentences: what the video covers and its overall line",
  "speakers": [
    {"label": "host", "name": "Philip DeFranco", "role": "host | anchor | reporter | narrator | analyst | former_official | official | lawyer_or_spokesperson | guest | other",
     "affiliation": "as stated in the video, or null", "id_basis": "how you know who this is: self-introduction, introduced by the host at u0041, channel name, not identified"}
  ],
  "relies_on": ["the original reports, documents or officials this video says it draws on, e.g. 'New York Times reporting on Megaspeed', 'NVIDIA 10-Q', 'Commerce Department statement'"],
  "segments": [{"u0": 0, "u1": 57, "kind": "own_voice | interview | clip_of_huang | clip_of_hearing | clip_of_other | ad_or_unrelated"}],
  "mentions_hearing": "none | previews | recaps | analyses",
  "huang_clips": [{"u0": 120, "u1": 131, "note": "Huang speaking at the hearing about Megaspeed"}],
  "name_variants": ["any names this video uses differently from 'Jensen Huang', 'Alice Huang', 'Megaspeed', 'Tim Teeter'"],
  "notes": "anything a later reader should know: satire, AI-voiced narration, heavy speculation, sponsor reads"
}
```

Format definitions: `news_report` is a newsroom's own reporting (including a newsroom podcast with its reporters);
`news_broadcast` is a live or as-live news programme with anchors and guests; `documentary` is a produced newsroom
film; `explainer` is a channel summarising and explaining published material; `commentary` is a host giving a take
on the news. Choose by what the video does, not by who made it. Between `explainer` and `commentary`: if most of
the relevant running time retells published material and the host's judgments are asides, it is an explainer; if
the host argues a line of their own throughout, it is commentary.

`mentions_hearing`: `none`; `previews` (made before it, looks ahead to it); `recaps` (retells what happened, with
asides); `analyses` (mostly argument or new reporting about what the testimony means).

Segments must cover every unit once, in order. Use the REPLAY hints, but check them against the content.
`clip_of_huang` is a stretch where only Huang is heard, from any recording; `clip_of_hearing` is hearing audio in
which a senator is heard, including exchanges; `interview` includes archive interviews with people other than
Huang; everything not about Huang, NVIDIA or these matters is `ad_or_unrelated`. List every stretch where Huang
speaks in `huang_clips` whichever kind it sits in. The roster lists every voice you can tell apart, including
voices heard only in clips (add `"clip_only": true` to those).
A host reading Huang's or a senator's words from the hearing aloud counts as a clip of the hearing: segment it
`clip_of_hearing`, note it in `huang_clips`, and do not quote it.

## Output 2: counterpoints

A **counterpoint** is one assertion by an outside voice that bears on Huang's account of events, on NVIDIA's
conduct, or on a claim Huang makes (about China, Huawei, export controls, competition). Record assertions in
either direction: against Huang's account, in its favour, and neutral facts that a reader would need.

Record roughly one point per minute in which outside voices are talking about these matters (clips and
unrelated segments do not count), and up to two a minute where scripted narration packs in distinct facts; at most
**40 per video**, spread over the whole relevant running time. Prefer the points that carry facts or reasons over repetition and tone. Write them as JSON arrays in files of
at most 45, in order: `extract.points.1.json` (and `.2.json` if needed) in the video's folder.

```json
{
  "u0": 211, "u1": 214,
  "quote": "verbatim words, copied exactly and contiguously from those units",
  "speaker": "label from the roster above",
  "party": "independent | subject_side | questioner_side | government | other_interested",
  "point": "Megaspeed, an NVIDIA customer that bought about $4.8 billion of chips, listed two employees in its Singapore filings.",
  "basis": "cites_record | own_reporting | relayed_reporting | stated_fact | expert_analysis | inference | opinion | rhetorical | prediction | speculation",
  "basis_detail": "what the speaker says the assertion rests on, in a few words, or null",
  "mode": "asserts | reports | alleges | speculates | asks",
  "stance": "adverse | favourable | neutral",
  "topic": "slug from topics.md",
  "importance": 4,
  "time_ref": "when the thing asserted happened, if said (e.g. 'March 2025'), or null",
  "clip_ref": [198, 205]
}
```

Field rules

- `u0`, `u1`: first and last unit the quote is taken from (inclusive). At most 6 units. Two points may cite
  overlapping units.
- `quote`: 10 to 40 words, copied character for character and contiguously from those units. Keep the
  transcript's wording even where it is rough. Never quote from a unit marked REPLAY or from a clip of Huang or of
  the hearing: those are not outside voices. The quote must be one continuous stretch of one person's speech:
  do not run it across a cut between a clip and the host, or across a place where words have been lost.
- `speaker`: who says it, by roster label. If the speaker is quoting or paraphrasing someone else (a senator, a
  report, Huang), the speaker is still the person talking; say whose claim it is in `basis_detail`.
- `party`: `subject_side` for Huang, NVIDIA, NVIDIA's lawyers, spokespeople or board speaking for the company;
  `questioner_side` for members of Congress (or their staff) who questioned Huang, in the Senate or the House,
  speaking outside the hearing room; `government` for other officials; `other_interested` for anyone with a declared stake (a competitor, a short seller); otherwise
  `independent`.
- `point`: ONE self-contained sentence, in the third person and present or past tense, stating what is asserted
  as a plain proposition: name every person and company in full, give figures and dates as stated. Do not begin
  with "X says" or "According to": the attribution lives in the other fields. Do not strengthen or soften it.
  Use the standard spellings in `point` whatever the transcript shows: Jensen Huang, Alice Huang, Megaspeed, Tim
  Teeter, Howard Lutnick. A private person other than Alice Huang is described by role, not named ("a senior
  NVIDIA employee"), and where you can, choose a quote that does not name them.
  A reader should be able to compare this sentence directly with a sentence of the form "Huang says …".
- `basis`: what the assertion rests on **as stated or evident in the video**, never what you believe:
  - `cites_record`: points to a document, filing, law, regulation, court record or on-the-record official statement.
  - `own_reporting`: the speaker's own or their newsroom's reporting ("we've learned", "sources told us").
  - `relayed_reporting`: repeats reporting by someone else, or an on-the-record statement by an official or
    lawmaker that the speaker is passing on. Put the named outlet or person in `basis_detail`; if none is named
    ("reports say"), write `basis_detail: "unnamed"`.
  - `stated_fact`: a checkable fact stated flatly with no source given at all (most scripted narration; a host's
    "NVIDIA spent enormous sums lobbying against export controls").
  - `expert_analysis`: reasoned assessment by someone presented with relevant expertise (a former intelligence
    officer on clearance rules, an export-control lawyer, a securities analyst).
  - `inference`: the speaker's own reasoning from stated facts.
  - `opinion`: assertion, disbelief or ridicule with no stated basis ("that's ridiculous", "he's obviously lying").
  - `rhetorical`, `prediction`, `speculation`: jokes and flourishes, forecasts, and guesses about what may be true.
    Sarcasm: record the assertion the speaker means, with basis `rhetorical`, and say so in `basis_detail`.
  From strongest to weakest: cites_record, own_reporting, relayed_reporting, stated_fact, expert_analysis,
  inference, opinion. When in doubt between two, choose the weaker.
- `mode`: `asserts` (states it as fact), `reports` (attributes it to reporting or a record), `alleges` (hedges:
  "allegedly", "reportedly", "is accused of"), `speculates`, `asks`.
- `stance`: toward **Huang's account of events and Huang's positions**. `adverse` if the point, taken as true,
  cuts against what Huang has said or makes it harder to believe; `favourable` if it supports it; `neutral` if it
  is background. If you do not know what Huang has said on the matter, judge by whether the point reflects badly
  or well on Huang's or NVIDIA's conduct.
- `importance`: 5 = a specific fact or documented claim central to the hearing's disputes; 3 = substantive;
  1 = colour.
- `time_ref`: resolve relative dates against the video's publication date ("yesterday (2 December 2026)").
- `clip_ref`: if the point is a reaction to a clip that has just been played, the unit range of that clip;
  otherwise null.
- If the speaker is passing on a claim made by someone with a stake (a short seller, a competitor, a party to a
  lawsuit), `party` is still the speaker's, and `basis_detail` says whose claim it is and what their stake is.

What not to record

- Anything Huang says, in any clip. Anything said by a senator **inside the hearing room** (already in the record).
- A bare retelling of what happened at the hearing ("Warren asked him about the form and he said he didn't
  recall") with nothing added. If the speaker adds a fact, a reason or a judgment, record that.
- Sponsor reads, channel housekeeping, unrelated news items.
- Allegations about a private person's character or private life that do not bear on Huang's or NVIDIA's conduct.

## Before you finish

- Every `quote` appears, word for word, inside units `u0` to `u1` of `units.review.txt`.
- `segments` cover every unit exactly once.
- Report in your final message: the format you chose, the number of points, how many are adverse, favourable and
  neutral, the three most important points, and anything odd about the video.
