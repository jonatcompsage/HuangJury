#!/usr/bin/env python3
"""Step 05 — speaker IDENTIFICATION and the final speaker-attributed transcripts.

What was learned on this corpus (kept here because it cost time to find out):
  * Unsupervised clustering of voiceprints over a 3-hour hearing both over-splits (Jensen
    became 5 clusters) and over-merges (several senators became one). See git history /
    alt_diarize_sherpa.py for the abandoned approach.
  * A *detector* for one known voice is far more robust than discovering all voices:
    on hand-checked stretches (Scott / Warren / Huang opening statements) raw cosine
    similarity to Jensen's voiceprint separates sentences >= 1.5 s with 100 % accuracy.

Technique
  1. Centring. WeSpeaker embeddings share a large common offset (the toolkit subtracts a
     training-set mean that is not baked into the ONNX file). We estimate a
     speaker-balanced mean from the hearing (many voices) and subtract it.
  2. Two-stage clustering per video: strict agglomerative clustering of long units
     (pure micro-clusters), then greedy merging of clusters with similar centroids.
     Clusters are only used as *voices*, not yet as identities.
  3. Seed voiceprint. Jensen's reference is the duration-weighted mean embedding of his
     sworn opening statement in the Senate hearing ("My name is Jensen Huang…",
     0:16:42-0:23:30) — an unambiguous, self-identified stretch of his voice. Every
     cluster whose centroid is close to the seed is Jensen; all others are "not Jensen".
     (A first attempt trained the classifier only on units far from the seed and so had
     never "heard" look-alike voices such as Sen. Warner's — it called them Jensen.)
  4. A logistic-regression classifier is trained per video on the long units of those
     clusters (per video = per microphone/room) and scores every unit, including short
     ones -> P(Jensen | voice). Viterbi smoothing over the sentence sequence lets short
     units ("No, sir.") lean on context while long units decide for themselves.
  4b. Other videos (different rooms / microphones). Voiceprints do not transfer cleanly
     across recordings: a raw similarity threshold fails, and forcing "2 speakers" on the
     Rogan episode split Jensen's own voice in half. What does transfer is *relative*
     identity: each video is over-clustered (k-means, k = 6-8) into small pure voice
     clusters, and each sentence is asked "among Jensen's enrolment voiceprint (all his
     hearing speech) and a cohort of 14 other hearing voices, who is the nearest?".
     Clusters where Jensen wins most votes are Jensen; clusters where he rarely wins are
     someone else; undecided clusters are left to the classifier, which is trained on the
     decided ones and then scores every sentence individually.
  5. Naming everyone else:
       podcasts -> the host (from the registry)
       keynote  -> "Other voice (video / guest)"
       hearing  -> speakers.manual.json, produced by a language-based review pass that
                   uses the hearing's formal structure ("Senator X is recognized") to
                   name each questioner and to correct residual voice errors.
     Final speaker = manual override > voice says Jensen > block default speaker.

Outputs per video folder
    speakers.json    per-speaker totals + detector diagnostics
    transcript.json  paragraphs [{pid, name, s, e, voice_match, text, u0, u1}] + per-unit speakers
    transcript.md    readable transcript with timestamps and speaker names
    units.review.txt (hearing only) unit listing with voice labels for the review pass

Usage:
    .venv/bin/python pipeline/05_speakers.py [--videos senate jre ...]
"""
import argparse
import json
import re

import numpy as np
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.linear_model import LogisticRegression

from common import VIDEOS, VIDEOS_DIR, fix_names, fmt_ts, load, save, vdir

SEED_VIDEO, SEED_START, SEED_END = "senate", 16 * 60 + 42, 23 * 60 + 30
ANCHOR_MIN = 2.5  # s; units this long seed clusters and train the classifier
T1 = 0.75  # stage-1 cosine distance threshold (strict -> pure clusters)
T2 = 0.50  # stage-2: merge clusters whose centroid similarity >= T2
MIN_SPK_SEC = 12.0
JENSEN_CLUSTER_SIM = 0.40  # centred-centroid similarity to the seed to count as Jensen
SWITCH_COST = 1.25  # interviews: turns are long, so a lone weak sentence should not flip speaker
# The hearing has rapid one-word answers (and a review pass), so switching is cheap there.
SWITCH_COST_BY_VIDEO = {"senate": 0.4}

