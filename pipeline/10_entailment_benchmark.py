#!/usr/bin/env python3
"""Step 10 — benchmark the machine entailment signals against the reviewers' labels.

The legal-case-entailment literature (COLIEE and successors) evaluates two things: whether
the retrieval stage finds the passages that matter (recall@k, MRR, P@1) and whether the
entailment classifier labels premise / hypothesis pairs correctly (precision, recall, F1,
accuracy). This step does the same for this corpus, using the 788 statement pairs that were
reviewed in context as the gold standard:

    support   = reviewer said "consistent" or "refinement"
    conflict  = reviewer said "contradiction", "reversal", "shift" or "tension"
    unrelated = reviewer said "unrelated"

A. Retrieval. For every reviewed pair that is related (support or conflict), one statement
   is used as the query and we ask at what rank the other is returned among all 704
   statements — by BM25 alone, by dense embeddings alone, by their reciprocal-rank fusion,
   and by the dense-weighted fusion the Judge uses. (The reviewed pairs were themselves
   proposed by embedding similarity, so this gold set favours the dense ranker.)
B. Entailment classifier. The cross-encoder NLI model's contradiction and entailment
   probabilities (both directions, max) are scored as classifiers of the reviewers' labels.

These numbers are why nothing in the app is called a contradiction on the model's word
alone, and why the Judge uses a language model with a bench vote on top of retrieval.

C. (optional, costs API calls) --llm N runs N self-consistency probes through the Judge:
   a sworn statement's own restatement must come back "sustained". Not run by default.

Output: data/analysis/entailment_benchmark.json (step 09 copies it into the app's Method tab)
Usage:  .venv/bin/python pipeline/10_entailment_benchmark.py [--llm N]
"""
import argparse
import json
import re
import sys
from collections import Counter

import numpy as np

from common import ANALYSIS, ROOT

SUPPORT, CONFLICT = {"consistent", "refinement"}, {"contradiction", "reversal", "shift", "tension"}
TOK = re.compile(r"[a-z0-9]+")


