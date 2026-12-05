#!/usr/bin/env python3
"""Step 22 — sentence units for each outside video, with two hints for the reader:

  replay   the words match a stretch of one of the five corpus recordings (the hearing or an earlier appearance).
           Found by aligning 18-word windows against each corpus transcript. This is the hard gate used later:
           a replayed clip of Huang or of a senator is not an outside voice.
  voice    the voiceprint is closer to Huang's than to any other voice at the hearing. Only a hint: it also fires
           for some other speakers, and it is the only thing that can flag Huang clips from other recordings.

Writes, per video (none committed): words.json, units.json, voice_embeddings.npy, voice.json, replay.json and
units.review.txt, the file the extraction reader works from.

Usage:  .venv/bin/python pipeline/22_counter_units.py [all | key ...]
"""
import bisect
import json
import random
import sys
import time

import numpy as np
import soundfile as sf
from rapidfuzz import fuzz

from counter_common import BY_KEY, CBY, VIDEOS, VIDEOS_DIR, cdir, cjson, cnpy, cwrite, fix_names_counter, fmt_ts, keys_from_argv, mod

m04, m05, m06 = mod("04_voice_embeddings"), mod("05_speakers"), mod("06_align_quotes")
WIN, STRIDE, REPLAY_MIN = 18, 6, 82
LOW_CONF = 0.75


def corpus_dir(key):
    v = BY_KEY[key]
    return VIDEOS_DIR / f"{v['date']}_{v['key']}_{v['id']}"


class CorpusText:
    """One corpus recording as a single token string, with the way back to time and speaker."""

    def __init__(self, key):
        self.key = key
        d = corpus_dir(key)
        words = json.loads((d / "words.json").read_text())["words"]
        paras = json.loads((d / "transcript.json").read_text())["paragraphs"]
        self.tok, self.tok_time = [], []
        for w in words:
            for t in m06.norm_tokens(w["w"]):
                self.tok.append(t)
                self.tok_time.append(w["s"])
        self.off, pos = [], 0
        for t in self.tok:
            self.off.append(pos)
            pos += len(t) + 1
        self.text = " ".join(self.tok)
        self.p_start = [p["s"] for p in paras]
        self.p_name = [p["name"] for p in paras]

    def find(self, q):
        """Best match of the token string q anywhere in this recording: (score, time, speaker)."""
        al = fuzz.partial_ratio_alignment(q, self.text, score_cutoff=REPLAY_MIN - 12)
        if al is None:
            return 0, None, None
        ti = max(0, bisect.bisect_right(self.off, al.dest_start) - 1)
        t = self.tok_time[ti]
        return al.score, t, self.p_name[max(0, bisect.bisect_right(self.p_start, t + 0.01) - 1)]


def hearing_voices():
    """Huang's enrolment voiceprint and the other hearing voices, rebuilt in memory exactly as step 05 does.
    Nothing is saved; the result is checked against the two files step 05 left on disk."""
    d = corpus_dir(m05.SEED_VIDEO)
    su = json.loads((d / "units.json").read_text())
    sraw = np.load(d / "voice_embeddings.npy").astype(np.float32)
    shas = np.abs(sraw).sum(1) > 0
    sd = np.array([u["e"] - u["s"] for u in su])
    mu = sraw[shas].mean(0)
    for _ in range(2):
        Ec = np.where(shas[:, None], m05.norm(sraw - mu), 0)
        anchors, lab, _ = m05.cluster(Ec, sd)
        mu = np.mean([sraw[anchors[lab == c]].mean(0) for c in set(lab)], axis=0)
    Ec = np.where(shas[:, None], m05.norm(sraw - mu), 0)
    m = np.array([(m05.SEED_START <= u["s"] < m05.SEED_END) and (u["e"] - u["s"] >= 2.0) for u in su]) & shas
    seed = m05.norm((Ec[m] * sd[m, None]).sum(0))
    anchors_h, lab_h, cents_h = m05.cluster(Ec, sd)
    jc = {c for c in range(len(cents_h)) if cents_h[c] @ seed >= m05.JENSEN_CLUSTER_SIM}
    enroll = m05.norm(sraw[np.concatenate([anchors_h[lab_h == c] for c in jc])].mean(0))
    cohort = np.stack([m05.norm(sraw[anchors_h[lab_h == c]].mean(0)) for c in range(len(cents_h)) if c not in jc])
    saved = np.load(VIDEOS_DIR / "jensen_voiceprint.npy")
    assert np.abs(saved - enroll).max() < 1e-5, "rebuilt voiceprint differs from the one step 05 saved"
    assert cohort.shape[1] == 256 and len(cohort) >= 8, cohort.shape
    return enroll, cohort


