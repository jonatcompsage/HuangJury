#!/usr/bin/env python3
"""Step 26 — counterweighted grades and the overlay the app loads.

Reads the as-is record (app/data/data.json, never written), the verified outside points, the origin registry and
the reviewed links, and computes every grade a second time with the outside evidence weighed in
(pipeline/counter_scoring.py). Three strengths are computed; the overlay carries "measured" in full and the letter
changes of the other two for comparison.

    data/counter/analysis/score_report.json     the report printed below, as data
    app/data/counter.json                        the overlay (only with --write)

Usage:  .venv/bin/python pipeline/26_counter_score.py            dry run: print the report
        .venv/bin/python pipeline/26_counter_score.py --write    also write the overlay
"""
import hashlib
import json
import os
import pathlib
import random
import re
import sys
from collections import Counter, defaultdict

import counter_scoring as cs
from counter_common import ANCHOR, CAN, CBY, COUNTER, OVERLAY, ROOT, cdir, cjson, jread, when

STRENGTH = "measured"
QUOTE_WORDS, VIDEO_SHARE, VIDEO_WORDS = 30, 0.10, 600
BANNED = re.compile(r"\b(proved|proven|false|lied|liar|guilty)\b", re.I)
FOCUS = {
    "clearance": ("The security clearance and briefings", r"clearance|classified|defensive briefing|counter.?intelligence|briefing"),
    "relationship": ("The relationship with Alice Huang", r"alice|relationship|affair|unfaithful"),
    "company": ("Company affairs: the board, counsel and disclosure", r"\bboard\b|general counsel|disclos|10-?q|annual report|succession|resign"),
}
STANDING = {
    "reporting_contradicts": ("Contradicted by outside reporting", "Contradicted"),
    "reporting_undermines": ("Undermined by outside reporting", "Undermined"),
    "analysis_disputes": ("Disputed by outside analysis", "Disputed"),
    "background_against": ("Outside reporting sits against it", "Sits against"),
    "mixed": ("Outside sources split", "Split"),
    "reporting_backs": ("Backed by outside reporting", "Backed"),
    "analysis_backs": ("Backed by outside analysis", "Backed (analysis)"),
    "background_for": ("Outside reporting sits with it", "Sits with"),
    "commentary_only": ("Questioned in commentary only", "Commentary"),
    "none": ("No outside source addresses it", "No outside source"),
}
LABELS = {
    "standing": STANDING,
    "relation": {"contradicts": "Contradicts it", "undermines": "Undermines it", "disputes": "Disputes it", "supports": "Supports it", "context": "Background",
                 "background_against": "Background, counted lightly against", "background_for": "Background, counted lightly in favour"},
    "basis": {"cites_record": "cites a record", "own_reporting": "own reporting", "relayed_reporting": "relays reporting", "expert_analysis": "expert analysis",
              "inference": "reasoning from public facts", "opinion": "opinion", "rhetorical": "rhetoric", "prediction": "prediction", "speculation": "speculation"},
    "class": {"H": "reporting and records", "R": "analysis", "V": "opinion"},
    "format": {"news_report": "News report", "news_broadcast": "News broadcast", "documentary": "Documentary", "explainer": "Explainer", "commentary": "Commentary"},
    "q_relation": {"backs_premise": "backs the question’s premise", "undercuts_premise": "undercuts the question’s premise", "same_issue": "raises the same issue"},
    "bank": {"puts_counterpoint": "Puts an outside counterpoint to Huang", "favourable": "Raises a point in Huang’s favour", "none": "Not on the outside record"},
    "premise": {"grounded": "Premise backed outside", "off_base": "Premise contradicted outside", "mixed": "Premise disputed both ways", "unchecked": "Premise not checked outside"},
    "tag": {"elicited_contested": "Drew an answer outside sources contest", "pressed": "Pressed the contested answer", "passed": "Let the contested answer pass"},
    "judge": {"backs": "Outside sources back the claim", "disputes": "Outside sources dispute the claim", "mixed": "Outside sources split", "partial": "Outside sources back part of it", "silent": "Outside sources are silent"},
}
JUDGE_LINE = {
    ("sustained", "backs"): "Affirmed by Huang; outside reporting agrees.",
    ("sustained", "disputes"): "Affirmed by Huang; disputed outside. Rests on Huang’s account.",
    ("sustained", "mixed"): "Affirmed by Huang; outside sources split.",
    ("sustained", "partial"): "Affirmed by Huang; outside sources back part of it.",
    ("contradicted", "backs"): "Huang says the opposite; outside reporting asserts it.",
    ("contradicted", "disputes"): "Rejected by Huang and by outside sources.",
    ("contradicted", "mixed"): "Huang says the opposite; outside sources split.",
    ("contradicted", "partial"): "Huang says the opposite; outside sources assert part of it.",
    ("conflicted", "backs"): "Huang’s record is split; outside reporting sides with the claim.",
    ("conflicted", "disputes"): "Huang’s record is split; outside reporting sides against it.",
    ("conflicted", "mixed"): "Split on both sides: Huang’s record and the outside sources.",
    ("conflicted", "partial"): "Huang’s record is split; outside sources back part of the claim.",
    ("not_established", "backs"): "Huang’s words do not settle it; reported outside, not established.",
    ("not_established", "disputes"): "Huang’s words do not settle it; disputed outside.",
    ("not_established", "mixed"): "Not settled by Huang’s words; outside sources split.",
    ("not_established", "partial"): "Huang’s words do not settle it; outside sources back part of it.",
}


