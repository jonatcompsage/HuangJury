#!/usr/bin/env python3
"""Step 23 — check every extracted counterpoint against the audio transcript.

The reader that extracted the points (pipeline/prompts/counter_extract.md) is not trusted on quotes. For each one:
  1. the quote is aligned to the transcript near the units it cites (widening if needed);
  2. it is replaced by the transcript's own words and timed from the word timestamps;
  3. it is dropped if it cannot be found (< 80), is a replay of Huang or the hearing, is too short, or sits in a
     stretch of low transcription confidence;
  4. field values are checked against the allowed vocabulary.
Points get stable ids `<key>-pNNN` from their position in the extraction files.

Writes per video: points.json and verify_report.json (both committable: short attributed quotes only).

Usage:  .venv/bin/python pipeline/23_counter_verify.py [all | key ...]
"""
import bisect
import hashlib
import json
import sys

from rapidfuzz import fuzz

import counter_scoring as cs
from counter_common import CBY, FORMATS, cdir, cjson, jread, keys_from_argv, mod, when

m06 = mod("06_align_quotes")
MIN_SCORE, PAD_BEFORE, PAD_AFTER = m06.MIN_SCORE, m06.PAD_BEFORE, m06.PAD_AFTER
LOW_CONF, MIN_WORDS, MAX_WORDS = 0.75, 8, 45
MODES = {"asserts", "reports", "alleges", "speculates", "asks"}
STANCES = {"adverse", "favourable", "neutral"}
PARTIES = {"independent", "subject_side", "questioner_side", "government", "other_interested"}


class Text:
    def __init__(self, words, units):
        self.words, self.units = words, units
        self.tok, self.tok_word = [], []
        for wi, w in enumerate(words):
            for t in m06.norm_tokens(w["w"]):
                self.tok.append(t)
                self.tok_word.append(wi)
        self.off, pos = [], 0
        for t in self.tok:
            self.off.append(pos)
            pos += len(t) + 1
        self.text = " ".join(self.tok)
        self.word_tok0 = {}
        for ti, wi in enumerate(self.tok_word):
            self.word_tok0.setdefault(wi, ti)
        self.unit_of_word = {}
        for u in units:
            for wi in range(u["w0"], u["w1"]):
                self.unit_of_word[wi] = u

    def _align(self, q, t0, t1):
        t0, t1 = max(0, t0), min(len(self.tok), t1)
        if t1 - t0 < 1:
            return 0, None
        a, b = self.off[t0], (self.off[t1] if t1 < len(self.tok) else len(self.text))
        region = self.text[a:b]
        if len(region) < len(q):
            return 0, None
        al = fuzz.partial_ratio_alignment(q, region)
        if al is None:
            return 0, None
        cs_, ce = a + al.dest_start, a + al.dest_end
        ts = max(0, bisect.bisect_right(self.off, cs_) - 1)
        te = max(ts, bisect.bisect_left(self.off, ce) - 1)
        return al.score, (ts, te)

    def tok_range(self, u0, u1, pad):
        a, b = max(0, u0 - pad), min(len(self.units) - 1, u1 + pad)
        w0, w1 = self.units[a]["w0"], self.units[b]["w1"] - 1
        t0 = next((self.word_tok0[w] for w in range(w0, w1 + 1) if w in self.word_tok0), 0)
        t1 = next((self.word_tok0[w] for w in range(w1, w0 - 1, -1) if w in self.word_tok0), len(self.tok) - 1) + 2
        return t0, t1

    def locate(self, quote, u0, u1):
        q = " ".join(m06.norm_tokens(quote))
        best = (0, None)
        for pad in (1, 6, 30):
            best = max(best, self._align(q, *self.tok_range(u0, u1, pad)), key=lambda x: x[0])
            if best[0] >= 92:
                break
        if best[0] < 88 and len(q) >= 40:
            best = max(best, self._align(q, 0, len(self.tok)), key=lambda x: x[0])
        return best


