#!/usr/bin/env python3
"""Step 04 — speaker diarization ("who spoke when"), fully local.

Pipeline (sherpa-onnx implementation of the pyannote recipe):
  1. pyannote segmentation-3.0 (ONNX) slides a 10 s window over the audio and marks
     speech / speaker-change / overlap frames.
  2. A speaker-embedding network (WeSpeaker ResNet34-LM, trained on VoxCeleb) turns
     every local speaker turn into a 256-d voiceprint.
  3. Agglomerative clustering of the voiceprints (cosine distance, threshold) groups
     turns that belong to the same voice. The number of speakers is NOT given — it
     is discovered, which matters for the Senate hearing (many senators).

Speed note: the default window shift (10 % = 1 s) costs ~0.4x realtime on an M1 Pro
because every window needs its own embedding. --shift 0.25..0.5 is 3-5x faster with
little loss, because word timestamps from Whisper refine the turn boundaries later.

Output: data/videos/<video>/diarization.json  {"segments": [{"start","end","speaker"}]}

Usage:
    .venv/bin/python pipeline/04_diarize.py <key|id> [--threshold 0.5] [--num-speakers N]
                                            [--shift 0.25] [--start S --end E]
"""
import argparse
import json
import time

import sherpa_onnx
import soundfile as sf

from common import MODELS, resolve, vdir

SEG = MODELS / "sherpa-onnx-pyannote-segmentation-3-0" / "model.onnx"
EMB = {
    "wespeaker": MODELS / "wespeaker_en_voxceleb_resnet34_LM.onnx",
    "titanet": MODELS / "nemo_en_titanet_large.onnx",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("vid")
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--num-speakers", type=int, default=-1)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--embedding", choices=list(EMB), default="wespeaker")
    ap.add_argument("--start", type=float, default=0)
    ap.add_argument("--end", type=float, default=0)
    ap.add_argument("--shift", type=float, default=0.25, help="window shift as a fraction of the 10 s window")
    ap.add_argument("--suffix", default="")
    args = ap.parse_args()

    args.vid = resolve(args.vid)["key"]
    wav = vdir(args.vid) / "audio.wav"
    info = sf.info(str(wav))
    start = int(args.start * info.samplerate)
    stop = int(args.end * info.samplerate) if args.end else None
    audio, sr = sf.read(str(wav), dtype="float32", start=start, stop=stop)
    assert sr == 16000, sr

    cfg = sherpa_onnx.OfflineSpeakerDiarizationConfig(
        segmentation=sherpa_onnx.OfflineSpeakerSegmentationModelConfig(
            pyannote=sherpa_onnx.OfflineSpeakerSegmentationPyannoteModelConfig(model=str(SEG), window_shift_ratio=args.shift),
            num_threads=args.threads,
        ),
        embedding=sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(EMB[args.embedding]), num_threads=args.threads),
        clustering=sherpa_onnx.FastClusteringConfig(num_clusters=args.num_speakers, threshold=args.threshold),
        min_duration_on=0.3,
        min_duration_off=0.5,
    )
    if not cfg.validate():
        raise SystemExit("invalid diarization config")
    sd = sherpa_onnx.OfflineSpeakerDiarization(cfg)

    t0 = time.time()
    state = {"last": -1}

    def progress(done, total):
        pct = int(100 * done / max(total, 1))
        if pct >= state["last"] + 5:
            state["last"] = pct
            print(f"{args.vid}: {pct}% ({done}/{total} chunks, {time.time() - t0:.0f}s)", flush=True)
        return 0

    result = sd.process(audio, callback=progress).sort_by_start_time()
    segs = [{"start": round(r.start + args.start, 2), "end": round(r.end + args.start, 2), "speaker": int(r.speaker)} for r in result]
    dur = len(audio) / sr
    out = {
        "id": args.vid,
        "params": {"embedding": args.embedding, "shift": args.shift, "threshold": args.threshold, "num_speakers": args.num_speakers, "start": args.start, "end": args.end},
        "audio_seconds": round(dur, 1),
        "elapsed_s": round(time.time() - t0, 1),
        "segments": segs,
    }
    dest = vdir(args.vid) / f"diarization{args.suffix}.json"
    dest.write_text(json.dumps(out))
    talk = {}
    for s in segs:
        talk[s["speaker"]] = talk.get(s["speaker"], 0) + s["end"] - s["start"]
    print(f"{args.vid}: {len(segs)} segments, {len(talk)} speakers, {dur:.0f}s audio in {time.time() - t0:.0f}s")
    for spk, t in sorted(talk.items(), key=lambda kv: -kv[1]):
        print(f"   speaker {spk:>2}: {t:7.0f}s ({100 * t / max(sum(talk.values()), 1):.0f}%)")


if __name__ == "__main__":
    main()
