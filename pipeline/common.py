"""Shared paths and the video registry.

Every video owns one folder under data/videos/ that holds *all* of its underlying
files (audio, raw transcripts, diarization, final transcript, extracted statements):

    data/videos/<date>_<key>_<youtube id>/
        meta.youtube.json          full yt-dlp metadata dump
        audio.m4a / audio.wav      source audio / 16 kHz mono copy
        transcript.supadata.json   captions as returned by the Supadata API
        transcript.whisper.json    local Whisper transcript with word timestamps
        diarization.json           who-spoke-when segments (anonymous speaker ids)
        speakers.json              speaker id -> name, voiceprint similarity to Jensen
        transcript.json            FINAL: speaker-attributed turns with word timings
        transcript.md              FINAL, human readable
        statements.json            extracted statements with verified timestamps

The Senate hearing is the ANCHOR: every other video is correlated against it.
`venue_weight` and the date feed the recency / reliability weighting in step 09.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
VIDEOS_DIR = DATA / "videos"
ANALYSIS = DATA / "analysis"
MODELS = ROOT / "models"

ANCHOR = "senate"
# Recordings whose full transcript is published in the app and the dataset. The hearing is public congressional testimony;
# the other four are other publishers' recordings, so only the quoted statements (with links to the second) are published.
FULL_TRANSCRIPTS = {"senate"}

# key, youtube id, date (upload/air date), venue type, short label
VIDEOS = [
    {
        "key": "jre",
        "id": "3hptKYix4X8",
        "date": "2025-12-03",
        "label": "Joe Rogan Experience #2422",
        "venue": "friendly long-form interview",
        "venue_weight": 0.8,
        "host": "Joe Rogan",
    },
    {
        "key": "gtc",
        "id": "jIviHI7fqyc",
        "date": "2026-03-16",
        "label": "GTC 2026 keynote",
        "venue": "scripted corporate keynote",
        "venue_weight": 0.6,
        "host": None,
    },
    {
        "key": "lex",
        "id": "vif8NQcjVf0",
        "date": "2026-03-23",
        "label": "Lex Fridman Podcast #494",
        "venue": "friendly long-form interview",
        "venue_weight": 0.8,
        "host": "Lex Fridman",
    },
    {
        "key": "dwarkesh",
        "id": "Hrbq66XqtCo",
        "date": "2026-04-15",
        "label": "Dwarkesh Patel interview",
        "venue": "challenging long-form interview",
        "venue_weight": 0.9,
        "host": "Dwarkesh Patel",
    },
    {
        "key": "senate",
        "id": "WB6H2CXILKw",
        "date": "2026-12-03",
        "label": "U.S. Senate hearing testimony",
        "venue": "sworn congressional testimony",
        "venue_weight": 1.0,
        "host": None,
    },
]

BY_KEY = {v["key"]: v for v in VIDEOS}
BY_ID = {v["id"]: v for v in VIDEOS}


def resolve(key_or_id: str) -> dict:
    v = BY_KEY.get(key_or_id) or BY_ID.get(key_or_id)
    if not v:
        raise SystemExit(f"unknown video {key_or_id!r}; known: {[x['key'] for x in VIDEOS]}")
    return v


def vdir(key_or_id: str) -> pathlib.Path:
    v = resolve(key_or_id)
    d = VIDEOS_DIR / f"{v['date']}_{v['key']}_{v['id']}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load(key_or_id: str, name: str):
    return json.loads((vdir(key_or_id) / name).read_text())


def save(key_or_id: str, name: str, obj, indent=None):
    p = vdir(key_or_id) / name
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=indent))
    return p


def fmt_ts(seconds: float) -> str:
    s = int(seconds)
    return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def yt_url(key_or_id: str, seconds: float) -> str:
    return f"https://www.youtube.com/watch?v={resolve(key_or_id)['id']}&t={int(seconds)}s"


# The speech recogniser mishears the surname "Huang" (pronounced "hwong").
NAME_FIXES = [
    (re.compile(r"\b(Mr|Ms|Mrs|Miss)\.? (?:Wong|Hwang|Wang|Hong|Wall)\b"), r"\1. Huang"),
    (re.compile(r"\bAlice Wong\b"), "Alice Huang"),
    (re.compile(r"\bJensen (?:Wong|Hwang|Wang)\b"), "Jensen Huang"),
    (re.compile(r"\bMr\. Swamp, "), ""),
]


def fix_names(text: str) -> str:
    for rx, rep in NAME_FIXES:
        text = rx.sub(rep, text)
    return text
