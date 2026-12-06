"""Counterweight scoring: pure functions, no file access except `load_base()`.

The as-is grade of a statement uses one kind of evidence, Huang's own other statements:

    score = 72 + 26*(1 - exp(-sup/0.9)) - 55*(1 - exp(-con))            (pipeline/09_score_and_build.py)

With counterweights, reviewed links from outside sources add a penalty and a bonus, and discount the credit a
statement gets from Huang repeating it:

    c     = 1 - exp(-(H + 0.5*R) / K)                 how contested: H = reporting and records, R = analysis
    pen   = min(cap, PEN_H*(1-e^(-H/K)) + PEN_R*(1-e^(-R/K)) + PEN_V*(1-e^(-V/V_SAT)))      V = opinion
    bon   = min(cap, BON_H*(1-e^(-Hs/K)) + BON_R*(1-e^(-Rs/K)))
    score = 72 + 26*(1-e^(-sup/0.9))*(1 - SELF_DISCOUNT*c) - 55*(1-e^(-con)) - pen + bon

H, R, V, Hs, Rs are "masses": for each independent origin, the weight of its strongest link, summed. A link's
weight is relation x directness x basis x source format x mode. Three presets differ only in constants and guards.
With no links every new term is exactly zero, so the as-is score comes back unchanged.
"""
import json
import math
from collections import Counter, defaultdict

from counter_common import ANCHOR, ROOT, mod

m08, m09 = mod("08_metrics_sentiment"), mod("09_score_and_build")
five, share, grade_block, ANSWER_SCORE = m08.five, m08.share, m08.grade_block, m08.ANSWER_SCORE
CONFLICT_BASE, SEV_FACTOR, SUPPORT_KINDS = m09.CONFLICT_BASE, m09.SEV_FACTOR, m09.SUPPORT_KINDS

REL_W = {"contradicts": 1.0, "undermines": 0.6, "disputes": 0.35, "supports": 1.0, "background_against": 0.35, "background_for": 0.35}
# The background rule. A reviewer may find that a point is about the very matter a statement addresses (directness 2 or 3)
# and still label it "background", because it does not logically conflict with what Huang said (a report about events set
# against a statement of belief, say). Two further readers then say, independently, which way such a point leans on that
# particular statement. With the rule on, a point both readers place on the same side counts lightly when it comes from
# reporting or analysis: as analysis, at the weight of a dispute, never as reporting. It works both ways.
# BACKGROUND_RULE = False restores the stricter reading, in which background never moves a grade.
BACKGROUND_RULE = True
BACKGROUND_MIN_DIRECT = 2
BACKGROUND = {"against": "background_against", "with": "background_for"}
FOR = {"supports", "background_for"}
DIRECT_W = {3: 1.0, 2: 0.8, 1: 0.5}  # contradicts / supports only
BASIS = {"cites_record": ("H", 1.0), "own_reporting": ("H", 0.85), "relayed_reporting": ("H", 0.6), "stated_fact": ("H", 0.6),
         "expert_analysis": ("R", 0.8), "inference": ("R", 0.5), "opinion": ("V", 1.0),
         "rhetorical": ("N", 0.0), "prediction": ("N", 0.0), "speculation": ("N", 0.0)}
FORMAT_W = {"news_report": 1.0, "news_broadcast": 1.0, "documentary": 0.9, "explainer": 0.7, "commentary": 0.6}
REPORTING_FORMATS = {"news_report", "news_broadcast", "documentary"}
MODE_W = {"asserts": 1.0, "reports": 1.0, "alleges": 0.8}  # speculates / asks never count
AGAINST = {"contradicts", "undermines", "disputes", "background_against"}
SOFT_TYPES = {"position", "value", "prediction", "commitment", "self_description", "promotion"}
CUTS = (("A", 86), ("B", 66), ("C", 48), ("D", 30), ("F", 0))
ORDER = [g for g, _ in CUTS]
FLOOR = dict(CUTS)

