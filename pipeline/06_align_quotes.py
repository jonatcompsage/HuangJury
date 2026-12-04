#!/usr/bin/env python3
"""Step 06 — attribution check: verify every extracted quote against the transcript and
attach exact start / end times (so the app can play precisely those seconds).

The language model that extracted statements and Q&A (pipeline/prompts/*.md) is not
trusted on quotes. For each quote we:
  1. fuzzy-align it (rapidfuzz partial-ratio alignment on normalised tokens) against the
     words around the paragraph it cited, widening to the whole video if needed;
  2. take start/end from Whisper's word timestamps of the matched span;
  3. replace the quote by the transcript's own words for that span (what is displayed is
     exactly what the audio says there);
  4. check who is speaking in that span (share of the span attributed to Jensen Huang by
     the voice detector + review) and the mean voiceprint probability;
  5. drop anything that fails (text match < 80, or the voice in the span is not his).

Two-pass refinement (interviews): the extraction also tells us, from the *content*, who
said each quoted span. Those spans are written to speaker_hints.json; step 05 can use them
as extra training labels for the voice classifier (never as hard overrides), after which
this step is run again against the refined transcript. Paragraph ids cited by the
extraction are resolved through extraction_view.json (the transcript as the extractor saw
it), so refining the transcript never breaks a reference.

Inputs  (per video folder): extract.statements.*.json, extract.qa.*.json,
                            extract.summary.json, extract.interactions[.partN].json
Outputs (per video folder): statements.json, qa.json, summary.json, interactions.json,
                            speaker_hints.json, alignment_report.json

Usage:  .venv/bin/python pipeline/06_align_quotes.py [key ...]
"""
import bisect
import glob
import itertools
import json
import re
import sys

from rapidfuzz import fuzz

from common import VIDEOS, fix_names, load, save, vdir

PAD_BEFORE, PAD_AFTER = 0.25, 0.45
MIN_SCORE = 80
MIN_JENSEN_SHARE = 0.6
TOK = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")


SURNAME = {"wong": "huang", "hwang": "huang"}  # same mishearing on both sides of the match


def norm_tokens(text):
    return [SURNAME.get(t, t) for t in TOK.findall((text or "").lower().replace("’", "'"))]


class Index:
    """Token-level index of one video: tokens -> word -> time / speaker."""

    def __init__(self, key):
        self.key = key
        self.words = load(key, "words.json")["words"]
        tr = load(key, "transcript.json")
        self.units, self.paras = tr["units"], tr["paragraphs"]
        vp = vdir(key) / "extraction_view.json"
        self.view = json.loads(vp.read_text()) if vp.exists() else {p["pid"]: [p["s"], p["e"], p["name"]] for p in self.paras}
        self.tok, self.tok_word = [], []
        for wi, w in enumerate(self.words):
            for t in norm_tokens(w["w"]):
                self.tok.append(t)
                self.tok_word.append(wi)
        self.tok_time = [self.words[wi]["s"] for wi in self.tok_word]
        self.off, pos = [], 0
        for t in self.tok:
            self.off.append(pos)
            pos += len(t) + 1
        self.text = " ".join(self.tok)
        self.unit_of_word = {}
        for u in self.units:
            for wi in range(u["w0"], u["w1"]):
                self.unit_of_word[wi] = u
        self.para_starts = [p["s"] for p in self.paras]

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
        cs, ce = a + al.dest_start, a + al.dest_end
        ts = max(0, bisect.bisect_right(self.off, cs) - 1)
        te = max(ts, bisect.bisect_left(self.off, ce) - 1)
        return al.score, (ts, te)

    def locate(self, quote, pid=None):
        q = " ".join(norm_tokens(quote))
        if len(q) < 2:
            return None
        best = (0, None)
        if pid in self.view:
            s, e = self.view[pid][0], self.view[pid][1]
            for pad in (2, 45, 240):
                t0 = bisect.bisect_left(self.tok_time, s - pad)
                t1 = bisect.bisect_right(self.tok_time, e + pad)
                best = max(best, self._align(q, t0, t1), key=lambda x: x[0])
                if best[0] >= 92:
                    break
        if best[0] < 88 and len(q) >= 25:  # short quotes ("No, sir.") are only trusted near their paragraph
            best = max(best, self._align(q, 0, len(self.tok)), key=lambda x: x[0])
        score, span = best
        if span is None:
            return None
        ts, te = span
        w0, w1 = self.tok_word[ts], self.tok_word[te]
        s, e = self.words[w0]["s"], self.words[w1]["e"]
        names, pj, tot = {}, 0.0, 0.0
        for wi in range(w0, w1 + 1):
            u = self.unit_of_word.get(wi)
            if not u:
                continue
            d = max(self.words[wi]["e"] - self.words[wi]["s"], 0.05)
            names[u["name"]] = names.get(u["name"], 0) + d
            pj += u["p_jensen"] * d
            tot += d
        top = max(names, key=names.get) if names else None
        n = max(0, bisect.bisect_right(self.para_starts, s + 0.01) - 1)
        return {
            "start": round(max(0, s - PAD_BEFORE), 2),
            "end": round(e + PAD_AFTER, 2),
            "raw": (s, e),
            "match": round(score, 1),
            "text": fix_names("".join(w["w"] for w in self.words[w0 : w1 + 1]).strip()),
            "speaker": top,
            "jensen_share": round(names.get("Jensen Huang", 0) / tot, 2) if tot else 0,
            "voice_match": round(pj / tot, 2) if tot else 0,
            "pid": self.paras[n]["pid"],
        }


