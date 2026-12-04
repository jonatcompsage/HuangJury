#!/bin/zsh
# Step 01 — download audio for every video in videos.txt and make a 16 kHz mono WAV
# (16 kHz mono is what both Whisper and the speaker-embedding model expect).
# Also saves the full yt-dlp metadata. Everything lands in that video's own folder:
#   data/videos/<date>_<key>_<id>/{meta.youtube.json, audio.m4a, audio.wav}
# The folder name comes from pipeline/common.py, so add new videos there first.
#
# Usage: pipeline/01_download_audio.sh
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p data/logs

download_one() {
  local url="$1"
  local id="${url##*v=}"
  local dir
  dir=$(.venv/bin/python -c "import sys; sys.path.insert(0,'pipeline'); from common import vdir; print(vdir('$id'))") || { echo "FAIL $id (not in pipeline/common.py)"; return; }
  [ -s "$dir/meta.youtube.json" ] || yt-dlp --skip-download --no-warnings --dump-single-json "$url" > "$dir/meta.youtube.json" 2> "data/logs/meta_$id.log"
  if ! ls "$dir"/audio.* 2>/dev/null | grep -qv '\.wav$'; then
    yt-dlp --no-warnings -N 4 -f "ba[ext=m4a]/ba" -o "$dir/audio.%(ext)s" "$url" > "data/logs/audio_$id.log" 2>&1
  fi
  local src
  src=$(ls "$dir"/audio.* 2>/dev/null | grep -v '\.wav$' | head -1)
  if [ -n "$src" ] && [ ! -s "$dir/audio.wav" ]; then
    ffmpeg -hide_banner -loglevel error -y -i "$src" -ac 1 -ar 16000 -c:a pcm_s16le "$dir/audio.wav"
  fi
  if [ -s "$dir/audio.wav" ]; then
    echo "OK   $id $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$dir/audio.wav")s"
  else
    echo "FAIL $id (see data/logs/audio_$id.log)"
  fi
}

# two at a time is a reasonable balance between speed and YouTube throttling
grep -E '^https?://' videos.txt | while read -r url; do
  download_one "$url" &
  while [ "$(jobs -r | wc -l)" -ge 2 ]; do sleep 2; done
done
wait
echo "ALL DONE"
