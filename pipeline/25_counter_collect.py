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
  * a second review of a reporting-class link is merged by taking the weaker label of the two;
  * a pair first judged "background" although the point bears directly on the statement gets a blind second opinion,
    and a third if the two disagree: it is upgraded only when two independent reviewers say it cuts the same way,
    and then to the weaker of their two labels.

Usage:  .venv/bin/python pipeline/25_counter_collect.py                collect what is waiting
        .venv/bin/python pipeline/25_counter_collect.py --borderline   queue the blind second opinions on borderline "background" calls
        .venv/bin/python pipeline/25_counter_collect.py --tiebreak     queue the third opinions where the first two disagree
        .venv/bin/python pipeline/25_counter_collect.py --second       queue the second review of reporting-class links
        .venv/bin/python pipeline/25_counter_collect.py --second-questions   the same for reporting-class question links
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
BEARING = ("against", "with", "neither")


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
    org = jread(CAN / "origins.json", {"origins": [], "assign": {}})
    oparty = {o["id"]: o.get("party") for o in org["origins"]}
    for c in COUNTER:
        for p in jread(cdir(c["key"]) / "points.json", []):
            p["origin"] = org["assign"].get(p["pid"])
            p["origin_party"] = oparty.get(p["origin"])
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
                "basis_downgrade": bd, "note": " ".join((ans.get("note") or "").split())[:700]}, auto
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
                "note": " ".join((ans.get("note") or "").split())[:700]}, auto
    rel = ans.get("relation")
    assert rel in J_REL, (ans["key"], rel)
    return {"relation": rel, "note": " ".join((ans.get("note") or "").split())[:700]}, auto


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
    if stage == "questions":
        out = dict(first)
        rank = {"unrelated": 0, "same_issue": 1, "backs_premise": 2, "undercuts_premise": 2}
        qa, qb = first["q_relation"], second["q_relation"]
        out["q_relation"] = qa if qa == qb else (qb if rank[qb] < rank[qa] else qa) if rank[qa] != rank[qb] else "same_issue"
        if out["q_relation"] != qa:
            out["premise"] = None
        out["echo"] = first["echo"] or second["echo"]
        n = lambda a: "unrelated" if a == "none" else a
        a = weaker_st(n(first["a_relation"]), n(second["a_relation"]))
        out["a_relation"] = first["a_relation"] if a == n(first["a_relation"]) else a
        if (out["q_relation"], out["a_relation"]) != (first["q_relation"], first["a_relation"]):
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
        qf = next((q for q in QUEUE.glob("*.json") if json.loads(q.read_text())["queue_id"] == j["queue_id"]), None)
        assert qf, f"{f.name}: no queue part with queue_id {j['queue_id']}"
        qj = json.loads(qf.read_text())
        stage, second, purpose = qj["stage"], bool(qj.get("second")), qj.get("purpose")
        items = {it["key"]: it for it in qj["items"]}
        seen = set()
        n_auto = 0
        for ans in j["answers"]:
            key = ans["key"]
            assert key in items, f"{f.name}: unknown key {key}"
            assert key not in seen, f"{f.name}: {key} answered twice"
            seen.add(key)
            if purpose == "bearing":
                # which way a background point leans on this statement: two independent readers, and it counts only if they agree
                assert ans.get("bearing") in BEARING, (key, ans.get("bearing"))
                row = by_key[key]
                row.setdefault("bearing", {})[qj["reader"]] = {"bearing": ans["bearing"], "note": " ".join((ans.get("note") or "").split())[:700]}
                got = [v["bearing"] for v in row["bearing"].values()]
                row["final"]["bearing"] = got[0] if len(got) >= 2 and len(set(got)) == 1 and got[0] != "neither" else None
                continue
            final, auto = normalise(stage, ans, items[key], P)
            n_auto += bool(auto)
            if purpose in ("borderline", "tiebreak"):
                row = by_key[key]
                row["b2" if purpose == "borderline" else "b3"] = final
                row["auto"] = row.get("auto", []) + auto
                if purpose == "tiebreak":
                    a, b = row["b2"], final
                    same_side = (a["relation"] in AGAINST_RANK and b["relation"] in AGAINST_RANK) or (a["relation"] == b["relation"] == "supports")
                    if same_side:
                        up = dict(a if weaker_st(a["relation"], b["relation"]) == a["relation"] else b)
                        up["directness"] = min(a["directness"], b["directness"], row["answer"]["directness"])
                        up["fact_premise"] = a["fact_premise"] and b["fact_premise"]
                        row["final"] = up
                        row["auto"].append("first judged background; two independent reviewers then judged that it bears on the statement")
            elif second:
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
        print(f"{f.name}: {len(seen)} answers ({purpose or ('second review' if second else stage)}), {n_auto} adjusted automatically")
    cjson(CAN / "links.json", links, indent=1)
    for k in ("statement", "question", "judge"):
        key = "q_relation" if k == "question" else "relation"
        c = {}
        for r in links[k]:
            c[r["final"][key]] = c.get(r["final"][key], 0) + 1
        print(f"  {k:9s} {len(links[k]):4d} links: {dict(sorted(c.items(), key=lambda kv: -kv[1]))}")