def read_parts(key, pattern):
    out = []
    files = sorted(glob.glob(str(vdir(key) / pattern)), key=lambda p: int(re.findall(r"\.(\d+)\.json$", p)[0]))
    for f in files:
        data = json.loads(open(f).read())
        out += data if isinstance(data, list) else data.get("statements") or data.get("exchanges") or []
    return out


def merge_interaction_parts(key):
    """The hearing's Q&A was catalogued in two halves: merge the interaction files."""
    parts = sorted(glob.glob(str(vdir(key) / "extract.interactions.part*.json")))
    if not parts:
        return
    merged = {}
    lists = {k: [] for k in ("friendliest", "most_hostile", "best_questions", "softest_questions", "unanswered", "patterns")}
    temps = []
    for n, f in enumerate(parts, 1):
        d = json.loads(open(f).read())
        for q in d.get("questioners", []):
            if q["name"] in merged:  # same senator in both halves (e.g. a closing follow-up)
                m = merged[q["name"]]
                a, b = m.get("n_exchanges") or 1, q.get("n_exchanges") or 1
                for kk in ("tone_score", "challenge", "quality"):
                    if m.get(kk) is not None and q.get(kk) is not None:
                        m[kk] = round((m[kk] * a + q[kk] * b) / (a + b), 2)
                m["n_exchanges"] = a + b
                for kk in ("focus", "what_they_got", "huang_demeanor"):
                    if q.get(kk):
                        m[kk] = (m.get(kk, "") + " Later: " + q[kk]).strip()
            else:
                merged[q["name"]] = q
        o = d.get("overall", {})
        if o.get("temperature"):
            temps.append(("First half: " if n == 1 else "Second half: ") + o["temperature"])
        for kk in lists:
            lists[kk].append(o.get(kk, []))
    inter = lambda ll: [x for tup in itertools.zip_longest(*ll) for x in tup if x is not None]
    overall = {"temperature": " ".join(temps), **{kk: inter(v) for kk, v in lists.items()}}
    overall["best_questions"] = overall["best_questions"][:12]
    (vdir(key) / "extract.interactions.json").write_text(json.dumps({"questioners": list(merged.values()), "overall": overall}, indent=1))


