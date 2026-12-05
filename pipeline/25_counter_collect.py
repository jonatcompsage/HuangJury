#!/usr/bin/env python3
"""Step 25 — fold the reviewers' answers into one store of links, keyed by stable ids.

Reviewers (pipeline/prompts/counter_adjudicate.md) answer a queue part written by step 24. Every answer carries
the item's `key` ("<point id>|<statement, exchange or claim element>"), so nothing depends on queue numbers.

    data/counter/analysis/review/*.json      answers waiting to be collected
    data/counter/analysis/reviewed/          answers after collection (kept)
    data/counter/analysis/links.json         the store: statement, question and judge links, each with its final label

Rules applied here, each one logged on the row it changed:
  * a relation the item did not allow is weakened (a "don't recall" cannot be contradicted; a source from before
    the hearing cannot be an echo of it);
  * a basis may be downgraded by the reviewer, never upgraded;
  * a second review of the same pair is merged by taking the weaker label of the two.

Usage:  .venv/bin/python pipeline/25_counter_collect.py            collect what is waiting
        .venv/bin/python pipeline/25_counter_collect.py --second   write the second-review queue for reporting-class links
"""
import json
import sys

import counter_scoring as cs
from counter_common import CAN, COUNTER, cdir, cjson, cwrite, jread

QUEUE, REVIEW, DONE, ITEMS = CAN / "queue", CAN / "review", CAN / "reviewed", CAN / "items"
ST_REL = ["contradicts", "undermines", "disputes", "supports", "context", "echo", "unrelated"]
Q_REL = ["backs_premise", "undercuts_premise", "same_issue", "unrelated"]
J_REL = ["backs", "disputes", "context", "unrelated"]
BASIS_RANK = ["cites_record", "own_reporting", "relayed_reporting", "stated_fact", "expert_analysis", "inference", "opinion", "rhetorical", "prediction", "speculation"]
AGAINST_RANK = {"contradicts": 3, "undermines": 2, "disputes": 1}


def weaker_st(a, b):
    """The weaker of two statement relations. Opposite sides cancel to context."""
    if a == b:
        return a
    for none in ("unrelated", "echo", "context"):
        if none in (a, b):
            return none
    if (a == "supports") != (b == "supports"):
        return "context"
    return a if AGAINST_RANK[a] <= AGAINST_RANK[b] else b


def weaker_basis(a, b):
    return a if BASIS_RANK.index(a) >= BASIS_RANK.index(b) else b


def points():
    out = {}
    for c in COUNTER:
        for p in jread(cdir(c["key"]) / "points.json", []):
            out[p["pid"]] = p
    return out


def normalise(stage, ans, item, P):
    """One reviewer answer -> the stored form, with any automatic change listed."""
    auto = []
    pid = ans["key"].split("|")[0]
    if stage == "statements":
        rel = ans.get("relation")
        assert rel in ST_REL, (ans["key"], rel)
        allowed = item["statement"]["allowed"]
        if rel not in allowed:
            new = "undermines" if rel == "contradicts" else "context"
            auto.append(f"{rel} not allowed here -> {new}")
            rel = new
        d = int(ans.get("directness") or 2)
        assert d in (1, 2, 3), (ans["key"], d)
        bd = ans.get("basis_downgrade")
        if bd:
            if bd not in BASIS_RANK or weaker_basis(bd, P[pid]["basis"]) != bd or bd == P[pid]["basis"]:
                auto.append(f"basis change {P[pid]['basis']} -> {bd} ignored (not a downgrade)")
                bd = None
        return {"relation": rel, "directness": d, "fact_premise": bool(ans.get("fact_premise")), "echo_of": ans.get("echo_of"),
                "basis_downgrade": bd, "note": " ".join((ans.get("note") or "").split())[:400]}, auto
    if stage == "questions":
        q = ans.get("q_relation")
        assert q in Q_REL, (ans["key"], q)
        a = ans.get("a_relation") or "none"
        assert a in ST_REL + ["none"], (ans["key"], a)
        if a == "contradicts" and item["exchange"].get("a_responsiveness") == "no_recall":
            a = "undermines"
            auto.append("a 'don't recall' answer cannot be contradicted -> undermines")
        if a == "echo" and P[pid]["when"] == "before":
            a = "context"
            auto.append("a source from before the hearing cannot echo it -> context")
        return {"q_relation": q, "premise": ans.get("premise"), "echo": bool(ans.get("echo")), "a_relation": a,
                "note": " ".join((ans.get("note") or "").split())[:400]}, auto
    rel = ans.get("relation")
    assert rel in J_REL, (ans["key"], rel)
    return {"relation": rel, "note": " ".join((ans.get("note") or "").split())[:400]}, auto