PRESETS = {
    # one origin costs at most a letter; opinion never moves a letter; outside evidence alone cannot produce an F
    "measured": dict(K=0.8, PEN={"H": 32, "R": 14, "V": 4}, V_SAT=1.5, PEN_CAP=40, BON={"H": 16, "R": 6}, BON_CAP=18,
                     SELF_DISCOUNT=0.75, OPINION_LETTERS=0, ONE_ORIGIN_GUARD=True, OUTSIDE_FLOOR=30),
    # two reports can fail a statement on their own; analysis can cost two letters; opinion can cost one
    "hard_line": dict(K=0.8, PEN={"H": 44, "R": 24, "V": 10}, V_SAT=1.5, PEN_CAP=55, BON={"H": 16, "R": 6}, BON_CAP=18,
                      SELF_DISCOUNT=0.75, OPINION_LETTERS=1, ONE_ORIGIN_GUARD=False, OUTSIDE_FLOOR=None),
    # only reporting and records move a grade
    "facts_only": dict(K=0.8, PEN={"H": 32, "R": 0, "V": 0}, V_SAT=1.5, PEN_CAP=40, BON={"H": 16, "R": 0}, BON_CAP=18,
                       SELF_DISCOUNT=0.75, OPINION_LETTERS=0, ONE_ORIGIN_GUARD=True, OUTSIDE_FLOOR=30, FACTS_ONLY=True),
}


def letter(score):
    return next((g for g, lo in CUTS if score >= lo), "F")


def letter_below(g, steps=1):
    return ORDER[min(len(ORDER) - 1, ORDER.index(g) + steps)]


def sat(x, k):
    return 1 - math.exp(-x / k) if x > 0 else 0.0


# ------------------------------------------------------------------ one link
def classify(link, point, fmt, st, background=None):
    """(side, class, weight, origin group, effective relation) for one reviewed link, or None when it carries no weight.
    side: 'against' | 'for'.  class: 'H' reporting and records, 'R' analysis, 'V' opinion.
    background: apply the background rule (default: BACKGROUND_RULE)."""
    rel = link.get("relation")
    if rel == "context" and (BACKGROUND_RULE if background is None else background) and int(link.get("directness") or 0) >= BACKGROUND_MIN_DIRECT:
        rel = BACKGROUND.get(link.get("bearing"))
    if rel not in REL_W:
        return None  # context, echo, unrelated
    mode = point.get("mode", "asserts")
    if mode not in MODE_W:
        return None
    basis = link.get("basis_downgrade") or point.get("basis")
    cls, bw = BASIS.get(basis, ("N", 0.0))
    if cls == "N":
        return None
    direct = int(link.get("directness") or 2)
    party = point.get("party", "independent")
    if rel == "contradicts" and (direct == 1 or st.get("type") == "non_answer"):
        rel = "undermines"  # a tangential point, or a "don't recall", can be undermined but not contradicted
    if rel in FOR and party == "subject_side":
        return None  # Huang's own side cannot count as outside support
    origin_party = point.get("origin_party")
    if rel in FOR and origin_party == "subject_side":
        return None  # NVIDIA's own statements, relayed by someone else, are still Huang's side
    if cls == "H" and ({party, origin_party} & {"questioner_side", "other_interested"}):
        cls, bw = "R", min(bw, 0.5)  # an interested party's account (a lawmaker who questioned Huang, a short seller) is never reporting-class
    if cls == "H" and basis == "own_reporting" and fmt not in REPORTING_FORMATS:
        cls = "R"  # "our reporting" from a channel that does no reporting is analysis at best
    if basis == "stated_fact" and fmt not in REPORTING_FORMATS:
        cls, bw = "R", 0.4  # a fact stated without a source by a channel that does no reporting: weak, and never reporting-class
    if cls == "H" and basis == "relayed_reporting" and not point.get("origin"):
        cls, bw = "V", 1.0  # "reports say", with no report anyone can name
    if cls == "H" and rel in ("disputes", "background_against", "background_for"):
        cls = "R"  # disbelief, and background, are never reporting-class
    if cls == "V" and rel in ("background_against", "background_for"):
        return None  # background counts only when it comes from reporting or analysis
    soft = st.get("type") in SOFT_TYPES or st.get("checkable") is False
    if cls == "H" and soft and rel in AGAINST and not link.get("fact_premise"):
        cls = "R"  # a position or prediction is not contradicted by a report unless it rests on a factual premise
    w = REL_W[rel] * (DIRECT_W.get(direct, 0.8) if rel in ("contradicts", "supports") else 1.0) * bw * FORMAT_W.get(fmt, 0.6) * MODE_W[mode]
    if rel in FOR and cls == "V":
        return None  # applause is not support
    group = point.get("origin") or point.get("group") or f"voice:{point.get('channel', point.get('video', '?'))}"
    return ("for" if rel in FOR else "against", cls, w, group, rel)