def nice(label):
    """'analyst_a' -> 'Analyst': a readable stand-in for a speaker the video never names."""
    return re.sub(r"[_ ][a-z0-9]$", "", str(label)).replace("_", " ").strip().capitalize()


def load():
    d = cs.load_base()
    pts, fmt, src = {}, {}, {}
    for c in COUNTER:
        s = jread(cdir(c["key"]) / "source.json") or {}
        src[c["key"]] = s
        fmt[c["key"]] = s.get("format", c["format"])
        for p in jread(cdir(c["key"]) / "points.json", []):
            pts[p["pid"]] = p
    org = jread(CAN / "origins.json", {"origins": [], "assign": {}})
    oparty = {o["id"]: o.get("party") for o in org["origins"]}
    for pid, p in pts.items():
        p["origin"] = org["assign"].get(pid)
        p["origin_party"] = oparty.get(p["origin"])
        if not p["origin"] and p["basis"] == "expert_analysis" and p.get("speaker_name"):
            p["group"] = f"expert:{p['speaker_name']}"
    # COUNTER_LINKS / COUNTER_OUT: a made-up links file and a scratch output, for building test overlays only
    links = jread(os.environ.get("COUNTER_LINKS") or CAN / "links.json", {"statement": [], "question": [], "judge": []})
    return d, pts, fmt, src, org, links


# Wording corrections for text shown in the app (the site says "Huang", never "he" or "his", of Huang): reviewed
# rewrites of point sentences and notes, keyed by id. Meaning is never changed here; the originals stay in the data.
WORDING = {"points": {}, "notes": {}, **jread(CAN / "wording.json", {})}


def tidy(note):
    """A reviewer's note, never ending mid-word: one cut short by a length limit is trimmed back to its last full sentence."""
    note = (note or "").strip()
    if not note or note[-1] in ".!?'\"”’)":
        return note
    k = max(note.rfind(". "), note.rfind("; "))
    return note[:k + 1].rstrip(";") + ("" if note[k] == "." else ".") if k > 80 else note + "…"


RANK = {"contradicts": 4, "undermines": 3, "supports": 3, "disputes": 2, "context": 1, "echo": 0, "unrelated": 0}


def reading(row, which):
    """Which reviewer's label to use: "final" (the rule: weaker of two, or two agreeing), "first" (the first reviewer
    alone) or "any" (the strongest label any reviewer gave). The last two are for comparison only."""
    if which == "final":
        return row["final"]
    if which == "first":
        return row["answer"]
    return max([row[k] for k in ("answer", "second", "b2", "b3") if row.get(k)], key=lambda f: RANK[f["relation"]])


def classify_all(d, pts, fmt, links, mutate=None, drop_video=None, only_when=None, flat_format=False, no_groups=False, which="final", background=None):
    """sid -> [classified links], with options used by the ablations."""
    by = {s["sid"]: s for s in d["statements"]}
    out = defaultdict(list)
    for k, row in enumerate(links["statement"]):
        pid, sid = row["key"].split("|")
        p = pts.get(pid)
        if not p or sid not in by or p["video"] == drop_video:
            continue
        if only_when and (p["when"] == "before") != (only_when == "before"):
            continue
        final = mutate(reading(row, which), k) if mutate else reading(row, which)
        pp = dict(p, origin=None, group=f"each:{pid}") if no_groups and False else p
        c = cs.classify(final, pp, "news_report" if flat_format else fmt[p["video"]], by[sid], background=background)
        if c:
            if no_groups:
                c = c[:3] + (f"each:{pid}",) + c[4:]
            out[sid].append(c + (pid,))
    return out


def score_all(d, base, items, P):
    res = {}
    for s in d["statements"]:
        sup, con, sc = base[s["sid"]]
        it = [c[:5] for c in items.get(s["sid"], [])]
        m = cs.masses(it)
        r = cs.score_statement(sup, con, m, P)
        r.update(m=m, standing=cs.standing(it, m, P), base=sc)
        res[s["sid"]] = r
    return res


def answer_contest(x, qlinks, pts, fmt, P):
    """How contested the answer is from points linked directly to it (not through an extracted statement)."""
    pseudo = {"type": "non_answer" if x.get("a_responsiveness") == "no_recall" else "factual_claim", "checkable": True}
    it = []
    for l in qlinks:
        if l["a_relation"] in cs.REL_W:
            c = cs.classify({"relation": l["a_relation"], "directness": 2}, pts[l["pid"]], fmt[pts[l["pid"]]["video"]], pseudo)
            if c:
                it.append(c)
    m = cs.masses(it)
    H, R = m["H"], (0.0 if P.get("FACTS_ONLY") else m["R"])
    return cs.sat(H + 0.5 * R, P["K"])


def questions(d, pts, fmt, links, st, P):
    """Regraded exchanges for every appearance, plus the hearing's ratings against the bank."""
    qrows = defaultdict(list)
    for row in links["question"]:
        pid, qid = row["key"].split("|")
        if pid in pts:
            qrows[qid].append(dict(row["final"], pid=pid))
    out, info = {}, {}
    for v in d["videos"]:
        key = v["key"]
        xs = sorted((x for x in d["qa"] if x["video"] == key), key=lambda x: x["q_start"])
        if not xs:
            continue
        _, by_q = cs.exchange_map(d, key)
        for x in xs:
            ql = qrows.get(x["qid"], []) if key == ANCHOR else []
            adj, B, U, det = cs.premise_adjust(ql, pts, fmt, P["K"], bool(P.get("FACTS_ONLY")))
            c_st = max([st[s]["c"] for s in by_q.get(x["qid"], [])] or [0.0])
            c_ans = max(c_st, answer_contest(x, ql, pts, fmt, P)) if ANSWERABLE(x) else 0.0
            out[x["qid"]] = cs.regrade_exchange(x, adj, c_ans)
            info[x["qid"]] = {"adj": adj, "B": B, "U": U, "c_ans": c_ans, "links": ql, **det}
    return out, info


