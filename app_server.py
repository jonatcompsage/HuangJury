#!/usr/bin/env python3
"""HuangJury (Jensen Under Oath) — local app server, with the Judge.

Serves the static app in app/. It takes no claims over HTTP: the Judge page shows rulings that
pipeline/12_judge_claims.py prepared by calling judge() below directly.

The Judge treats a claim as a LEGAL CASE ENTAILMENT problem: the premises are Jensen Huang's
own recorded statements, the hypothesis is the claim, and the question is whether the
hypothesis is entailed by, contradicted by, or independent of the premises. The pipeline
follows the standard shape of that literature (COLIEE-style systems), stage by stage:

  1. Hybrid retrieval cascade
       lexical  — BM25 over each statement's restatement + verbatim quote
       semantic — dense sentence embeddings (BAAI/bge-base-en-v1.5)
       fusion   — reciprocal-rank fusion of the two rankings, dense weighted 3:1 (benchmarked)
       expansion — statements a reviewer marked as conflicting with a retrieved one are added,
                   so that distributed, cross-statement signals reach the judge together
  2. Paragraph-level entailment — a cross-encoder NLI model (DeBERTa-v3) scores every
     retrieved statement against the claim: entails / contradicts / neutral. This is the
     cheap machine signal, shown per statement; it is known to be noisy (see
     pipeline/10_entailment_benchmark.py) and never decides the verdict.
  3. Claim decomposition (neuro-symbolic step) — the model breaks the claim into elements
     (actor, act, state of mind, timing, quantity, obligation, position) and flags negation,
     temporal, numeric and modal qualifiers, which are where entailment systems fail most.
     Each element gets its own finding: admitted / asserted / denied / conflicting /
     not_recalled / not_addressed, with the statements relied on.
  4. A fixed rule turns the element findings into a verdict (rule_verdict). If the judge's
     own verdict disagrees with the rule, the disagreement is reported and confidence drops.
  5. Bench of three (label aggregation) — in "bench" mode three independent rulings run in
     parallel with different prompts: the full ruling, a legal-syllogism second opinion, and a
     ruling on the NEGATED claim. The negation ruling is mapped back (sustained <-> contradicted)
     and the three votes are aggregated by majority; the agreement level sets confidence.
     The negation test doubles as a logical-consistency check.
  6. Guards against the known error classes
       hallucinated facts — every quoted fragment in the ruling is checked against the
                            evidence text; unknown evidence ids are dropped
       temporal / numeric — dates and figures in each statement are extracted with rules and
                            listed for the judge, who must return a dated timeline

What the Judge is not: it has only his words (and reviewers' notes on where they conflict).
It cannot establish facts in dispute and does not make findings of legal guilt.

The API key is read from the ANTHROPIC_API_KEY environment variable or the .ant-api file in
this folder; it never leaves this process. Without a key the route returns stages 1-2 only.

Usage:  .venv/bin/python app_server.py [port] [--lan]      (run_app.sh does this)
        --lan listens on the local network too, so a phone on the same Wi-Fi can open the app.
"""
import json
import os
import pathlib
import re
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent
APP = ROOT / "app"
ANALYSIS = ROOT / "data" / "analysis"
MODEL = "claude-opus-5-5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
CONFLICT = {"contradiction", "reversal", "shift", "tension"}
VERDICTS = ["sustained", "contradicted", "conflicted", "not_established"]
NEGATION_MAP = {"sustained": "contradicted", "contradicted": "sustained", "conflicted": "conflicted", "not_established": "not_established"}
STATUSES = ["admitted", "asserted", "denied", "conceded_false", "conflicting", "not_recalled", "not_addressed"]
KINDS = ["fact", "state_of_mind", "timing", "quantity", "obligation", "position"]
TOK = re.compile(r"[a-z0-9]+")