def masses(items):
    """items: classify() results -> {'H','R','V','Hs','Rs'} masses and the independent origins behind each."""
    best = defaultdict(float)
    for side, cls, w, group, _rel in items:
        k = (cls if side == "against" else cls + "s", group)
        best[k] = max(best[k], w)
    m = {"H": 0.0, "R": 0.0, "V": 0.0, "Hs": 0.0, "Rs": 0.0}
    groups = defaultdict(set)
    for (k, group), w in best.items():
        m[k] = m.get(k, 0.0) + w
        groups[k].add(group)
    m["n_sub"] = len(groups["H"] | groups["R"])  # independent substantive origins against
    sub = [i for i in items if i[0] == "against" and i[1] in ("H", "R")]
    m["bg_only"] = bool(sub) and all(i[4] == "background_against" for i in sub)  # nothing against it but background
    m["n_for"] = len(groups["Hs"] | groups["Rs"])
    m["n_voiced"] = len(groups["V"])
    return m


# ------------------------------------------------------------------ one statement
def score_statement(sup, con, m, P):
    """sup, con: the statement's own-record sums (see base_parts). m: masses(). P: a preset.
    Returns the counterweighted score and the parts that explain it. With m all zero this is the as-is score."""
    K = P["K"]
    H, R, V, Hs, Rs = m["H"], m["R"], m["V"], m["Hs"], m["Rs"]
    if P.get("FACTS_ONLY"):
        R = V = Rs = 0.0
    self_credit = 26 * (1 - math.exp(-sup / 0.9))
    conflict = 55 * (1 - math.exp(-con))
    c = sat(H + 0.5 * R, K)
    pen_h, pen_r, pen_v = P["PEN"]["H"] * sat(H, K), P["PEN"]["R"] * sat(R, K), P["PEN"]["V"] * sat(V, P["V_SAT"])
    pen = min(P["PEN_CAP"], pen_h + pen_r + pen_v)
    bon = min(P["BON_CAP"], P["BON"]["H"] * sat(Hs, K) + P["BON"]["R"] * sat(Rs, K))
    kept = self_credit * (1 - P["SELF_DISCOUNT"] * c)
    raw = 72 + kept - conflict - pen + bon
    guards = []
    # opinion may move the letter by at most OPINION_LETTERS, measured against the same evidence without it
    no_v = raw + pen - min(P["PEN_CAP"], pen_h + pen_r)
    bound = FLOOR[letter_below(letter(round_half(no_v)), P["OPINION_LETTERS"])]
    if raw < bound <= no_v:
        raw = bound
        guards.append("opinion")
    # a single independent origin costs at most one letter beyond the loss of repetition credit
    if P["ONE_ORIGIN_GUARD"] and (H > 0 or R > 0) and m["n_sub"] < 2:
        bound = FLOOR[letter_below(letter(round_half(72 - conflict)))]
        if raw < bound:
            raw = bound
            guards.append("one_origin")
    # background alone, however many sources, costs at most one letter
    if m.get("bg_only"):
        bound = FLOOR[letter_below(letter(round_half(72 + self_credit - conflict)))]
        if raw < bound:
            raw = bound
            guards.append("background")
    # outside evidence alone cannot take a statement below the floor; Huang's own record has to conflict as well
    if P["OUTSIDE_FLOOR"] is not None and con == 0 and raw < P["OUTSIDE_FLOOR"]:
        raw = P["OUTSIDE_FLOOR"]
        guards.append("outside_floor")
    score = max(0, min(100, round_half(raw)))
    return {"score": score, "grade": letter(score), "c": c,
            "parts": {"self": round(kept, 1), "self_lost": round(self_credit - kept, 1), "conflict": round(conflict, 1),
                      "pen_reporting": round(pen_h, 1), "pen_analysis": round(pen_r, 1), "pen_opinion": round(pen_v, 1),
                      "pen": round(pen, 1), "bonus": round(bon, 1)}, "guards": guards}


