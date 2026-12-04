#!/usr/bin/env python3
"""Step 03 — local speech-to-text with word-level timestamps (Whisper large-v3-turbo on Apple MLX).

Why local Whisper as well as Supadata captions?
  * YouTube auto-captions have no punctuation and coarse timing; quotes need both.
  * The Senate hearing was a live stream with no captions at all.
  * Word-level timestamps let us (a) assign every word to a diarized speaker and
    (b) cut playable clips that start and stop on the exact words of a quote.

Output: data/videos/<video>/transcript.whisper.json
    {"id", "model", "duration", "segments": [{"start","end","text","words":[{"w","s","e","p"}]}]}

Usage:
    .venv/bin/python pipeline/03_transcribe_whisper.py <key|id> [<key|id> ...]
"""
import json
import sys
import time

import mlx_whisper

from common import resolve, vdir

MODEL = "mlx-community/whisper-large-v3-turbo"

# Spelling hints for proper nouns that recur in these talks.
PROMPT = (
    "Jensen Huang, NVIDIA, CUDA, GeForce, TSMC, CoWoS, ASML, Huawei, hyperscalers, Dwarkesh Patel, "
    "Lex Fridman, Joe Rogan, GTC, Vera Rubin, Blackwell, Groq, Anthropic, OpenAI, xAI, CoreWeave, "
    "TPU, ASIC, tokens, inference, export controls, Senator, Mr. Huang, Megaspeed."
)


def transcribe(vid: str):
    vid = resolve(vid)["key"]
    wav = vdir(vid) / "audio.wav"
    dest = vdir(vid) / "transcript.whisper.json"
    if dest.exists():
        print(f"{vid}: already transcribed", flush=True)
        return
    t0 = time.time()
    res = mlx_whisper.transcribe(
        str(wav),
        path_or_hf_repo=MODEL,
        language="en",
        word_timestamps=True,
        condition_on_previous_text=False,  # avoids repetition loops on long audio
        hallucination_silence_threshold=2.0,  # skip invented text over music / silence
        initial_prompt=PROMPT,
        verbose=None,
    )
    segs = []
    for s in res["segments"]:
        words = [
            {"w": w["word"], "s": round(float(w["start"]), 2), "e": round(float(w["end"]), 2), "p": round(float(w.get("probability", 0)), 3)}
            for w in s.get("words", [])
        ]
        segs.append(
            {
                "start": round(float(s["start"]), 2),
                "end": round(float(s["end"]), 2),
                "text": s["text"].strip(),
                "no_speech_prob": round(float(s.get("no_speech_prob", 0)), 3),
                "avg_logprob": round(float(s.get("avg_logprob", 0)), 3),
                "words": words,
            }
        )
    out = {"id": vid, "model": MODEL, "elapsed_s": round(time.time() - t0, 1), "segments": segs}
    dest.write_text(json.dumps(out, ensure_ascii=False))
    dur = segs[-1]["end"] if segs else 0
    print(f"{vid}: {len(segs)} segments, {dur:.0f}s audio in {time.time() - t0:.0f}s ({dur / max(time.time() - t0, 1):.1f}x realtime)", flush=True)


if __name__ == "__main__":
    for v in sys.argv[1:]:
        transcribe(v)
