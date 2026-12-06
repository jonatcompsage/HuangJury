#!/usr/bin/env python3
"""Checks on the counterweight scoring that need no outside video: the as-is record is reproduced exactly when there
are no links, and the scoring rules behave as stated on synthetic links.

Usage:  .venv/bin/python pipeline/counter_selftest.py
"""
import itertools

import counter_scoring as cs

P = cs.PRESETS["measured"]
ZERO = cs.masses([])


def st(**kw):
    return {"type": "factual_claim", "checkable": True, **kw}


def link(rel, basis, direct=3, fmt="news_report", origin="o1", mode="asserts", party="independent", **kw):
    """One synthetic reviewed link, already classified."""
    point = {"basis": basis, "mode": mode, "origin": origin, "party": party, "channel": "x"}
    return cs.classify({"relation": rel, "directness": direct, **kw}, point, fmt, st(**{k: v for k, v in kw.items() if k in ("type", "checkable")}))


def score(sup, con, links, preset=P):
    items = [x for x in links if x]
    return cs.score_statement(sup, con, cs.masses(items), preset)["score"]


def regression():
    d = cs.load_base()
    base = cs.base_parts(d)
    bad = [s["sid"] for s in d["statements"] if base[s["sid"]][2] != s["score"] or cs.letter(base[s["sid"]][2]) != s["grade"]]
    assert not bad, f"as-is scores not reproduced for {len(bad)} statements, e.g. {bad[:3]}"
    for s in d["statements"]:
        sup, con, sc = base[s["sid"]]
        for name, preset in cs.PRESETS.items():
            r = cs.score_statement(sup, con, ZERO, preset)
            assert r["score"] == sc and not r["guards"], (s["sid"], name, r, sc)
    # exchanges and grade blocks, through the same functions step 08 uses
    for x in d["qa"]:
        y = cs.regrade_exchange(x)
        assert (y["insight"], y["q_grade"], y["a_score"], y["x_score"]) == (x["insight"], x["q_grade"], x["a_score"], x["x_score"]), x["qid"]
    blocks = 0
    for v in d["videos"]:
        xs = [x for x in d["qa"] if x["video"] == v["key"]]
        if not xs:
            continue
        assert cs.grade_block(xs) == v["metrics"]["grades"], v["key"]
        blocks += 1
        for name, m in v["metrics"]["by_questioner"].items():
            assert cs.grade_block([x for x in xs if x["questioner"] == name]) == m["grades"], (v["key"], name)
            blocks += 1
    key = d["meta"]["anchor"]
    senate = next(v for v in d["videos"] if v["key"] == key)
    card = cs.report_card(d, senate["metrics"]["grades"])
    # the weighted card with every weight 1 is the plain card; heavier weights never touch a statement's own grade
    hx = [x for x in d["qa"] if x["video"] == d["meta"]["anchor"]]
    flat = cs.weighted_card(d, hx, {}, lambda t: 1)
    assert flat["tiles"] == card["tiles"] and flat["gpa"] == card["gpa"], "weighted card at weight 1 differs from the report card"
    assert set(cs.IMPORTANCE) <= {t["slug"] for t in d["topics"]}, "an importance weight names a topic that does not exist"
    assert all(v in cs.IMPORTANCE_TIERS for v in cs.IMPORTANCE.values()) and 1 in cs.IMPORTANCE_TIERS
    ex_of, by_q = cs.exchange_map(d, key)
    n = sum(1 for s in d["statements"] if s["video"] == key)
    return {"statements": len(d["statements"]), "exchanges": len(d["qa"]), "grade_blocks": blocks, "report_card": card,
            "hearing_statements_mapped": f"{len(ex_of)} of {n}", "exchanges_with_a_statement": len(by_q)}


