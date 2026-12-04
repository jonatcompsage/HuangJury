#!/usr/bin/env python3
"""Step 08 — rhetoric metrics and interaction sentiment (computational, no LLM).

A. Rhetoric per appearance, computed on Jensen Huang's own words only:
     words, speaking rate (words / minute of his speech), hedges and absolutes per 1,000
     words, first-person singular vs plural ("I" : "we" — ownership vs institutional voice),
     non-recall phrases per 1,000 words.
   These are register signals. Deception research treats several of them (more hedging,
   fewer first-person pronouns, more non-recall) as weak correlates at best; they are
   reported as descriptions of how he talks in each room, never as lie detection.

B. Interaction metrics from the Q&A catalog:
     responsiveness distribution, direct-answer rate, mean tone / difficulty / quality,
     median latency (pause between the end of the question and the start of his answer,
     from word timestamps), all per appearance and per questioner.

C. Model-based sentiment as an independent cross-check on the LLM tone ratings:
     cardiffnlp/twitter-roberta-base-sentiment-latest  -> P(positive) - P(negative)
     j-hartmann/emotion-english-distilroberta-base     -> anger + disgust probability
   scored on the verbatim question and answer quotes.

E. Interaction grades (rule-based, from the per-exchange ratings; no model involved):
     question insight  = 0.65 x quality + 0.35 x difficulty (both 1-5)          -> letter
     answer score      = direct 1.0, partial 0.6, deflected 0.2, "don't recall" 0.2,
                         declined 0; exchanges where he was cut off or given no chance to
                         answer are not held against him
     his answers       = answer scores averaged with hard questions weighted more -> letter
     interaction       = what the exchange produced: sqrt(insight/5 x answer) averaged over
                         every turn, with speeches and cut-offs counting as zero   -> letter
   Stored per exchange (insight, q_grade, a_score, x_score), per questioner and per appearance.

D. The same sentiment model scores every statement's verbatim quote; step 09 turns those
   into open / high / low / close "candles" per topic per appearance.

Outputs: data/analysis/metrics.json, data/analysis/qa_scored.json, data/analysis/statement_sentiment.json
Usage:   .venv/bin/python pipeline/08_metrics_sentiment.py
"""
import json
import re
import statistics
from collections import Counter, defaultdict

from transformers import pipeline as hf_pipeline

from common import ANALYSIS, VIDEOS, load, vdir

HEDGES = [
    "i think", "i believe", "i guess", "i suppose", "i assume", "i would say", "i'd say", "probably", "maybe", "perhaps", "possibly",
    "sort of", "kind of", "to my knowledge", "as far as i know", "to the best of my", "my understanding", "my recollection",
    "it seems", "might", "could be", "i'm not sure", "i am not sure", "more or less", "in some ways", "generally",
]
ABSOLUTES = [
    "never", "always", "every single", "absolutely", "no evidence", "not once", "zero", "100%", "100 percent", "completely", "entirely",
    "without question", "no doubt", "definitely", "certainly", "nobody", "no one", "everyone", "everybody", "none of", "nothing", "impossible", "exactly",
]
NORECALL = [
    "i don't recall", "i do not recall", "don't remember", "do not remember", "i don't know", "i do not know", "not that i recall",
    "not that i know", "no recollection", "not aware", "wasn't aware", "was not aware", "can't recall", "cannot recall", "not to my knowledge",
    "have to check", "get back to you", "i'm not sure", "i am not sure", "i don't have", "not familiar",
]
I_WORDS = {"i", "i'm", "i've", "i'd", "i'll", "my", "me", "myself", "mine"}
WE_WORDS = {"we", "we're", "we've", "we'd", "we'll", "our", "us", "ours", "ourselves"}


ANSWER_SCORE = {"direct": 1.0, "partial": 0.6, "deflect": 0.2, "no_recall": 0.2, "refusal": 0.0}  # cut_off / none: no chance to answer


def five(x):
    """Letter for a 1-5 rubric score."""
    for lo, g in ((4.5, "A"), (4.2, "A−"), (3.7, "B+"), (3.4, "B"), (3.1, "B−"), (2.8, "C+"), (2.5, "C"), (2.2, "C−"), (1.8, "D")):
        if x >= lo:
            return g
    return "F"


