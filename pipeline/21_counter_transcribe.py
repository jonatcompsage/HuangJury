#!/usr/bin/env python3
"""Step 21 — transcribe the outside videos locally with word timestamps (same model and settings as step 03).

Two additions for outside material:
  * a language probe every five minutes. Step 03's settings force English, so an interview in another language
    would come out as invented English. Probed stretches that are not English are recorded and later skipped.
  * sanity checks on the result (words per minute, repetition loops).

Output: data/counter/videos/<video>/transcript.whisper.json (never committed)

Usage:  .venv/bin/python pipeline/21_counter_transcribe.py [all | key ...]
"""
import os
import sys
import time

os.environ.pop("HF_HUB_OFFLINE", None)  # the model is cached, but let the hub library decide
import mlx_whisper  # noqa: E402

from counter_common import cdir, cjson, keys_from_argv, mod  # noqa: E402

MODEL = mod("03_transcribe_whisper").MODEL
# Spelling hints only for names that are not in doubt. (No "Alice Huang": one source says "Alice Wong",
# and the transcript should show what was said.)
PROMPT = "Jensen Huang, Nvidia, Megaspeed, Huawei, DeepSeek, SMIC, TSMC, Howard Lutnick, Commerce Department, export controls, Senator, Blackwell."
PROBE_EVERY = 300


def language_probe(wav):
    """[{t, lang, p}] for a 30-second window every five minutes. Best effort: a failure is recorded, not raised."""
    try:
        import mlx.core as mx
        from mlx_whisper import audio as A
        from mlx_whisper.decoding import detect_language
        from mlx_whisper.load_models import load_model
        model = load_model(MODEL)
        samples = A.load_audio(str(wav))
        out = []
        for t in range(0, max(1, len(samples) // A.SAMPLE_RATE - 20), PROBE_EVERY):
            seg = samples[t * A.SAMPLE_RATE:(t + 30) * A.SAMPLE_RATE]
            mel = A.log_mel_spectrogram(A.pad_or_trim(seg, A.N_SAMPLES), n_mels=model.dims.n_mels)
            mel = mx.expand_dims(mel, 0) if mel.ndim == 2 else mel
            _, probs = detect_language(model, mel)
            p = probs[0] if isinstance(probs, list) else probs
            lang = max(p, key=p.get)
            out.append({"t": t, "lang": lang, "p": round(float(p[lang]), 3), "p_en": round(float(p.get("en", 0)), 3)})
        return out
    except Exception as e:  # noqa: BLE001
        return [{"error": f"{type(e).__name__}: {e}"}]


def transcribe(key):
    d = cdir(key)
    wav, dest = d / "audio.wav", d / "transcript.whisper.json"
    if dest.exists():
        print(f"{key}: already transcribed", flush=True)
        return
    t0 = time.time()
    res = mlx_whisper.transcribe(
        str(wav), path_or_hf_repo=MODEL, language="en", word_timestamps=True,
        condition_on_previous_text=False, hallucination_silence_threshold=2.0, initial_prompt=PROMPT, verbose=None,
    )
    segs = []
    for s in res["segments"]:
        words = [{"w": w["word"], "s": round(float(w["start"]), 2), "e": round(float(w["end"]), 2), "p": round(float(w.get("probability", 0)), 3)} for w in s.get("words", [])]
        segs.append({"start": round(float(s["start"]), 2), "end": round(float(s["end"]), 2), "text": s["text"].strip(),
                     "no_speech_prob": round(float(s.get("no_speech_prob", 0)), 3), "avg_logprob": round(float(s.get("avg_logprob", 0)), 3), "words": words})
    dur = segs[-1]["end"] if segs else 0
    n_words = sum(len(s["words"]) for s in segs)
    wpm = n_words / max(dur / 60, 1e-6)
    # a repetition loop shows up as the same segment text many times in a row
    run = worst = 1
    for a, b in zip(segs, segs[1:]):
        run = run + 1 if a["text"] and a["text"] == b["text"] else 1
        worst = max(worst, run)
    probe = language_probe(wav)
    flags = []
    if not 80 <= wpm <= 260:
        flags.append(f"words per minute {wpm:.0f}")
    if worst >= 5:
        flags.append(f"the same segment {worst} times in a row")
    non_en = [p for p in probe if p.get("lang") and p["lang"] != "en" and p["p"] >= 0.6]
    if non_en:
        flags.append(f"{len(non_en)} of {len(probe)} probes not English")
    cjson(dest, {"id": key, "model": MODEL, "elapsed_s": round(time.time() - t0, 1), "words_per_minute": round(wpm), "language_probe": probe, "flags": flags, "segments": segs})
    print(f"{key}: {len(segs)} segments, {dur:.0f}s audio in {time.time() - t0:.0f}s, {wpm:.0f} wpm{' | FLAGS: ' + '; '.join(flags) if flags else ''}", flush=True)


if __name__ == "__main__":
    for k in keys_from_argv(sys.argv[1:]):
        try:
            transcribe(k)
        except Exception as e:  # noqa: BLE001
            print(f"FAIL {k}: {type(e).__name__}: {e}", flush=True)