def round_half(x):
    """Python's round(), which is what step 09 uses (banker's rounding on exact halves)."""
    return round(x)


def standing(items, m, P=None):
    """Outside standing of a statement, first match wins. items: classify() results.
    Anything that carries weight on both sides makes it "mixed"; on one side, the strongest kind of link names it."""
    facts = bool(P and P.get("FACTS_ONLY"))
    live = [i for i in items if i[1] == "H" or (i[1] == "R" and not facts)]
    against, backing = [i for i in live if i[0] == "against"], [i for i in live if i[0] == "for"]
    if against and backing:
        return "mixed"
    if any(i[1] == "H" for i in against):
        return "reporting_contradicts" if any(i[1] == "H" and i[4] == "contradicts" for i in against) else "reporting_undermines"
    if against:
        return "analysis_disputes" if any(i[4] != "background_against" for i in against) else "background_against"
    if any(i[1] == "H" for i in backing):
        return "reporting_backs"
    if backing:
        return "analysis_backs" if any(i[4] != "background_for" for i in backing) else "background_for"
    if any(i[0] == "against" for i in items):
        return "commentary_only"
    return "none"


# ------------------------------------------------------------------ the as-is record (for the regression gate)
def load_base():
    d = json.loads((ROOT / "app" / "data" / "data.json").read_text())
    return d


def base_parts(d):
    """sid -> (sup, con, score) recomputed from data.json exactly as step 09 computes them."""
    W = {v["key"]: m09.weight(v["key"])[2] for v in m09.VIDEOS}
    by = {s["sid"]: s for s in d["statements"]}
    out = {}
    for s in d["statements"]:
        wi, sup, con = W[s["video"]], 0.0, 0.0
        for r in s.get("rel") or []:
            o = by[r["sid"]]
            wj, same = W[o["video"]], o["video"] == s["video"]
            if r["kind"] in SUPPORT_KINDS:
                sup += wj * (0.5 if same else 1.0) * (0.6 if r["kind"] == "refinement" else 1.0)
            elif r["kind"] in CONFLICT_BASE:
                con += CONFLICT_BASE[r["kind"]] * SEV_FACTOR.get(r["sev"], 0.85) * 2 * wj / (wi + wj)
        score = max(0, min(100, round(72 + 26 * (1 - math.exp(-sup / 0.9)) - 55 * (1 - math.exp(-con)))))
        out[s["sid"]] = (sup, con, score)
    return out


def exchange_map(d, key):
    """Which exchange each statement was said in: the app's rule (app/mobile.js mData), ported."""
    sts = sorted((s for s in d["statements"] if s["video"] == key), key=lambda s: s["start"])
    xs = sorted((x for x in d["qa"] if x["video"] == key), key=lambda x: x["q_start"])
    ex_of, by_q = {}, {}
    for s in sts:
        x = next((q for q in xs if q.get("a_start") is not None and q["a_start"] - 2 <= s["start"] <= q["a_end"] + 2), None) \
            or next((q for q in reversed(xs) if q["q_start"] <= s["start"] and s["start"] - q["q_start"] < 150), None)
        if x:
            ex_of[s["sid"]] = x["qid"]
            by_q.setdefault(x["qid"], []).append(s["sid"])
    return ex_of, by_q