def norm(x):
    return x / (np.linalg.norm(x, axis=-1, keepdims=True) + 1e-9)


def cluster(E, dur):
    """Two-stage clustering of anchor units. Returns (anchor indices, anchor labels, centroids)."""
    has = np.abs(E).sum(1) > 0
    anchors = np.where(has & (dur >= ANCHOR_MIN))[0]
    lab1 = AgglomerativeClustering(n_clusters=None, metric="cosine", linkage="average", distance_threshold=T1).fit_predict(E[anchors])
    groups = {int(c): list(anchors[lab1 == c]) for c in set(lab1)}

    def centroid(idx):
        idx = np.asarray(idx)
        return norm((E[idx] * dur[idx, None]).sum(0))

    while len(groups) > 1:
        keys = list(groups)
        C = np.stack([centroid(groups[k]) for k in keys])
        S = C @ C.T
        np.fill_diagonal(S, -1)
        i, j = np.unravel_index(S.argmax(), S.shape)
        if S[i, j] < T2:
            break
        groups[keys[i]] += groups.pop(keys[j])
    majors = sorted((g for g in groups.values() if dur[np.asarray(g)].sum() >= MIN_SPK_SEC), key=lambda g: -dur[np.asarray(g)].sum())
    cents = np.stack([centroid(g) for g in majors])
    # every anchor joins its nearest major voice
    lab = np.argmax(E[anchors] @ cents.T, axis=1)
    cents = np.stack([centroid(anchors[lab == c]) if (lab == c).any() else cents[c] for c in range(len(cents))])
    return anchors, lab, cents


def detect_jensen(E, dur, seed):
    """E: centred, L2-normalised embeddings (zero rows = none). Returns logit(Jensen) per unit + diagnostics."""
    has = np.abs(E).sum(1) > 0
    anchors, lab, cents = cluster(E, dur)
    csim = cents @ seed
    jc = {c for c in range(len(cents)) if csim[c] >= JENSEN_CLUSTER_SIM} or {int(np.argmax(csim))}
    y = np.array([1 if l in jc else 0 for l in lab])
    clf = LogisticRegression(C=2.0, class_weight="balanced", max_iter=3000)
    clf.fit(E[anchors], y)
    logit = np.zeros(len(E))
    logit[has] = clf.decision_function(E[has])
    secs = [float(dur[anchors[lab == c]].sum()) for c in range(len(cents))]
    diag = {
        "voices_found": int(len(cents)),
        "voice_clusters": [{"seconds": round(secs[c]), "seed_sim": round(float(csim[c]), 2), "jensen": c in jc} for c in np.argsort(-np.array(secs))],
        "train_units": {"jensen": int(y.sum()), "other": int(len(y) - y.sum())},
    }
    return logit, has, diag


