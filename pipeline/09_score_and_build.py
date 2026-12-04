#!/usr/bin/env python3
"""Step 09 — consistency grades, conflict list, topic digests, and the app's data bundle.

Grading (self-consistency, NOT truth):
  Every statement starts at 72/100 ("nothing found against it").
  * Support raises it: other statements that restate or corroborate it, weighted by the
    weight of the appearance they come from (recency x venue) and halved when they come
    from the same appearance (repeating yourself in one room is weak corroboration).
  * Conflict lowers it: adjudicated contradictions / reversals / shifts / tensions,
    scaled by severity and by RELATIVE weight — a statement contradicted by a more recent
    or sworn statement loses much more than a sworn statement contradicted by an old
    podcast remark. This is how "recent statements count more" enters the grade.
      support_i  = sum_j  w_j * (0.5 if same appearance) * (0.6 if refinement)
      conflict_i = sum_j  base(kind) * sev_factor * 2*w_j / (w_i + w_j)
      score_i    = 72 + 26*(1 - exp(-support/0.9)) - 55*(1 - exp(-conflict))
    A >= 86 corroborated · B >= 66 consistent · C >= 48 in tension · D >= 30 heavily contested · F < 30 contradicted
  Appearance weight w = 0.5 ** (days before the hearing / HALF_LIFE) * venue_weight.

Reads:  per-video statements.json / qa.json / summary.json / interactions.json / speakers.json,
        data/analysis/{pairs, verdicts, metrics, qa_scored,
        topic_evolution, profile}.json
Writes: data/analysis/{scored_statements, conflicts, topic_digest, profile_digest}.json
        app/data/data.json, app/data/transcripts/<key>.json

Usage:  .venv/bin/python pipeline/09_score_and_build.py
"""
import glob
import json
import math
import re
import time
from collections import Counter, defaultdict
from datetime import date

from common import ANALYSIS, ANCHOR, BY_KEY, ROOT, VIDEOS, load, vdir, FULL_TRANSCRIPTS

HALF_LIFE = 270
APP = ROOT / "app" / "data"
CONFLICT_BASE = {"contradiction": 1.0, "reversal": 0.8, "shift": 0.5, "tension": 0.35}
SEV_FACTOR = {1: 0.6, 2: 0.85, 3: 1.1}
SUPPORT_KINDS = {"consistent", "support", "refinement"}
SHORT = {"jre": "Rogan", "gtc": "GTC keynote", "lex": "Fridman", "dwarkesh": "Dwarkesh", "senate": "Senate hearing"}
TOPIC_LABELS = {
    "china-chip-sales": "Selling AI chips to China",
    "export-controls": "Export controls and compliance",
    "chip-smuggling-diversion": "Smuggling, diversion and Megaspeed",
    "china-capability": "China's AI and chip capability",
    "china-government-relations": "Dealings with China's government",
    "us-ai-leadership": "U.S. leadership in AI",
    "national-security": "National security",
    "trump-administration": "Trump administration ties",
    "ai-regulation-safety": "AI risk, safety and regulation",
    "ai-jobs-labor": "AI and jobs",
    "ai-future-predictions": "Where AI is going",
    "energy-infrastructure": "Energy and AI infrastructure",
    "nvidia-strategy-moat": "NVIDIA's strategy and moat",
    "supply-chain-taiwan": "Supply chain and Taiwan",
    "customers-investments": "Customers, investments and demand",
    "products-roadmap": "Products and roadmap",
    "open-models-distillation": "Open models and distillation",
    "leadership-management": "Leadership and management style",
    "personal-values-character": "Personal values and character",
    "personal-conduct-scandal": "Personal conduct and the affair",
    "board-governance": "Board, disclosure and governance",
    "knowledge-recollection": "What he knew and recalls",
    "wealth-philanthropy": "Wealth and philanthropy",
    "other": "Other",
}


# Broad themes for the topic map (fixed order = fixed colour slot; never re-ordered).
THEMES = [
    ("china", "China and export controls", ["china-chip-sales", "export-controls", "chip-smuggling-diversion", "china-capability", "china-government-relations"]),
    ("policy", "U.S. policy and security", ["us-ai-leadership", "national-security", "trump-administration"]),
    ("ai", "AI's future, risk and jobs", ["ai-regulation-safety", "ai-jobs-labor", "ai-future-predictions", "open-models-distillation"]),
    ("business", "NVIDIA's business", ["nvidia-strategy-moat", "supply-chain-taiwan", "customers-investments", "energy-infrastructure"]),
    ("products", "Products and marketing", ["products-roadmap"]),
    ("character", "Leadership and character", ["leadership-management", "personal-values-character", "wealth-philanthropy"]),
    ("conduct", "Conduct and governance", ["personal-conduct-scandal", "board-governance", "knowledge-recollection"]),
    ("other", "Other", []),
]
THEME_OF = {t: key for key, _, topics in THEMES for t in topics}