def fixtures():
    sup83 = -0.9 * __import__("math").log(1 - 11 / 26)   # a B 83: credit of 11 from repetition
    sup89 = -0.9 * __import__("math").log(1 - 17 / 26)   # an A 89
    con58 = -__import__("math").log(1 - 14 / 55)         # a C 58: one self-tension
    rows = [
        ("one reported contradiction on a B 72", score(0, 0, [link("contradicts", "own_reporting")]), (49, 51)),
        ("one record-citing contradiction on a B 72", score(0, 0, [link("contradicts", "cites_record")]), (48, 51)),
        ("one report undermining the B 83 non-recall", score(sup83, 0, [link("undermines", "own_reporting")]), (63, 65)),
        ("two independent reports on a B 72", score(0, 0, [link("contradicts", "own_reporting", origin="o1"), link("contradicts", "cites_record", origin="o2")]), (42, 45)),
        ("everything saturated, outside only", score(0, 0, [link("contradicts", "cites_record", origin=f"o{i}") for i in range(12)] + [link("contradicts", "expert_analysis", origin=f"e{i}") for i in range(12)] + [link("disputes", "opinion", origin=f"v{i}") for i in range(12)]), (30, 34)),
        ("opinion from six channels", score(0, 0, [link("disputes", "opinion", origin=f"v{i}") for i in range(6)]), (66, 71)),
        ("one expert analysis undermining", score(0, 0, [link("undermines", "expert_analysis")]), (65, 67)),
        ("one reported support", score(0, 0, [link("supports", "own_reporting")]), (81, 83)),
        ("two independent reported supports", score(0, 0, [link("supports", "own_reporting", origin="o1"), link("supports", "cites_record", origin="o2")]), (85, 88)),
        ("an A 89 by repetition, one record contradiction", score(sup89, 0, [link("contradicts", "cites_record")]), (55, 59)),
        ("a C 58 with a self-tension, two reports", score(0, con58, [link("contradicts", "own_reporting", origin="o1"), link("contradicts", "cites_record", origin="o2")]), (27, 31)),
    ]
    for name, got, (lo, hi) in rows:
        assert lo <= got <= hi, f"{name}: {got}, expected {lo}-{hi}"
    return rows


