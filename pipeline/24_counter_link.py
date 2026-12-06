#!/usr/bin/env python3
"""Step 24 — propose links between outside counterpoints and the record, and write them as review queues.

Nothing here decides anything. A model's similarity or NLI score only chooses which pairs a reviewer reads, and in
what order (pipeline/prompts/counter_adjudicate.md). Three stages, run in this order:

  statements   counterpoint  x  one of Huang's 704 statements
  questions    counterpoint  x  one of the hearing's 287 exchanges (uses the reviewed statement links)
  judge        counterpoint  x  one element of one of the ten Judge rulings (uses the reviewed statement links)

Candidates come from several sources, because a similarity threshold alone is useless in this corpus (hundreds of
claims sit above 0.58 of any one): nearest neighbours by meaning, keyword overlap for names and numbers, a clip the
point reacts to, and a sweep of the three focus areas. Pairs already reviewed are never queued again; items carry
a stable key, so answers never depend on queue numbers.

Usage:  .venv/bin/python pipeline/24_counter_link.py statements|questions|judge [--cap N] [--new]
"""
import argparse
import hashlib
import json
import math
import re
from collections import Counter, defaultdict

import numpy as np

import counter_scoring as cs
from counter_common import ANALYSIS, ANCHOR, BY_KEY, CAN, CBY, COUNTER, ROOT, cdir, cjson, cnpy, fmt_ts, jread

QUEUE = CAN / "queue"
TOK = re.compile(r"[a-z0-9]+")
FOCUS = {
    "clearance": r"clearance|classified|defensive briefing|counter.?intelligence|briefing",
    "relationship": r"alice|relationship|affair|unfaithful",
    "company": r"\bboard\b|general counsel|disclos|10-?q|annual report|succession|resign",
}
ST_ALLOWED = ["contradicts", "undermines", "disputes", "supports", "context", "echo", "unrelated"]


def all_points():
    """Verified points that could carry weight. Rhetoric, predictions, speculation and open questions never count
    (counter_scoring.BASIS, MODE_W), so no reviewer's time is spent on them."""
    pts = []
    for c in COUNTER:
        pts += [p for p in jread(cdir(c["key"]) / "points.json", []) if cs.BASIS.get(p["basis"], ("N",))[0] != "N" and p["mode"] in cs.MODE_W]
    return pts


ONLY = None  # with --new: the pids added since the last full statements run; other points are not queued again


def only_new(stage):
    """--new: restrict a stage to points added by a supplementary reading. The statements stage works the set out
    (points with no saved embedding) and saves it; the later stages reuse it."""
    global ONLY
    f = CAN / "new_pids.json"
    if stage == "statements":
        old = set(json.loads((CAN / "point_embedding_ids.json").read_text()))
        ONLY = {p["pid"] for p in all_points()} - old
        if ONLY:
            cjson(f, sorted(ONLY))
        else:  # a second run after the embeddings were saved: keep the set worked out the first time
            ONLY = set(jread(f, []))
    else:
        ONLY = set(jread(f, []))
    print(f"--new: {len(ONLY)} new points")


def reviewed_keys():
    links = jread(CAN / "links.json", {})
    return {r["key"] for k in ("statement", "question", "judge") for r in links.get(k, [])}, links


def models():
    from sentence_transformers import CrossEncoder, SentenceTransformer
    return SentenceTransformer("BAAI/bge-base-en-v1.5"), CrossEncoder("cross-encoder/nli-deberta-v3-base")


def encode(emb, texts):
    return emb.encode(texts, normalize_embeddings=True, batch_size=64, show_progress_bar=False).astype(np.float32)