def ANSWERABLE(x):
    return cs.ANSWER_SCORE.get(x.get("a_responsiveness")) is not None


def aggregates(d, regraded):
    agg = {}
    for v in d["videos"]:
        xs = [regraded[x["qid"]] for x in d["qa"] if x["video"] == v["key"]]
        if not xs:
            continue
        agg[v["key"]] = {"grades": cs.grade_block(xs), "by_questioner": {n: cs.grade_block([x for x in xs if x["questioner"] == n]) for n in v["metrics"]["by_questioner"]}}
    return agg


def question_tags(d, pts, qinfo, st, pre_c):
    """Labels for each hearing exchange: against the bank, on its premise, and what happened after a contested answer."""
    xs = sorted((x for x in d["qa"] if x["video"] == ANCHOR), key=lambda x: x["q_start"])
    _, by_q = cs.exchange_map(d, ANCHOR)
    tags = {}
    for i, x in enumerate(xs):
        q = qinfo[x["qid"]]
        on_issue = [l for l in q["links"] if l["q_relation"] in ("backs_premise", "same_issue", "undercuts_premise")]
        adverse = any(pts[l["pid"]]["stance"] == "adverse" and l["q_relation"] in ("backs_premise", "same_issue") for l in on_issue)
        fav = any(pts[l["pid"]]["stance"] == "favourable" and l["q_relation"] in ("backs_premise", "same_issue") for l in on_issue)
        bank = "puts_counterpoint" if adverse else "favourable" if fav else "none"
        premise = None
        if any(l["q_relation"] in ("backs_premise", "undercuts_premise") for l in on_issue):
            premise = "mixed" if q["B"] > 0 and q["U"] > 0 else "grounded" if q["B"] > 0 else "off_base" if q["U"] > 0 else "unchecked"
        t = []
        # a contested answer: judged on evidence the senator could have had (sources from before the hearing)
        ce = max([pre_c.get(s, 0.0) for s in by_q.get(x["qid"], [])] or [0.0])
        if q["c_ans"] >= 0.3:
            t.append("elicited_contested")
        if ce >= 0.3:
            nxt = [y for y in xs[i + 1:i + 4] if y["questioner"] == x["questioner"]]
            if nxt:
                pressed = any((y.get("q_challenge") or 0) >= 4 and y.get("topic") == x.get("topic") for y in nxt)
                t.append("pressed" if pressed else "passed")
        tags[x["qid"]] = {"bank": bank, "premise": premise, "tags": t,
                          "mat": [len({pts[l["pid"]].get("origin") or pts[l["pid"]]["video"] for l in on_issue if pts[l["pid"]]["when"] == "before"}),
                                  len({pts[l["pid"]].get("origin") or pts[l["pid"]]["video"] for l in on_issue if pts[l["pid"]]["when"] != "before"})]}
    return tags


def judge_overlay(pts, links):
    idx = json.loads((ROOT / "app" / "data" / "judge" / "index.json").read_text())
    claims = idx["claims"] if isinstance(idx, dict) else idx
    rows = defaultdict(lambda: defaultdict(list))
    for row in links["judge"]:
        pid, cid, eid = row["key"].split("|")
        if pid in pts and row["final"]["relation"] in ("backs", "disputes"):
            rows[cid][eid].append((pid, row["final"]))
    out = {}
    for cl in claims:
        r = json.loads((ROOT / "app" / "data" / "judge" / f"{cl['id']}.json").read_text())
        els = r["ruling"]["claim_analysis"]["elements"]
        find = {f["element"]: f for f in r["ruling"]["findings"]}
        el_out, statuses, has_mind = {}, [], False
        for e in els:
            has_mind |= e["kind"] == "state_of_mind"
            back = dis = 0.0
            voiced = False
            for pid, f in rows[cl["id"]].get(e["id"], []):
                p = pts[pid]
                cls, bw = cs.BASIS.get(p["basis"], ("N", 0))
                if cls == "N" or p.get("party") == "subject_side" and f["relation"] == "backs" and False:
                    continue
                if cls == "H" and e["kind"] == "state_of_mind" and p["basis"] != "cites_record":
                    cls = "R"
                if cls == "V":
                    voiced = True
                    continue
                w = bw * (1.0 if cls == "H" else 0.5)
                if f["relation"] == "backs":
                    back = max(back, w) if True else back
                else:
                    dis = max(dis, w)
            status = "mixed" if back and dis else "backed" if back else "disputed" if dis else "voiced" if voiced else "silent"
            hard = max(back, dis) >= 0.6
            statuses.append((status, hard))
            el_out[e["id"]] = {"huang": (find.get(e["id"]) or {}).get("status"), "outside": status, "cls": "reported" if hard else "argued" if back or dis else None,
                               "points": [pid for pid, _ in rows[cl["id"]].get(e["id"], [])]}
        names = [s for s, _ in statuses]
        if any(s == "disputed" and h for s, h in statuses):
            outside = "disputes"
        elif names and all(s == "backed" for s in names):
            outside = "backs"
        elif "mixed" in names or ("backed" in names and "disputed" in names):
            outside = "mixed"
        elif "backed" in names or "disputed" in names:
            outside = "partial" if "backed" in names else "mixed"
        else:
            outside = "silent"
        if has_mind and outside == "backs":
            outside = "partial"  # a claim about what Huang knew or intended is not settled by reports of what happened
        verdict = r["panel"]["verdict"]
        out[cl["id"]] = {"outside": outside, "elements": el_out, "line": JUDGE_LINE.get((verdict, outside), "")}
    return out