def rules():
    kinds = [("contradicts", "cites_record"), ("contradicts", "own_reporting"), ("undermines", "relayed_reporting"), ("undermines", "expert_analysis"),
             ("disputes", "inference"), ("disputes", "opinion"), ("supports", "own_reporting"), ("supports", "expert_analysis")]
    for name, preset in cs.PRESETS.items():
        for sup, con in itertools.product((0, 0.4, 1.2), (0, 0.3, 1.0)):
            base = score(sup, con, [], preset)
            for n in range(1, 4):
                for combo in itertools.combinations(range(len(kinds)), n):
                    ls = [link(kinds[i][0], kinds[i][1], origin=f"o{i}") for i in combo]
                    s = score(sup, con, ls, preset)
                    if all(kinds[i][0] != "supports" for i in combo):
                        assert s <= base, (name, sup, con, combo, s, base)          # a link against never raises a score
                        more = score(sup, con, ls + [link("contradicts", "cites_record", origin="extra")], preset)
                        assert more <= s, (name, combo)                              # and more of it never raises it either
                    if all(kinds[i][0] == "supports" for i in combo):
                        assert s >= base, (name, sup, con, combo, s, base)          # a support never lowers one
            # ten relays of one origin count as one
            one = score(sup, con, [link("contradicts", "relayed_reporting", origin="same")], preset)
            ten = score(sup, con, [link("contradicts", "relayed_reporting", origin="same", fmt=f) for f in ["explainer", "commentary"] * 4 + ["news_report"]], preset)
            assert ten == one, (name, one, ten)
            # opinion alone
            op = score(sup, con, [link("disputes", "opinion", origin=f"v{i}") for i in range(20)], preset)
            steps = cs.ORDER.index(cs.letter(op)) - cs.ORDER.index(cs.letter(base))
            assert steps <= preset["OPINION_LETTERS"], (name, base, op)
            # one independent origin: at most one letter under the statement's own-record letter without repetition credit
            if preset["ONE_ORIGIN_GUARD"]:
                s1 = score(sup, con, [link("contradicts", "cites_record", origin="solo")], preset)
                ref = cs.letter(round(72 - 55 * (1 - __import__("math").exp(-con))))
                assert cs.ORDER.index(cs.letter(s1)) <= cs.ORDER.index(ref) + 1, (name, sup, con, s1, ref)
            if preset["OUTSIDE_FLOOR"] is not None and con == 0:
                worst = score(sup, 0, [link("contradicts", "cites_record", origin=f"o{i}") for i in range(30)], preset)
                assert worst >= preset["OUTSIDE_FLOOR"], (name, worst)
    # eligibility and fairness
    assert link("contradicts", "cites_record", type="non_answer")[4] == "undermines"           # a "don't recall" cannot be contradicted
    assert link("contradicts", "cites_record", type="position")[1] == "R"                      # a position is not contradicted by a report...
    assert link("contradicts", "cites_record", type="position", fact_premise=True)[1] == "H"   # ...unless it rests on a factual premise
    assert link("supports", "own_reporting", party="subject_side") is None                     # Huang's own side cannot back Huang
    assert link("contradicts", "own_reporting", party="questioner_side")[1:3] == ("R", 0.5)    # an interested party's account is never reporting-class
    assert link("contradicts", "own_reporting", fmt="commentary")[1] == "R"                    # "our reporting" from a commentary channel
    assert link("contradicts", "relayed_reporting", origin=None)[1] == "V"                     # "reports say", unnamed
    assert link("contradicts", "prediction") is None and link("contradicts", "own_reporting", mode="speculates") is None
    for rel in ("context", "echo", "unrelated"):
        assert link(rel, "cites_record") is None
    assert link("supports", "opinion") is None
    # the background rule: direct background from reporting or analysis counts lightly, as analysis, on the side two readers put it
    bg = link("context", "cites_record", direct=2, bearing="against")
    assert bg[:3] == ("against", "R", cs.REL_W["disputes"]) and bg[4] == "background_against"
    assert link("context", "cites_record", direct=2, bearing="with")[:2] == ("for", "R")
    assert link("context", "cites_record", direct=1, bearing="against") is None                 # tangential background counts for nothing
    assert link("context", "cites_record", direct=3, bearing=None) is None                 # background the readers did not place on a side counts for nothing
    assert link("context", "opinion", direct=3, bearing="against") is None                      # nor does background opinion
    assert link("context", "own_reporting", direct=3, bearing="with", party="subject_side") is None
    assert cs.classify({"relation": "context", "directness": 3, "bearing": "against"}, {"basis": "cites_record", "mode": "asserts", "origin": "o1"}, "news_report", st(), background=False) is None
    many = [link("context", "cites_record", direct=3, bearing="against", origin=f"o{i}") for i in range(12)]
    for name, preset in cs.PRESETS.items():
        for sup, con in ((0, 0), (2.5, 0), (0.6, 0.3)):
            asis = cs.score_statement(sup, con, ZERO, preset)
            r = cs.score_statement(sup, con, cs.masses(many), preset)
            assert cs.ORDER.index(r["grade"]) - cs.ORDER.index(asis["grade"]) <= 1, (name, sup, con, asis["grade"], r["grade"])  # background alone: one letter at most
            assert r["score"] <= asis["score"]
    assert cs.standing(many, cs.masses(many)) == "background_against"
    both = many + [link("supports", "own_reporting")]
    assert cs.standing(both, cs.masses(both)) == "mixed"
    return True


if __name__ == "__main__":
    r = regression()
    print("regression: with no links, every as-is value is reproduced:", {k: v for k, v in r.items() if k != "report_card"})
    print("   hearing report card as the app computes it:", r["report_card"])
    for name, got, rng in fixtures():
        print(f"   fixture  {name:50s} -> {got} {cs.letter(got)}")
    rules()
    print("rules: monotonic; relays of one origin count once; opinion, single-origin and outside-only guards hold; eligibility and fairness rules hold")