def topic_map(S):
    """2-D map of every statement: t-SNE of the claim embeddings, lightly pulled together by
    topic (the embedding is concatenated with a scaled one-hot of the topic) so that the
    regions of the map read as topics while neighbours inside a region are still nearest by meaning."""
    import numpy as np
    from sklearn.manifold import TSNE

    ep, ip = ANALYSIS / "embeddings.npy", ANALYSIS / "embedding_ids.json"
    if not ep.exists():
        return
    E, ids = np.load(ep), json.loads(ip.read_text())
    row = {sid: i for i, sid in enumerate(ids)}
    keep = [s for s in S if s["sid"] in row]
    if len(keep) < 12:
        return
    X = E[[row[s["sid"]] for s in keep]]
    topics = sorted({s["topic"] for s in keep})
    onehot = np.zeros((len(keep), len(topics)), dtype=np.float32)
    for i, s in enumerate(keep):
        onehot[i, topics.index(s["topic"])] = 0.45
    xy = TSNE(n_components=2, metric="cosine", perplexity=min(30, max(5, len(keep) // 12)), init="pca", random_state=0).fit_transform(np.hstack([X, onehot]))
    lo, hi = np.percentile(xy, 1, axis=0), np.percentile(xy, 99, axis=0)
    xy = np.clip((xy - lo) / (hi - lo + 1e-9), 0, 1)
    for s, (x, y) in zip(keep, xy):
        s["x"], s["y"] = round(float(x), 4), round(float(y), 4)


def category_evidence(S, videos):
    """Attribution for each talk's broad categories: the statements closest in meaning."""
    import numpy as np

    ep, ip = ANALYSIS / "embeddings.npy", ANALYSIS / "embedding_ids.json"
    if not ep.exists():
        return
    try:
        from sentence_transformers import SentenceTransformer

        emb = SentenceTransformer("BAAI/bge-base-en-v1.5")
    except Exception as e:  # model unavailable: categories simply stay unlinked
        print("category attribution skipped:", e)
        return
    E, ids = np.load(ep), json.loads(ip.read_text())
    row = {sid: i for i, sid in enumerate(ids)}
    for v in videos:
        cats = (v.get("summary") or {}).get("categories") or []
        mine = [s for s in S if s["video"] == v["key"] and s["sid"] in row]
        if not cats or not mine:
            continue
        C = emb.encode([f"{c.get('name', '')}. {c.get('what', '')}" for c in cats], normalize_embeddings=True, show_progress_bar=False)
        sims = C @ E[[row[s["sid"]] for s in mine]].T
        for c, srow in zip(cats, sims):
            order_ = np.argsort(-srow)[:6]
            c["sids"] = [mine[i]["sid"] for i in order_ if srow[i] >= 0.45][:6] or [mine[int(order_[0])]["sid"]]


def weight(key):
    v = BY_KEY[key]
    days = (date.fromisoformat(BY_KEY[ANCHOR]["date"]) - date.fromisoformat(v["date"])).days
    rec = 0.5 ** (days / HALF_LIFE)
    return rec, v["venue_weight"], rec * v["venue_weight"]


def jload(path, default=None):
    try:
        return json.loads(open(path).read())
    except Exception:
        return default


def main():
    W = {v["key"]: weight(v["key"])[2] for v in VIDEOS}
    have = [v for v in VIDEOS if (vdir(v["key"]) / "statements.json").exists()]
    S = []
    for v in have:
        S += load(v["key"], "statements.json")
    by = {s["sid"]: s for s in S}
    order = {v["key"]: i for i, v in enumerate(VIDEOS)}

    pairs = jload(ANALYSIS / "pairs.json", [])
    store = jload(ANALYSIS / "verdicts.json", {"statements": [], "qa": []})
    seen_pairs = {frozenset((v["a"], v["b"])) for v in store["statements"]}
    for f in sorted(glob.glob(str(ANALYSIS / "leads*.json"))):  # reviewer follow-ups outside the machine queue
        for v in jload(f, []):
            if frozenset((v["a"], v["b"])) in seen_pairs:  # a targeted follow-up supersedes the queue verdict
                store["statements"] = [x for x in store["statements"] if frozenset((x["a"], x["b"])) != frozenset((v["a"], v["b"]))]
            store["statements"].append(v)
            seen_pairs.add(frozenset((v["a"], v["b"])))

    # ---------------- relations
    rel = defaultdict(dict)  # sid -> other sid -> relation dict
    adjudicated_keys = set()
    conflicts = []
    for vd in store["statements"]:
        a, b = vd["a"], vd["b"]
        if a not in by or b not in by:
            continue
        adjudicated_keys.add(frozenset((a, b)))
        if vd.get("relation") in (None, "unrelated"):
            continue
        kind = vd["relation"]
        sev = int(vd.get("severity") or 1) if kind in CONFLICT_BASE else 0
        for x, y in ((a, b), (b, a)):
            rel[x][y] = {"sid": y, "kind": kind, "sev": sev, "note": vd.get("note", ""), "w": round(W[by[y]["video"]], 2)}
        if kind in CONFLICT_BASE:
            first, second = sorted((a, b), key=lambda s: (order[by[s]["video"]], by[s]["start"]))
            scope = "cross" if by[a]["video"] != by[b]["video"] else ("hearing" if by[a]["video"] == ANCHOR else "within")
            conflicts.append({"a": first, "b": second, "kind": kind, "sev": sev, "note": vd.get("note", ""), "scope": scope, "topic": by[second]["topic"], "source": "semantic comparison + review"})
    for p in pairs:  # machine-only corroboration (never machine-only conflict)
        a, b = p["a"], p["b"]
        if a not in by or b not in by or frozenset((a, b)) in adjudicated_keys:
            continue
        if p["entail"] >= 0.6 and p["contra"] < 0.15 and p["sim"] >= 0.62:
            for x, y in ((a, b), (b, a)):
                rel[x].setdefault(y, {"sid": y, "kind": "support", "sev": 0, "note": "", "w": round(W[by[y]["video"]], 2)})

    # ---------------- within-talk tensions found by the reader of each transcript
    def stmt_at(key, start, end):
        best, ov = None, 0
        for s in S:
            if s["video"] != key or start is None:
                continue
            o = min(end, s["end"]) - max(start, s["start"])
            if o > ov:
                best, ov = s, o
        return best if ov > 1.0 else None

    for v in have:
        summ = jload(vdir(v["key"]) / "summary.json", {})
        for t in summ.get("internal_tensions", []):
            if t.get("a_start") is None or t.get("b_start") is None:
                continue
            sev = {"minor": 1, "moderate": 2, "major": 3}.get(t.get("severity"), 2)
            kind = t.get("kind") or "tension"  # only an explicit label from the reader makes it a contradiction / reversal
            sa, sb = stmt_at(v["key"], t["a_start"], t["a_end"]), stmt_at(v["key"], t["b_start"], t["b_end"])
            scope = "hearing" if v["key"] == ANCHOR else "within"
            if sa and sb and sa["sid"] != sb["sid"]:
                if sb["sid"] in rel[sa["sid"]] and rel[sa["sid"]][sb["sid"]]["kind"] in CONFLICT_BASE:
                    continue  # already recorded
                for x, y in ((sa, sb), (sb, sa)):
                    rel[x["sid"]][y["sid"]] = {"sid": y["sid"], "kind": kind, "sev": sev, "note": t["explanation"], "w": round(W[v["key"]], 2)}
                conflicts.append({"a": sa["sid"], "b": sb["sid"], "kind": kind, "sev": sev, "note": t["explanation"], "scope": scope, "topic": sb["topic"], "source": "close reading of the transcript"})
            else:
                side = lambda p: {"video": v["key"], "quote": t[f"{p}_quote"], "start": t[f"{p}_start"], "end": t[f"{p}_end"], "pid": t.get(f"{p}_pid")}
                conflicts.append({"a": side("a"), "b": side("b"), "kind": kind, "sev": sev, "note": t["explanation"], "scope": scope, "topic": (sa or sb or {}).get("topic"), "source": "close reading of the transcript"})

    def cw(c):
        wa = W[by[c["a"]]["video"]] if isinstance(c["a"], str) else W[c["a"]["video"]]
        wb = W[by[c["b"]]["video"]] if isinstance(c["b"], str) else W[c["b"]["video"]]
        return (c["sev"], CONFLICT_BASE[c["kind"]], max(wa, wb) + min(wa, wb))

    # notes written by the readers sometimes cite internal paragraph ids: drop the parenthetical ones
    pid_ref = re.compile(r"\s*\((?:(?:see |at |cf\. )?[a-z]+-\d{4}(?:\s*(?:,|;|and|→|->|to)\s*)?)+\)")
    for c in conflicts:
        c["note"] = pid_ref.sub("", c["note"])
    for sid_rel in rel.values():
        for r in sid_rel.values():
            r["note"] = pid_ref.sub("", r.get("note") or "")
    conflicts.sort(key=cw, reverse=True)
    for n, c in enumerate(conflicts, 1):
        c["id"] = f"x{n:03d}"

    # ---------------- scores
    near = defaultdict(list)
    for p in sorted(pairs, key=lambda p: -p["sim"]):
        for x, y in ((p["a"], p["b"]), (p["b"], p["a"])):
            if len(near[x]) < 5 and y in by:
                near[x].append(y)
    for s in S:
        wi = W[s["video"]]
        sup = con = 0.0
        sup_ids, con_ids = [], []
        for r in rel[s["sid"]].values():
            wj, same = W[by[r["sid"]]["video"]], by[r["sid"]]["video"] == s["video"]
            if r["kind"] in SUPPORT_KINDS:
                sup += wj * (0.5 if same else 1.0) * (0.6 if r["kind"] == "refinement" else 1.0)
                sup_ids.append(r["sid"])
            elif r["kind"] in CONFLICT_BASE:
                con += CONFLICT_BASE[r["kind"]] * SEV_FACTOR.get(r["sev"], 0.85) * 2 * wj / (wi + wj)
                con_ids.append((r["sid"], r["kind"]))
        score = 72 + 26 * (1 - math.exp(-sup / 0.9)) - 55 * (1 - math.exp(-con))
        score = max(0, min(100, round(score)))
        grade = "A" if score >= 86 else "B" if score >= 66 else "C" if score >= 48 else "D" if score >= 30 else "F"
        parts = [f"Score {score}/100."]
        if con_ids:
            parts.append("Conflicts with " + ", ".join(f"{sid} ({kind}, {SHORT[by[sid]['video']]})" for sid, kind in con_ids[:4]) + ".")
        if sup_ids:
            apps = sorted({SHORT[by[x]["video"]] for x in sup_ids})
            parts.append(f"Corroborated by {len(sup_ids)} other statement{'s' if len(sup_ids) > 1 else ''} ({', '.join(apps)}).")
        if not con_ids and not sup_ids:
            parts.append("Nothing else in the record contradicts it, and nothing independently repeats it.")
        s.update(score=score, grade=grade, why=" ".join(parts), near=near[s["sid"]],
                 rel=sorted(rel[s["sid"]].values(), key=lambda r: (-(r["kind"] in CONFLICT_BASE), -r["sev"], -r["w"])))
        s["vm"] = s.pop("voice_match", None)

    # ---- the sworn ledger: every hearing statement against the rest of his record.
    # Logic of the exercise: a sworn statement either matches what he said before, conflicts
    # with it (then one of the two cannot stand), conflicts with other testimony given the same
    # day, or has nothing earlier to be compared with.
    for s in S:
        if s["video"] != ANCHOR:
            continue
        prior = [r for r in s["rel"] if by[r["sid"]]["video"] != ANCHOR]
        within = [r for r in s["rel"] if by[r["sid"]]["video"] == ANCHOR]
        hard = {"contradiction", "reversal"}
        if any(r["kind"] in hard for r in prior):
            s["ledger"] = "contradicts_prior"
        elif any(r["kind"] in hard for r in within):
            s["ledger"] = "conflict_within"
        elif any(r["kind"] in CONFLICT_BASE for r in prior):
            s["ledger"] = "shifted_prior"
        elif any(r["kind"] in CONFLICT_BASE for r in within):
            s["ledger"] = "tension_within"
        elif any(r["kind"] in SUPPORT_KINDS for r in prior):
            s["ledger"] = "matches_prior"
        else:
            s["ledger"] = "no_prior"

    (ANALYSIS / "scored_statements.json").write_text(json.dumps(S, indent=1))
    (ANALYSIS / "conflicts.json").write_text(json.dumps(conflicts, indent=1))

    # ---------------- topics
    evo = {}
    for f in sorted(glob.glob(str(ANALYSIS / "topic_evolution*.json"))):
        for t in jload(f, []):
            evo[t["slug"]] = t
    tcount = Counter(s["topic"] for s in S)
    topics = []
    for slug, n in tcount.most_common():
        bv = Counter(s["video"] for s in S if s["topic"] == slug)
        e = evo.get(slug, {})
        topics.append({"slug": slug, "label": TOPIC_LABELS.get(slug, slug.replace("-", " ").capitalize()), "theme": THEME_OF.get(slug, "other"), "n": n, "by_video": dict(bv),
                       "headline": e.get("headline"), "drift": e.get("drift"), "current": e.get("current"),
                       "timeline": [r for r in e.get("timeline", []) if r.get("video") in BY_KEY]})

    # ---------------- tone candles: how he sounds on each topic, appearance by appearance.
    # One candle per (topic, appearance): open = tone of his first statement on the topic in
    # that appearance, close = his last, high / low = the range, from the sentiment model's
    # score of each verbatim quote (-1 negative .. +1 positive). Tone is not truth: it shows
    # whether he is expansive or guarded on a subject in a given room.
    sent = jload(ANALYSIS / "statement_sentiment.json", {})
    CERT = ["absolute", "confident", "hedged", "uncertain"]
    for s_ in S:
        s_["sent"] = sent.get(s_["sid"])
    for t in topics:
        t["candles"] = []
        for v in VIDEOS:
            xs = sorted((x for x in S if x["topic"] == t["slug"] and x["video"] == v["key"] and x.get("sent") is not None), key=lambda x: x["start"])
            if not xs:
                continue
            vals = [x["sent"] for x in xs]
            t["candles"].append({"video": v["key"], "n": len(xs), "open": vals[0], "close": vals[-1], "high": max(vals), "low": min(vals), "mean": round(sum(vals) / len(vals), 3),
                                 "certainty": {c: sum(1 for x in xs if x.get("certainty") == c) for c in CERT}, "sids": [x["sid"] for x in xs]})

    # ---------------- threads: the same proposition restated across appearances.
    # Agglomerative clustering (average linkage, cosine distance <= 0.22, i.e. mean similarity
    # >= 0.78) of the claim embeddings: tight enough that a thread is one line of argument.
    threads = []
    ep = ANALYSIS / "embeddings.npy"
    if ep.exists():
        import numpy as np
        from sklearn.cluster import AgglomerativeClustering

        E, ids = np.load(ep), json.loads((ANALYSIS / "embedding_ids.json").read_text())
        keep = [i for i, sid in enumerate(ids) if sid in by]
        lab = AgglomerativeClustering(n_clusters=None, metric="cosine", linkage="average", distance_threshold=0.22).fit_predict(E[keep])
        groups = defaultdict(list)
        for i, l in zip(keep, lab):
            groups[int(l)].append(ids[i])
        for members in groups.values():
            vids_ = sorted({by[m]["video"] for m in members}, key=lambda k: order[k])
            if len(vids_) < 2:
                continue
            mset = set(members)
            contested = any(r["kind"] in CONFLICT_BASE and r["sid"] in mset for m in members for r in by[m]["rel"])
            lead = max(members, key=lambda m: ((by[m].get("importance") or 0), W[by[m]["video"]]))
            threads.append({"title": by[lead]["claim"], "topic": by[lead]["topic"], "members": sorted(members, key=lambda m: (order[by[m]["video"]], by[m]["start"])),
                            "videos": vids_, "consistent": not contested, "anchor": ANCHOR in vids_})
    threads.sort(key=lambda t: (-len(t["videos"]), -t["anchor"], -len(t["members"])))
    for n, t in enumerate(threads, 1):
        t["tid"] = f"t{n:03d}"
        for m in t["members"]:
            by[m]["thread"] = t["tid"]

    # ---------------- digests for the narrative passes
    digest = {"topics": [], "conflicts": [{"a": c["a"], "b": c["b"], "relation": c["kind"], "severity": c["sev"], "note": c["note"]} for c in conflicts if isinstance(c["a"], str) and isinstance(c["b"], str)]}
    for t in topics:
        sts = sorted((s for s in S if s["topic"] == t["slug"]), key=lambda s: (order[s["video"]], s["start"]))
        digest["topics"].append({"slug": t["slug"], "label": t["label"], "statements": [{"sid": s["sid"], "video": s["video"], "date": BY_KEY[s["video"]]["date"], "claim": s["claim"], "type": s["type"], "importance": s["importance"], "certainty": s["certainty"], "grade": s["grade"], "quote": s["quote"][:260]} for s in sts]})
    (ANALYSIS / "topic_digest.json").write_text(json.dumps(digest, indent=1))
    # two halves so that two writers can work in parallel (hearing-centred themes / the rest)
    first = {"china", "policy", "conduct"}
    for n, pick in ((1, lambda t: THEME_OF.get(t["slug"], "other") in first), (2, lambda t: THEME_OF.get(t["slug"], "other") not in first)):
        topics_n = [t for t in digest["topics"] if pick(t)]
        sids_n = {x["sid"] for t in topics_n for x in t["statements"]}
        (ANALYSIS / f"topic_digest.part{n}.json").write_text(json.dumps({"topics": topics_n, "conflicts": [c for c in digest["conflicts"] if c["a"] in sids_n or c["b"] in sids_n]}, indent=1))

    # ---------------- Q&A
    Q = jload(ANALYSIS / "qa_scored.json")
    if Q is None:
        Q = []
        for v in have:
            Q += jload(vdir(v["key"]) / "qa.json", [])
    for x in Q:
        x["a_vm"] = x.pop("a_voice_match", None)
    qby = {x["qid"]: x for x in Q}
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    edges = []
    for vd in store["qa"]:
        a, b = vd["a"], vd["b"]
        if vd.get("verdict") in (None, "different_question") or a not in qby or b not in qby:
            continue
        parent[find(a)] = find(b)
        edges.append((a, b, vd))
    groups = defaultdict(lambda: {"members": set(), "verdicts": []})
    for a, b, vd in edges:
        g = groups[find(a)]
        g["members"] |= {a, b}
        g["verdicts"].append(vd)
    rank = {"inconsistent": 2, "evolved": 1, "consistent": 0}
    qa_groups = []
    for g in groups.values():
        vs = sorted(g["verdicts"], key=lambda v: -rank.get(v["verdict"], 0))
        members = sorted(g["members"], key=lambda m: (order[qby[m]["video"]], qby[m]["q_start"]))[:8]
        qa_groups.append({"label": vs[0].get("label", ""), "verdict": vs[0]["verdict"], "note": " ".join(dict.fromkeys(v["note"] for v in vs[:2])), "members": members,
                          "cross": len({qby[m]["video"] for m in members}) > 1})
    # the same question can surface as several components (different senators, no shared exchange): merge by label
    merged = {}
    for g in qa_groups:
        k = re.sub(r"[^a-z0-9]+", " ", g["label"].lower()).strip()
        if k in merged:
            m = merged[k]
            m["members"] = sorted(set(m["members"]) | set(g["members"]), key=lambda x: (order[qby[x]["video"]], qby[x]["q_start"]))[:10]
            if rank.get(g["verdict"], 0) > rank.get(m["verdict"], 0):
                m["verdict"] = g["verdict"]
            if g["note"] not in m["note"]:
                m["note"] = (m["note"] + " " + g["note"]).strip()
            m["cross"] = len({qby[x]["video"] for x in m["members"]}) > 1
        else:
            merged[k] = g
    qa_groups = list(merged.values())
    qa_groups.sort(key=lambda g: (-rank.get(g["verdict"], 0), -g["cross"], -len(g["members"])))
    for n, g in enumerate(qa_groups, 1):
        g["id"] = f"g{n:02d}"

    # ---------------- videos
    metrics = jload(ANALYSIS / "metrics.json", {})
    videos, hours = [], 0.0
    APP.mkdir(parents=True, exist_ok=True)
    (APP / "transcripts").mkdir(exist_ok=True)
    for v in VIDEOS:
        k = v["key"]
        meta = jload(vdir(k) / "meta.youtube.json", None) or jload(vdir(k) / "meta.public.json", {})  # the public copy has the few fields needed
        rec, ven, w = weight(k)
        sts = [s for s in S if s["video"] == k]
        rep = jload(vdir(k) / "alignment_report.json", {})
        spk = jload(vdir(k) / "speakers.json", {})
        hours += (meta.get("duration") or 0) / 3600
        videos.append({
            "key": k, "id": v["id"], "label": v["label"], "short": SHORT[k], "date": v["date"], "venue": v["venue"], "host": v.get("host"),
            "duration": meta.get("duration"), "title": meta.get("title"), "channel": meta.get("channel"),
            "recency_weight": round(rec, 3), "venue_weight": ven, "weight": round(w, 3),
            "n_statements": len(sts), "n_qa": sum(1 for x in Q if x["video"] == k), "grades": dict(Counter(s["grade"] for s in sts)),
            "summary": jload(vdir(k) / "summary.json", {}), "interactions": jload(vdir(k) / "interactions.json", {}), "metrics": metrics.get(k, {}),
            "speakers": [{"name": n, **d} for n, d in (spk.get("speakers") or {}).items()],
            "review": {**(spk.get("manual_review") or {}), "units": sum(d.get("units", 0) for d in (spk.get("speakers") or {}).values())},
            "align": {"extracted": rep.get("statements", {}).get("extracted"), "verified": rep.get("statements", {}).get("verified"), "dropped": len(rep.get("statements", {}).get("dropped", [])),
                      "voice": round(sum(s["vm"] or 0 for s in sts) / len(sts), 3) if sts else None},
        })
        tr = jload(vdir(k) / "transcript.json") if k in FULL_TRANSCRIPTS else None
        if tr:
            (APP / "transcripts" / f"{k}.json").write_text(json.dumps({"paragraphs": [{kk: p[kk] for kk in ("pid", "name", "s", "e", "text")} for p in tr["paragraphs"]]}, ensure_ascii=False))

    topic_map(S)
    category_evidence(S, videos)
    profile = jload(ANALYSIS / "profile.json", {})
    rhet = {k: {kk: m.get(kk) for kk in ("words", "minutes", "wpm", "hedges_per_1k", "absolutes_per_1k", "norecall_per_1k", "i_we_ratio", "direct_rate", "norecall_rate")} for k, m in metrics.items()}

    method = {
        "steps": [
            {"name": "Audio and captions", "what": "Audio for each video was downloaded with yt-dlp; existing YouTube captions were fetched through the Supadata API and kept as a reference copy."},
            {"name": "Transcription", "what": "Every video was transcribed locally with Whisper large-v3-turbo, with a timestamp for every word, so quotes can be cut to the exact seconds."},
            {"name": "Speaker identification", "what": "Each sentence was turned into a voiceprint (WeSpeaker ResNet34). Jensen Huang's reference voice is his sworn, self-identified opening statement in the hearing; a classifier per recording then scores every sentence for 'is this his voice'. Senators were named from the hearing's formal recognition of each questioner, in a separate review pass."},
            {"name": "Extraction", "what": "A language model read each full transcript and recorded his major statements, every question and answer, and a summary. It was not trusted on wording: each quote was then matched back to the transcript, replaced by the transcript's own words, timed from the word timestamps, and dropped if it could not be found or was not in his voice."},
            {"name": "Semantic comparison", "what": "Sentence embeddings (BGE) find statements about the same thing; a natural-language-inference model (DeBERTa) scores each related pair for contradiction and entailment. The hearing is the anchor: every sworn statement is paired with its nearest statements from each earlier appearance."},
            {"name": "Review of conflicts", "what": "Machine-flagged pairs were reviewed in context and labelled contradiction, reversal, shift, tension, refinement, consistent or unrelated, with a written reason. Nothing is shown as a conflict on the model's word alone."},
            {"name": "Grades", "what": "Each statement gets a consistency score from its corroborations and conflicts, weighted by how recent and how formal the other statement's venue was."},
            {"name": "The Judge", "what": "A claim typed into the Judge is handled as a legal-case-entailment problem: his statements are the premises, the claim is the hypothesis. Keyword (BM25) and embedding retrieval are rank-fused; a cross-encoder scores each retrieved statement against the claim; a language model splits the claim into elements and rules on each; a fixed rule turns the element findings into a verdict; and in full-bench mode three independent rulings, one of them on the negated claim, are aggregated by majority. Quoted fragments in the ruling are checked against the evidence."},
            {"name": "Interactions", "what": "Every exchange was rated for tone, difficulty, quality and responsiveness on fixed scales, and independently scored by sentiment and emotion models. Three grades follow by rule. The questioner's grade is the insight of their questions (65% quality, 35% difficulty). His grade is how he answered: a direct answer scores 1, a partial one 0.6, a deflection or 'don't recall' 0.2, a refusal 0, with hard questions weighted more; turns where he was cut off or given no chance are not held against him. The interaction grade is what the exchange produced: an insightful question that got a real answer scores high, and a speech with no question, a cut-off or a dodge scores low. Rhetoric measures (hedges, absolutes, 'I' vs 'we', non-recall, speaking rate, pause before answering) are computed directly from the transcripts."},
        ],
        "grading": "A grade says how well a statement holds up against the rest of his own record. It starts at 72 of 100. Corroboration by other statements raises it (more if they come from another appearance, most if from sworn testimony). Reviewed conflicts lower it, in proportion to severity and to how much heavier the conflicting statement is: a podcast remark contradicted under oath falls far, while sworn testimony contradicted only by an old podcast remark falls less but still shows the conflict.",
        "grades": {
            "A": "Repeated or corroborated elsewhere in the record, with nothing against it.",
            "B": "Nothing found against it; little or no independent repetition.",
            "C": "Pulls against something else he said, or has shifted over time.",
            "D": "In conflict with several of his other statements, or with one that carries more weight (later or sworn).",
            "F": "Directly contradicted by another of his statements, or in conflict with many of them.",
        },
        "weights": f"Recency halves every {HALF_LIFE} days counted back from the hearing. Venue weights: sworn testimony 1.0, challenging interview 0.9, friendly interviews 0.8, scripted keynote 0.6.",
        "limits": [
            "Consistency is not truth. A statement repeated five times can be false; a statement contradicted once can be the true one.",
            "Five recordings is a sample, not his whole public record. 'Nothing found against it' means nothing in these five.",
            "Transcripts are automatic. Names and numbers are sometimes misheard; play the clip before relying on a quote.",
            "Speaker identification is automatic outside the hearing and reviewed inside it. Each statement shows a voice-match figure; low values deserve a listen.",
            "Tone, difficulty and quality ratings are judgments applied with one fixed rubric; the sentiment-model scores are shown alongside as an independent check.",
            "The profile describes patterns in public speech. It is not a psychological assessment, and it draws no conclusion about facts in dispute before Congress or regulators.",
        ],
    }
    n_conf = len(conflicts)
    LEDGER = [
        ("contradicts_prior", "Contradicts or reverses something he said earlier"),
        ("conflict_within", "Contradicts or reverses other testimony the same day"),
        ("shifted_prior", "Shifted from, or in tension with, an earlier statement"),
        ("tension_within", "In tension with other testimony the same day"),
        ("matches_prior", "Matches what he said before"),
        ("no_prior", "Nothing earlier to compare it with"),
    ]
    lc = Counter(s.get("ledger") for s in S if s["video"] == ANCHOR)
    ledger = [{"key": k, "label": l, "n": lc.get(k, 0)} for k, l in LEDGER]
    data = {
        "meta": {"built": time.strftime("%Y-%m-%d %H:%M"), "anchor": ANCHOR, "half_life_days": HALF_LIFE, "hours": round(hours, 1),
                 "ledger": ledger, "benchmark": jload(ANALYSIS / "entailment_benchmark.json", {}), "counts": {"statements": len(S), "qa": len(Q), "conflicts": n_conf, "pairs_compared": len(pairs), "pairs_reviewed": len(store["statements"]), "questions_matched": len(store["qa"])}, "method": method},
        "videos": videos, "topics": topics, "themes": [{"key": k, "label": l} for k, l, _ in THEMES], "threads": threads, "statements": S, "conflicts": conflicts, "qa": Q, "qa_groups": qa_groups, "profile": profile, "rhetoric": rhet,
    }
    (APP / "data.json").write_text(json.dumps(data, ensure_ascii=False))

    # compact digest for writing the profile
    pd = {
        "videos": [{"key": v["key"], "label": v["label"], "date": v["date"], "weight": v["weight"], "grades": v["grades"], "summary_one_line": v["summary"].get("one_line"),
                    "character_notes": v["summary"].get("character_notes"), "internal_tensions": v["summary"].get("internal_tensions"), "marketing_pct": v["summary"].get("marketing_pct"),
                    "interactions_overall": (v["interactions"] or {}).get("overall"), "metrics": {kk: vv for kk, vv in v["metrics"].items() if kk not in ("by_questioner",)}} for v in videos],
        "conflicts": conflicts[:60], "topics": [{kk: t[kk] for kk in ("slug", "label", "n", "by_video", "headline", "drift", "current")} for t in topics],
        "self_interest": {k: dict(Counter(s["self_interest"] for s in S if s["video"] == k)) for k in order},
        "against_interest_statements": [{"sid": s["sid"], "claim": s["claim"]} for s in S if s.get("self_interest") == "against"][:60],
        "top_statements": [{"sid": s["sid"], "video": s["video"], "claim": s["claim"], "type": s["type"], "grade": s["grade"], "topic": s["topic"]} for s in sorted(S, key=lambda s: -(s.get("importance") or 0))[:140]],
        "qa_groups": qa_groups[:30],
    }
    (ANALYSIS / "profile_digest.json").write_text(json.dumps(pd, indent=1))
    print(f"statements {len(S)} | grades {dict(Counter(s['grade'] for s in S))} | conflicts {n_conf} ({dict(Counter(c['kind'] for c in conflicts))}) | qa {len(Q)} | qa groups {len(qa_groups)} | reviewed pairs {len(store['statements'])}, question pairs {len(store['qa'])}")
    print("weights:", {k: round(w, 2) for k, w in W.items()}, "| sworn ledger:", {x["key"]: x["n"] for x in ledger})


if __name__ == "__main__":
    main()