# ------------------------------------------------------------------ questions and answers
def premise_adjust(qlinks, points, formats, K=0.8, facts_only=False):
    """qlinks: reviewed (point, exchange) rows. Returns (adjustment on the 1-5 insight scale, backed, undercut, detail).
    Backing counts sources from before the hearing, or later original reporting that is not an echo of the room.
    Undercutting counts independent sources from any date. Opinion and interested parties count for nothing."""
    back, under = defaultdict(float), defaultdict(float)
    for l in qlinks:
        p = points[l["pid"]]
        if l.get("q_relation") not in ("backs_premise", "undercuts_premise"):
            continue
        cls, bw = BASIS.get(p.get("basis"), ("N", 0.0))
        if cls in ("N", "V") or p.get("party") in ("subject_side", "questioner_side") or p.get("mode", "asserts") not in MODE_W:
            continue
        if cls == "R" and facts_only:
            continue
        w = bw * FORMAT_W.get(formats[p["video"]], 0.6) * MODE_W[p.get("mode", "asserts")] * (1.0 if cls == "H" else 0.5)
        group = p.get("origin") or f"voice:{p.get('channel', p['video'])}"
        if l["q_relation"] == "backs_premise":
            if p.get("when") == "before" or (p.get("basis") in ("cites_record", "own_reporting") and not l.get("echo")):
                back[group] = max(back[group], w)
        else:
            under[group] = max(under[group], w)
    B, U = sat(sum(back.values()), K), sat(sum(under.values()), K)
    return 0.5 * B - 1.0 * U, B, U, {"backing_origins": len(back), "undercut_origins": len(under)}


def regrade_exchange(x, p_adj=0.0, c_ans=0.0):
    """A copy of one exchange with counterweighted insight, question grade, answer score and exchange score."""
    y = dict(x)
    ins = 0.65 * (x.get("q_quality") or 3) + 0.35 * (x.get("q_challenge") or 3)
    ins = max(1.0, min(5.0, ins + p_adj)) if p_adj else ins
    a = ANSWER_SCORE.get(x.get("a_responsiveness"))
    if a is not None and c_ans:
        a = a * (1 - 0.5 * c_ans)
    y["insight"] = round(ins, 2)
    y["q_grade"] = five(ins)
    y["a_score"] = a if a is None or not c_ans else round(a, 3)
    y["x_score"] = round(((ins / 5) * (a or 0)) ** 0.5, 3)
    return y


# ------------------------------------------------------------------ the hearing report card (ported from app/mobile.js)
M_GP = {"A": 4, "A−": 3.7, "B+": 3.3, "B": 3, "B−": 2.7, "C+": 2.3, "C": 2, "C−": 1.7, "D": 1, "F": 0}
STEPS = ["A", "A−", "B+", "B", "B−", "C+", "C", "C−", "D", "F"]


def from_gp(g):
    for lo, name in ((3.85, "A"), (3.5, "A−"), (3.15, "B+"), (2.85, "B"), (2.5, "B−"), (2.15, "C+"), (1.85, "C"), (1.35, "C−"), (0.5, "D")):
        if g >= lo:
            return name
    return "F"


def report_card(d, grades, extra=None):
    """The five tiles the app shows for the hearing, and Overall. `grades` is the hearing's grade_block.
    `extra`: an optional sixth tile grade (the outside record)."""
    key = d["meta"]["anchor"]
    sts = [s for s in d["statements"] if s["video"] == key]
    by = {s["sid"]: s for s in d["statements"]}
    L = {x["key"]: x["n"] for x in d["meta"]["ledger"]}
    hearing = [c for c in d["conflicts"] if c.get("scope") == "hearing"]
    hard = sum(1 for c in hearing if c["kind"] in ("contradiction", "reversal"))
    clash = sum(1 for s in sts if any(r["kind"] in CONFLICT_BASE and by[r["sid"]]["video"] == key for r in s.get("rel") or []))
    within = STEPS[min(len(STEPS) - 1, STEPS.index(share(1 - clash / max(len(sts), 1))) + (1 if hard else 0))]
    comparable = L.get("matches_prior", 0) + L.get("shifted_prior", 0) + L.get("contradicts_prior", 0)
    prior = share((L.get("matches_prior", 0) + 0.5 * L.get("shifted_prior", 0)) / comparable) if comparable else share(0)
    tiles = [grades["questions"], grades["answers"], grades["interaction"], within, prior] + ([extra] if extra else [])
    graded = [t for t in tiles if t in M_GP]
    gpa = sum(M_GP[t] for t in graded) / max(len(graded), 1)
    return {"tiles": tiles, "overall": from_gp(gpa), "gpa": round(gpa, 2)}