BASE = """You are a judge in "HuangJury", a tool that tests a claim about NVIDIA CEO Jensen Huang against his own recorded statements from five appearances: Joe Rogan (3 Dec 2025), the GTC keynote (16 Mar 2026), Lex Fridman (23 Mar 2026), Dwarkesh Patel (15 Apr 2026) and a sworn U.S. Senate Banking Committee hearing (3 Dec 2026).

This is an entailment task. The premises are his statements in the evidence. The hypothesis is the claim. You decide what his own words show about the claim.

The evidence
- STATEMENTS are things Huang himself said, each verified against the audio: an id, the appearance and date, whether it was sworn, a plain restatement, the verbatim quote, dates and figures found in it, a consistency grade against the rest of his record (A corroborated … F repeatedly contradicted), and CONFLICTS: reviewed notes on where that statement conflicts with another of his statements.
- EXCHANGES are questions put to him and how he answered, with how responsive the answer was.
- Nothing else is evidence. Questioners' accusations are not evidence. Your own knowledge of events is not evidence: rule only from what is in front of you, and never state a fact that is not in the evidence.

The four verdicts
- "sustained": his own statements affirm the claim (he admits it, asserts it, or says the same thing consistently).
- "contradicted": his own statements say the opposite, consistently, and nothing in his record supports the claim. Use this for claims about what he says, believes or advocates.
- "conflicted": his record has statements on both sides, or his account changed, or reviewed conflicts bear directly on the claim.
- "not_established": his statements do not reach the claim, or reach it only by denial. Use this when the claim alleges a fact about the world (what he knew, did or intended) that he has denied or not addressed and that his own words cannot settle either way.

How to weigh
- Sworn testimony and more recent statements carry more weight than older, unsworn ones.
- A denial is evidence of what he says, not proof the claim is false. An admission against his own interest is strong evidence. "I don't recall" is neither admission nor denial: it is a gap.
- Read negation, qualifiers and scope exactly: "did not believe", "no evidence that", "not to my knowledge", "previous-generation only", "only if the government decides" are not the same as a flat yes or no. Check dates and numbers against each other rather than assuming they agree.
- Where a sworn statement conflicts with an earlier one, both cannot stand, and his words alone do not show which is accurate.
- Never state as fact that he lied, committed an offence, or is guilty or innocent of anything.
- If the claim is not about Huang or NVIDIA, or the evidence is unrelated, the verdict is "not_established" and you say why.

Writing
- Plain, direct, neutral sentences. No adjectives about his character, no speculation about motive.
- Cite evidence by id (senate-s087, senate-q118). Use only ids that appear in the evidence. Quote only words that appear in the evidence.

Style: in everything you write, refer to him by name ("Huang", "Huang's"), not with pronouns ("he", "his", "him")."""

FULL = BASE + """

Your output (full ruling)
1. "claim_analysis": restate the claim as one precise proposition; write its logical "negation" as a sentence; split it into its "elements" — the separate things that must each hold for the claim to be true (who, did or knew what, when, how much, under what duty, or what position he holds). Give each element an id (E1, E2, …) and a kind: fact, state_of_mind, timing, quantity, obligation, or position (what he says / believes / advocates). Note any negation, temporal, numeric or modal ("must", "should", "knew", "intended") qualifier in the claim.
2. "findings": one per element. status = admitted (he concedes the element is true, against his own interest) | asserted (he says it is true) | denied (he says it is not so, and saying so serves his interest or is neutral) | conceded_false (he says it is not so, and saying so is AGAINST his interest: an admission that this part of the claim is wrong) | conflicting (his statements go both ways or changed) | not_recalled | not_addressed. One sentence of explanation and the evidence ids.
3. "timeline": the dated events in the evidence that bear on the claim, in chronological order, each with its evidence ids. Empty if dates do not matter to this claim.
4. "verdict", "confidence" (high / medium / low), "ruling" (one or two sentences answering the claim), "reasoning" (three to six sentences with dates and whether key statements were sworn).
5. "supports" and "undercuts": what in his own words supports the claim and what cuts against it; each point cites at least one id. Either may be empty.
6. "record_gaps": what his statements cannot tell you, and what evidence outside his words would settle it."""