def embed(units, wav, threads=2):
    import sherpa_onnx
    ext = sherpa_onnx.SpeakerEmbeddingExtractor(sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(m04.EMB_MODEL), num_threads=threads))
    embs = np.zeros((len(units), ext.dim), dtype=np.float32)
    with sf.SoundFile(str(wav)) as f:
        assert f.samplerate == m04.SR
        total = len(f)
        for n, u in enumerate(units):
            a, b = max(0, int((u["s"] - 0.1) * m04.SR)), min(total, int((u["e"] + 0.1) * m04.SR))
            if b - a < int(0.4 * m04.SR):
                continue
            f.seek(a)
            st = ext.create_stream()
            st.accept_waveform(m04.SR, f.read(b - a, dtype="float32"))
            st.input_finished()
            if ext.is_ready(st):
                embs[n] = np.asarray(ext.compute(st), dtype=np.float32)
    return embs


def replays(words, corpora):
    """Per word: None, or (corpus key, time there, speaker there, score). 18-word windows, 6-word stride."""
    toks, tok_word = [], []
    for wi, w in enumerate(words):
        for t in m06.norm_tokens(w["w"]):
            toks.append(t)
            tok_word.append(wi)
    hit = [None] * len(words)
    for a in range(0, max(1, len(toks) - WIN + 1), STRIDE):
        q = " ".join(toks[a:a + WIN])
        best = (0, None, None, None)
        for c in corpora:
            sc, t, name = c.find(q)
            if sc > best[0]:
                best = (sc, c.key, t, name)
        if best[0] >= REPLAY_MIN:
            for ti in range(a, min(a + WIN, len(toks))):
                wi = tok_word[ti]
                if hit[wi] is None or hit[wi][3] < best[0]:
                    hit[wi] = (best[1], round(best[2], 1), best[3], round(best[0], 1))
    return hit


