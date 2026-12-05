#!/usr/bin/env python3
"""Final gate for the counter bank: production data untouched, nothing private committable, the overlay sound.

Usage:  .venv/bin/python pipeline/counter_validate.py --snapshot    record hashes of the production data (before work)
        .venv/bin/python pipeline/counter_validate.py               check everything against that snapshot
"""
import hashlib
import json
import re
import subprocess
import sys

import counter_scoring as cs
from counter_common import CAN, CBY, COUNTER, OVERLAY, ROOT, cdir, cjson, jread

SNAP = CAN / "production_snapshot.json"
PROD = ["app/data/data.json", "app/data/transcripts", "app/data/judge", "app/data/dataset", "data/analysis", "data/videos", "data/judge"]
TOK = re.compile(r"[a-z0-9]+(?:'[a-z]+)?")
BANNED = re.compile(r"\b(proved|proven|lied|liar|guilty)\b", re.I)


def tree_hash():
    out = {}
    for rel in PROD:
        p = ROOT / rel
        files = [p] if p.is_file() else sorted(f for f in p.rglob("*") if f.is_file() and f.suffix not in (".wav", ".m4a", ".webm"))
        h = hashlib.sha256()
        for f in files:
            h.update(str(f.relative_to(ROOT)).encode())
            h.update(hashlib.sha256(f.read_bytes()).digest())
        out[rel] = {"files": len(files), "sha256": h.hexdigest()}
    return out


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout


def main():
    if "--snapshot" in sys.argv:
        cjson(SNAP, tree_hash(), indent=1)
        print("snapshot written:", SNAP.relative_to(ROOT))
        return
    bad = []
    snap = jread(SNAP)
    now = tree_hash()
    for k, v in (snap or {}).items():
        if now.get(k) != v:
            bad.append(f"production data changed since the snapshot: {k}")
    if not snap:
        bad.append("no snapshot to compare against")
    tracked = git("ls-files", "data/counter", "app/data").split()
    for f in tracked:
        if re.search(r"audio\.|transcript\.whisper|words\.json|units\.|voice|replay\.json|extract\.|queue/|items/|tmp/|meta\.youtube", f):
            bad.append(f"private or third-party file is tracked: {f}")
    for f in tracked + git("ls-files", "pipeline", "docs").split():
        try:
            t = (ROOT / f).read_text()
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        if f != "pipeline/counter_validate.py" and re.search(r"/Users/[a-z]+/|sk-ant-[A-Za-z0-9]|AKIA[0-9A-Z]{16}|[a-z0-9-]+\.googlevideo\.com|[?&]ip=\d", t):
            bad.append(f"private string in {f}")
    pub = (ROOT / "publish_site.sh").read_text()
    if "refusing to publish" not in pub or "data/counter*.json" not in pub:
        bad.append("publish_site.sh has lost its branch guard or its overlay exclusion")
    o = jread(OVERLAY)
    if not o:
        bad.append("no overlay")
    else:
        d = cs.load_base()
        if o["meta"]["base"]["data_built"] != d["meta"]["built"] or o["meta"]["base"]["data_sha256"] != hashlib.sha256((ROOT / "app/data/data.json").read_bytes()).hexdigest():
            bad.append("the overlay was computed for a different data.json")
        sids, qids = {s["sid"] for s in d["statements"]}, {x["qid"] for x in d["qa"]}
        words = {}
        quoted = {}
        for pid, p in o["points"].items():
            if p["v"] not in CBY:
                bad.append(f"{pid}: unknown source {p['v']}")
                continue
            if "q" not in p:
                continue
            if p["v"] not in words:
                words[p["v"]] = jread(cdir(p["v"]) / "words.json")["words"]
            span = " ".join(t for w in words[p["v"]] if p["t"][0] - 1.5 <= w["s"] <= p["t"][1] + 1.5 for t in TOK.findall(w["w"].lower().replace("’", "'")))
            q = " ".join(TOK.findall(p["q"].rstrip("…").lower().replace("’", "'")))
            if q not in span:
                bad.append(f"{pid}: quote not found in the transcript at its time")
            n = len(p["q"].split())
            quoted[p["v"]] = quoted.get(p["v"], 0) + n
            if n > 31:
                bad.append(f"{pid}: quote of {n} words")
        for v, n in quoted.items():
            if n > min(600, 0.10 * len(words[v])) + 30:
                bad.append(f"{v}: {n} quoted words is over the budget")
        for sid, ls in o["links"]["st"].items():
            if sid not in sids or any(l["p"] not in o["points"] for l in ls):
                bad.append(f"bad statement link {sid}")
        for qid, ls in o["links"]["qa"].items():
            if qid not in qids or any(l["p"] not in o["points"] for l in ls):
                bad.append(f"bad question link {qid}")
        for sid, s in o["statements"].items():
            if sid not in sids or cs.letter(s["score"]) != s["grade"]:
                bad.append(f"bad statement entry {sid}")
        text = " ".join([v.get("line", "") for v in o["judge"].values()] + [f["line"] for f in o["digest"]["focus"]] + [s["why"] for s in o["statements"].values()])
        m = BANNED.search(text)
        if m:
            bad.append(f"generated text uses '{m.group(0)}'")
        print(f"overlay: {len(o['points'])} points, {sum(len(v) for v in o['links']['st'].values())} statement links, {len(o['statements'])} statements re-graded, {sum(quoted.values())} quoted words")
    print("production data unchanged since the snapshot:", not any("production data" in b for b in bad))
    for b in bad:
        print("FAIL", b)
    print("all checks passed" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