SYLLOGISM = BASE + """

Your output (second opinion by legal syllogism). Reason in three steps and report them briefly:
- "major_premise": what his statements would have to show for this claim to be sustained, and what would contradict it.
- "minor_premise": what the evidence actually shows on those points, with ids.
- then "verdict", "confidence" and a one- or two-sentence "ruling". You have not seen any other judge's ruling."""

NEGATION = BASE + """

Your output (negation test). First write "negation": the logical negation of the claim as one sentence. Then rule on THE NEGATION, not the original claim: give "verdict", "confidence" and a one- or two-sentence "ruling" about the negation. You have not seen any other judge's ruling."""

POINT = {"type": "object", "properties": {"point": {"type": "string"}, "evidence": {"type": "array", "items": {"type": "string"}}}, "required": ["point", "evidence"], "additionalProperties": False}
FULL_SCHEMA = {
    "type": "object",
    "properties": {
        "claim_analysis": {
            "type": "object",
            "properties": {
                "restated": {"type": "string"},
                "negation": {"type": "string"},
                "elements": {"type": "array", "items": {"type": "object", "properties": {"id": {"type": "string"}, "element": {"type": "string"}, "kind": {"type": "string", "enum": KINDS}}, "required": ["id", "element", "kind"], "additionalProperties": False}},
                "qualifiers": {"type": "object", "properties": {"negation": {"type": "boolean"}, "temporal": {"type": "string"}, "numeric": {"type": "string"}, "modal": {"type": "string"}}, "required": ["negation", "temporal", "numeric", "modal"], "additionalProperties": False},
            },
            "required": ["restated", "negation", "elements", "qualifiers"],
            "additionalProperties": False,
        },
        "findings": {"type": "array", "items": {"type": "object", "properties": {"element": {"type": "string"}, "status": {"type": "string", "enum": STATUSES}, "note": {"type": "string"}, "evidence": {"type": "array", "items": {"type": "string"}}}, "required": ["element", "status", "note", "evidence"], "additionalProperties": False}},
        "timeline": {"type": "array", "items": {"type": "object", "properties": {"when": {"type": "string"}, "what": {"type": "string"}, "evidence": {"type": "array", "items": {"type": "string"}}}, "required": ["when", "what", "evidence"], "additionalProperties": False}},
        "verdict": {"type": "string", "enum": VERDICTS},
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
        "ruling": {"type": "string"},
        "reasoning": {"type": "string"},
        "supports": {"type": "array", "items": POINT},
        "undercuts": {"type": "array", "items": POINT},
        "record_gaps": {"type": "string"},
    },
    "required": ["claim_analysis", "findings", "timeline", "verdict", "confidence", "ruling", "reasoning", "supports", "undercuts", "record_gaps"],
    "additionalProperties": False,
}
SYLLOGISM_SCHEMA = {
    "type": "object",
    "properties": {"major_premise": {"type": "string"}, "minor_premise": {"type": "string"}, "verdict": {"type": "string", "enum": VERDICTS}, "confidence": {"type": "string", "enum": ["high", "medium", "low"]}, "ruling": {"type": "string"}},
    "required": ["major_premise", "minor_premise", "verdict", "confidence", "ruling"],
    "additionalProperties": False,
}
NEGATION_SCHEMA = {
    "type": "object",
    "properties": {"negation": {"type": "string"}, "verdict": {"type": "string", "enum": VERDICTS}, "confidence": {"type": "string", "enum": ["high", "medium", "low"]}, "ruling": {"type": "string"}},
    "required": ["negation", "verdict", "confidence", "ruling"],
    "additionalProperties": False,
}

MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
DATE_RX = re.compile(rf"\b(?:(?:{MONTHS})(?: \d{{1,2}})?,? (?:of )?(?:19|20)\d{{2}}|(?:early|late|mid|end of|beginning of|sometime in|around|in|since|before|after) (?:19|20)\d{{2}}|(?:19|20)\d{{2}}|(?:{MONTHS}) \d{{1,2}}(?:st|nd|rd|th)?)\b", re.I)
NUM_RX = re.compile(r"(?:\$\s?\d[\d,.]*(?:\s?(?:trillion|billion|million|thousand|[bmk]))?|\b\d[\d,.]*\s?(?:trillion|billion|million|thousand|percent|%|x|times|days|weeks|months|years|chips|servers|gigawatts?|megawatts?)\b|\b(?:tens|hundreds) of (?:billions|millions|thousands)\b)", re.I)


def rule_verdict(elements, findings):
    """Stage 4: a fixed rule over the element findings (the symbolic half of the pipeline)."""
    kind = {e["id"]: e["kind"] for e in elements}
    st = [(f["status"], kind.get(f["element"], "fact")) for f in findings]
    if not st:
        return "not_established"
    if any(s == "conflicting" for s, _ in st):
        return "conflicted"
    if all(s in ("admitted", "asserted") for s, _ in st):
        return "sustained"
    if any(s == "conceded_false" for s, _ in st):  # his own admission that part of the claim is wrong
        return "contradicted"
    denied = [k for s, k in st if s == "denied"]
    if denied:  # a denied position contradicts a claim about his position; a denied fact stays unproven
        return "contradicted" if all(k == "position" for k in denied) else "not_established"
    return "not_established"