def fragility(d, base, pts, fmt, links, P, n=200, p_move=0.15):
    """Share of 200 perturbed re-scorings in which each linked statement keeps its letter."""
    order = ["contradicts", "undermines", "disputes", "context"]
    full = score_all(d, base, classify_all(d, pts, fmt, links), P)
    linked = {r["key"].split("|")[1] for r in links["statement"]}
    keep = Counter()
    for seed in range(n):
        rnd = random.Random(seed)

        def mutate(f, k, rnd=rnd):
            g = dict(f)
            if rnd.random() < p_move:
                r = g["relation"]
                if r in order:
                    i = order.index(r)
                    g["relation"] = order[max(0, min(3, i + rnd.choice((-1, 1))))]
                elif r == "supports":
                    g["relation"] = "context"
            if rnd.random() < p_move:
                g["directness"] = max(1, min(3, int(g.get("directness") or 2) + rnd.choice((-1, 1))))
            return g
        res = score_all(d, base, classify_all(d, pts, fmt, links, mutate=mutate), P)
        for sid in linked:
            keep[sid] += res[sid]["grade"] == full[sid]["grade"]
    return {sid: keep[sid] / n for sid in linked}


def letters(d, res, key=None):
    return dict(sorted(Counter(res[s["sid"]]["grade"] for s in d["statements"] if key is None or s["video"] == key).items()))


def changes(d, a, b, key=None):
    return sum(1 for s in d["statements"] if (key is None or s["video"] == key) and a[s["sid"]]["grade"] != b[s["sid"]]["grade"])


