# -*- coding: utf-8 -*-
"""Checks profile.json: schema, counts, ids, quoted fragments, and the numbers it cites."""
import json, pathlib, re, sys
from collections import Counter

ROOT = str(pathlib.Path(__file__).resolve().parent.parent) + "/"
A = ROOT + "data/analysis/"
P = json.load(open(A + "profile.json"))
S = {s["sid"]: s for s in json.load(open(A + "scored_statements.json"))}
Q = {q["qid"]: q for q in json.load(open(A + "qa_scored.json"))}
D = json.load(open(ROOT + "app/data/data.json"))
M = json.load(open(A + "metrics.json"))
problems = []


def bad(msg):
    problems.append(msg)


# ---- schema and counts
for k in ["headline", "caveat", "verdicts", "character", "policy_beliefs", "philosophies", "drives", "patterns", "pressure", "lenses"]:
    if k not in P:
        bad(f"missing key {k}")
VQ = ["Is he a liar?", "Is he principled?", "Does his story change with the room?",
      "How does he behave under oath and under pressure?", "Whose interests do his positions serve?"]
if [v["q"] for v in P["verdicts"]] != VQ:
    bad("verdict questions / order wrong")


def rng(name, n, lo, hi):
    if not lo <= n <= hi:
        bad(f"{name}: {n} not in {lo}-{hi}")


rng("character", len(P["character"]), 7, 9)
rng("policy_beliefs", len(P["policy_beliefs"]), 10, 16)
rng("philosophies", len(P["philosophies"]), 6, 9)
rng("drives", len(P["drives"]), 4, 6)
rng("patterns", len(P["patterns"]), 4, 6)
rng("pressure", len(P["pressure"]), 3, 5)
for k in ["policymakers", "investors", "partners"]:
    rng(f"lens {k}", len(P["lenses"][k]["points"]), 4, 6)
    for f in ["audience", "summary", "points"]:
        if f not in P["lenses"][k]:
            bad(f"lens {k} missing {f}")


def sentences(t):
    t = re.sub(r"\b(Sen|U\.S|e\.g|i\.e|vs)\.", lambda m: m.group(0).replace(".", "<dot>"), t)
    t = re.sub(r"(\d)\.(\d)", r"\1<dot>\2", t)
    return len([x for x in re.split(r"(?<=[.?!])['\"]?\s+(?=[A-Z0-9'\"(])", t.strip()) if x.strip()])


rng("headline sentences", sentences(P["headline"]), 2, 3)
rng("caveat sentences", sentences(P["caveat"]), 2, 3)
for v in P["verdicts"]:
    rng(f"verdict '{v['q']}' basis sentences", sentences(v["basis"]), 3, 5)
    rng(f"verdict '{v['q']}' for", len(v["for"]), 2, 5)
    rng(f"verdict '{v['q']}' against", len(v["against"]), 2, 5)
    rng(f"verdict '{v['q']}' evidence", len(v["evidence"]), 4, 8)
    for f in ["q", "a", "basis", "for", "against", "evidence"]:
        if not v.get(f):
            bad(f"verdict {v['q']} empty {f}")
    if sum(1 for e in v["evidence"][:4] if e in S) < 4:
        bad(f"verdict {v['q']}: first four evidence ids should be statements (overview shows only those)")
for c in P["character"]:
    if c["rating"] not in ("strong", "mixed", "weak", "not shown"):
        bad(f"rating {c['rating']}")
    rng(f"trait '{c['trait']}' assessment sentences", sentences(c["assessment"]), 2, 3)
    if not c["for"] or not c["against"] or not c["evidence"]:
        bad(f"trait {c['trait']} missing for/against/evidence")
for b in P["policy_beliefs"]:
    if b["held"] not in ("firmly", "conditionally", "shifted", "reversed", "first stated under oath"):
        bad(f"held {b['held']}")
    if b["interest"] not in ("aligned", "neutral", "against"):
        bad(f"interest {b['interest']}")
    rng(f"belief '{b['area']}' sentences", sentences(b["belief"]), 1, 1)
    rng(f"belief '{b['area']}' consistency sentences", sentences(b["consistency"]), 1, 1)
    # earliest first
    order = {"jre": 0, "gtc": 1, "lex": 2, "dwarkesh": 3, "senate": 4}
    vs = [order[e.split("-")[0]] for e in b["evidence"]]
    if vs != sorted(vs):
        bad(f"belief '{b['area']}' evidence not earliest-first: {b['evidence']}")