def share(p):
    """Letter for a 0-1 share."""
    for lo, g in ((0.85, "A"), (0.78, "B+"), (0.70, "B"), (0.62, "B−"), (0.55, "C+"), (0.48, "C"), (0.40, "C−"), (0.30, "D")):
        if p >= lo:
            return g
    return "F"


def grade_exchange(x):
    ins = 0.65 * (x.get("q_quality") or 3) + 0.35 * (x.get("q_challenge") or 3)
    a = ANSWER_SCORE.get(x.get("a_responsiveness"))
    x["insight"] = round(ins, 2)
    x["q_grade"] = five(ins)
    x["a_score"] = a
    x["x_score"] = round(((ins / 5) * (a or 0)) ** 0.5, 3)


def grade_block(xs):
    """Three grades for a set of exchanges: the questions, his answers, the interaction."""
    if not xs:
        return {}
    ins = sum(x["insight"] for x in xs) / len(xs)
    ans = [x for x in xs if x["a_score"] is not None]
    w = sum((x.get("q_challenge") or 3) for x in ans)
    a = sum((x.get("q_challenge") or 3) * x["a_score"] for x in ans) / w if ans else None
    inter = sum(x["x_score"] for x in xs) / len(xs)
    r = Counter(x.get("a_responsiveness") or "none" for x in xs)
    return {
        "questions": five(ins), "questions_score": round(ins, 2),
        "answers": share(a) if a is not None else None, "answers_score": round(a, 3) if a is not None else None,
        "interaction": share(inter), "interaction_score": round(inter, 3),
        "turns": len(xs), "real_questions": sum(1 for x in xs if x.get("q_type") != "accusation"),
        "answerable": len(ans), "answered": r.get("direct", 0) + r.get("partial", 0), "direct": r.get("direct", 0),
        "no_recall": r.get("no_recall", 0), "deflected": r.get("deflect", 0), "declined": r.get("refusal", 0), "no_chance": len(xs) - len(ans),
    }


