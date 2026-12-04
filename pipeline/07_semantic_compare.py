#!/usr/bin/env python3
"""Step 07 — semantic comparison: every statement against every other statement.

Technique (all local, no API):
  1. Sentence embeddings (BAAI/bge-base-en-v1.5) of each statement's normalised `claim`.
     Cosine similarity finds statements about the same thing even when worded differently.
  2. Candidate pairs = each statement's nearest neighbours, with guaranteed coverage of the
     ANCHOR (Senate hearing): every hearing statement is paired with its closest statements
     from every earlier video, and every earlier statement with its closest hearing statements.
  3. Natural-language inference (cross-encoder/nli-deberta-v3-base) on each pair in both
     directions -> P(contradiction), P(entailment). This is the machine "does B contradict
     A?" signal.
  4. NLI is noisy on conversational claims (it flags ~20 % of merely related pairs), so
     nothing is called a contradiction on the model's word alone. The closest pairs —
     hearing-vs-earlier first — go into an adjudication queue that is reviewed with full
     context (step 09 consumes the verdicts); NLI only nudges the queue order and supplies
     the entailment signal used for corroboration.
  5. Position threads: agglomerative clustering of the claim embeddings groups repeated
     statements of the same proposition across videos (used for drift-over-time views).
  6. Question matching: embeddings of every catalogued question find the same question
     asked in different rooms (or by different senators), and NLI compares the answers.

Outputs (data/analysis/):
    embeddings.npy + embedding_ids.json   claim embeddings
    pairs.json                            scored statement pairs
    threads.json                          clusters of same-proposition statements
    qa_pairs.json                         same-question pairs with answer NLI
    adjudication_queue.json               pairs that need a contextual verdict

Usage:  .venv/bin/python pipeline/07_semantic_compare.py
"""
import json
from collections import defaultdict
from datetime import date

import numpy as np
from sentence_transformers import CrossEncoder, SentenceTransformer
from sklearn.cluster import AgglomerativeClustering

from common import ANALYSIS, ANCHOR, BY_KEY, VIDEOS, vdir

K_NEIGHBOURS, MIN_SIM = 10, 0.55
ANCHOR_K, ANCHOR_MIN_SIM = 2, 0.50  # per other video
THREAD_DIST = 0.28
QUEUE_CAP = 760
SUBSTANTIVE = {"position", "factual_claim", "prediction", "commitment", "value", "denial", "admission", "non_answer", "self_description"}


def days_before_anchor(key):
    return (date.fromisoformat(BY_KEY[ANCHOR]["date"]) - date.fromisoformat(BY_KEY[key]["date"])).days


