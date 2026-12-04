#!/usr/bin/env python3
"""Step 07b — fold the reviewers' verdict files into one store keyed by statement / question ids.

Reviewers (pipeline/prompts/adjudicate.md) answer against the numbered queue that step 07
wrote. Queue numbers change every time step 07 runs, so their answers are translated to the
stable ids of the two statements (or two questions) and appended to data/analysis/verdicts.json.
Consumed files are moved to data/analysis/reviewed/. Run this after each review wave and
BEFORE re-running step 07.

Usage:  .venv/bin/python pipeline/07b_collect_verdicts.py
"""
import glob
import json
import pathlib

from common import ANALYSIS


def main():
    queue = json.loads((ANALYSIS / "adjudication_queue.json").read_text())
    sp = {q["n"]: (q["a"]["sid"], q["b"]["sid"]) for q in queue["statement_pairs"]}
    qp = {q["n"]: (q["a"]["qid"], q["b"]["qid"]) for q in queue["qa_pairs"]}
    vp = ANALYSIS / "verdicts.json"
    store = json.loads(vp.read_text()) if vp.exists() else {"statements": [], "qa": []}
    have_s = {frozenset((v["a"], v["b"])) for v in store["statements"]}
    have_q = {frozenset((v["a"], v["b"])) for v in store["qa"]}
    done_dir = ANALYSIS / "reviewed"
    done_dir.mkdir(exist_ok=True)
    added = [0, 0]
    for f in sorted(glob.glob(str(ANALYSIS / "adjudicated*.json"))):
        is_qa = pathlib.Path(f).name.startswith("adjudicated_qa")
        for r in json.loads(open(f).read()):
            pair = (qp if is_qa else sp).get(r.get("n"))
            if not pair or frozenset(pair) in (have_q if is_qa else have_s):
                continue
            rec = {"a": pair[0], "b": pair[1], **{k: v for k, v in r.items() if k != "n"}}
            (store["qa"] if is_qa else store["statements"]).append(rec)
            (have_q if is_qa else have_s).add(frozenset(pair))
            added[is_qa] += 1
        n = len(list(done_dir.glob("*.json")))
        pathlib.Path(f).rename(done_dir / f"{n:02d}_{pathlib.Path(f).name}")
    vp.write_text(json.dumps(store, indent=1))
    from collections import Counter

    print(f"added {added[0]} statement verdicts, {added[1]} question verdicts")
    print("statement verdicts:", dict(Counter(v.get("relation") for v in store["statements"])))
    print("question verdicts:", dict(Counter(v.get("verdict") for v in store["qa"])))


if __name__ == "__main__":
    main()