def selfcheck(emb, d):
    """New embeddings must live in the same space as the stored ones: re-encode 20 stored claims."""
    ids = json.loads((ANALYSIS / "embedding_ids.json").read_text())
    E = np.load(ANALYSIS / "embeddings.npy")
    by = {s["sid"]: s for s in d["statements"]}
    pick = list(range(0, len(ids), max(1, len(ids) // 20)))[:20]
    R = encode(emb, [by[ids[i]]["claim"] for i in pick])
    worst = float(min(R[k] @ E[i] for k, i in enumerate(pick)))
    assert worst >= 0.9999, f"embedding self-check failed: cosine {worst:.5f} to the stored rows"
    return ids, E


class BM25:
    def __init__(self, docs):
        self.tf = [Counter(TOK.findall(t.lower())) for t in docs]
        self.len = np.array([sum(c.values()) for c in self.tf], dtype=float)
        self.avg = float(self.len.mean())
        df = Counter(t for c in self.tf for t in c)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def score(self, text):
        q = set(TOK.findall(text.lower()))
        out = np.zeros(len(self.tf))
        for i, c in enumerate(self.tf):
            s = 0.0
            for t in q:
                f = c.get(t)
                if f:
                    s += self.idf[t] * f * 2.5 / (f + 1.5 * (0.25 + 0.75 * self.len[i] / self.avg))
            out[i] = s
        return out


def context_of(p, pad=2, words=90):
    units = jread(cdir(p["video"]) / "units.json")
    a, b = max(0, p["u0"] - pad), min(len(units) - 1, p["u1"] + pad)
    return " ".join(" ".join(u["text"] for u in units[a:b + 1]).split()[:words])


def point_view(p):
    c = CBY[p["video"]]
    return {"pid": p["pid"], "source": f"{c['channel']}: {c['title']}", "date": c["date"], "when": p["when"], "format": p["format"],
            "at": fmt_ts(p["start"]), "speaker": p.get("speaker_name") or p.get("speaker"), "role": p.get("role"), "party": p["party"],
            "point": p["point"], "quote": p["quote"], "basis": p["basis"], "basis_detail": p.get("basis_detail"), "mode": p["mode"],
            "stance": p["stance"], "context": context_of(p)}


def write_parts(stage, items, per=110):
    QUEUE.mkdir(parents=True, exist_ok=True)
    for f in QUEUE.glob(f"{stage}_part*.json"):
        f.unlink()
    parts = [items[i:i + per] for i in range(0, len(items), per)]
    for k, part in enumerate(parts, 1):
        for n, it in enumerate(part):
            it["n"] = n
        qid = hashlib.sha1("|".join(it["key"] for it in part).encode()).hexdigest()[:10]
        cjson(QUEUE / f"{stage}_part{k}.json", {"stage": stage, "queue_id": qid, "items": part}, indent=1)
    print(f"{stage}: {len(items)} items in {len(parts)} part(s) under {QUEUE.relative_to(ROOT)}")


# ------------------------------------------------------------------ statements
def stage_statements(cap):
    d = cs.load_base()
    pts = all_points()
    done, _ = reviewed_keys()
    emb, nli = models()
    ids, E = selfcheck(emb, d)
    by = {s["sid"]: s for s in d["statements"]}
    sts = [by[i] for i in ids]
    hearing = np.array([s["video"] == ANCHOR for s in sts])
    P = encode(emb, [p["point"] for p in pts])
    sim = P @ E.T
    bm = BM25([s["claim"] + " " + s["quote"] for s in sts])
    cand = defaultdict(lambda: {"why": set(), "sim": 0.0})

    def add(pi, si, why):
        c = cand[(pi, si)]
        c["why"].add(why)
        c["sim"] = float(sim[pi, si])

    hidx = np.where(hearing)[0]
    for pi, p in enumerate(pts):
        for si in np.argsort(-sim[pi])[:3]:
            add(pi, int(si), "knn")
        for si in hidx[np.argsort(-sim[pi, hidx])[:2]]:
            add(pi, int(si), "knn")
        b = bm.score(p["point"] + " " + p["quote"])
        for si in np.argsort(-b)[:2]:
            if b[si] > 0 and sim[pi, si] >= 0.45:
                add(pi, int(si), "keyword")
    # the clip a point reacts to: the statement Huang was making at that moment of the replayed recording
    for pi, p in enumerate(pts):
        if not p.get("clip_ref"):
            continue
        rep = {r["u"]: r for r in jread(cdir(p["video"]) / "replay.json", [])}
        for u in range(p["clip_ref"][0], p["clip_ref"][1] + 1):
            r = rep.get(u)
            if not r:
                continue
            for si, s in enumerate(sts):
                if s["video"] == r["key"] and s["start"] - 20 <= r["t"] <= s["end"] + 20:
                    add(pi, si, "clip")
    # the three focus areas: every hearing statement there gets its closest points looked at
    focus_sids = set()
    for si in hidx:
        s = sts[si]
        if any(re.search(rx, s["claim"] + " " + s["quote"], re.I) for rx in FOCUS.values()):
            focus_sids.add(s["sid"])
            for pi in np.argsort(-sim[:, si])[:5]:
                if sim[pi, si] >= 0.45:
                    add(int(pi), int(si), "focus")
    # every hearing statement: its single closest point, if close
    for si in hidx:
        pi = int(np.argmax(sim[:, si]))
        if sim[pi, si] >= 0.6:
            add(pi, int(si), "cover")
    rows = []
    for (pi, si), c in cand.items():
        p, s = pts[pi], sts[si]
        key = f"{p['pid']}|{s['sid']}"
        if key in done or (ONLY is not None and p["pid"] not in ONLY):
            continue
        pr = c["sim"] + 0.15 * ("clip" in c["why"]) + 0.05 * ("focus" in c["why"]) + 0.05 * bool(hearing[si]) + 0.03 * ("keyword" in c["why"]) + 0.01 * p["importance"] + 0.01 * (s.get("importance") or 3)
        rows.append((pr, pi, si, c))
    rows.sort(key=lambda r: -r[0])
    total = len(rows)
    rows = rows[:cap]
    pairs = [(sts[si]["claim"], pts[pi]["point"]) for _, pi, si, _ in rows]
    pr1 = nli.predict(pairs, apply_softmax=True, batch_size=32) if pairs else []
    pr2 = nli.predict([(b, a) for a, b in pairs], apply_softmax=True, batch_size=32) if pairs else []
    items = []
    for k, (prio, pi, si, c) in enumerate(rows):
        p, s = pts[pi], sts[si]
        v = BY_KEY[s["video"]]
        allowed = [r for r in ST_ALLOWED if not (r == "contradicts" and s["type"] == "non_answer") and not (r == "echo" and p["when"] == "before")]
        items.append({"key": f"{p['pid']}|{s['sid']}", "why": sorted(c["why"]), "similarity": round(c["sim"], 3),
                      "nli_contradiction": round(float(max(pr1[k][0], pr2[k][0])), 2), "nli_entailment": round(float(max(pr1[k][1], pr2[k][1])), 2),
                      "point": point_view(p),
                      "statement": {"sid": s["sid"], "video": v["label"], "date": v["date"], "sworn": s["video"] == ANCHOR, "claim": s["claim"], "quote": s["quote"],
                                    "context": s.get("context"), "type": s["type"], "topic": s["topic"], "checkable": s.get("checkable"), "allowed": allowed}})
    # reviewers see the closest and the clip-linked pairs first; parts mix sources so no reviewer gets only one video
    write_parts("statements", items)
    by_why = Counter(w for it in items for w in it["why"])
    sims = [it["similarity"] for it in items]
    print(f"points {len(pts)}; candidates {total}, queued {len(items)} (cap {cap}); by source {dict(by_why)}; focus statements {len(focus_sids)}; "
          f"similarity min/median/max {min(sims):.2f}/{sorted(sims)[len(sims) // 2]:.2f}/{max(sims):.2f}; hearing statements with a queued link {len({it['statement']['sid'] for it in items if it['statement']['sworn']})} of {int(hearing.sum())}")
    cnpy(CAN / "point_embeddings.npy", P)
    cjson(CAN / "point_embedding_ids.json", [p["pid"] for p in pts])


# ------------------------------------------------------------------ questions
def stage_questions(cap):
    d = cs.load_base()
    pts = all_points()
    pby = {p["pid"]: p for p in pts}
    done, links = reviewed_keys()
    qids = json.loads((ANALYSIS / "qa_embedding_ids.json").read_text())
    QE = np.load(ANALYSIS / "qa_embeddings.npy")
    qa = {x["qid"]: x for x in d["qa"]}
    keep = [i for i, q in enumerate(qids) if qa[q]["video"] == ANCHOR]
    hq = [qa[qids[i]] for i in keep]
    QE = QE[keep]
    P = np.load(CAN / "point_embeddings.npy")
    prow_ids = json.loads((CAN / "point_embedding_ids.json").read_text())
    pid_row = {p: i for i, p in enumerate(prow_ids)}
    cand = defaultdict(lambda: {"why": set(), "sim": 0.0})
    sim = P @ QE.T
    qrow = {x["qid"]: i for i, x in enumerate(hq)}

    def add(pid, qid, why):
        if pid not in pid_row or qid not in qrow:
            return
        c = cand[(pid, qid)]
        c["why"].add(why)
        c["sim"] = float(sim[pid_row[pid], qrow[qid]])

    for p in pts:
        r = pid_row.get(p["pid"])
        if r is None:
            continue
        for qi in np.argsort(-sim[r])[:2]:
            if sim[r, qi] >= 0.55:
                add(p["pid"], hq[qi]["qid"], "knn")
    for qi, x in enumerate(hq):
        for r in np.argsort(-sim[:, qi])[:2]:
            if sim[r, qi] >= 0.6:
                add(prow_ids[r], x["qid"], "knn")
    # a point already linked to something Huang said in answer to this question
    ex_of, _ = cs.exchange_map(d, ANCHOR)
    for row in links.get("statement", []):
        if row.get("final", {}).get("relation") in ("contradicts", "undermines", "disputes", "supports"):
            pid, sid = row["key"].split("|")
            if sid in ex_of:
                add(pid, ex_of[sid], "answer")
    # a point reacting to a replayed clip of the question
    for p in pts:
        if not p.get("clip_ref"):
            continue
        rep = {r["u"]: r for r in jread(cdir(p["video"]) / "replay.json", [])}
        for u in range(p["clip_ref"][0], p["clip_ref"][1] + 1):
            r = rep.get(u)
            if r and r["key"] == ANCHOR:
                for x in hq:
                    if x["q_start"] - 10 <= r["t"] <= (x.get("a_end") or x["q_end"]) + 10:
                        add(p["pid"], x["qid"], "clip")
    rows = []
    for (pid, qid), c in cand.items():
        key = f"{pid}|{qid}"
        if key in done or (ONLY is not None and pid not in ONLY):
            continue
        rows.append((c["sim"] + 0.2 * ("answer" in c["why"]) + 0.15 * ("clip" in c["why"]) + 0.01 * pby[pid]["importance"], pid, qid, c))
    rows.sort(key=lambda r: -r[0])
    total, rows = len(rows), rows[:cap]
    items = []
    for _, pid, qid, c in rows:
        x = qa[qid]
        items.append({"key": f"{pid}|{qid}", "why": sorted(c["why"]), "similarity": round(c["sim"], 3), "point": point_view(pby[pid]),
                      "exchange": {"qid": qid, "questioner": x["questioner"], "at": fmt_ts(x["q_start"]), "question": x["question"], "q_quote": x.get("q_quote"),
                                   "q_type": x.get("q_type"), "q_tone": x.get("q_tone"), "answer": x.get("answer"), "a_quote": x.get("a_quote"),
                                   "a_responsiveness": x.get("a_responsiveness")}})
    write_parts("questions", items)
    print(f"candidates {total}, queued {len(items)} (cap {cap}); by source {dict(Counter(w for it in items for w in it['why']))}; exchanges covered {len({it['exchange']['qid'] for it in items})} of {len(hq)}")


# ------------------------------------------------------------------ judge
def stage_judge(cap):
    pts = all_points()
    pby = {p["pid"]: p for p in pts}
    done, links = reviewed_keys()
    emb, _ = models()
    P = np.load(CAN / "point_embeddings.npy")
    prow = json.loads((CAN / "point_embedding_ids.json").read_text())
    linked = defaultdict(set)  # sid -> points with a reviewed, non-neutral link
    for row in links.get("statement", []):
        if row.get("final", {}).get("relation") in ("contradicts", "undermines", "disputes", "supports"):
            pid, sid = row["key"].split("|")
            linked[sid].add(pid)
    idx = json.loads((ROOT / "app" / "data" / "judge" / "index.json").read_text())
    claims = idx["claims"] if isinstance(idx, dict) else idx
    items = []
    for cl in claims:
        r = json.loads((ROOT / "app" / "data" / "judge" / f"{cl['id']}.json").read_text())
        R = r["ruling"]
        els = R["claim_analysis"]["elements"]
        find = {f["element"]: f for f in R["findings"]}
        Q = encode(emb, [f"{R['claim_analysis']['restated']} {e['element']}" for e in els])
        sim = Q @ P.T
        for ei, e in enumerate(els):
            f = find.get(e["id"], {})
            cands = {}
            for sid in f.get("evidence") or []:
                for pid in linked.get(sid, ()):
                    cands[pid] = ("evidence", float(sim[ei, prow.index(pid)]) if pid in prow else 0.0)
            for pi in np.argsort(-sim[ei])[:4]:
                if sim[ei, pi] >= 0.55:
                    cands.setdefault(prow[pi], ("knn", float(sim[ei, pi])))
            for pid, (why, s) in cands.items():
                key = f"{pid}|{cl['id']}|{e['id']}"
                if key in done or pid not in pby:
                    continue
                items.append({"key": key, "why": [why], "similarity": round(s, 3), "point": point_view(pby[pid]),
                              "claim": {"id": cl["id"], "claim": r["claim"], "restated": R["claim_analysis"]["restated"], "element_id": e["id"], "element": e["element"],
                                        "kind": e["kind"], "huang_status": f.get("status"), "huang_note": f.get("note"), "saved_verdict": r["panel"]["verdict"]}})
    items.sort(key=lambda it: -(it["similarity"] + (0.2 if it["why"] == ["evidence"] else 0)))
    if ONLY is not None:
        items = [it for it in items if it["key"].split("|")[0] in ONLY]
    total, items = len(items), items[:cap]
    write_parts("judge", items)
    print(f"candidates {total}, queued {len(items)} (cap {cap}); claims covered {len({it['claim']['id'] for it in items})} of {len(claims)}")


def stage_origins():
    """Input for the origin registry (pipeline/prompts/counter_origins.md): every point that rests on reporting or a record."""
    rows = [{"pid": p["pid"], "video": p["video"], "channel": p["channel"], "date": CBY[p["video"]]["date"], "speaker": p.get("speaker_name") or p.get("speaker"),
             "point": p["point"], "quote": p["quote"], "basis": p["basis"], "basis_detail": p.get("basis_detail"), "context": context_of(p, words=70)}
            for p in all_points() if p["basis"] in ("cites_record", "own_reporting", "relayed_reporting")]
    cjson(CAN / "points_for_origins.json", rows, indent=1)
    print(f"{len(rows)} reporting-based points written for the origin registry")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["origins", "statements", "questions", "judge"])
    ap.add_argument("--cap", type=int)
    ap.add_argument("--new", action="store_true", help="only points added since the last full statements run")
    a = ap.parse_args()
    pending = [f.name for f in (CAN / "review").glob("*.json")] if (CAN / "review").exists() else []
    assert not pending, f"review answers not yet collected ({pending[:3]}...): run 25_counter_collect.py first"
    if a.new and a.stage != "origins":
        only_new(a.stage)
    if a.stage == "origins":
        stage_origins()
    else:
        {"statements": stage_statements, "questions": stage_questions, "judge": stage_judge}[a.stage](a.cap or {"statements": 900, "questions": 300, "judge": 200}[a.stage])
