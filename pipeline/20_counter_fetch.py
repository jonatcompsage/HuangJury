#!/usr/bin/env python3
"""Step 20 — fetch the outside videos: audio, a 16 kHz mono copy, and seven public metadata fields.

The full yt-dlp metadata dump is never written to disk: its stream links embed the downloader's network address.
The fields are picked in memory and the result is checked for that address before it is saved.

Usage:  .venv/bin/python pipeline/20_counter_fetch.py [all | key ...]
"""
import json
import subprocess
import sys

import soundfile as sf

from counter_common import CBY, LOGS, cdir, cjson, keys_from_argv

KEEP = ("id", "title", "channel", "uploader", "duration", "upload_date", "webpage_url")


def run(cmd, log):
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / log, "ab") as lf:
        return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=lf)


def fetch(key):
    c, d = CBY[key], cdir(key)
    url = f"https://www.youtube.com/watch?v={c['id']}"
    meta_p = d / "meta.public.json"
    if not meta_p.exists():
        r = run(["yt-dlp", "--skip-download", "--no-warnings", "--no-cache-dir", "-J", "--", url], f"counter_meta_{key}.log")
        full = json.loads(r.stdout)
        meta = {k: full.get(k) for k in KEEP}
        text = json.dumps(meta, ensure_ascii=False)
        assert "ip=" not in text and "googlevideo" not in text, "metadata still holds a stream link"
        assert meta["id"] == c["id"], (meta["id"], c["id"])
        cjson(meta_p, meta, indent=1)
    meta = json.loads(meta_p.read_text())
    assert set(meta) == set(KEEP)
    assert meta["channel"] == c["channel"], (meta["channel"], c["channel"])
    assert meta["upload_date"] == c["date"].replace("-", ""), (meta["upload_date"], c["date"])
    if not any(p.suffix != ".wav" for p in d.glob("audio.*")):
        run(["yt-dlp", "--no-warnings", "--no-cache-dir", "-N", "4", "-f", "ba[ext=m4a]/ba", "-o", str(d / "audio.%(ext)s"), "--", url], f"counter_audio_{key}.log")
    src = next((p for p in d.glob("audio.*") if p.suffix != ".wav"), None)
    assert src, f"{key}: no audio downloaded (see data/logs/counter_audio_{key}.log)"
    wav = d / "audio.wav"
    if not wav.exists():
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)], check=True)
    info = sf.info(str(wav))
    assert info.samplerate == 16000 and info.channels == 1, (info.samplerate, info.channels)
    assert abs(info.duration - c["seconds"]) <= max(3, 0.02 * c["seconds"]), f"{key}: {info.duration:.0f}s on disk, {c['seconds']}s in the registry"
    assert not list(d.glob("*.info.json")) and not (d / "meta.youtube.json").exists()
    print(f"OK   {key:18s} {info.duration:6.0f}s  {meta['title'][:60]}", flush=True)


if __name__ == "__main__":
    for k in keys_from_argv(sys.argv[1:]):
        try:
            fetch(k)
        except Exception as e:  # keep going; the summary shows what is missing
            print(f"FAIL {k}: {e}", flush=True)