def main(write):
    d, pts, fmt, src, org, links = load()
    base = cs.base_parts(d)
    by = {s["sid"]: s for s in d["statements"]}
    # ---- regression: no links -> the record as it is
    zero = score_all(d, base, {}, cs.PRESETS[STRENGTH])
    assert all(zero[s["sid"]]["score"] == s["score"] and zero[s["sid"]]["grade"] == s["grade"] for s in d["statements"]), "as-is scores not reproduced"
    P = cs.PRESETS[STRENGTH]
    items = classify_all(d, pts, fmt, links)
    res = {name: score_all(d, base, items, preset) for name, preset in cs.PRESETS.items()}
    st = res[STRENGTH]
    regraded, qinfo = questions(d, pts, fmt, links, st, P)
    agg = aggregates(d, regraded)
    if not links["statement"] and not links["question"]:
        for v in d["videos"]:
            if v["key"] in agg:
                assert agg[v["key"]]["grades"] == v["metrics"]["grades"], f"aggregates not reproduced for {v['key']}"
    pre_items = classify_all(d, pts, fmt, links, only_when="before")
    pre = score_all(d, base, pre_items, P)
    qtags = question_tags(d, pts, qinfo, st, {sid: r["c"] for sid, r in pre.items()})
    judge = judge_overlay(pts, links)
    frag = fragility(d, base, pts, fmt, links, P) if links["statement"] else {}
    hearing = [s for s in d["statements"] if s["video"] == ANCHOR]
    # ---- outside ledger and the sixth tile
    ledger = Counter(st[s["sid"]]["standing"] for s in hearing)
    addressed = sum(ledger[k] for k in ("reporting_contradicts", "reporting_undermines", "analysis_disputes", "background_against", "mixed", "reporting_backs", "analysis_backs", "background_for"))
    backed = ledger["reporting_backs"] + ledger["analysis_backs"] + ledger["background_for"]
    stands = backed + 0.5 * ledger["mixed"] + 0.5 * ledger["background_against"]
    sixth = None
    if addressed >= 5:
        sixth = {"grade": cs.share(stands / addressed),
                 "line": f"Of {addressed} sworn statements that outside reporting or analysis addresses: {backed} backed, {ledger['mixed']} split, "
                         f"{ledger['background_against']} with reporting that sits against them, {ledger['analysis_disputes']} disputed, {ledger['reporting_undermines']} undermined, {ledger['reporting_contradicts']} contradicted.",
                 "rule": "Share of the sworn statements addressed by outside reporting or analysis that stand: backed counts in full; split, and background reporting that sits against a statement without conflicting with it, count half. Commentary without a stated basis is not counted. The outside videos were chosen by the site’s owner as counter-opinion; they are not a sample of all coverage."}
    senate = next(v for v in d["videos"] if v["key"] == ANCHOR)
    card_as_is = cs.report_card(d, senate["metrics"]["grades"])
    card_cw = cs.report_card(d, agg[ANCHOR]["grades"], sixth["grade"] if sixth else None)
    # ---- importance of the topic: the report card with each statement and exchange counted by how much its topic matters
    standing = {s["sid"]: st[s["sid"]]["standing"] for s in hearing}
    hx = [regraded[x["qid"]] for x in d["qa"] if x["video"] == ANCHOR]
    flat = cs.weighted_card(d, hx, standing, lambda t: 1)
    assert flat["tiles"] == card_cw["tiles"] and flat["gpa"] == card_cw["gpa"], "the weighted card with every weight 1 must equal the plain card"
    card_w = cs.weighted_card(d, hx, standing, cs.importance) if cs.IMPORTANCE_RULE else None
    top = max(cs.IMPORTANCE.values())
    tlabel = {t["slug"]: t["label"] for t in d["topics"]}
    by_topic = []
    for slug in sorted({s["topic"] for s in hearing} | {x.get("topic") for x in hx if x.get("topic") in tlabel}, key=lambda t: (-cs.importance(t), -sum(1 for s in hearing if s["topic"] == t))):
        ss = [s for s in hearing if s["topic"] == slug]
        ans = [x for x in hx if x.get("topic") == slug and x["a_score"] is not None]
        adr = [s for s in ss if standing[s["sid"]] in cs.STANDS]
        by_topic.append({"slug": slug, "w": cs.importance(slug), "statements": len(ss), "exchanges": sum(1 for x in hx if x.get("topic") == slug),
                         "low": sum(1 for s in ss if st[s["sid"]]["grade"] in "CDF"),
                         "answers": cs.share(sum((x.get("q_challenge") or 3) * x["a_score"] for x in ans) / sum((x.get("q_challenge") or 3) for x in ans)) if len(ans) >= 5 else None,
                         "addressed": len(adr), "stands": sum(cs.STANDS[standing[s["sid"]]] for s in adr)})
    imp = {"on": cs.IMPORTANCE_RULE, "tiers": [{"w": w_, "label": cs.IMPORTANCE_TIERS[w_], "topics": [r["slug"] for r in by_topic if r["w"] == w_],
                                               "statements": sum(r["statements"] for r in by_topic if r["w"] == w_), "exchanges": sum(r["exchanges"] for r in by_topic if r["w"] == w_)} for w_ in sorted(cs.IMPORTANCE_TIERS, reverse=True)],
           "by_topic": by_topic,
           "variants": {"unweighted": {k: card_cw[k] for k in ("tiles", "overall", "gpa")},
                        "top_x5": cs.weighted_card(d, hx, standing, lambda t: 5 if cs.importance(t) == top else cs.importance(t)),
                        "top_x10": cs.weighted_card(d, hx, standing, lambda t: 10 if cs.importance(t) == top else cs.importance(t)),
                        "top_only": cs.weighted_card(d, hx, standing, lambda t: 1 if cs.importance(t) == top else 1e-9)}}
    # ---- report
    rep = {"points": len(pts), "points_by_video": dict(Counter(p["video"] for p in pts.values())), "origins": len(org["origins"]),
           "links": {k: len(links[k]) for k in ("statement", "question", "judge")},
           "link_relations": dict(Counter(r["final"]["relation"] for r in links["statement"])),
           "weighted_links": dict(Counter(f"{c[0]}:{c[1]}" for its in items.values() for c in its)),
           "letters_as_is": {"hearing": letters(d, zero, ANCHOR), "all": letters(d, zero)},
           "letters": {name: {"hearing": letters(d, r, ANCHOR), "all": letters(d, r), "changed_hearing": changes(d, zero, r, ANCHOR), "changed_all": changes(d, zero, r)} for name, r in res.items()},
           "outside_ledger": dict(ledger), "report_card": {"as_is": card_as_is, "counter": card_cw, **({"weighted": card_w} if card_w else {})},
           "importance": {"weights": cs.IMPORTANCE, "tiers": [{k: t[k] for k in ("w", "statements", "exchanges")} for t in imp["tiers"]], "variants": imp["variants"]},
           "judge": {k: v["outside"] for k, v in judge.items()},
           "fragile": sum(1 for v in frag.values() if v < 0.8)}
    trans = Counter((s["grade"], st[s["sid"]]["grade"]) for s in hearing)
    rep["transitions_hearing"] = {f"{a}->{b}": n for (a, b), n in sorted(trans.items()) if a != b}
    movers = sorted(hearing, key=lambda s: st[s["sid"]]["score"] - s["score"])[:30]
    rep["top_movers"] = [{"sid": s["sid"], "from": f"{s['grade']} {s['score']}", "to": f"{st[s['sid']]['grade']} {st[s['sid']]['score']}", "standing": st[s["sid"]]["standing"],
                          "claim": s["claim"][:150], "points": [c[5] for c in items.get(s["sid"], [])][:6]} for s in movers if st[s["sid"]]["score"] != s["score"]]
    abl = {}
    full = st
    for name, kw in (("format weights all 1", dict(flat_format=True)), ("no origin grouping", dict(no_groups=True)),
                     ("pre-hearing sources only", dict(only_when="before")), ("post-hearing sources only", dict(only_when="after")),
                     ("without the background rule", dict(background=False))):
        abl[name] = changes(d, full, score_all(d, base, classify_all(d, pts, fmt, links, **kw), P))
    for name, mod_ in (("no self-corroboration discount", dict(SELF_DISCOUNT=0.0)), ("no bonus", dict(BON={"H": 0, "R": 0})), ("no one-origin guard", dict(ONE_ORIGIN_GUARD=False)),
                       ("caps +25%", dict(PEN={k: v * 1.25 for k, v in P["PEN"].items()}, PEN_CAP=P["PEN_CAP"] * 1.25)),
                       ("caps -25%", dict(PEN={k: v * 0.75 for k, v in P["PEN"].items()}, PEN_CAP=P["PEN_CAP"] * 0.75))):
        abl[name] = changes(d, full, score_all(d, base, items, {**P, **mod_}))
    abl["leave one video out (largest change)"] = max([(changes(d, full, score_all(d, base, classify_all(d, pts, fmt, links, drop_video=c["key"]), P)), c["key"]) for c in COUNTER] or [(0, None)])
    rep["ablations_letter_changes_vs_measured"] = abl
    rv = {}
    for name, which in (("as built: second reviews applied", "final"), ("first reviewer only", "first"), ("strongest label any reviewer gave", "any")):
        r_ = score_all(d, base, classify_all(d, pts, fmt, links, which=which), P)
        rv[name] = {"hearing": letters(d, r_, ANCHOR), "changed_hearing": changes(d, zero, r_, ANCHOR),
                    "lower": sum(1 for s in hearing if r_[s["sid"]]["score"] < s["score"]), "higher": sum(1 for s in hearing if r_[s["sid"]]["score"] > s["score"])}
    rep["review_variants_measured"] = rv
    strict = classify_all(d, pts, fmt, links, background=False)
    rep["background_rule"] = {"on": cs.BACKGROUND_RULE, "links_counted_lightly": dict(Counter(c[4] for its in items.values() for c in its if c[4].startswith("background_"))),
                              "letters_without_it": {name: {"hearing": letters(d, r_, ANCHOR), "changed_hearing": changes(d, zero, r_, ANCHOR)}
                                                     for name, r_ in ((n_, score_all(d, base, strict, p_)) for n_, p_ in cs.PRESETS.items())}}
    if not os.environ.get("COUNTER_LINKS"):
        cjson(CAN / "score_report.json", rep, indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k not in ("top_movers", "points_by_video")}, ensure_ascii=False, indent=1))
    print("top movers (hearing):")
    for m in rep["top_movers"][:30]:
        print(f"  {m['sid']}  {m['from']} -> {m['to']}  [{m['standing']}]  {m['claim'][:110]}")
    if not write:
        return
    # ---- the overlay
    shown = set()
    for k in ("statement", "question", "judge"):
        for r in links[k]:
            f = r["final"]
            rel = f.get("relation") or f.get("q_relation")
            if rel not in ("unrelated", "echo") or (k == "question" and f.get("a_relation") not in (None, "none", "unrelated", "echo")):
                shown.add(r["key"].split("|")[0])
    shown &= set(pts)
    # quote budget: 30 words a point; per video at most 10% of its spoken words and 600 words, most important first
    quotes = {}
    for c in COUNTER:
        rpt = jread(cdir(c["key"]) / "verify_report.json") or {}
        budget = min(VIDEO_WORDS, int(VIDEO_SHARE * rpt.get("spoken_words", 0)))
        for p in sorted((pts[x] for x in shown if pts[x]["video"] == c["key"]), key=lambda p: -p["importance"]):
            w = p["quote"].split()
            q = " ".join(w[:QUOTE_WORDS]) + ("…" if len(w) > QUOTE_WORDS else "")
            if budget - min(len(w), QUOTE_WORDS) >= 0:
                quotes[p["pid"]] = q
                budget -= min(len(w), QUOTE_WORDS)
    o_points = {pid: {"v": p["video"], "t": [p["start"], p["end"]], "sp": p.get("speaker_name") or nice(p.get("role") or p.get("speaker") or "speaker"), "role": p.get("role"),
                      "pt": WORDING["points"].get(pid, p["point"]), **({"q": quotes[pid]} if pid in quotes else {}), "basis": p["basis"], "detail": p.get("basis_detail"),
                      "stance": p["stance"], "mode": p["mode"], "origin": p.get("origin"), "when": p["when"], "imp": p["importance"]} for pid, p in sorted(pts.items()) if pid in shown}
    l_st = defaultdict(list)
    for sid, its in items.items():
        for c in its:
            pass
    cls_of = {(sid, c[5]): c for sid, its in items.items() for c in its}
    for r in links["statement"]:
        pid, sid = r["key"].split("|")
        f = r["final"]
        if pid in shown and f["relation"] not in ("unrelated", "echo"):
            c = cls_of.get((sid, pid))
            note = WORDING["notes"].get(f"{pid}|{sid}", f["note"])
            if c and c[4].startswith("background_"):
                note = WORDING["notes"].get(f"{pid}|{sid}|bearing", r["bearing"]["a"]["note"]) or note
            l_st[sid].append({"p": pid, "r": c[4] if c else f["relation"], "d": f["directness"], "cls": c[1] if c else None, "w": round(c[2], 2) if c else 0, "note": tidy(note)})
    l_qa = defaultdict(list)
    for r in links["question"]:
        pid, qid = r["key"].split("|")
        f = r["final"]
        if pid in shown and (f["q_relation"] != "unrelated" or f["a_relation"] in cs.REL_W):
            l_qa[qid].append({"p": pid, "q": f["q_relation"], "a": f["a_relation"], "premise": f.get("premise"), "note": tidy(WORDING["notes"].get(f"{pid}|{qid}", f["note"]))})
    l_j = defaultdict(lambda: defaultdict(list))
    for r in links["judge"]:
        pid, cid, eid = r["key"].split("|")
        if pid in shown and r["final"]["relation"] in ("backs", "disputes", "context"):
            l_j[cid][eid].append({"p": pid, "r": r["final"]["relation"], "note": tidy(r["final"]["note"])})
    o_st = {}
    for s in d["statements"]:
        r = st[s["sid"]]
        if not items.get(s["sid"]) and r["score"] == s["score"]:
            continue
        pa = r["parts"]
        parts = [{"label": "As is", "v": s["score"]}]
        its = items.get(s["sid"], [])
        r_against = {c[4] == "background_against" for c in its if c[0] == "against" and c[1] == "R"}
        r_for = {c[4] == "background_for" for c in its if c[0] == "for"}
        only_bg = r_against == {True} and not r["m"]["H"]
        if pa["self_lost"] >= 0.5:
            parts.append({"label": "Credit for repetition, discounted because outside reporting sits against it" if only_bg else
                          "Credit for repetition, discounted because outside reporting or analysis contests it", "delta": -pa["self_lost"]})
        lab_r = "Background reporting, counted lightly" if r_against == {True} else "Outside analysis and background reporting" if True in r_against else "Outside analysis"
        for lab, k in (("Outside reporting and records", "pen_reporting"), (lab_r, "pen_analysis"), ("Outside opinion", "pen_opinion")):
            if pa[k] >= 0.5:
                parts.append({"label": lab, "delta": -pa[k]})
        if pa["bonus"] >= 0.5:
            parts.append({"label": "Background reporting in favour, counted lightly" if r_for == {True} else "Outside support", "delta": pa["bonus"]})
        g = {"opinion": "opinion alone cannot change a letter", "one_origin": "a single independent source costs at most one letter", "background": "background alone costs at most one letter", "outside_floor": "outside evidence alone cannot produce an F"}
        why = (f"As is {s['grade']} {s['score']}; with counterweights {r['grade']} {r['score']}. {STANDING[r['standing']][0]}"
               f" ({r['m']['n_sub']} independent source{'s' if r['m']['n_sub'] != 1 else ''} against, {r['m']['n_for']} for)."
               + ("".join(f" Limit applied: {g[x]}." for x in r["guards"])))
        o_st[s["sid"]] = {"score": r["score"], "grade": r["grade"], "standing": r["standing"], "parts": parts, "origins": [r["m"]["n_sub"], r["m"]["n_for"], r["m"]["n_voiced"]],
                          **({"fragile": True} if frag.get(s["sid"], 1) < 0.8 else {}), "why": why}
    o_qa = {}
    for x in d["qa"]:
        y, q = regraded[x["qid"]], qinfo[x["qid"]]
        t = qtags.get(x["qid"])
        changed = (y["insight"], y["q_grade"], y["a_score"], y["x_score"]) != (x["insight"], x["q_grade"], x["a_score"], x["x_score"])
        if not changed and not (t and (t["bank"] != "none" or t["premise"] or t["tags"])) and x["qid"] not in l_qa:
            continue
        adj = []
        if abs(q["adj"]) >= 0.01:
            adj.append({"label": "Premise check against the outside record", "delta": round(q["adj"], 2),
                        "why": f"{q['backing_origins']} independent source(s) back what the question asserts; {q['undercut_origins']} contradict it."})
        if x["a_score"] is not None and y["a_score"] != x["a_score"]:
            adj.append({"label": "Answer discounted: outside reporting or analysis contests what was said", "delta": round(y["a_score"] - x["a_score"], 2), "why": f"Answer score {x['a_score']} to {y['a_score']} of 1."})
        o_qa[x["qid"]] = {"insight": y["insight"], "q_grade": y["q_grade"], "a_score": y["a_score"], "x_score": y["x_score"], **(t or {}), "adj": adj}
    ex_of, _ = cs.exchange_map(d, ANCHOR)
    # ---- digests, built from the scores (no model-written narrative)
    focus = []
    for k, (title, rx) in FOCUS.items():
        ss = [s for s in hearing if re.search(rx, s["claim"] + " " + s["quote"], re.I)]
        led = Counter(st[s["sid"]]["standing"] for s in ss)
        ch = sum(1 for s in ss if st[s["sid"]]["grade"] != s["grade"])
        focus.append({"key": k, "title": title, "sids": [s["sid"] for s in sorted(ss, key=lambda s: st[s["sid"]]["score"] - s["score"])],
                      "counts": dict(led), "changed": ch,
                      "line": f"{len(ss)} sworn statements. Outside reporting contradicts {led['reporting_contradicts']} and undermines {led['reporting_undermines']}; outside analysis disputes {led['analysis_disputes']}; background reporting sits against {led['background_against']}; "
                              f"{led['reporting_backs'] + led['analysis_backs'] + led['background_for']} are backed; {led['mixed']} split; {led['none'] + led['commentary_only']} are not addressed. {ch} change letter with counterweights."})
    asked = {r["key"].split("|")[0] for r in links["question"] if r["final"]["q_relation"] in ("backs_premise", "same_issue", "undercuts_premise")}
    unasked = [pid for pid in sorted(shown, key=lambda x: -pts[x]["importance"]) if pts[pid]["stance"] == "adverse" and pts[pid]["importance"] >= 4 and pid not in asked
               and cs.BASIS[pts[pid]["basis"]][0] in ("H", "R")]
    digest = {"focus": focus, "top_contested": [m["sid"] for m in rep["top_movers"]], "unasked": unasked[:40],
              "questions": {t: [qid for qid, v in qtags.items() if v["premise"] == t] for t in ("grounded", "off_base", "mixed")} |
                           {t: [qid for qid, v in qtags.items() if t in v["tags"]] for t in ("pressed", "passed")}}
    sources = []
    for c in COUNTER:
        s = src[c["key"]]
        mine = [p for pid, p in pts.items() if pid in shown and p["video"] == c["key"]]
        title = c["title"].split("|")[0].strip()
        sources.append({"k": c["key"], "id": c["id"], "date": c["date"], "channel": c["channel"], "title": c["title"], "label": f"{c['channel']}: {title}"[:60], "short": c["channel"],
                        "format": fmt[c["key"]], "when": when(c["key"]),
                        "summary": s.get("summary"), "speakers": [{"name": x.get("name") or nice(x.get("role") or x.get("label") or "speaker"), "role": x.get("role") if x.get("name") else None} for x in s.get("speakers", []) if not x.get("clip_only")][:8],
                        "n": len(mine), "stance": dict(Counter(p["stance"] for p in mine))})
    data_sha = hashlib.sha256((ROOT / "app" / "data" / "data.json").read_bytes()).hexdigest()
    overlay = {
        "meta": {"schema": 1, "base": {"data_built": d["meta"]["built"], "data_sha256": data_sha, "statements": len(d["statements"]), "qa": len(d["qa"])},
                 "strength": STRENGTH, "regression": "ok",
                 "bank": {"videos": len(COUNTER), "points": len(o_points), "links": sum(len(v) for v in l_st.values()), "origins": len(org["origins"]),
                          "before": sum(1 for s in sources if s["when"] == "before"), "after": sum(1 for s in sources if s["when"] != "before"),
                          "selection": "Fifteen videos chosen by the site’s owner as counter-opinion. They are not a sample of all coverage."},
                 "labels": LABELS,
                 "method": {"rules": [
                     "A counterpoint is one assertion by a named speaker in an outside video, quoted from the audio. Its weight comes from what the speaker rests it on: reporting and records, analysis, or opinion.",
                     "A reviewer set each counterpoint against the statements it bears on (contradicts, undermines, disputes, supports, background). Every reporting-class link was reviewed twice and the weaker label kept. Model scores only ordered the reading.",
                     "Sources that retell the same original report count once. Replays of the hearing inside an outside video count for nothing.",
                     "One independent source costs at most one letter; two independent reports or records can cost two. Outside evidence alone cannot produce an F. Opinion alone never changes a letter.",
                     "Repetition by Huang stops lifting a statement that outside reporting contests. Outside support raises a grade on the same scale; Huang’s own side cannot count as outside support.",
                     "A “don’t recall” can be undermined but not contradicted. No outside coverage, no change.",
                     "Background counts lightly. Reporting or analysis that is about the very matter a statement addresses, but does not conflict with what Huang said, went to two more readers, who said independently which way it leans on that statement. Where both put it on the same side it counts as analysis at the weight of a dispute, never as reporting, and background alone costs at most one letter. It works both ways."],
                     "limits": [
                         "Counterweights show how a statement stands once these fifteen videos are weighed in. They are not findings of fact: a report can be wrong, and a statement nobody has contradicted can be untrue.",
                         "The videos were chosen as counter-opinion, so the outside record leans against Huang by construction.",
                         "Whether a counterpoint contradicts or merely disputes a statement is a reviewer’s judgment; each link shows its reason and can be played.",
                         "Outside transcripts are automatic. Play the clip before relying on a quote."],
                     "constants": {k: v for k, v in P.items()}}},
        "sources": sources, "origins": org["origins"], "points": o_points,
        "links": {"st": dict(l_st), "qa": dict(l_qa), "judge": {k: dict(v) for k, v in l_j.items()}},
        "statements": o_st, "qa": o_qa, "ex": ex_of,
        "agg": {"videos": {k: v for k, v in agg.items()}, "outside_ledger": [{"key": k, "label": STANDING[k][0], "short": STANDING[k][1], "n": ledger.get(k, 0)} for k in STANDING],
                "sixth_tile": sixth, "report_card": {"as_is": card_as_is, "counter": card_cw, **({"weighted": card_w} if card_w else {})}, "importance": imp},
        "judge": judge, "digest": digest,
        "strengths": {**{name: {"hearing": rep["letters"][name]["hearing"], "changed": rep["letters"][name]["changed_hearing"],
                                "grades": {sid: [r["grade"], r["score"]] for sid, r in res[name].items() if r["score"] != r["base"]}} for name in cs.PRESETS},
                      **({"measured_strict": {"hearing": rep["background_rule"]["letters_without_it"][STRENGTH]["hearing"],
                                              "changed": rep["background_rule"]["letters_without_it"][STRENGTH]["changed_hearing"]}} if cs.BACKGROUND_RULE else {})},
    }
    text = json.dumps(overlay, ensure_ascii=False, separators=(",", ":"))
    gen = " ".join([v["line"] for v in judge.values()] + [f["line"] for f in focus] + [v["why"] for v in o_st.values()])
    assert not BANNED.search(gen), f"generated text uses a banned word: {BANNED.search(gen).group(0)}"
    assert "/Users/" not in text and "ip=" not in text
    out = (ROOT / os.environ["COUNTER_OUT"]) if os.environ.get("COUNTER_OUT") else OVERLAY
    cjson(out, overlay)
    print(f"overlay written: {out.relative_to(ROOT)} ({len(text) / 1024:.0f} KB; {len(o_points)} points, {len(o_st)} statements, {len(o_qa)} exchanges)")


if __name__ == "__main__":
    main("--write" in sys.argv)