def matcher_selftest(corpora):
    """The matcher must find a recording's own words and must not find them in a different recording."""
    rnd = random.Random(7)
    by = {c.key: c for c in corpora}
    own = cross = 0
    n = 60
    for _ in range(n):
        src = by["senate"]
        a = rnd.randrange(0, len(src.tok) - WIN)
        q = " ".join(src.tok[a:a + WIN])
        own += src.find(q)[0] >= 99
        cross += max(c.find(q)[0] for c in corpora if c.key != "senate") >= REPLAY_MIN
    assert own == n, f"matcher found only {own} of {n} of the hearing's own windows"
    assert cross <= max(1, n // 50), f"{cross} of {n} hearing windows 'found' in another recording"
    return own, cross


def process(key, corpora, enroll, cohort):
    d = cdir(key)
    tr = json.loads((d / "transcript.whisper.json").read_text())
    for seg in tr["segments"]:
        for w in seg.get("words", []):
            w["w"] = fix_names_counter(w["w"])
    words = m04.flat_words(tr)
    units = m04.build_units(words)
    for u in units:
        u["text"] = fix_names_counter(u["text"])
    t0 = time.time()
    embs = embed(units, d / "audio.wav")
    assert len(embs) == len(units)
    has = np.abs(embs).sum(1) > 0
    U = m05.norm(embs)
    margin = np.where(has, U @ enroll - (U @ cohort.T).max(1), -1.0)
    vote = (margin > 0) & has
    dur = np.array([u["e"] - u["s"] for u in units])
    # smooth: share of nearby speaking time whose voice votes Huang
    hv = np.zeros(len(units))
    for i in range(len(units)):
        a, b = max(0, i - 2), min(len(units), i + 3)
        w = dur[a:b] * has[a:b]
        hv[i] = float((w * vote[a:b]).sum() / w.sum()) if w.sum() > 0 else 0.0
    hit = replays(words, corpora)
    probe = [p for p in tr.get("language_probe", []) if p.get("lang")]
    non_en = [(p["t"], p["t"] + 300) for p in probe if p["lang"] != "en" and p["p"] >= 0.6]
    lines, rep_rows = [], []
    for u in units:
        ws = range(u["w0"], u["w1"])
        hits = [hit[w] for w in ws if hit[w]]
        share = len(hits) / max(1, len(ws))
        u["replay_share"] = round(share, 2)
        u["word_p"] = round(float(np.mean([words[w]["p"] for w in ws])), 3) if len(ws) else 0.0
        u["huang_voice"] = round(float(hv[u["i"]]), 2)
        tags = []
        if share >= 0.5:
            k, t, name, sc = max(hits, key=lambda h: h[3])
            u["replay"] = {"key": k, "t": t, "name": name, "score": sc}
            rep_rows.append({"u": u["i"], **u["replay"], "share": u["replay_share"]})
            tags.append(f"REPLAY of {BY_KEY[k]['label']} at {fmt_ts(t)}, speaker there: {name}")
        elif hv[u["i"]] >= 0.6 and dur[u["i"]] >= 1.5:
            tags.append("voice resembles Huang")
        if u["word_p"] < LOW_CONF:
            tags.append("low transcription confidence")
        if any(a <= u["s"] < b for a, b in non_en):
            tags.append("stretch may not be English")
        lines.append(f"[u{u['i']:04d}] {fmt_ts(u['s'])}  {u['text']}" + (f"   {{{'; '.join(tags)}}}" if tags else ""))
    c = CBY[key]
    head = (f"# {c['channel']}: {c['title']}\n# published {c['date']}, {fmt_ts(c['seconds'])} long. One line per sentence-sized unit: [unit] time  text  {{hints}}\n"
            f"# Hints are automatic. REPLAY = these words match a recording of Huang or the hearing that is already in the record.\n\n")
    cjson(d / "words.json", {"source": "whisper", "words": words})
    cjson(d / "units.json", units)
    cnpy(d / "voice_embeddings.npy", embs.astype(np.float16))
    cjson(d / "voice.json", {"margin": [round(float(x), 3) for x in margin], "vote": [bool(x) for x in vote]})
    cjson(d / "replay.json", rep_rows)
    cwrite(d / "units.review.txt", head + "\n".join(lines) + "\n")
    rep_s = sum(dur[r["u"]] for r in rep_rows)
    print(f"{key}: {len(units)} units, {len(words)} words; replayed {rep_s:.0f}s in {len(rep_rows)} units ({', '.join(sorted({r['key'] for r in rep_rows})) or 'none'}); "
          f"Huang-like voice {float((dur * (hv >= 0.6)).sum()):.0f}s; low confidence {sum(1 for u in units if u['word_p'] < LOW_CONF)} units; {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    missing = [v["key"] for v in VIDEOS if not (corpus_dir(v["key"]) / "words.json").exists()]
    assert not missing, f"corpus transcripts missing for {missing}: replays of those recordings could not be detected"
    corpora = [CorpusText(v["key"]) for v in VIDEOS]
    print("corpus transcripts used for replay detection:", ", ".join(c.key for c in corpora), flush=True)
    print("matcher self-test (own windows found, false cross-recording matches of 60):", matcher_selftest(corpora), flush=True)
    enroll, cohort = hearing_voices()
    print(f"hearing voices rebuilt: enrolment matches the saved voiceprint; cohort of {len(cohort)}", flush=True)
    for k in keys_from_argv(sys.argv[1:]):
        try:
            process(k, corpora, enroll, cohort)
        except FileNotFoundError as e:
            print(f"SKIP {k}: {e}", flush=True)