def detect_by_enrolment(raw, dur, enroll, cohort, k, hint_labels=None):
    """Videos other than the hearing: over-cluster, then decide each cluster by cohort voting."""
    has = np.abs(raw).sum(1) > 0
    anchors = np.where(has & (dur >= ANCHOR_MIN))[0]
    mu_v = raw[anchors].mean(0)
    E = np.where(has[:, None], norm(raw - mu_v), 0)
    lab = KMeans(k, n_init=10, random_state=0).fit_predict(E[anchors])
    U = norm(raw[anchors])
    wins = (U @ enroll) > (U @ cohort.T).max(1)  # per sentence: is Jensen the nearest known voice?
    y = np.full(len(anchors), -1)
    info = []
    votes = [float(wins[lab == c].mean()) for c in range(k)]
    # "other" = clusters where Jensen almost never wins; relative to the least Jensen-like
    # cluster so that a recording whose other voice happens to sit near Jensen's (Rogan)
    # still yields negatives, while a middling cluster (Fridman episode: 0.20) stays undecided
    # and is settled sentence by sentence by the classifier.
    other_max = max(0.10, min(votes) + 0.03)
    for c in range(k):
        m = lab == c
        vote = votes[c]
        cr = norm(raw[anchors[m]].mean(0))
        coh = cohort @ cr
        z = float((cr @ enroll - coh.mean()) / coh.std())
        y[m] = 1 if vote >= 0.6 else (0 if vote <= other_max else -1)
        info.append({"seconds": round(float(dur[anchors[m]].sum())), "jensen_vote": round(vote, 2), "cohort_z": round(z, 2), "decision": {1: "jensen", 0: "other", -1: "undecided"}[int(y[m][0])]})
    # ---- optional second pass: speaker labels derived from the CONTENT of quotes that the
    # extraction attributed to Huang / to the questioner (speaker_hints.json, step 06).
    # They are used only as training labels: (a) a cluster with enough hinted units is
    # decided by its hint majority instead of the cross-recording vote, and (b) hinted units
    # carry their own label. The final call for every unit is still the classifier's.
    n_hint = 0
    if hint_labels is not None:
        hl = hint_labels[anchors]
        for c in range(k):
            m = (lab == c) & (hl >= 0)
            if m.sum() >= 8:
                share = float(hl[m].mean())
                y[lab == c] = 1 if share >= 0.8 else (0 if share <= 0.2 else -1)
                info[c]["hint_units"], info[c]["hint_jensen_share"] = int(m.sum()), round(share, 2)
                info[c]["decision"] = {1: "jensen", 0: "other", -1: "undecided"}[int(y[lab == c][0])] + " (by content hints)"
        y = np.where(hl >= 0, hl, y)
        n_hint = int((hl >= 0).sum())
    logit = np.zeros(len(raw))
    if (y == 1).any() and (y == 0).any():
        clf = LogisticRegression(C=2.0, class_weight="balanced", max_iter=3000)
        clf.fit(E[anchors][y >= 0], y[y >= 0])
        logit[has] = clf.decision_function(E[has])
    else:  # only one voice found
        logit[has] = 6.0 if (y == 1).any() else -6.0
    diag = {"voices_found": k, "voice_clusters": sorted(info, key=lambda d: -d["seconds"]), "train_units": {"jensen": int((y == 1).sum()), "other": int((y == 0).sum()), "undecided": int((y == -1).sum()), "from_content_hints": n_hint}}
    return logit, has, diag


