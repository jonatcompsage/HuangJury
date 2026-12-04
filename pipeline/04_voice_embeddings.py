#!/usr/bin/env python3
"""Step 04 — cut the transcript into sentence-sized "units" and voiceprint each one.

Technique
  * Units come from Whisper's word timestamps: a new unit starts at every sentence end
    or pause >= 0.6 s (and long sentences are split at ~10 s). Sentence boundaries are
    where speakers change in interviews and hearings, so a unit is nearly always one voice.
  * Each unit's audio slice is passed through a speaker-embedding network
    (WeSpeaker ResNet34-LM trained on VoxCeleb, ONNX, run with sherpa-onnx) which yields
    a 256-d voiceprint. Voiceprints of the same person are close in cosine distance
    regardless of what is said.
  * Embeddings are saved, so clustering / identification (step 05) can be re-tuned in
    seconds without touching the audio again.

Why not an off-the-shelf diarizer? pipeline/alt_diarize_sherpa.py (pyannote recipe) was
tried first: ~0.4x realtime at the default settings (hours for this corpus) and it hides
the embeddings, so nothing can be re-tuned or matched across videos.

Output (per video folder):
    units.json             [{"i","s","e","w0","w1","text"}]  (w0/w1 = word index range)
    voice_embeddings.npy   float16 [n_units, 256]; all-zero row = too short to embed

Usage:
    .venv/bin/python pipeline/04_voice_embeddings.py <key|id> [--threads 2] [--source whisper|supadata]
"""
import argparse
import json
import time

import numpy as np
import sherpa_onnx
import soundfile as sf

from common import MODELS, load, resolve, save, vdir

EMB_MODEL = MODELS / "wespeaker_en_voxceleb_resnet34_LM.onnx"
NO_SPLIT = {"mr.", "mrs.", "ms.", "dr.", "u.s.", "st.", "vs.", "sen.", "rep.", "gen.", "jr.", "sr.", "inc.", "no."}
SR = 16000


def flat_words(tr):
    """Whisper segments -> one flat word list [{w,s,e,p}] with sane timings."""
    words = []
    for seg in tr["segments"]:
        for w in seg.get("words", []):
            if not w["w"].strip():
                continue
            s, e = float(w["s"]), float(w["e"])
            if e - s > 3.0:  # Whisper sometimes stretches a word across a silence
                s = e - 0.6
            words.append({"w": w["w"], "s": round(s, 2), "e": round(e, 2), "p": w.get("p", 0)})
    return words


def build_units(words):
    units, cur = [], []

    def flush():
        if cur:
            units.append(
                {
                    "i": len(units),
                    "s": words[cur[0]]["s"],
                    "e": words[cur[-1]]["e"],
                    "w0": cur[0],
                    "w1": cur[-1] + 1,
                    "text": "".join(words[k]["w"] for k in cur).strip(),
                }
            )
            cur.clear()

    for i, w in enumerate(words):
        if cur:
            prev = words[cur[-1]]
            tok = prev["w"].strip().lower()
            gap = w["s"] - prev["e"]
            dur = prev["e"] - words[cur[0]]["s"]
            sentence_end = tok[-1:] in ".?!" and tok not in NO_SPLIT and not (len(tok) == 2 and tok[0].isalpha())
            soft_break = tok[-1:] in ",;:" or gap >= 0.25
            if gap >= 0.6 or sentence_end or (dur >= 8 and soft_break) or dur >= 12:
                flush()
        cur.append(i)
    flush()
    return units


def units_from_supadata(sd):
    """Fallback when no Whisper transcript exists: one unit per caption chunk."""
    units, words = [], []
    content = sd["content"]
    for k, c in enumerate(content):
        s = c["offset"] / 1000
        nxt = content[k + 1]["offset"] / 1000 if k + 1 < len(content) else s + c.get("duration", 4000) / 1000
        e = min(s + c.get("duration", 4000) / 1000, nxt)
        toks = c["text"].replace("\xa0", " ").split()
        if not toks or e <= s:
            continue
        w0 = len(words)
        step = (e - s) / len(toks)
        for j, t in enumerate(toks):  # evenly spread word times inside the chunk
            words.append({"w": " " + t, "s": round(s + j * step, 2), "e": round(s + (j + 1) * step, 2), "p": 0})
        units.append({"i": len(units), "s": round(s, 2), "e": round(e, 2), "w0": w0, "w1": len(words), "text": " ".join(toks)})
    return units, words


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vid")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--source", choices=["whisper", "supadata"], default="whisper")
    args = ap.parse_args()
    key = resolve(args.vid)["key"]
    d = vdir(key)

    if args.source == "whisper":
        words = flat_words(load(key, "transcript.whisper.json"))
        units = build_units(words)
    else:
        units, words = units_from_supadata(load(key, "transcript.supadata.json"))

    ext = sherpa_onnx.SpeakerEmbeddingExtractor(
        sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(EMB_MODEL), num_threads=args.threads)
    )
    embs = np.zeros((len(units), ext.dim), dtype=np.float32)
    t0 = time.time()
    with sf.SoundFile(str(d / "audio.wav")) as f:
        assert f.samplerate == SR
        total = len(f)
        for n, u in enumerate(units):
            a = max(0, int((u["s"] - 0.1) * SR))
            b = min(total, int((u["e"] + 0.1) * SR))
            if b - a < int(0.4 * SR):
                continue
            f.seek(a)
            samples = f.read(b - a, dtype="float32")
            st = ext.create_stream()
            st.accept_waveform(SR, samples)
            st.input_finished()
            if ext.is_ready(st):
                embs[n] = np.asarray(ext.compute(st), dtype=np.float32)
            if n % 500 == 0:
                print(f"{key}: {n}/{len(units)} units ({time.time() - t0:.0f}s)", flush=True)

    save(key, "words.json", {"source": args.source, "words": words})
    save(key, "units.json", units)
    np.save(d / "voice_embeddings.npy", embs.astype(np.float16))
    ok = int((np.abs(embs).sum(1) > 0).sum())
    print(f"{key}: {len(units)} units ({ok} embedded), {len(words)} words, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