class Corpus:
    """Statements, Q&A, their embeddings and a BM25 index, loaded once."""

    def __init__(self):
        data = json.loads((APP / "data" / "data.json").read_text())
        self.videos = {v["key"]: v for v in data["videos"]}
        self.anchor = data["meta"]["anchor"]
        self.st = {s["sid"]: s for s in data["statements"]}
        self.qa = {q["qid"]: q for q in data["qa"]}
        ids = json.loads((ANALYSIS / "embedding_ids.json").read_text())
        E = np.load(ANALYSIS / "embeddings.npy")
        keep = [i for i, sid in enumerate(ids) if sid in self.st]
        self.s_ids, self.s_E = [ids[i] for i in keep], E[keep]
        qids = json.loads((ANALYSIS / "qa_embedding_ids.json").read_text())
        QE = np.load(ANALYSIS / "qa_embeddings.npy")
        keepq = [i for i, qid in enumerate(qids) if qid in self.qa]
        self.q_ids, self.q_E = [qids[i] for i in keepq], QE[keepq]
        # BM25 (k1 = 1.5, b = 0.75) over restatement + quote
        docs = [TOK.findall((self.st[s]["claim"] + " " + self.st[s]["quote"]).lower()) for s in self.s_ids]
        self.doc_tf = [Counter(d) for d in docs]
        self.doc_len = np.array([len(d) for d in docs], dtype=float)
        df = Counter(t for tf in self.doc_tf for t in tf)
        n = len(docs)
        self.idf = {t: float(np.log(1 + (n - c + 0.5) / (c + 0.5))) for t, c in df.items()}
        self._emb = self._nli = None
        self._lock = threading.Lock()

    def bm25(self, text):
        q = [t for t in TOK.findall(text.lower()) if t in self.idf]
        avg = self.doc_len.mean()
        out = np.zeros(len(self.s_ids))
        for i, tf in enumerate(self.doc_tf):
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * self.doc_len[i] / avg))
            out[i] = s
        return out

    def models(self):
        with self._lock:
            if self._emb is None:
                from sentence_transformers import CrossEncoder, SentenceTransformer

                self._emb = SentenceTransformer("BAAI/bge-base-en-v1.5")
                self._nli = CrossEncoder("cross-encoder/nli-deberta-v3-base")
        return self._emb, self._nli

    def retrieve(self, claim, n_statements=26, n_qa=8, n_partners=8):  # also used for questions
        emb, nli = self.models()
        with self._lock:
            q = emb.encode([QUERY_PREFIX + claim], normalize_embeddings=True, show_progress_bar=False)[0]
        dense, lex = self.s_E @ q, self.bm25(claim)
        r_dense, r_lex = np.argsort(np.argsort(-dense)), np.argsort(np.argsort(-lex))
        # reciprocal-rank fusion, with a small edge for sworn and important statements
        boost = np.array([0.001 * (self.st[s].get("importance") or 3) + (0.002 if self.st[s]["video"] == self.anchor else 0) for s in self.s_ids])
        # dense-weighted: on this corpus embeddings alone out-recall an equal-weight fusion
        # (pipeline/10_entailment_benchmark.py); BM25 stays in for exact names and numbers.
        rrf = 3 / (60 + r_dense) + 1 / (60 + r_lex) + boost
        order = np.argsort(-rrf)[:n_statements]
        picked = [self.s_ids[i] for i in order]
        info = {self.s_ids[i]: {"dense": round(float(dense[i]), 3), "bm25": round(float(lex[i]), 2), "rank_dense": int(r_dense[i]) + 1, "rank_bm25": int(r_lex[i]) + 1} for i in order}
        extra = []
        for sid in picked[:14]:
            for r in self.st[sid].get("rel") or []:
                if r["kind"] in CONFLICT and r["sid"] in self.st and r["sid"] not in picked and r["sid"] not in extra:
                    extra.append(r["sid"])
        picked += extra[:n_partners]
        # stage 2: paragraph-level entailment of the claim by each statement
        with self._lock:
            probs = nli.predict([(self.st[s]["claim"], claim) for s in picked], apply_softmax=True, batch_size=32, show_progress_bar=False)
        for s, p in zip(picked, probs):  # label order: contradiction, entailment, neutral
            info.setdefault(s, {"expanded": True}).update(nli_contra=round(float(p[0]), 3), nli_entail=round(float(p[1]), 3))
        qs = self.q_E @ q
        qpicked = [self.q_ids[i] for i in np.argsort(-qs)[:n_qa] if qs[i] >= 0.5]
        return picked, qpicked, info

    def evidence_text(self, sids, qids):
        lines = ["STATEMENTS"]
        for sid in sids:
            s, v = self.st[sid], self.videos[self.st[sid]["video"]]
            sworn = "SWORN" if s["video"] == self.anchor else "not sworn"
            lines.append(f"\n[{sid}] {v['label']}, {v['date']} ({sworn}; {v['venue']}). Type: {s.get('type')}. Certainty: {s.get('certainty')}. Consistency grade: {s.get('grade')}.")
            lines.append(f"  Restated: {s['claim']}")
            lines.append(f"  Quote: \"{s['quote']}\"")
            if s.get("context"):
                lines.append(f"  Context: {s['context']}")
            text = s["quote"] + " " + s["claim"]
            dates, nums = sorted(set(m.group(0).lower() for m in DATE_RX.finditer(text))), sorted(set(m.group(0).lower() for m in NUM_RX.finditer(text)))
            if dates or nums:
                lines.append(f"  Dates mentioned: {', '.join(dates) or 'none'}. Figures mentioned: {', '.join(nums) or 'none'}.")
            for r in s.get("rel") or []:
                if r["kind"] in CONFLICT and r.get("note"):
                    lines.append(f"  CONFLICT ({r['kind']}, severity {r.get('sev')}) with [{r['sid']}]: {r['note']}")
        if qids:
            lines.append("\nEXCHANGES")
        for qid in qids:
            x, v = self.qa[qid], self.videos[self.qa[qid]["video"]]
            sworn = "SWORN" if x["video"] == self.anchor else "not sworn"
            lines.append(f"\n[{qid}] {v['label']}, {v['date']} ({sworn}). Asked by {x['questioner']}: {x['question']}")
            lines.append(f"  His answer ({x.get('a_responsiveness')}): {x.get('answer') or 'no answer'}")
            if x.get("a_quote"):
                lines.append(f"  Quote: \"{x['a_quote']}\"")
        return "\n".join(lines)

    def quote_check(self, ruling, sids, qids):
        """Hallucination guard: every quoted fragment in the ruling must occur in the evidence."""
        norm = lambda t: " ".join(TOK.findall(t.lower()))
        hay = norm(" ".join(self.st[s]["quote"] + " " + self.st[s]["claim"] + " " + (self.st[s].get("context") or "") + " " + " ".join(r.get("note") or "" for r in self.st[s].get("rel") or []) for s in sids)
                   + " " + " ".join((self.qa[q].get("a_quote") or "") + " " + (self.qa[q].get("q_quote") or "") + " " + (self.qa[q].get("answer") or "") + " " + (self.qa[q].get("question") or "") for q in qids))
        text = json.dumps(ruling, ensure_ascii=False)
        frags = {m.group(1) or m.group(2) for m in re.finditer(r"(?<![A-Za-z0-9])'([^']{12,200})'(?![A-Za-z0-9])|\\\"([^\\\"]{12,200})\\\"", text)}
        # text that merely sits between two separate quotes begins or ends with a space or bracket: skip it
        frags = [f for f in frags if len(f.split()) >= 3 and f == f.strip() and f[0] not in "(,;." and not re.search(r"\([a-z]+-[sq]\d{3}", f)]
        # an elided quote ('first part … second part') is checked part by part
        missing = [f for f in frags if any(norm(part) not in hay for part in re.split(r"…|\.\.\.", f) if len(part.split()) >= 3)]
        return {"quoted": len(frags), "found": len(frags) - len(missing), "missing": missing[:8]}