def viterbi(logit, has, dur, units, switch_cost=SWITCH_COST, neg_scale=1.0):
    """Two states (0 = other, 1 = Jensen). Emission weight grows with unit length."""
    n = len(logit)
    w = np.clip(dur / 1.5, 0.3, 1.0) * has
    em = np.clip(logit, -8, 8) * w  # log-odds in favour of Jensen
    # "not Jensen" evidence is less reliable than "Jensen" evidence outside the hearing: his
    # voice has modes that resemble the host's clusters, while false Jensen matches are rare.
    em = np.where(em < 0, em * neg_scale, em)
    score = np.zeros((n, 2))
    back = np.zeros((n, 2), dtype=int)
    score[0] = [-em[0] / 2, em[0] / 2]
    for i in range(1, n):
        gap = units[i]["s"] - units[i - 1]["e"]
        cost = switch_cost * (0.5 if gap >= 1.0 else 1.0)
        for s in (0, 1):
            stay, switch = score[i - 1, s], score[i - 1, 1 - s] - cost
            back[i, s] = s if stay >= switch else 1 - s
            score[i, s] = max(stay, switch) + (em[i] / 2 if s == 1 else -em[i] / 2)
    path = np.zeros(n, dtype=int)
    path[-1] = int(np.argmax(score[-1]))
    for i in range(n - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    return path


def build_paragraphs(key, units, names, prob):
    paras, cur = [], None
    for u, nm, p in zip(units, names, prob):
        new = cur is None or nm != cur["name"]
        if not new:
            gap, plen = u["s"] - cur["e"], cur["e"] - cur["s"]
            new = (gap >= 2.0 and plen >= 20) or plen >= 70 or gap >= 20
        if new:
            cur = {"name": nm, "s": u["s"], "e": u["e"], "u0": u["i"], "u1": u["i"] + 1, "text": u["text"], "_p": [(p, u["e"] - u["s"])]}
            paras.append(cur)
        else:
            cur["e"], cur["u1"] = u["e"], u["i"] + 1
            cur["text"] += " " + u["text"]
            cur["_p"].append((p, u["e"] - u["s"]))
    for n, p in enumerate(paras):
        ws = sum(d for _, d in p["_p"]) or 1
        vm = sum(a * d for a, d in p.pop("_p")) / ws
        p["voice_match"] = round(float(vm), 2)  # mean P(Jensen | voice) over the paragraph
        p["pid"] = f"{key}-{n:04d}"
    return paras


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--videos", nargs="*")
    ap.add_argument("--no-hints", action="store_true", help="ignore speaker_hints.json (first pass)")
    ap.add_argument("--dry-run", action="store_true", help="print the result without writing any file")
    ap.add_argument("--review-only", action="store_true", help="only write units.review.txt + voice_labels.review.json for the language-based review pass")
    args = ap.parse_args()

    # ---- centring vector (speaker-balanced mean, estimated on the hearing) + seed voiceprint
    su = load(SEED_VIDEO, "units.json")
    sraw = np.load(vdir(SEED_VIDEO) / "voice_embeddings.npy").astype(np.float32)
    shas = np.abs(sraw).sum(1) > 0
    sd = np.array([u["e"] - u["s"] for u in su])
    mu = sraw[shas].mean(0)
    for _ in range(2):
        Ec = np.where(shas[:, None], norm(sraw - mu), 0)
        anchors, lab, _ = cluster(Ec, sd)
        mu = np.mean([sraw[anchors[lab == c]].mean(0) for c in set(lab)], axis=0)
    Ec = np.where(shas[:, None], norm(sraw - mu), 0)
    m = np.array([(SEED_START <= u["s"] < SEED_END) and (u["e"] - u["s"] >= 2.0) for u in su]) & shas
    seed = norm((Ec[m] * sd[m, None]).sum(0))
    anchors_h, lab_h, cents_h = cluster(Ec, sd)
    jc_h = {c for c in range(len(cents_h)) if cents_h[c] @ seed >= JENSEN_CLUSTER_SIM}
    enroll = norm(sraw[np.concatenate([anchors_h[lab_h == c] for c in jc_h])].mean(0))  # raw-space enrolment
    cohort = np.stack([norm(sraw[anchors_h[lab_h == c]].mean(0)) for c in range(len(cents_h)) if c not in jc_h])
    np.save(VIDEOS_DIR / "voice_mean.npy", mu)
    np.save(VIDEOS_DIR / "jensen_voiceprint.npy", enroll)

    vids = [v for v in VIDEOS if (vdir(v["key"]) / "voice_embeddings.npy").exists()]
    if args.videos:
        vids = [v for v in vids if v["key"] in args.videos]

    for v in vids:
        k = v["key"]
        units = load(k, "units.json")
        for u in units:
            u["text"] = fix_names(u["text"])
        raw = np.load(vdir(k) / "voice_embeddings.npy").astype(np.float32)
        E = np.where((np.abs(raw).sum(1) > 0)[:, None], norm(raw - mu), 0)
        dur = np.array([u["e"] - u["s"] for u in units])
        if k == SEED_VIDEO:
            logit, has, diag = detect_jensen(E, dur, seed)
        else:
            hint_labels = None
            hp = vdir(k) / "speaker_hints.json"
            if hp.exists() and not args.no_hints:
                hint_labels = np.full(len(units), -1)
                for h in json.loads(hp.read_text()):
                    for u in units:
                        if u["e"] <= h["s"] or u["s"] >= h["e"]:
                            continue
                        ov = min(u["e"], h["e"]) - max(u["s"], h["s"])
                        if ov >= 0.7 * (u["e"] - u["s"]):
                            hint_labels[u["i"]] = 1 if h["label"] == "J" else 0
            logit, has, diag = detect_by_enrolment(raw, dur, enroll, cohort, k=8 if v.get("host") is None else 6, hint_labels=hint_labels)
        prob = 1 / (1 + np.exp(-logit))
        is_j = viterbi(logit, has, dur, units, SWITCH_COST_BY_VIDEO.get(k, SWITCH_COST), 1.0 if k in SWITCH_COST_BY_VIDEO else 0.8)

        # The language-based review (speakers.manual.json) lists corrections RELATIVE to the
        # voice labels it was shown, so those labels are frozen at review time and reused.
        vl = vdir(k) / "voice_labels.review.json"
        has_manual = (vdir(k) / "speakers.manual.json").exists()
        if has_manual and vl.exists():
            frozen = json.loads(vl.read_text())
            is_j, prob = np.array(frozen["is_j"]), np.array(frozen["p"])
        elif args.review_only or has_manual:
            vl.write_text(json.dumps({"is_j": [int(x) for x in is_j], "p": [round(float(x), 3) for x in prob], "detector": diag}))
        if args.review_only:
            lines = [f"u{u['i']:04d} [{fmt_ts(u['s'])}] {'J' if j else 'o'} {pj:.2f} | {u['text']}" for u, j, pj in zip(units, is_j, prob)]
            (vdir(k) / "units.review.txt").write_text("\n".join(lines))
            tj = float(dur[np.array(is_j) == 1].sum())
            print(f"{k}: review file written ({len(units)} units; voice says Huang {tj / 60:.0f} min of {dur.sum() / 60:.0f}) | train {diag['train_units']}")
            continue

        # ---- names
        manual = {}
        mp = vdir(k) / "speakers.manual.json"
        if mp.exists():
            manual = json.loads(mp.read_text())
        default_other = v.get("host") or ("Other voice (video / guest)" if k == "gtc" else "Unresolved speaker")
        block_of = {}
        for b in manual.get("blocks", []):
            for i in range(b["u0"], b["u1"] + 1):
                block_of[i] = b["speaker"]
        override = {o["u"]: o["speaker"] for o in manual.get("overrides", [])}
        names = []
        for i in range(len(units)):
            if i in override:
                names.append(override[i])
            elif is_j[i]:
                names.append("Jensen Huang")
            else:
                names.append(block_of.get(i, default_other))

        # ---- split units in which the review found more than one speaker (someone cutting in).
        # Two forms: {"u", "second_speaker_starts_with", "first", "second"} or, for three or
        # more turns, {"u", "parts": [{"speaker"}, {"starts_with", "speaker"}, ...]}.
        splits = {sp["u"]: sp for sp in manual.get("splits", [])}
        n_split = 0
        if splits:
            words = load(k, "words.json")["words"]
            key_of = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
            nu, nn, npb = [], [], []
            for u, nm, pj in zip(units, names, prob):
                sp = splits.get(u["i"])
                if not sp:
                    nu.append(u), nn.append(nm), npb.append(pj)
                    continue
                parts = sp.get("parts") or [{"speaker": sp["first"]}, {"starts_with": sp["second_speaker_starts_with"], "speaker": sp["second"]}]
                toks = words[u["w0"] : u["w1"]]
                cuts, pos = [(0, parts[0]["speaker"])], 0
                for part in parts[1:]:
                    target = key_of(part.get("starts_with", ""))[:24]
                    for j in range(pos + 1, len(toks)):
                        if target and key_of("".join(t["w"] for t in toks[j : j + 12])).startswith(target):
                            cuts.append((j, part["speaker"]))
                            pos = j
                            break
                if len(cuts) == 1:  # no marker found: leave the unit whole
                    nu.append(u), nn.append(nm), npb.append(pj)
                    continue
                n_split += 1
                for (c0, who), nxt in zip(cuts, cuts[1:] + [(len(toks), None)]):
                    seg = toks[c0 : nxt[0]]
                    nu.append({"s": seg[0]["s"], "e": seg[-1]["e"], "w0": u["w0"] + c0, "w1": u["w0"] + nxt[0], "text": fix_names("".join(t["w"] for t in seg).strip())})
                    nn.append(who)
                    npb.append(1.0 if who == "Jensen Huang" else 0.0)
            units, names, prob = nu, nn, np.array(npb)
            for i, u in enumerate(units):
                u["i"] = i
            dur = np.array([u["e"] - u["s"] for u in units])

        paras = build_paragraphs(k, units, names, prob)
        tot = {}
        for nm, d in zip(names, dur):
            tot[nm] = tot.get(nm, 0) + float(d)
        speakers = {
            nm: {"seconds": round(t, 1), "share": round(t / max(sum(tot.values()), 1), 3), "units": int(sum(1 for x in names if x == nm))}
            for nm, t in sorted(tot.items(), key=lambda kv: -kv[1])
        }
        changed = int(sum(1 for i in range(len(units)) if i in override and (override[i] == "Jensen Huang") != bool(is_j[i])))
        if args.dry_run:
            print(f"{k} (dry run): {len(paras)} paragraphs | train {diag['train_units']}")
            print("    clusters:", [tuple(c.values()) for c in diag["voice_clusters"]])
            for nm, sp in list(speakers.items())[:4]:
                print(f"    {nm:<34} {sp['seconds'] / 60:6.1f} min ({100 * sp['share']:.0f}%)")
            if args.dry_run and (vdir(k) / "speaker_hints.json").exists():
                hs = json.loads((vdir(k) / "speaker_hints.json").read_text())
                ok = tot = 0
                for h in hs:
                    us = [(nm, min(u["e"], h["e"]) - max(u["s"], h["s"])) for u, nm in zip(units, names) if u["e"] > h["s"] and u["s"] < h["e"]]
                    d = sum(x for _, x in us) or 1
                    js = sum(x for nm, x in us if nm == "Jensen Huang") / d
                    tot += 1
                    ok += (js >= 0.6) == (h["label"] == "J")
                print(f"    agreement with content hints: {ok}/{tot}")
            continue
        save(
            k,
            "speakers.json",
            {
                "method": "Jensen voice detector (seed: sworn opening statement) + logistic regression + Viterbi; others named from registry / speakers.manual.json",
                "detector": diag,
                "manual_review": {"blocks": len(manual.get("blocks", [])), "overrides": len(override), "voice_label_flipped_by_review": changed, "units_split": n_split},
                "speakers": speakers,
            },
            indent=1,
        )
        save(
            k,
            "transcript.json",
            {
                "video": v,
                "speakers": speakers,
                "paragraphs": [{kk: p[kk] for kk in ("pid", "name", "s", "e", "voice_match", "u0", "u1", "text")} for p in paras],
                "units": [{"i": u["i"], "s": u["s"], "e": u["e"], "w0": u["w0"], "w1": u["w1"], "name": nm, "p_jensen": round(float(pj), 2), "text": u["text"]} for u, nm, pj in zip(units, names, prob)],
            },
        )
        md = [f"# {v['label']} — {v['date']}", f"Source: https://www.youtube.com/watch?v={v['id']}", f"Venue: {v['venue']}", ""]
        md.append("Speaking time: " + "; ".join(f"{nm} {s['seconds'] / 60:.0f} min" for nm, s in speakers.items()))
        md.append("")
        for p in paras:
            md.append(f"**[{fmt_ts(p['s'])}] {p['name']}** `{p['pid']}`: {p['text']}\n")
        (vdir(k) / "transcript.md").write_text("\n".join(md))

        print(f"{k}: {len(units)} units -> {len(paras)} paragraphs | voices {diag['voices_found']} | train {diag['train_units']}")
        print("    clusters:", [tuple(c.values()) for c in diag["voice_clusters"]])
        for nm, s in list(speakers.items())[:28]:
            print(f"    {nm:<34} {s['seconds'] / 60:6.1f} min ({100 * s['share']:.0f}%)  {s['units']} units")


if __name__ == "__main__":
    main()