def verify(key):
    d = cdir(key)
    c = CBY[key]
    words = jread(d / "words.json")["words"]
    units = jread(d / "units.json")
    src = jread(d / "source.json")
    assert src, f"{key}: no source.json"
    assert src.get("format") in FORMATS, f"{key}: format {src.get('format')!r}"
    roster = {s["label"]: s for s in src.get("speakers", [])}
    raw = []
    for f in sorted(d.glob("extract.points.*.json"), key=lambda p: int(p.stem.split(".")[-1])):
        j = json.loads(f.read_text())
        raw += j["points"] if isinstance(j, dict) else j
    T = Text(words, units)
    spoken = len(words)
    out, dropped, warn = [], [], []
    for n, p in enumerate(raw, 1):
        pid = f"{key}-p{n:03d}"
        why = None
        if p.get("basis") not in cs.BASIS or p.get("mode") not in MODES or p.get("stance") not in STANCES or p.get("party") not in PARTIES:
            why = "vocabulary"
        if not why and not (isinstance(p.get("u0"), int) and isinstance(p.get("u1"), int) and 0 <= p["u0"] <= p["u1"] < len(units)):
            why = "bad_units"
        if not why:
            score, span = T.locate(p.get("quote", ""), p["u0"], p["u1"])
            if span is None or score < MIN_SCORE:
                why = "not_found"
        if not why:
            w0, w1 = T.tok_word[span[0]], T.tok_word[span[1]]
            ws = list(range(w0, w1 + 1))
            if len(ws) < MIN_WORDS:
                why = "short"
        if not why:
            durs = [max(words[w]["e"] - words[w]["s"], 0.05) for w in ws]
            us = [T.unit_of_word.get(w) for w in ws]
            tot = sum(durs)
            replay_share = sum(dd for dd, u in zip(durs, us) if u and u.get("replay")) / tot
            huang_voice = sum(dd * (u or {}).get("huang_voice", 0) for dd, u in zip(durs, us)) / tot
            word_p = sum(words[w]["p"] for w in ws) / len(ws)
            gap = max([words[b]["s"] - words[a]["e"] for a, b in zip(ws, ws[1:])] or [0])
            if replay_share >= 0.5:
                why = "replay"
            elif gap > 3.0:
                why = "gap"  # the "quote" runs across a cut: not one continuous stretch of speech
            elif word_p < LOW_CONF:
                why = "low_confidence"
        if why:
            dropped.append({"n": n, "why": why, "quote": (p.get("quote") or "")[:90]})
            continue
        if len(ws) > MAX_WORDS:  # keep the quote short: trim to the first MAX_WORDS words
            ws = ws[:MAX_WORDS]
            w1 = ws[-1]
        text = "".join(words[w]["w"] for w in ws).strip()
        start, end = round(max(0, words[w0]["s"] - PAD_BEFORE), 2), round(words[w1]["e"] + PAD_AFTER, 2)
        sp = roster.get(p.get("speaker"))
        if not sp:
            warn.append(f"{pid}: speaker {p.get('speaker')!r} not in the roster")
        if huang_voice >= 0.8:
            warn.append(f"{pid}: voice resembles Huang ({huang_voice:.2f}) but attributed to {p.get('speaker')!r}: {text[:70]}")
        u_first, u_last = T.unit_of_word[w0]["i"], T.unit_of_word[w1]["i"]
        out.append({
            "pid": pid, "ph": hashlib.sha1(f"{key}|{start}|{text}".encode()).hexdigest()[:6], "video": key,
            "u0": u_first, "u1": u_last, "start": start, "end": end, "match": round(score, 1),
            "speaker": p.get("speaker"), "speaker_name": (sp or {}).get("name"), "role": (sp or {}).get("role"), "party": p["party"],
            "point": " ".join(p["point"].split()), "quote": text, "basis": p["basis"], "basis_detail": p.get("basis_detail"),
            "mode": p["mode"], "stance": p["stance"], "topic": p.get("topic"), "importance": int(p.get("importance") or 3),
            "time_ref": p.get("time_ref"), "clip_ref": p.get("clip_ref"),
            "replay_share": round(replay_share, 2), "huang_voice": round(huang_voice, 2), "word_p": round(word_p, 3),
            "when": when(key), "channel": c["channel"], "format": src["format"], "words": len(ws),
        })
    rep = {"video": key, "extracted": len(raw), "verified": len(out), "dropped": dropped,
           "drop_reasons": {w: sum(1 for x in dropped if x["why"] == w) for w in sorted({x["why"] for x in dropped})},
           "format": src["format"], "format_in_registry": c["format"], "spoken_words": spoken,
           "quoted_words": sum(p["words"] for p in out), "warnings": warn}
    cjson(d / "points.json", out, indent=1)
    cjson(d / "verify_report.json", rep, indent=1)
    share = len(out) / max(len(raw), 1)
    st = {s: sum(1 for p in out if p["stance"] == s) for s in ("adverse", "favourable", "neutral")}
    print(f"{key:18s} {len(out):3d} of {len(raw):3d} verified ({share:.0%}); dropped {rep['drop_reasons'] or '{}'}; stance {st}; "
          f"quotes {rep['quoted_words']} of {spoken} words ({rep['quoted_words'] / max(spoken, 1):.1%}); format {src['format']}"
          + ("" if src["format"] == c["format"] else f" (REGISTRY SAYS {c['format']})") + (f"; {len(warn)} warning(s)" if warn else "")
          + ("" if share >= 0.7 else "  <-- under 70%: re-extract"), flush=True)
    for w in warn:
        print("     ", w[:200], flush=True)


if __name__ == "__main__":
    for k in keys_from_argv(sys.argv[1:]):
        try:
            verify(k)
        except (AssertionError, FileNotFoundError, TypeError) as e:
            print(f"SKIP {k}: {e}", flush=True)