def write_queue(name, items, extra, per=110):
    import hashlib
    QUEUE.mkdir(parents=True, exist_ok=True)
    parts = [items[i:i + per] for i in range(0, len(items), per)]
    for k, part in enumerate(parts, 1):
        for n, it in enumerate(part):
            it["n"] = n
        qid = hashlib.sha1((name + "|" + "|".join(it["key"] for it in part)).encode()).hexdigest()[:10]
        cjson(QUEUE / f"{name}_part{k}.json", {"stage": "statements", **extra, "queue_id": qid, "items": part}, indent=1)
    print(f"{name}: {len(items)} items in {len(parts)} part(s)")


def blind(it):
    return {k: v for k, v in it.items() if k not in ("n", "nli_contradiction", "nli_entailment", "why", "similarity")}


def borderline_queue():
    """Pairs first judged "background" where the point is about the same matter (directness 2 or 3), rests on reporting
    or analysis, and takes a side. A second reviewer judges them afresh, without seeing the first answer."""
    links, P, arch = jread(CAN / "links.json", {}), points(), jread(ITEMS / "statements.json", {})
    items = []
    for r in links.get("statement", []):
        p = P[r["key"].split("|")[0]]
        if "b2" in r or r["answer"]["relation"] != "context" or r["answer"]["directness"] < 2:
            continue
        if p["stance"] == "neutral" or cs.BASIS[p["basis"]][0] not in ("H", "R") or r["key"] not in arch:
            continue
        items.append(blind(arch[r["key"]]))
    write_queue("borderline", items, {"purpose": "borderline"})


def bearing_queue():
    """Pairs whose settled label is "background" although the point is about the very matter (directness 2 or 3), rests on
    reporting or analysis and takes a side. Two readers, independently, say which way each leans on that statement."""
    links, P, arch = jread(CAN / "links.json", {}), points(), jread(ITEMS / "statements.json", {})
    items = []
    for r in links.get("statement", []):
        f, p = r["final"], P[r["key"].split("|")[0]]
        if f["relation"] != "context" or f["directness"] < cs.BACKGROUND_MIN_DIRECT or "bearing" in r or r["key"] not in arch:
            continue
        if p["stance"] == "neutral" or cs.BASIS[f.get("basis_downgrade") or p["basis"]][0] not in ("H", "R"):
            continue
        it = blind(arch[r["key"]])
        it["point"] = {k: v for k, v in it["point"].items() if k != "stance"}
        it["statement"] = {k: v for k, v in it["statement"].items() if k != "allowed"}
        items.append(it)
    for reader in ("a", "b"):
        write_queue(f"bearing_{reader}", [dict(it) for it in (items if reader == "a" else items[::-1])], {"purpose": "bearing", "reader": reader}, per=79)


def tiebreak_queue():
    links, arch = jread(CAN / "links.json", {}), jread(ITEMS / "statements.json", {})
    items = [blind(arch[r["key"]]) for r in links.get("statement", [])
             if "b2" in r and "b3" not in r and (r["b2"]["relation"] in AGAINST_RANK or r["b2"]["relation"] == "supports")]
    write_queue("tiebreak", items, {"purpose": "tiebreak"})


def second_queue():
    """Every statement link that would count as reporting-class evidence goes to a second, independent reviewer."""
    links = jread(CAN / "links.json", {})
    P = points()
    arch = jread(ITEMS / "statements.json", {})
    fmt = {c["key"]: (jread(cdir(c["key"]) / "source.json") or {}).get("format", c["format"]) for c in COUNTER}
    items = []
    for r in links.get("statement", []):
        if "second" in r or "b3" in r:  # already seen by two reviewers who agreed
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


def second_questions_queue():
    """Question links where a reporting-class point backs or undercuts a premise, or undermines an answer: second review."""
    links, P, arch = jread(CAN / "links.json", {}), points(), jread(ITEMS / "questions.json", {})
    items = []
    for r in links.get("question", []):
        f, p = r["final"], P[r["key"].split("|")[0]]
        if "second" in r or cs.BASIS[p["basis"]][0] != "H" or r["key"] not in arch:
            continue
        if f["q_relation"] in ("backs_premise", "undercuts_premise") or f["a_relation"] in ("contradicts", "undermines"):
            items.append(blind(arch[r["key"]]))
    for it in items:
        it.pop("n", None)
    import hashlib
    QUEUE.mkdir(parents=True, exist_ok=True)
    parts = [items[i:i + 110] for i in range(0, len(items), 110)]
    for k, part in enumerate(parts, 1):
        qid = hashlib.sha1(("secondq|" + "|".join(it["key"] for it in part)).encode()).hexdigest()[:10]
        cjson(QUEUE / f"secondq_part{k}.json", {"stage": "questions", "second": True, "queue_id": qid, "items": part}, indent=1)
    print(f"second review of question links: {len(items)} in {len(parts)} part(s)")


if __name__ == "__main__":
    if "--second-questions" in sys.argv:
        second_questions_queue()
    elif "--second" in sys.argv:
        second_queue()
    elif "--borderline" in sys.argv:
        borderline_queue()
    elif "--tiebreak" in sys.argv:
        tiebreak_queue()
    elif "--bearing" in sys.argv:
        bearing_queue()
    else:
        collect()