def merge(stage, first, second):
    if stage == "statements":
        out = dict(first)
        out["relation"] = weaker_st(first["relation"], second["relation"])
        out["directness"] = min(first["directness"], second["directness"])
        out["fact_premise"] = first["fact_premise"] and second["fact_premise"]
        bds = [b for b in (first.get("basis_downgrade"), second.get("basis_downgrade")) if b]
        out["basis_downgrade"] = max(bds, key=BASIS_RANK.index) if bds else None
        if out["relation"] != first["relation"]:
            out["note"] = second["note"] or first["note"]
        return out
    return dict(first)


def collect():
    links = jread(CAN / "links.json", {"statement": [], "question": [], "judge": [], "rejected": []})
    store = {"statements": "statement", "questions": "question", "judge": "judge"}
    by_key = {r["key"]: r for k in ("statement", "question", "judge") for r in links[k]}
    P = points()
    files = sorted(REVIEW.glob("*.json")) if REVIEW.exists() else []
    if not files:
        print("nothing waiting in", REVIEW)
    DONE.mkdir(parents=True, exist_ok=True)
    ITEMS.mkdir(parents=True, exist_ok=True)
    wave = 1 + max([r.get("wave", 0) for r in by_key.values()] or [0])
    for f in files:
        j = json.loads(f.read_text())
        stage, second = j["stage"], bool(j.get("second"))
        qf = next((q for q in QUEUE.glob("*.json") if json.loads(q.read_text())["queue_id"] == j["queue_id"]), None)
        assert qf, f"{f.name}: no queue part with queue_id {j['queue_id']}"
        items = {it["key"]: it for it in json.loads(qf.read_text())["items"]}
        seen = set()
        n_auto = 0
        for ans in j["answers"]:
            key = ans["key"]
            assert key in items, f"{f.name}: unknown key {key}"
            assert key not in seen, f"{f.name}: {key} answered twice"
            seen.add(key)
            final, auto = normalise(stage, ans, items[key], P)
            n_auto += bool(auto)
            if second:
                row = by_key[key]
                row["second"] = final
                row["final"] = merge(stage, row["answer"], final)
                row["auto"] = row.get("auto", []) + auto
            else:
                assert key not in by_key, f"{f.name}: {key} was already reviewed"
                row = {"key": key, "why": items[key].get("why"), "similarity": items[key].get("similarity"), "wave": wave, "file": f.name,
                       "ph": P[key.split("|")[0]]["ph"], "answer": final, "final": dict(final), "auto": auto}
                links[store[stage]].append(row)
                by_key[key] = row
        missing = set(items) - seen
        assert not missing, f"{f.name}: {len(missing)} item(s) not answered, e.g. {sorted(missing)[:3]}"
        # keep the item texts so a second review can be queued later without re-running step 24
        arch = jread(ITEMS / f"{stage}.json", {})
        arch.update(items)
        cjson(ITEMS / f"{stage}.json", arch)
        n = len(list(DONE.glob("*.json")))
        cwrite(DONE / f"{n:02d}_{f.name}", f.read_text())
        f.unlink()
        qf.unlink()
        print(f"{f.name}: {len(seen)} answers ({'second review' if second else stage}), {n_auto} adjusted automatically")
    cjson(CAN / "links.json", links, indent=1)
    for k in ("statement", "question", "judge"):
        key = "q_relation" if k == "question" else "relation"
        c = {}
        for r in links[k]:
            c[r["final"][key]] = c.get(r["final"][key], 0) + 1
        print(f"  {k:9s} {len(links[k]):4d} links: {dict(sorted(c.items(), key=lambda kv: -kv[1]))}")


def second_queue():
    """Every statement link that would count as reporting-class evidence goes to a second, independent reviewer."""
    links = jread(CAN / "links.json", {})
    P = points()
    arch = jread(ITEMS / "statements.json", {})
    fmt = {c["key"]: (jread(cdir(c["key"]) / "source.json") or {}).get("format", c["format"]) for c in COUNTER}
    items = []
    for r in links.get("statement", []):
        if "second" in r:
            continue
        p = P[r["key"].split("|")[0]]
        it = arch.get(r["key"])
        if not it:
            continue
        c = cs.classify(r["final"], p, fmt[p["video"]], it["statement"])
        if c and c[1] == "H":
            items.append({k: v for k, v in it.items() if k not in ("n", "nli_contradiction", "nli_entailment")})
    QUEUE.mkdir(parents=True, exist_ok=True)
    import hashlib
    per = 110
    parts = [items[i:i + per] for i in range(0, len(items), per)]
    for k, part in enumerate(parts, 1):
        for n, it in enumerate(part):
            it["n"] = n
        qid = hashlib.sha1(("second|" + "|".join(it["key"] for it in part)).encode()).hexdigest()[:10]
        cjson(QUEUE / f"second_part{k}.json", {"stage": "statements", "second": True, "queue_id": qid, "items": part}, indent=1)
    print(f"second review: {len(items)} reporting-class links in {len(parts)} part(s)")


if __name__ == "__main__":
    second_queue() if "--second" in sys.argv else collect()