def api_key():
    k = os.environ.get("ANTHROPIC_API_KEY")
    if k:
        return k
    p = ROOT / ".ant-api"
    return p.read_text().strip() if p.exists() else None


def ask(system, schema, claim, evidence, effort):
    """One structured ruling from Claude. Returns (parsed, usage)."""
    import anthropic

    key = api_key()
    client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
    request = dict(
        model=MODEL,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": f"CLAIM\n{claim}\n\nEVIDENCE (retrieved by lexical and semantic search over all 704 statements, plus statements reviewers marked as conflicting with them)\n{evidence}"}],
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    )
    try:
        # Server-side fallbacks: if a safety classifier declines, the API re-runs the request on a fallback model.
        resp = client.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **request)
    except anthropic.BadRequestError:
        resp = client.messages.create(**request)  # e.g. fallbacks not available to this key
    if resp.stop_reason == "refusal":
        raise RuntimeError("The model declined to rule on this claim.")
    if resp.stop_reason == "max_tokens":
        raise RuntimeError("The ruling was cut off; try a narrower claim.")
    text = next(b.text for b in resp.content if b.type == "text")
    return json.loads(text), {"model": resp.model, "input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}


def judge(corpus, claim, mode):
    sids, qids, info = corpus.retrieve(claim)
    out = {"claim": claim, "mode": mode, "evidence": {"statements": sids, "qa": qids, "signals": info}}
    if not api_key():
        out["note"] = "No Anthropic API key found (.ant-api or ANTHROPIC_API_KEY), so there is no written ruling — only the retrieved evidence and the machine entailment scores."
        return out
    evidence = corpus.evidence_text(sids, qids)
    jobs = {"full": (FULL, FULL_SCHEMA, "high")}
    if mode == "bench":
        jobs["syllogism"] = (SYLLOGISM, SYLLOGISM_SCHEMA, "medium")
        jobs["negation"] = (NEGATION, NEGATION_SCHEMA, "medium")
    results, errors = {}, {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {name: pool.submit(ask, system, schema, claim, evidence, effort) for name, (system, schema, effort) in jobs.items()}
        for name, fut in futures.items():
            try:
                results[name] = fut.result()
            except Exception as e:
                errors[name] = e
    if "full" not in results:
        raise errors["full"]
    ruling, usage = results["full"]
    known = set(sids) | set(qids)
    for side in ("supports", "undercuts", "findings", "timeline"):
        for p in ruling.get(side, []):
            p["evidence"] = [e for e in p.get("evidence", []) if e in known]
    for side in ("supports", "undercuts"):
        ruling[side] = [p for p in ruling[side] if p["evidence"]]
    rv = rule_verdict(ruling["claim_analysis"]["elements"], ruling["findings"])
    votes = [{"judge": "Full ruling", "verdict": ruling["verdict"], "confidence": ruling["confidence"], "ruling": ruling["ruling"]}]
    usage_all = [usage]
    if "syllogism" in results:
        s, u = results["syllogism"]
        votes.append({"judge": "Second opinion (legal syllogism)", "verdict": s["verdict"], "confidence": s["confidence"], "ruling": s["ruling"], "major_premise": s["major_premise"], "minor_premise": s["minor_premise"]})
        usage_all.append(u)
    neg = None
    if "negation" in results:
        n, u = results["negation"]
        neg = {"negation": n["negation"], "verdict_on_negation": n["verdict"], "implies": NEGATION_MAP[n["verdict"]], "ruling": n["ruling"], "consistent": NEGATION_MAP[n["verdict"]] == ruling["verdict"]}
        votes.append({"judge": "Negation test (ruled on the opposite claim)", "verdict": neg["implies"], "confidence": n["confidence"], "ruling": n["ruling"]})
        usage_all.append(u)
    tally = Counter(v["verdict"] for v in votes)
    top, top_n = tally.most_common(1)[0]
    if top_n == 1 and len(votes) > 1:  # no majority: the full ruling stands, flagged as a split bench
        top = ruling["verdict"]
    agree = tally[top]
    rule_ok = rv == top
    conf = ruling["confidence"] if len(votes) == 1 else ("high" if agree == len(votes) and rule_ok else "medium" if agree >= 2 else "low")
    if len(votes) == 1 and not rule_ok and conf == "high":
        conf = "medium"
    out.update(
        ruling=ruling,
        panel={"verdict": top, "confidence": conf, "votes": votes, "agreement": f"{agree} of {len(votes)}", "split": agree < 2 and len(votes) > 1,
               "failed": {k: str(v)[:160] for k, v in errors.items()}},
        checks={"rule_verdict": rv, "rule_agrees": rule_ok, "negation": neg, "quotes": corpus.quote_check(ruling, sids, qids)},
        usage={"model": usage["model"], "calls": len(usage_all), "input_tokens": sum(u["input_tokens"] for u in usage_all), "output_tokens": sum(u["output_tokens"] for u in usage_all)},
    )
    return out


class Handler(SimpleHTTPRequestHandler):
    corpus = None

    def log_message(self, fmt, *args):
        if "/api/" in (args[0] if args else ""):
            super().log_message(fmt, *args)

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/api/status":
            return self._json(200, {"judge": True, "ruling": bool(api_key()), "model": MODEL})
        return super().do_GET()

    def do_POST(self):
        # The Judge page shows rulings prepared offline (pipeline/12_judge_claims.py). The app makes no API calls.
        return self._json(404, {"error": "This app does not take claims. The Judge's rulings are prepared with pipeline/12_judge_claims.py."})


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    port = int(args[0]) if args else 8777
    lan = "--lan" in sys.argv  # also listen on the local network, so a phone on the same Wi-Fi can open the app
    httpd = ThreadingHTTPServer(("0.0.0.0" if lan else "127.0.0.1", port), partial(Handler, directory=str(APP)))
    print(f"HuangJury → http://localhost:{port}   (static app; the Judge page shows saved rulings and makes no API calls)", flush=True)
    if lan:
        import socket

        try:
            probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            probe.connect(("10.255.255.255", 1))  # no packet is sent; this only picks the outgoing interface
            ip = probe.getsockname()[0]
            probe.close()
        except OSError:
            ip = "<this computer's IP address>"
        print(f"On your phone (same Wi-Fi): http://{ip}:{port}/#mobile   — anyone on this network can open it. Nothing in the app uses your API key.", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
