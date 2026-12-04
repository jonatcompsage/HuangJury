#!/usr/bin/env python3
"""Step 02 — fetch timestamped transcripts from Supadata (https://docs.supadata.ai).

Reads the API key from SUPADATA_API_KEY (or a .sd-api file), loops over videos.txt and stores the raw API
response in each video's folder as transcript.supadata.json so the transcripts
are kept for future reference.

By default only *native* captions are requested (1 credit per video). Videos
with no captions (e.g. a just-finished live stream) come back as
`transcript-unavailable`; pass --generate <id> to let Supadata AI-transcribe a
specific video (2 credits per minute of audio).

Usage:
    .venv/bin/python pipeline/02_fetch_transcripts_supadata.py
    .venv/bin/python pipeline/02_fetch_transcripts_supadata.py --generate WB6H2CXILKw
"""
import argparse
import json
import sys
import time

import requests

from common import ROOT, vdir

API = "https://api.supadata.ai/v1"


def headers():
    import os

    key = os.environ.get("SUPADATA_API_KEY") or ((ROOT / ".sd-api").read_text().strip() if (ROOT / ".sd-api").exists() else "")
    if not key:
        raise SystemExit("No Supadata API key: set SUPADATA_API_KEY or put the key in a file named .sd-api in the project folder.")
    return {"x-api-key": key}


def credits():
    try:
        d = requests.get(f"{API}/me", headers=headers(), timeout=30).json()
        return d.get("maxCredits", 0) - d.get("usedCredits", 0)
    except Exception:
        return None


def fetch(url: str, mode: str):
    r = requests.get(
        f"{API}/transcript",
        params={"url": url, "lang": "en", "text": "false", "mode": mode},
        headers=headers(),
        timeout=300,
    )
    if r.status_code == 202:  # long video -> async job, poll until done
        job = r.json()["jobId"]
        for _ in range(1800):
            time.sleep(2)
            j = requests.get(f"{API}/transcript/{job}", headers=headers(), timeout=60)
            body = j.json()
            if body.get("status") == "completed":
                return 200, body
            if body.get("status") == "failed":
                return 500, body
        return 504, {"error": "poll-timeout", "jobId": job}
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, {"error": "non-json", "body": r.text[:500]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", nargs="*", default=[], help="video ids allowed to use AI generation")
    ap.add_argument("--force", action="store_true", help="refetch even if a transcript is already stored")
    args = ap.parse_args()

    urls = [l.strip() for l in (ROOT / "videos.txt").read_text().splitlines() if l.strip().startswith("http")]
    print("credits before:", credits())
    for url in urls:
        vid = url.split("v=")[-1].split("&")[0]
        dest = vdir(vid) / "transcript.supadata.json"
        if dest.exists() and not args.force:
            have = json.loads(dest.read_text())
            if isinstance(have.get("content"), list) and have["content"]:
                print(f"{vid}: cached ({len(have['content'])} chunks)")
                continue
            if have.get("error") == "transcript-unavailable" and vid not in args.generate:
                print(f"{vid}: no captions when last checked ({have['_request']['fetched_at']}); use --force to re-check or --generate {vid}")
                continue  # every re-check costs a credit
        mode = "auto" if vid in args.generate else "native"
        status, body = fetch(url, mode)
        body["_request"] = {"url": url, "mode": mode, "http_status": status, "fetched_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        dest.write_text(json.dumps(body, ensure_ascii=False, indent=1))
        content = body.get("content")
        if isinstance(content, list) and content:
            last = content[-1]
            print(f"{vid}: {status} {len(content)} chunks, lang={body.get('lang')}, ends at {(last['offset'] + last.get('duration', 0)) / 1000:.0f}s")
        else:
            print(f"{vid}: {status} no transcript -> {body.get('error')} {body.get('message', '')}")
    print("credits after:", credits())


if __name__ == "__main__":
    sys.exit(main())