for x in P["philosophies"]:
    rng(f"philosophy '{x['title']}' sentences", sentences(x["text"]), 2, 4)
    if x["in_his_words"] not in S:
        bad(f"in_his_words {x['in_his_words']} not a statement id")
    if x["in_his_words"] not in x["evidence"]:
        bad(f"philosophy '{x['title']}': in_his_words not in evidence")
for k in ["drives", "patterns", "pressure"]:
    for x in P[k]:
        rng(f"{k} '{x['title']}' sentences", sentences(x["text"]), 2, 5)
        if not x.get("evidence"):
            bad(f"{k} {x['title']} no evidence")

# ---- ids: every id in an evidence list or mentioned in any text must exist
ID = re.compile(r"\b(?:jre|gtc|lex|dwarkesh|senate)-[sq]\d{3}\b")
all_ids, texts = [], []


def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            walk(v, path + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, f"{path}[{i}]")
    elif isinstance(o, str):
        is_id_field = path.endswith("]") and "/evidence[" in path or path.endswith("/in_his_words")
        if is_id_field:
            if not ID.fullmatch(o):
                bad(f"{path}: '{o}' is not an id")
            all_ids.append((path, o))
        else:
            texts.append((path, o))
            for m in ID.findall(o):
                all_ids.append((path, m))


walk(P)
missing = [(p, i) for p, i in all_ids if i not in S and i not in Q]
for p, i in missing:
    bad(f"unknown id {i} at {p}")
# duplicates inside one evidence list
for p, o in [(p, o) for p, o in all_ids]:
    pass


