#!/usr/bin/env python3
"""Step 12 — put a fixed list of claims to the Judge and save the rulings.

The Judge page in the app does not call the API. It shows rulings prepared here: each claim in
data/judge/claims.json is run through the full bench (three independent rulings: full, legal
syllogism, and the negation test; see app_server.py) and the result is saved as one file.

    data/judge/claims.json            the claims: id, theme, title (for the dropdown), claim
    app/data/judge/<id>.json          the ruling for one claim, exactly as the Judge returned it
    app/data/judge/index.json         the list the dropdown is built from

A claim that already has a saved ruling for the same wording is skipped, so adding or rewording
one claim costs three API calls, not thirty. Needs the Anthropic key (.ant-api or ANTHROPIC_API_KEY).

Usage:  .venv/bin/python pipeline/12_judge_claims.py [--force] [--only c03,c07] [--mode bench|single] [--list]
"""
import argparse
import datetime
import json
import sys
import time

from common import ROOT

SRC = ROOT / "data" / "judge" / "claims.json"
OUT = ROOT / "app" / "data" / "judge"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="run again even where a ruling is saved")
    ap.add_argument("--only", default="", help="comma-separated claim ids")
    ap.add_argument("--mode", default="bench", choices=["bench", "single"])
    ap.add_argument("--list", action="store_true", help="show the claims and what is saved; no API calls")
    args = ap.parse_args()
    claims = json.loads(SRC.read_text())
    only = {x for x in args.only.split(",") if x}
    OUT.mkdir(parents=True, exist_ok=True)

    def saved(c):
        f = OUT / f"{c['id']}.json"
        if not f.exists():
            return None
        r = json.loads(f.read_text())
        return r if r.get("claim") == c["claim"] and not r.get("error") and (r.get("panel") or {}).get("verdict") else None

    todo = [c for c in claims if (not only or c["id"] in only) and (args.force or not saved(c))]
    if args.list:
        for c in claims:
            r = saved(c)
            print(f"{c['id']}  {'saved: ' + r['panel']['verdict'] if r else 'not run'}  | {c['title']}")
        return
    if todo:
        sys.path.insert(0, str(ROOT))
        import app_server

        if not app_server.api_key():
            sys.exit("No Anthropic API key found (.ant-api or ANTHROPIC_API_KEY).")
        corpus = app_server.Corpus()
        for c in todo:
            t0 = time.time()
            try:
                r = app_server.judge(corpus, c["claim"], args.mode)
            except Exception as e:  # keep going: one failure should not lose the others
                print(f"{c['id']}  FAILED: {type(e).__name__}: {str(e)[:200]}", flush=True)
                continue
            r.update(id=c["id"], theme=c["theme"], title=c["title"], claim=c["claim"], ran=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
            (OUT / f"{c['id']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
            p = r.get("panel") or {}
            print(f"{c['id']}  {p.get('verdict')}  (bench: {', '.join(str(v) for v in (p.get('votes') or []))})  {time.time() - t0:.0f}s  | {c['title']}", flush=True)
    index = []
    for c in claims:
        r = saved(c)
        if r:
            p = r.get("panel") or {}
            index.append({"id": c["id"], "theme": c["theme"], "title": c["title"], "claim": c["claim"], "verdict": p.get("verdict"), "confidence": p.get("confidence"), "ran": r.get("ran"), "mode": r.get("mode")})
    (OUT / "index.json").write_text(json.dumps({"built": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "claims": index}, ensure_ascii=False, indent=1))
    print(f"{len(index)} of {len(claims)} rulings saved → {OUT.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    main()