def run(key):
    ix = Index(key)
    report = {"statements": {"extracted": 0, "verified": 0, "dropped": []}, "qa": {"extracted": 0, "q_verified": 0, "a_verified": 0, "issues": []}}
    hints = []

    statements = []
    for raw_n, raw in enumerate(read_parts(key, "extract.statements.*.json"), 1):
        report["statements"]["extracted"] += 1
        loc = ix.locate(raw.get("quote"), raw.get("pid"))
        if loc and loc["match"] >= 92:
            hints.append({"s": loc["raw"][0], "e": loc["raw"][1], "label": "J", "src": "statement"})
        if not loc or loc["match"] < MIN_SCORE or loc["jensen_share"] < MIN_JENSEN_SHARE:
            report["statements"]["dropped"].append({"pid": raw.get("pid"), "quote": (raw.get("quote") or "")[:120], "why": "quote not found in transcript" if not loc or loc["match"] < MIN_SCORE else f"voice in this span is not Huang's (share {loc['jensen_share']})"})
            continue
        st = {k: raw.get(k) for k in ("claim", "domain", "topic", "type", "importance", "certainty", "self_interest", "checkable", "context")}
        st.update(sid=f"{key}-s{raw_n:03d}", video=key, pid=loc["pid"], quote=loc["text"], start=loc["start"], end=loc["end"], match=loc["match"], voice_match=loc["voice_match"], jensen_share=loc["jensen_share"])
        statements.append(st)
    statements.sort(key=lambda s: s["start"])
    seen, uniq = set(), []
    for s in statements:  # the same span extracted twice
        k = (round(s["start"]), round(s["end"]))
        if k not in seen:
            seen.add(k)
            uniq.append(s)
    statements = uniq  # ids stay tied to the extraction order, so re-running never renumbers
    report["statements"]["verified"] = len(statements)
    save(key, "statements.json", statements, indent=1)

    qa = []
    for raw_n, raw in enumerate(read_parts(key, "extract.qa.*.json"), 1):
        report["qa"]["extracted"] += 1
        ex = {k: raw.get(k) for k in ("questioner", "question", "answer", "topic", "q_type", "q_tone", "q_tone_score", "q_challenge", "q_quality", "a_responsiveness", "a_tone", "a_tone_score", "notable")}
        ql = ix.locate(raw.get("q_quote"), raw.get("q_pid"))
        al = ix.locate(raw.get("a_quote"), raw.get("a_pid")) if raw.get("a_quote") else None
        if ql and ql["match"] >= 92 and ql["raw"][1] - ql["raw"][0] >= 1.5:
            hints.append({"s": ql["raw"][0], "e": ql["raw"][1], "label": "O", "src": "question"})
        if al and al["match"] >= 92 and al["raw"][1] - al["raw"][0] >= 1.5:
            hints.append({"s": al["raw"][0], "e": al["raw"][1], "label": "J", "src": "answer"})
        if not ql or ql["match"] < MIN_SCORE:
            report["qa"]["issues"].append({"q_pid": raw.get("q_pid"), "why": "question quote not found", "quote": (raw.get("q_quote") or "")[:100]})
            continue
        ex.update(qid=f"{key}-q{raw_n:03d}", video=key, q_pid=ql["pid"], q_quote=ql["text"], q_start=ql["start"], q_end=ql["end"], q_match=ql["match"], q_speaker=ql["speaker"], _view_pid=raw.get("q_pid"))
        report["qa"]["q_verified"] += 1
        if ql["jensen_share"] > 0.5:
            report["qa"]["issues"].append({"q_pid": ql["pid"], "why": "question span is attributed to Jensen Huang by the voice labels"})
        if al and al["match"] >= MIN_SCORE and al["jensen_share"] >= MIN_JENSEN_SHARE:
            ex.update(a_pid=al["pid"], a_quote=al["text"], a_start=al["start"], a_end=al["end"], a_match=al["match"], a_voice_match=al["voice_match"])
            ex["latency"] = round(al["raw"][0] - ql["raw"][1], 2)  # pause between question end and answer start
            report["qa"]["a_verified"] += 1
        else:
            ex.update(a_pid=None, a_quote="", a_start=None, a_end=None)
            if raw.get("a_quote"):
                report["qa"]["issues"].append({"q_pid": ql["pid"], "why": "answer quote not verified" + (f" (match {al['match']}, jensen share {al['jensen_share']})" if al else ""), "quote": raw["a_quote"][:100]})
        qa.append(ex)
    qa.sort(key=lambda x: x["q_start"])

    def qid_for(view_pid):
        """Resolve a paragraph id cited by the extractor to the catalogued exchange asked there."""
        if view_pid not in ix.view:
            return None
        s, e = ix.view[view_pid][0], ix.view[view_pid][1]
        hit = [x for x in qa if x.get("_view_pid") == view_pid] or [x for x in qa if s - 2 <= x["q_start"] <= e + 2]
        return hit[0]["qid"] if hit else None

    merge_interaction_parts(key)
    p = vdir(key) / "extract.interactions.json"
    if p.exists():
        d = json.loads(p.read_text())
        for qr in d.get("questioners", []):
            bq = qr.get("best_question") or {}
            if bq.get("q_pid"):
                bq["qid"] = qid_for(bq["q_pid"])
        for kk in ("best_questions", "softest_questions", "unanswered"):
            for item in (d.get("overall") or {}).get(kk, []):
                if isinstance(item, dict) and item.get("q_pid"):
                    item["qid"] = qid_for(item["q_pid"])
        save(key, "interactions.json", d, indent=1)
    for x in qa:
        x.pop("_view_pid", None)
    save(key, "qa.json", qa, indent=1)

    p = vdir(key) / "extract.summary.json"
    if p.exists():
        d = json.loads(p.read_text())
        for t in d.get("internal_tensions", []):
            for side in ("a", "b"):
                loc = ix.locate(t.get(f"{side}_quote"), t.get(f"{side}_pid"))
                if loc and loc["match"] >= MIN_SCORE:
                    t[f"{side}_quote"], t[f"{side}_start"], t[f"{side}_end"], t[f"{side}_pid"] = loc["text"], loc["start"], loc["end"], loc["pid"]
        for q in d.get("notable_quotes", []):
            loc = ix.locate(q.get("quote"), q.get("pid"))
            if loc and loc["match"] >= MIN_SCORE:
                q["quote"], q["start"], q["end"], q["pid"] = loc["text"], loc["start"], loc["end"], loc["pid"]
        for c in d.get("chapters", []):
            if c.get("start_pid") in ix.view:
                c["start"] = ix.view[c["start_pid"]][0]
                n = max(0, bisect.bisect_right(ix.para_starts, c["start"] + 0.01) - 1)
                c["start_pid"] = ix.paras[n]["pid"]
        save(key, "summary.json", d, indent=1)

    save(key, "speaker_hints.json", hints)
    save(key, "alignment_report.json", report, indent=1)
    st, q = report["statements"], report["qa"]
    nv = sum(1 for d in st["dropped"] if "voice" in d["why"])
    print(f"{key}: statements {st['verified']}/{st['extracted']} verified ({len(st['dropped'])} dropped, {nv} on voice) | Q&A {q['q_verified']}/{q['extracted']} questions, {q['a_verified']} answers verified, {len(q['issues'])} issues | hints {len(hints)}")


if __name__ == "__main__":
    keys = sys.argv[1:] or [v["key"] for v in VIDEOS if glob.glob(str(vdir(v["key"]) / "extract.statements.*.json"))]
    for k in keys:
        run(k)