# ------------------------------------------------------------------ importance of the matter
# With counterweights on, the hearing's report card counts each sworn statement and each exchange by how much its topic
# matters: counter-intelligence, national security, smuggling and China most, company and personal background least.
# The ranking is the owner's (5 December 2026: "counter intelligence and geopolitical and smuggling weighted higher than
# nvidia company info"). It changes the report card only, never the grade of a single statement or question.
IMPORTANCE_RULE = True
IMPORTANCE = {
    "national-security": 3, "personal-conduct-scandal": 3, "knowledge-recollection": 3,     # counter-intelligence: the clearance, the relationship, what Huang knew
    "chip-smuggling-diversion": 3, "export-controls": 3,                                     # smuggling and the export rules
    "china-chip-sales": 3, "china-government-relations": 3,                                  # geopolitics: China
    "trump-administration": 2, "us-ai-leadership": 2, "board-governance": 2,                 # politics at home, the AI race, how the board handled it
}                                                                                            # every other topic counts once
IMPORTANCE_TIERS = {3: "Counter-intelligence, national security, smuggling and China", 2: "Politics at home, the AI race and the board", 1: "The company, its products and personal background"}
STANDS = {"reporting_backs": 1, "analysis_backs": 1, "background_for": 1, "mixed": 0.5, "background_against": 0.5,
          "reporting_contradicts": 0, "reporting_undermines": 0, "analysis_disputes": 0}
PRIOR = {"matches_prior": 1, "shifted_prior": 0.5, "contradicts_prior": 0}


def importance(topic):
    return IMPORTANCE.get(topic, 1)


def weighted_card(d, xs, standing, w):
    """The hearing's six tiles and Overall with every exchange and sworn statement counted w(topic) times.
    `xs`: the hearing's exchanges as regraded; `standing`: sid -> outside standing. With w = 1 it equals report_card()."""
    key = d["meta"]["anchor"]
    sts = [s for s in d["statements"] if s["video"] == key]
    by = {s["sid"]: s for s in d["statements"]}
    W = lambda items: sum(w(i.get("topic")) for i in items)
    ins = sum(w(x.get("topic")) * x["insight"] for x in xs) / W(xs)
    ans = [x for x in xs if x["a_score"] is not None]
    a = sum(w(x.get("topic")) * (x.get("q_challenge") or 3) * x["a_score"] for x in ans) / sum(w(x.get("topic")) * (x.get("q_challenge") or 3) for x in ans)
    inter = sum(w(x.get("topic")) * x["x_score"] for x in xs) / W(xs)
    hard = sum(1 for c in d["conflicts"] if c.get("scope") == "hearing" and c["kind"] in ("contradiction", "reversal"))
    clean = 1 - W([s for s in sts if any(r["kind"] in CONFLICT_BASE and by[r["sid"]]["video"] == key for r in s.get("rel") or [])]) / W(sts)
    comp = [s for s in sts if s.get("ledger") in PRIOR]
    prior = sum(w(s["topic"]) * PRIOR[s["ledger"]] for s in comp) / W(comp) if comp else 0
    adr = [s for s in sts if standing.get(s["sid"]) in STANDS]
    tiles = [five(ins), share(a), share(inter), STEPS[min(len(STEPS) - 1, STEPS.index(share(clean)) + (1 if hard else 0))], share(prior)]
    scores = [round(ins, 2), round(a, 3), round(inter, 3), round(clean, 3), round(prior, 3)]
    if len(adr) >= 5:
        out = sum(w(s["topic"]) * STANDS[standing[s["sid"]]] for s in adr) / W(adr)
        tiles.append(share(out))
        scores.append(round(out, 3))
    gpa = sum(M_GP[t] for t in tiles) / len(tiles)
    return {"tiles": tiles, "scores": scores, "overall": from_gp(gpa), "gpa": round(gpa, 2)}


def letter_counts(grades):
    return dict(Counter(grades))
