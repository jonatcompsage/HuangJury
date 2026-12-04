# Brief — language-based speaker review of one transcript

You are doing a careful, mechanical **speaker-attribution review** of an automatic
transcript in which NVIDIA CEO Jensen Huang speaks. The result decides which words are
attributed to him in a public tool, so it has to be right. Do not summarise or analyse the
content — only work out who is speaking each line. Your output is one JSON file.

## Input
`units.review.txt` in the video folder named in your task. Read the WHOLE file with the
Read tool (page through it ~400 lines at a time; do not skip any part). Each line is one
sentence-sized unit:

`u0613 [0:58:37] o 0.11 | So, I'm presuming that …`

- `u0613` — unit id (use the integer 613 in your output)
- `[h:mm:ss]` — start time
- `J` / `o` — automatic voice label: `J` = the voiceprint says Jensen Huang, `o` = some other voice
- `0.11` — voiceprint probability that it is Jensen
- text — automatic speech recognition; names and technical terms are sometimes misheard

The voice label is right for most long sentences but is often WRONG for short ones
("Yeah.", "Right.", "No.", "Exactly.") and is sometimes wrong for whole sentences when two
people talk quickly. Some units contain two speakers (one cuts in mid-sentence).

## How to decide
Use the language. Who is asking and who is answering; who is addressed by name ("Jensen",
"Joe", "Lex", "Dwarkesh"); who says "we" about NVIDIA and tells its history in the first
person; who poses premises, reacts ("wow", "that's crazy"), introduces the guest, reads
sponsor messages or narrates. A sentence that continues the previous speaker's grammar is
the same speaker. Treat the voice probability as evidence: when the content is genuinely
ambiguous (a bare "Yeah."), keep the voice label unless the flow of the conversation makes
the other reading clearly more natural.

## Output
Write valid JSON to `speakers.manual.json` in the same video folder:

```json
{
  "notes": "anything notable about the structure: intro, sponsor reads, video inserts, guests, stretches of cross-talk",
  "roster": [{"name": "Jensen Huang", "role": "guest"}, {"name": "…", "role": "host"}],
  "blocks": [{"u0": 0, "u1": 2359, "speaker": "<default non-Huang speaker for this range>", "kind": "interview"}],
  "overrides": [{"u": 628, "speaker": "Jensen Huang"}],
  "splits": [{"u": 662, "second_speaker_starts_with": "How many times did the", "first": "Jensen Huang", "second": "<name>"}],
  "uncertain": [{"u": 1234, "chosen": "…", "alternative": "…", "why": "…"}]
}
```

Exact semantics — my code applies them in this order:
1. `blocks` must cover EVERY unit from 0 to the last unit: contiguous, non-overlapping,
   inclusive ranges. A block's `speaker` is **the non-Huang voice that holds the floor in
   that range** (the host for an interview; a narrator / announcer / named guest for a
   produced segment). Never use "Jensen Huang" as a block speaker.
2. Final speaker of a unit = its `overrides` entry if present; else `"Jensen Huang"` if the
   voice label is `J`; else the block's `speaker`.
3. So add an `overrides` entry ONLY where that default would be wrong:
   - label `o` but Huang is speaking → `{"u": N, "speaker": "Jensen Huang"}`
   - label `J` but someone else is speaking → `{"u": N, "speaker": "<their name>"}`
   - label `o` and the speaker is not the block's speaker → `{"u": N, "speaker": "<their name>"}`
4. `splits`: units that clearly contain two speakers. `second_speaker_starts_with` must be
   the first 4–8 words of the second speaker's part, copied EXACTLY from the unit text, and
   must occur only once in that unit. Do not also add an override for a split unit. If a
   unit has three or more turns, use the multi-part form instead:
   `{"u": 1039, "parts": [{"speaker": "Jensen Huang"}, {"starts_with": "let me ask you this", "speaker": "<name>"}, {"starts_with": "we put mega speed", "speaker": "Jensen Huang"}]}`
   — the first part starts at the beginning of the unit; each later `starts_with` is the
   exact first 3–8 words of that turn and must be findable after the previous part's start.
5. `uncertain`: every judgment call you could not settle with confidence.

Be thorough: go line by line. Short reactions matter less than sentences, but a full
sentence of Huang's attributed to the host (or the reverse) is exactly the error this
review exists to remove.

## Before you finish
- Check: blocks contiguous from 0 to the last unit id; every override / split id exists;
  every split marker occurs exactly once in its unit's text; names spelled consistently.
- Validate: `python3 -c "import json;d=json.load(open('<path>/speakers.manual.json'));print(len(d['blocks']),len(d['overrides']),len(d.get('splits',[])))"`
- Final message (brief): roster, number of overrides (how many o→Huang, J→other) and
  splits, and the unit ranges that remain uncertain. Do not paste the JSON.