def count_phrases(text, phrases):
    return sum(len(re.findall(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])", text)) for p in phrases)


def rhetoric(key):
    tr = load(key, "transcript.json")
    mine = [u for u in tr["units"] if u["name"] == "Jensen Huang"]
    text = " ".join(u["text"] for u in mine).lower().replace("’", "'")
    toks = re.findall(r"[a-z0-9']+", text)
    n = max(len(toks), 1)
    secs = sum(u["e"] - u["s"] for u in mine)
    i_n, we_n = sum(t in I_WORDS for t in toks), sum(t in WE_WORDS for t in toks)
    return {
        "words": len(toks),
        "minutes": round(secs / 60, 1),
        "wpm": round(len(toks) / max(secs / 60, 0.1), 1),
        "hedges_per_1k": round(1000 * count_phrases(text, HEDGES) / n, 2),
        "absolutes_per_1k": round(1000 * count_phrases(text, ABSOLUTES) / n, 2),
        "norecall_per_1k": round(1000 * count_phrases(text, NORECALL) / n, 2),
        "i_per_1k": round(1000 * i_n / n, 1),
        "we_per_1k": round(1000 * we_n / n, 1),
        "i_we_ratio": round(i_n / max(we_n, 1), 2),
    }


def main():
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    sent = hf_pipeline("text-classification", model="cardiffnlp/twitter-roberta-base-sentiment-latest", top_k=None, truncation=True, max_length=256)
    emo = hf_pipeline("text-classification", model="j-hartmann/emotion-english-distilroberta-base", top_k=None, truncation=True, max_length=256)

    def sent_score(texts):
        out = []
        for res in sent(texts, batch_size=32):
            d = {r["label"].lower(): r["score"] for r in res}
            out.append(round(d.get("positive", 0) - d.get("negative", 0), 3))
        return out

    def anger_score(texts):
        out = []
        for res in emo(texts, batch_size=32):
            d = {r["label"].lower(): r["score"] for r in res}
            out.append(round(d.get("anger", 0) + d.get("disgust", 0), 3))
        return out

    metrics, scored = {}, []
    for v in VIDEOS:
        k = v["key"]
        if not (vdir(k) / "transcript.json").exists():
            continue
        m = rhetoric(k)
        qp = vdir(k) / "qa.json"
        qa = json.loads(qp.read_text()) if qp.exists() else []
        if qa:
            qs = sent_score([x.get("q_quote") or x["question"] for x in qa])
            qa_anger = anger_score([x.get("q_quote") or x["question"] for x in qa])
            as_ = sent_score([x.get("a_quote") or x.get("answer") or "no answer" for x in qa])
            for x, a, b, c in zip(qa, qs, qa_anger, as_):
                x["sent_q"], x["anger_q"], x["sent_a"] = a, b, (c if x.get("a_quote") else None)
                grade_exchange(x)
            m["grades"] = grade_block(qa)
            resp = Counter(x.get("a_responsiveness") or "none" for x in qa)
            answered = [x for x in qa if x.get("a_responsiveness") not in ("cut_off", "none", None)]
            m.update(
                n_qa=len(qa),
                responsiveness=dict(resp),
                direct_rate=round(resp.get("direct", 0) / max(len(answered), 1), 3),
                norecall_rate=round(resp.get("no_recall", 0) / max(len(answered), 1), 3),
                mean_tone=round(statistics.mean(x.get("q_tone_score") or 0 for x in qa), 2),
                mean_challenge=round(statistics.mean(x.get("q_challenge") or 0 for x in qa), 2),
                mean_quality=round(statistics.mean(x.get("q_quality") or 0 for x in qa), 2),
                mean_sent_q=round(statistics.mean(qs), 3),
                mean_sent_a=round(statistics.mean(x["sent_a"] for x in qa if x["sent_a"] is not None), 3) if any(x["sent_a"] is not None for x in qa) else None,
            )
            byq = defaultdict(list)
            for x in qa:
                byq[x["questioner"]].append(x)
            m["by_questioner"] = {}
            for name, xs in byq.items():
                lat = [x["latency"] for x in xs if x.get("latency") is not None and -1 < x["latency"] < 30]
                ans = [x for x in xs if x.get("a_responsiveness") not in ("cut_off", "none", None)]
                r = Counter(x.get("a_responsiveness") or "none" for x in xs)
                m["by_questioner"][name] = {
                    "n": len(xs),
                    "responsiveness": dict(r),
                    "direct_rate": round(r.get("direct", 0) / max(len(ans), 1), 3),
                    "tone": round(statistics.mean(x.get("q_tone_score") or 0 for x in xs), 2),
                    "challenge": round(statistics.mean(x.get("q_challenge") or 0 for x in xs), 2),
                    "quality": round(statistics.mean(x.get("q_quality") or 0 for x in xs), 2),
                    "sent": round(statistics.mean(x["sent_q"] for x in xs), 3),
                    "anger": round(statistics.mean(x["anger_q"] for x in xs), 3),
                    "latency": round(statistics.median(lat), 2) if lat else None,
                    "grades": grade_block(xs),
                }
            # by topic: where does "I don't recall" cluster?
            byt = defaultdict(Counter)
            for x in qa:
                byt[x.get("topic") or "other"][x.get("a_responsiveness") or "none"] += 1
            m["by_topic"] = {t: dict(c) for t, c in byt.items()}
            scored += qa
        metrics[k] = m
        print(k, {kk: vv for kk, vv in m.items() if kk not in ("by_questioner", "by_topic", "responsiveness")})
    # ---- D. tone of every statement (drives the per-topic candlesticks in the app)
    st_sent = {}
    for v in VIDEOS:
        sp = vdir(v["key"]) / "statements.json"
        if sp.exists():
            sts = json.loads(sp.read_text())
            for st, sc in zip(sts, sent_score([x["quote"] for x in sts])):
                st_sent[st["sid"]] = sc
    (ANALYSIS / "statement_sentiment.json").write_text(json.dumps(st_sent))
    (ANALYSIS / "metrics.json").write_text(json.dumps(metrics, indent=1))
    (ANALYSIS / "qa_scored.json").write_text(json.dumps(scored))


if __name__ == "__main__":
    main()