def dupcheck(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "evidence" and len(v) != len(set(v)):
                bad(f"duplicate ids in {path}/evidence")
            dupcheck(v, path + "/" + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            dupcheck(v, f"{path}[{i}]")


dupcheck(P)

# ---- quoted fragments must be his words: found in the statement / answer quotes or the transcripts
def norm(t):
    t = t.lower().replace("’", "'").replace("‘", "'")
    t = re.sub(r"'", "", t)
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9$% ]", " ", t)).strip()


corpus_cited = {i: norm(S[i]["quote"]) for i in S}
corpus_cited.update({i: norm((Q[i].get("a_quote") or "")) for i in Q})
TR = {}
for k in ["senate", "jre", "lex", "dwarkesh", "gtc"]:
    TR[k] = " ¶ ".join(norm(p["text"]) for p in json.load(open(ROOT + f"app/data/transcripts/{k}.json"))["paragraphs"])
allq = " ¶ ".join(corpus_cited.values())
FRAG = re.compile(r"(?<![A-Za-z0-9])'([^']*(?:'(?=[A-Za-z])[^']*)*)'(?![A-Za-z0-9])")
ALLOW = {"sir", "ma'am", "I"}  # forms of address / the pronoun count, not quotations to verify
n_frag = n_local = 0
for path, t in texts:
    for m in FRAG.finditer(t):
        frag = m.group(1).strip()
        if not frag or frag in ALLOW:
            continue
        n_frag += 1
        f = norm(frag)
        # prefer: found in a quote of an id cited in the same string or the same card
        near_ids = ID.findall(t)
        if any(f in corpus_cited.get(i, "") for i in near_ids):
            n_local += 1
            continue
        if f in allq or any(f in TR[k] for k in TR):
            continue
        bad(f"quote not found in record: '{frag}' at {path}")

# ---- numbers cited in the text, checked against the current build
L = {x["key"]: x["n"] for x in D["meta"]["ledger"]}
cnt = D["meta"]["counts"]
sen = [s for s in S.values() if s["video"] == "senate"]
si = Counter(s["self_interest"] for s in S.values())
pairs = {}
for s in S.values():
    for r in s["rel"]:
        pairs[tuple(sorted([s["sid"], r["sid"]]))] = r["kind"]
cross = [k for (a, b), k in pairs.items() if (S[a]["video"] == "senate") != (S[b]["video"] == "senate")]
cc = Counter(cross)
hc = Counter((c["kind"]) for c in D["conflicts"] if c["scope"] == "hearing")
r = M["senate"]["responsiveness"]
answered = r["direct"] + r["partial"] + r["deflect"] + r["no_recall"]
expect = {
    "sworn statements": (len(sen), 211),
    "ledger contradicts_prior": (L["contradicts_prior"], 0),
    "ledger conflict_within": (L["conflict_within"], 2),
    "ledger shifted_prior": (L["shifted_prior"], 19),
    "ledger tension_within": (L["tension_within"], 47),
    "ledger matches_prior": (L["matches_prior"], 19),
    "ledger no_prior": (L["no_prior"], 124),
    "pairs reviewed": (cnt["pairs_reviewed"], 788),
    "statements": (cnt["statements"], 704),
    "qa": (cnt["qa"], 507),
    "aligned": (si["aligned"], 410), "neutral": (si["neutral"], 239), "against": (si["against"], 55),
    "against under oath": (sum(1 for s in sen if s["self_interest"] == "against"), 36),
    "aligned under oath": (sum(1 for s in sen if s["self_interest"] == "aligned"), 100),
    "gtc aligned": (sum(1 for s in S.values() if s["video"] == "gtc" and s["self_interest"] == "aligned"), 84),
    "gtc total": (sum(1 for s in S.values() if s["video"] == "gtc"), 90),
    "sworn non-answers": (sum(1 for s in sen if s["type"] == "non_answer"), 37),
    "non-answers on knowledge": (sum(1 for s in sen if s["type"] == "non_answer" and s["topic"] == "knowledge-recollection"), 27),
    "cross pairs judged related": (cc["consistent"] + cc["refinement"] + cc["tension"] + cc["shift"], 114),
    "cross consistent+refinement": (cc["consistent"] + cc["refinement"], 89),
    "cross tension+shift": (cc["tension"] + cc["shift"], 25),
    "cross contradiction": (cc["contradiction"] + cc["reversal"], 0),
    "hearing contradiction": (hc["contradiction"], 1), "hearing reversals": (hc["reversal"], 2), "hearing tensions": (hc["tension"], 32),
    "senate no_recall answers": (r["no_recall"], 26), "senate answered": (answered, 245), "senate deflect": (r["deflect"], 33),
    "senate direct %": (round(100 * M["senate"]["direct_rate"]), 42), "dwarkesh direct %": (round(100 * M["dwarkesh"]["direct_rate"]), 39),
    "jre direct %": (round(100 * M["jre"]["direct_rate"]), 74), "lex direct %": (round(100 * M["lex"]["direct_rate"]), 79),
    "dwarkesh deflect": (M["dwarkesh"]["responsiveness"]["deflect"], 14), "dwarkesh n": (M["dwarkesh"]["n_qa"], 71),
    "trump direct": (M["senate"]["by_topic"]["trump-administration"]["direct"], 21),
    "smuggling direct": (M["senate"]["by_topic"]["chip-smuggling-diversion"]["direct"], 18),
    "warner direct %": (round(100 * M["senate"]["by_questioner"]["Sen. Mark Warner"]["direct_rate"]), 78),
}
tt = M["senate"]["by_topic"]["trump-administration"]
expect["trump answered"] = (sum(tt.get(k, 0) for k in ["direct", "partial", "deflect", "no_recall"]), 29)
ts = M["senate"]["by_topic"]["chip-smuggling-diversion"]
expect["smuggling answered"] = (sum(ts.get(k, 0) for k in ["direct", "partial", "deflect", "no_recall"]), 59)
for k, (got, want) in expect.items():
    if got != want:
        bad(f"number drift: {k} is {got} in the data, profile text says {want}")
print("norecall/1k", {k: M[k]["norecall_per_1k"] for k in M}, "| absolutes/1k", {k: M[k]["absolutes_per_1k"] for k in M},
      "| hedges/1k", {k: M[k]["hedges_per_1k"] for k in M}, "| I/1k", {k: M[k]["i_per_1k"] for k in M})

print(f"ids checked: {len(all_ids)} ({len(set(i for _, i in all_ids))} distinct) | quoted fragments checked: {n_frag} ({n_local} found in a quote cited alongside)")
print("counts:", {k: len(P[k]) for k in ["verdicts", "character", "policy_beliefs", "philosophies", "drives", "patterns", "pressure"]},
      {k: len(v["points"]) for k, v in P["lenses"].items()})
print("data build:", D["meta"]["built"], "| ledger:", L)
if problems:
    print("\nPROBLEMS")
    for p in problems:
        print(" -", p)
    sys.exit(1)
print("OK")
