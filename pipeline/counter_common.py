"""Shared paths, registry and guards for the counter bank (outside videos about Huang and the hearing).

The counter bank is kept apart from the five-recording corpus on purpose. Nothing here adds to `common.VIDEOS`,
because steps 05-09 pool every video in that registry as if it were Huang's own words.

    data/counter/videos/<date>_<key>_<id>/     one folder per outside video (audio, transcript, points)
    data/counter/analysis/                     origins, review queues, links, score report
    app/data/counter.json                      the one overlay file the app loads

Everything a counter script writes goes through `cwrite` / `cjson`, which refuse any path outside those places,
so the production data (app/data/data.json, data/analysis, data/videos) cannot be touched by accident.
"""
import importlib
import json
import os
import pathlib
import re
import sys

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # every model is already cached; only step 20 uses the network

PIPE = pathlib.Path(__file__).resolve().parent
if str(PIPE) not in sys.path:
    sys.path.insert(0, str(PIPE))

import common  # noqa: E402
from common import ANALYSIS, ANCHOR, BY_KEY, DATA, MODELS, ROOT, VIDEOS, VIDEOS_DIR, fmt_ts  # noqa: E402,F401

CROOT = DATA / "counter"
CVID = CROOT / "videos"
CAN = CROOT / "analysis"
OVERLAY = ROOT / "app" / "data" / "counter.json"
LOGS = DATA / "logs"
HEARING_DATE = BY_KEY[ANCHOR]["date"]

mod = importlib.import_module  # the numbered scripts all have main guards: m05 = mod("05_speakers")

# key, YouTube id, date, channel, title, length in seconds, provisional format (the source card confirms it).
# Formats: news_report | news_broadcast | documentary | explainer | commentary
COUNTER = [
    {"key": "miller", "id": "3yIEoyP9pu4", "date": "2026-12-04", "channel": "Rod Miller", "title": "Trump, Nvidia, and the China Connection", "seconds": 1923, "format": "commentary"},
    {"key": "cnbc", "id": "Yx2lgDruVaI", "date": "2026-11-13", "channel": "CNBC", "title": "Nvidia In Crisis: The Rise Of Jensen Huang’s Empire At The Center Of The AI Boom", "seconds": 1177, "format": "documentary"},
    {"key": "defrancohearing", "id": "6SzPVpLXdIs", "date": "2026-12-03", "channel": "Philip DeFranco", "title": "The Jensen Huang Nvidia Hearing Was Crazy", "seconds": 1963, "format": "commentary"},
    {"key": "defrancomeltdown", "id": "vDxM1ElUFGQ", "date": "2026-11-12", "channel": "Philip DeFranco", "title": "The Jensen Huang Nvidia Meltdown is Worse Than You Think", "seconds": 1983, "format": "commentary"},
    {"key": "bloomberg", "id": "5DYD8a6sG-Q", "date": "2026-12-04", "channel": "Bloomberg Television", "title": "Nvidia’s Board To Probe Jensen Huang, Delays 10-Q Filing", "seconds": 3055, "format": "news_broadcast"},
    {"key": "nyt", "id": "Ub7dHQ8aCPM", "date": "2026-12-03", "channel": "New York Times Podcasts", "title": "The Woman at the Center of the Nvidia Spy Saga", "seconds": 1478, "format": "news_report"},
    {"key": "regan", "id": "SJrRLKUPPqE", "date": "2026-12-04", "channel": "Trish Regan", "title": "Marco Rubio Warned Trump TWICE About Alice Wong… Then It LEAKED…2028 Power Play?!", "seconds": 526, "format": "commentary"},
    {"key": "cashco", "id": "yiG8xkDF250", "date": "2026-11-09", "channel": "Cash and Companies", "title": "MegaSpeed and Nvidia Explained | The Black Market for Nvidia Chips", "seconds": 601, "format": "explainer"},
    {"key": "atlas", "id": "ZBoaTe9NNuY", "date": "2026-11-16", "channel": "Atlas Napkin", "title": "MEGASPEED: Nvidia's $4.8 Billion Customer Has 2 Employees", "seconds": 639, "format": "explainer"},
    {"key": "asianbossai", "id": "MIudp4xv7Io", "date": "2026-04-14", "channel": "Asian Boss", "title": "Why Chinese AI Is Suddenly So Good (ft. DeepSeek, SeeDance 2.0) | AB Explained", "seconds": 2558, "format": "explainer"},
    {"key": "asianbosshuawei", "id": "Jbq4wrZn-DI", "date": "2026-09-01", "channel": "Asian Boss", "title": "How Huawei Became China’s Nvidia | AB Explained", "seconds": 2925, "format": "explainer"},
    {"key": "impulse", "id": "pQLW_LcAjmg", "date": "2026-09-23", "channel": "global impulse", "title": "Jensen Huang Just Explained Why China Will WIN the AI Race!", "seconds": 1018, "format": "commentary"},
    {"key": "tomorrow", "id": "AxsgfTeylQg", "date": "2026-09-24", "channel": "Tomorrow Engineered", "title": "How Huawei Quietly Became China’s Nvidia", "seconds": 1407, "format": "explainer"},
    {"key": "voidzilla", "id": "_6UIbNGhGAU", "date": "2026-11-09", "channel": "voidzilla", "title": "nvidia ceo destroyed by chinese model", "seconds": 922, "format": "commentary"},
    {"key": "atlantic", "id": "LARDNhKdQ14", "date": "2026-12-04", "channel": "The Atlantic", "title": "The Humiliation of Jensen Huang", "seconds": 1728, "format": "commentary"},
]
CBY = {c["key"]: c for c in COUNTER}
FORMATS = {"news_report", "news_broadcast", "documentary", "explainer", "commentary"}