def prf(pred, gold):
    tp = int((pred & gold).sum())
    p = tp / max(int(pred.sum()), 1)
    r = tp / max(int(gold.sum()), 1)
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(2 * p * r / max(p + r, 1e-9), 3), "predicted": int(pred.sum()), "gold": int(gold.sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", type=int, default=0, help="number of paid self-consistency probes through the Judge")
    args = ap.parse_args()

    S = {s["sid"]: s for s in json.loads((ANALYSIS / "scored_statements.json").read_text())}
    ids = json.loads((ANALYSIS / "embedding_ids.json").read_text())
    E = np.load(ANALYSIS / "embeddings.npy")
    keep = [i for i, sid in enumerate(ids) if sid in S]
    ids, E = [ids[i] for i in keep], E[keep]
    row = {sid: i for i, sid in enumerate(ids)}
    store = json.loads((ANALYSIS / "verdicts.json").read_text())["statements"]
    import glob

    for f in sorted(glob.glob(str(ANALYSIS / "leads*.json"))):
        store += json.loads(open(f).read())
    gold = [(v["a"], v["b"], "support" if v["relation"] in SUPPORT else "conflict" if v["relation"] in CONFLICT else "unrelated") for v in store if v["a"] in row and v["b"] in row]
    print("reviewed pairs:", Counter(g for _, _, g in gold))

    # ---- A. retrieval
    docs = [TOK.findall((S[s]["claim"] + " " + S[s]["quote"]).lower()) for s in ids]
    tf = [Counter(d) for d in docs]
    dl = np.array([len(d) for d in docs], dtype=float)
    df = Counter(t for c in tf for t in c)
    idf = {t: float(np.log(1 + (len(docs) - c + 0.5) / (c + 0.5))) for t, c in df.items()}

    def bm25(q):
        out = np.zeros(len(ids))
        for i, c in enumerate(tf):
            out[i] = sum(idf[t] * c[t] * 2.5 / (c[t] + 1.5 * (0.25 + 0.75 * dl[i] / dl.mean())) for t in q if t in c)
        return out

    ranks = {"bm25": [], "dense": [], "hybrid": [], "hybrid_dense_x3": []}
    for a, b, g in gold:
        if g == "unrelated":
            continue
        for q, t in ((a, b), (b, a)):
            qi, ti = row[q], row[t]
            dense = E @ E[qi]
            lex = bm25(TOK.findall(S[q]["claim"].lower()))
            dense[qi] = lex[qi] = -1e9
            rd, rl = np.argsort(np.argsort(-dense)), np.argsort(np.argsort(-lex))
            rrf = 1 / (60 + rd) + 1 / (60 + rl)
            rrf[qi] = -1
            ranks["dense"].append(int(rd[ti]) + 1)
            ranks["bm25"].append(int(rl[ti]) + 1)
            ranks["hybrid"].append(int(np.argsort(np.argsort(-rrf))[ti]) + 1)
            rrf3 = 3 / (60 + rd) + 1 / (60 + rl)  # dense-weighted fusion: what the Judge uses
            rrf3[qi] = -1
            ranks["hybrid_dense_x3"].append(int(np.argsort(np.argsort(-rrf3))[ti]) + 1)
    retrieval = {}
    for name, r in ranks.items():
        r = np.array(r)
        retrieval[name] = {"queries": len(r), "p_at_1": round(float((r == 1).mean()), 3), "recall_at_5": round(float((r <= 5).mean()), 3), "recall_at_10": round(float((r <= 10).mean()), 3),
                           "recall_at_26": round(float((r <= 26).mean()), 3), "mrr": round(float((1 / r).mean()), 3)}
        print(f"retrieval {name:<7}", retrieval[name])

    # ---- B. NLI cross-encoder as a classifier of the reviewers' labels
    P = {frozenset((p["a"], p["b"])): p for p in json.loads((ANALYSIS / "pairs.json").read_text())}
    have = [(P[frozenset((a, b))], g) for a, b, g in gold if frozenset((a, b)) in P]
    contra = np.array([p["contra"] >= 0.5 for p, _ in have])
    entail = np.array([p["entail"] >= 0.5 for p, _ in have])
    g_conf = np.array([g == "conflict" for _, g in have])
    g_sup = np.array([g == "support" for _, g in have])
    pred3 = np.where(contra, "conflict", np.where(entail, "support", "unrelated"))
    nli = {"pairs": len(have), "contradiction_flag_vs_reviewed_conflict": prf(contra, g_conf), "entailment_flag_vs_reviewed_support": prf(entail, g_sup),
           "three_way_accuracy": round(float((pred3 == np.array([g for _, g in have])).mean()), 3),
           "majority_baseline_accuracy": round(max(Counter(g for _, g in have).values()) / len(have), 3)}
    print("NLI:", nli)

    out = {"gold_pairs": dict(Counter(g for _, _, g in gold)), "retrieval": retrieval, "nli": nli}

    # ---- C. optional paid probes through the Judge
    if args.llm:
        sys.path.insert(0, str(ROOT))
        import app_server

        corpus = app_server.Corpus()
        sworn = [s for s in S.values() if s["video"] == "senate" and s.get("type") in ("admission", "position", "factual_claim") and (s.get("importance") or 0) >= 4]
        rng = np.random.default_rng(0)
        probes, ok = [], 0
        for s in rng.choice(sworn, size=min(args.llm, len(sworn)), replace=False):
            claim = re.sub(r"^Huang (says|admits|states|acknowledges|confirms) (that )?", "He says ", s["claim"])
            res = app_server.judge(corpus, claim, "single")
            v = res.get("panel", {}).get("verdict")
            ok += v == "sustained"
            probes.append({"sid": s["sid"], "claim": claim, "verdict": v})
            print("probe", s["sid"], v)
        out["llm_probes"] = {"n": len(probes), "sustained": ok, "items": probes}

    (ANALYSIS / "entailment_benchmark.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