def main():
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    S = []
    for v in VIDEOS:
        p = vdir(v["key"]) / "statements.json"
        if p.exists():
            S += json.loads(p.read_text())
    ids = [s["sid"] for s in S]
    vid = np.array([s["video"] for s in S])
    print(f"{len(S)} statements from {sorted(set(vid))}")

    emb = SentenceTransformer("BAAI/bge-base-en-v1.5")
    E = emb.encode([s["claim"] for s in S], normalize_embeddings=True, batch_size=64, show_progress_bar=False)
    np.save(ANALYSIS / "embeddings.npy", E.astype(np.float32))
    (ANALYSIS / "embedding_ids.json").write_text(json.dumps(ids))
    sim = E @ E.T
    np.fill_diagonal(sim, -1)

    # ---- candidate pairs
    pairs = set()
    for i in range(len(S)):
        for j in np.argsort(-sim[i])[:K_NEIGHBOURS]:
            if sim[i, j] >= MIN_SIM:
                pairs.add((min(i, j), max(i, j)))
        # anchor coverage: closest statements in every *other* video
        for other in set(vid) - {vid[i]}:
            if ANCHOR not in (vid[i], other):
                continue
            cand = np.where(vid == other)[0]
            for j in cand[np.argsort(-sim[i, cand])[:ANCHOR_K]]:
                if sim[i, j] >= ANCHOR_MIN_SIM:
                    pairs.add((min(i, j), max(i, j)))
    pairs = sorted(pairs)
    print(f"{len(pairs)} candidate pairs")

    # ---- NLI both directions
    nli = CrossEncoder("cross-encoder/nli-deberta-v3-base")
    fwd = nli.predict([(S[i]["claim"], S[j]["claim"]) for i, j in pairs], apply_softmax=True, batch_size=32, show_progress_bar=False)
    bwd = nli.predict([(S[j]["claim"], S[i]["claim"]) for i, j in pairs], apply_softmax=True, batch_size=32, show_progress_bar=False)
    # label order for this model: 0 contradiction, 1 entailment, 2 neutral
    out = []
    for (i, j), f, b in zip(pairs, fwd, bwd):
        contra, entail = float(max(f[0], b[0])), float(max(f[1], b[1]))
        out.append(
            {
                "a": ids[i],
                "b": ids[j],
                "sim": round(float(sim[i, j]), 3),
                "contra": round(contra, 3),
                "entail": round(entail, 3),
                "cross_video": bool(vid[i] != vid[j]),
                "anchor": bool(ANCHOR in (vid[i], vid[j])),
                "proposed": "conflict" if contra >= 0.5 else ("support" if entail >= 0.5 and contra < 0.2 else "related"),
            }
        )
    (ANALYSIS / "pairs.json").write_text(json.dumps(out))
    print("proposed:", {k: sum(1 for p in out if p["proposed"] == k) for k in ("conflict", "support", "related")})

    # ---- threads (same proposition restated)
    lab = AgglomerativeClustering(n_clusters=None, metric="cosine", linkage="average", distance_threshold=THREAD_DIST).fit_predict(E)
    groups = defaultdict(list)
    for sid, l in zip(ids, lab):
        groups[int(l)].append(sid)
    by = {s["sid"]: s for s in S}
    threads = []
    for members in groups.values():
        if len(members) < 2:
            continue
        members.sort(key=lambda m: (BY_KEY[by[m]["video"]]["date"], by[m]["start"]))
        threads.append({"members": members, "videos": sorted({by[m]["video"] for m in members}), "topic": max((by[m]["topic"] for m in members), key=[by[m]["topic"] for m in members].count)})
    threads.sort(key=lambda t: (-len(t["videos"]), -len(t["members"])))
    for n, t in enumerate(threads, 1):
        t["tid"] = f"t{n:03d}"
    (ANALYSIS / "threads.json").write_text(json.dumps(threads, indent=1))
    print(f"{len(threads)} threads, {sum(1 for t in threads if len(t['videos']) > 1)} span more than one video")

    # ---- same question, different room
    Q = []
    for v in VIDEOS:
        p = vdir(v["key"]) / "qa.json"
        if p.exists():
            Q += json.loads(p.read_text())
    qa_pairs = []
    if Q:
        QE = emb.encode([q["question"] for q in Q], normalize_embeddings=True, batch_size=64, show_progress_bar=False)
        np.save(ANALYSIS / "qa_embeddings.npy", QE.astype(np.float32))
        (ANALYSIS / "qa_embedding_ids.json").write_text(json.dumps([q["qid"] for q in Q]))
        qs = QE @ QE.T
        cand = []
        for i in range(len(Q)):
            for j in range(i + 1, len(Q)):
                same_room = Q[i]["video"] == Q[j]["video"] and Q[i]["questioner"] == Q[j]["questioner"]
                if qs[i, j] >= 0.70 and not same_room and Q[i].get("answer") and Q[j].get("answer"):
                    cand.append((i, j))
        if cand:
            f = nli.predict([(Q[i]["answer"], Q[j]["answer"]) for i, j in cand], apply_softmax=True, batch_size=32, show_progress_bar=False)
            b = nli.predict([(Q[j]["answer"], Q[i]["answer"]) for i, j in cand], apply_softmax=True, batch_size=32, show_progress_bar=False)
            for (i, j), x, y in zip(cand, f, b):
                qa_pairs.append({"a": Q[i]["qid"], "b": Q[j]["qid"], "q_sim": round(float(qs[i, j]), 3), "contra": round(float(max(x[0], y[0])), 3), "entail": round(float(max(x[1], y[1])), 3), "cross_video": Q[i]["video"] != Q[j]["video"]})
        qa_pairs.sort(key=lambda p: -p["q_sim"])
    (ANALYSIS / "qa_pairs.json").write_text(json.dumps(qa_pairs))
    print(f"{len(Q)} questions, {len(qa_pairs)} same-question pairs")

    # ---- adjudication queue
    # Measured on this corpus: the NLI model calls ~20 % of merely *related* statement pairs
    # "contradiction" with high confidence (two different facts about the same subject look
    # contradictory to it). So the queue is driven by semantic similarity — the closer two
    # statements are in meaning, the more a real conflict between them matters — with the
    # hearing first, and the NLI score only nudging the order.
    # Which pairs are worth a reviewer's time (thresholds chosen from the measured
    # similarity distribution; ~1,900 hearing-vs-earlier pairs exceed 0.6):
    #   A  sworn statement vs earlier appearance: each hearing statement's 3 closest earlier
    #      statements (sim >= 0.66) and each earlier statement's closest hearing statement (>= 0.70)
    #   B  within the hearing: near-duplicates in meaning (>= 0.84) or strongly NLI-flagged (>= 0.72);
    #      the close reading of the hearing (internal_tensions) is the main source for these
    #   C  between earlier appearances: each statement's closest cross-appearance partner (>= 0.74)
    #   D  within one earlier appearance: >= 0.78 and strongly NLI-flagged
    partners = defaultdict(list)
    for p in out:
        if p["cross_video"]:
            partners[p["a"]].append(p)
            partners[p["b"]].append(p)
    keep_cross = set()
    for sid, ps in partners.items():
        is_anchor = by[sid]["video"] == ANCHOR
        anchor_ps = sorted((p for p in ps if p["anchor"]), key=lambda p: -p["sim"])
        other_ps = sorted((p for p in ps if not p["anchor"]), key=lambda p: -p["sim"])
        if is_anchor:
            keep_cross |= {(p["a"], p["b"]) for p in anchor_ps[:3] if p["sim"] >= 0.67}
        else:
            keep_cross |= {(p["a"], p["b"]) for p in anchor_ps[:1] if p["sim"] >= 0.70}
            keep_cross |= {(p["a"], p["b"]) for p in other_ps[:1] if p["sim"] >= 0.74}

    def group(p):
        a, b = by[p["a"]], by[p["b"]]
        if a.get("type") == "promotion" and b.get("type") == "promotion":
            return None
        if p["cross_video"]:
            if (p["a"], p["b"]) not in keep_cross:
                return None
            return "A" if p["anchor"] else "C"
        if p["anchor"]:
            return "B" if (p["sim"] >= 0.84 or (p["sim"] >= 0.72 and p["contra"] >= 0.985)) else None
        return "D" if (p["sim"] >= 0.78 and p["contra"] >= 0.95) else None

    def prio(p):
        a, b = by[p["a"]], by[p["b"]]
        imp = ((a.get("importance") or 3) + (b.get("importance") or 3)) / 2
        return p["sim"] + {"A": 0.10, "B": 0.06, "C": 0.03, "D": 0.0}[p["g"]] + 0.05 * p["contra"] + 0.015 * imp

    done = set()
    vp = ANALYSIS / "verdicts.json"
    if vp.exists():  # pairs reviewed in an earlier wave are not queued again
        store = json.loads(vp.read_text())
        done = {frozenset((v["a"], v["b"])) for v in store.get("statements", [])}
    queue = []
    for p in out:
        g = group(p)
        if g and frozenset((p["a"], p["b"])) not in done:
            queue.append({**p, "g": g})
    queue.sort(key=lambda p: -prio(p))
    print("queue candidates by group:", {g: sum(1 for p in queue if p["g"] == g) for g in "ABCD"})
    queue = queue[:QUEUE_CAP]

    def card(sid):
        s = by[sid]
        v = BY_KEY[s["video"]]
        return {"sid": sid, "video": v["label"], "date": v["date"], "venue": v["venue"], "claim": s["claim"], "quote": s["quote"], "context": s.get("context"), "type": s.get("type"), "topic": s.get("topic")}

    qcards = {q["qid"]: q for q in Q}
    qa_done = {frozenset((v["a"], v["b"])) for v in json.loads(vp.read_text()).get("qa", [])} if vp.exists() else set()
    aq = {
        "statement_pairs": [{"n": n, "group": p["g"], "nli_contradiction": p["contra"], "similarity": p["sim"], "a": card(p["a"]), "b": card(p["b"])} for n, p in enumerate(queue)],
        "qa_pairs": [
            {
                "n": n,
                "q_similarity": p["q_sim"],
                "nli_contradiction": p["contra"],
                "a": {k: qcards[p["a"]].get(k) for k in ("qid", "video", "questioner", "question", "answer", "a_quote", "a_responsiveness")},
                "b": {k: qcards[p["b"]].get(k) for k in ("qid", "video", "questioner", "question", "answer", "a_quote", "a_responsiveness")},
            }
            for n, p in enumerate([p for p in qa_pairs if frozenset((p["a"], p["b"])) not in qa_done][:140])
        ],
    }
    (ANALYSIS / "adjudication_queue.json").write_text(json.dumps(aq, indent=1))
    print(f"adjudication queue: {len(aq['statement_pairs'])} statement pairs, {len(aq['qa_pairs'])} question pairs")


if __name__ == "__main__":
    main()