def check_registry():
    """Keys are plain, unique, and cannot be mistaken for a corpus recording or a Judge claim."""
    keys = [c["key"] for c in COUNTER]
    assert len(set(keys)) == len(keys) and len({c["id"] for c in COUNTER}) == len(COUNTER), "duplicate key or id"
    for c in COUNTER:
        assert re.fullmatch(r"[a-z0-9]+", c["key"]), c["key"]
        assert "senate" not in c["key"] and c["key"] not in BY_KEY and not re.fullmatch(r"c\d\d", c["key"]), c["key"]
        assert c["format"] in FORMATS, c["format"]
        assert re.fullmatch(r"\d{4}-\d\d-\d\d", c["date"]), c["date"]


def when(key):
    """before | same_day | after, relative to the hearing (dates only; the source card settles same-day cases)."""
    d = CBY[key]["date"]
    return "before" if d < HEARING_DATE else "after" if d > HEARING_DATE else "same_day"


def cdir(key):
    c = CBY[key]
    d = CVID / f"{c['date']}_{c['key']}_{c['id']}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _allowed(path):
    p = pathlib.Path(path).resolve()
    return p == OVERLAY.resolve() or CROOT.resolve() in p.parents


def cwrite(path, text):
    """The only way counter scripts write text files."""
    if not _allowed(path):
        raise PermissionError(f"counter scripts may not write {path}")
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(path).write_text(text)


def cjson(path, obj, indent=None):
    cwrite(path, json.dumps(obj, ensure_ascii=False, indent=indent))


def cnpy(path, arr):
    import numpy as np
    if not _allowed(path):
        raise PermissionError(f"counter scripts may not write {path}")
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    np.save(path, arr)


def jread(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except FileNotFoundError:
        return default


def keys_from_argv(argv):
    """`all` or nothing = every video; otherwise the keys given."""
    ks = [a for a in argv if not a.startswith("-")]
    if not ks or ks == ["all"]:
        return [c["key"] for c in COUNTER]
    for k in ks:
        assert k in CBY, f"unknown counter video {k}"
    return ks


# Whisper mishears "Huang" in a few fixed ways. The corpus-wide fix in common.fix_names is too broad for outside
# videos (it would turn any Mr. Wong into Mr. Huang), so only the unmistakable case is corrected here.
def fix_names_counter(text):
    return re.sub(r"\bJen(?:sen|son) (?:Wong|Hwang|Wang|Hong|Huang)\b", "Jensen Huang", text)


check_registry()
