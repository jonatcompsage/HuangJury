#!/usr/bin/env python3
"""Step 11 — export everything as one labelled, documented dataset.

Reads what step 09 built for the app (app/data/data.json, app/data/transcripts/) together
with the review stores in data/analysis/ and the per-video folders, and writes flat tables
that open in a spreadsheet or pandas:

    app/data/dataset/
        README.md                 dataset card: what it is, how the labels were made, caveats
        data_dictionary.csv       every column of every table: type and meaning
        labels.csv                the codebook: every label value and its definition
        datapackage.json          the same schema, machine-readable (Frictionless Data)
        manifest.json             file list with row counts and sizes (the app reads this)
        <table>.csv               one file per table (see TABLES below)
        json/<table>.json         the same rows as JSON (the app's "this page" downloads use these)
        transcripts/<date>_<key>.txt   each video's transcript as a readable document: timecode, speaker, words
        huang-record-transcripts.zip   the five transcripts on their own
        huang_record.json         the app's complete nested data, unchanged
        profile.json  benchmark.json  method.json
        huang-record-dataset.zip  all of the above in one file

Audio is not included (it stays on YouTube; every row carries a link to the second).

Usage:  .venv/bin/python pipeline/11_export_dataset.py        (run after step 09)
"""
import csv
import glob
import json
import re
import shutil
import zipfile

from common import ANALYSIS, FULL_TRANSCRIPTS, ROOT, VIDEOS_DIR

APP_DATA = ROOT / "app" / "data"
OUT = APP_DATA / "dataset"
ZIP_NAME = "huang-record-dataset.zip"
TRANSCRIPTS_ZIP = "huang-record-transcripts.zip"

D = json.loads((APP_DATA / "data.json").read_text())
META = D["meta"]
ANCHOR = META["anchor"]
V = {v["key"]: v for v in D["videos"]}
T = {t["slug"]: t for t in D["topics"]}
THEME = {t["key"]: t["label"] for t in D["themes"]}
ST = {s["sid"]: s for s in D["statements"]}
QA = {x["qid"]: x for x in D["qa"]}
LEDGER = {l["key"]: l["label"] for l in META["ledger"]}
GRADE_WORD = {"A": "Corroborated", "B": "Consistent", "C": "In tension", "D": "Heavily contested", "F": "Contradicted"}
CONFLICT = {"contradiction", "reversal", "shift", "tension"}
SUPPORT = {"consistent", "refinement", "support"}


def ts(sec):
    if sec is None:
        return None
    sec = int(sec)
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def url(key, sec):
    return None if sec is None else f"https://www.youtube.com/watch?v={V[key]['id']}&t={int(sec)}s"


def group(rel):
    return "conflict" if rel in CONFLICT else "support" if rel in SUPPORT else "unrelated"


def vfolder(key):
    hits = glob.glob(str(VIDEOS_DIR / f"*_{key}_*"))
    return hits[0] if hits else None


# ------------------------------------------------------------------ the codebook
LABELS = {
    "statement.type": ("statements.type", {
        "position": "A stance on what should be done, or on what is right for a company, a market or a policy.",
        "factual_claim": "An assertion of fact about events, the company or the world.",
        "prediction": "A claim about what will happen.",
        "commitment": "A promise or undertaking about future conduct.",
        "value": "A moral or values claim.",
        "denial": "He denies an allegation or a premise put to him.",
        "admission": "He concedes something that cuts against him or NVIDIA.",
        "non_answer": "A substantive non-answer, such as “I don’t recall”.",
        "self_description": "A statement about himself: habits, motives, history.",
        "promotion": "Product or sales talk that carries a strategic, market-size, competitive or policy claim.",
    }),
    "statement.domain": ("statements.domain", {
        "policy": "Government policy and regulation.", "company": "NVIDIA as a business: strategy, customers, operations.",
        "moral": "Right and wrong, duty, values.", "personal": "His own life, habits and history.",
        "technology": "How the technology works and where it is going.", "economy": "Markets, jobs, growth.",
        "geopolitics": "Relations between countries, above all the U.S. and China.", "conduct": "His or NVIDIA’s conduct under scrutiny: compliance, disclosure, relationships.",
    }),
    "statement.certainty": ("statements.certainty", {
        "absolute": "Stated flatly, with no qualification.", "confident": "Stated firmly, with ordinary qualification.",
        "hedged": "Qualified: “I think”, “to my knowledge”, “probably”.", "uncertain": "He says he is not sure or does not know.",
    }),
    "statement.self_interest": ("statements.self_interest", {
        "aligned": "The position serves NVIDIA’s commercial interest or his own.", "neutral": "Unrelated to those interests.",
        "against": "The position cuts against NVIDIA’s interest or his own.",
    }),
    "statement.grade": ("statements.grade", {
        "A": "Corroborated: consistency score 86–100. Independently repeated elsewhere and not contradicted.",
        "B": "Consistent: 66–85. Nothing in the record contradicts it.",
        "C": "In tension: 48–65. Pulls against something else he said.",
        "D": "Heavily contested: 30–47. Several or serious conflicts with other statements.",
        "F": "Contradicted: below 30. Cannot stand alongside another statement of his.",
    }),
    "statement.sworn_ledger": ("statements.sworn_ledger", {**LEDGER}),
    "relation": ("statement_pairs.relation, statement_relations.relation, conflicts.kind", {
        "contradiction": "Both cannot be true, or cannot both be sincerely held, and timing does not explain it.",
        "reversal": "The later statement takes the opposite position to the earlier one.",
        "shift": "Not opposite, but materially different over time or between audiences.",
        "tension": "They pull against each other but can be reconciled on a charitable reading.",
        "refinement": "The later statement narrows or clarifies the earlier one consistently.",
        "consistent": "The same position restated, or mutually supporting.",
        "support": "An independent restatement that corroborates (used in scoring).",
        "unrelated": "Different subjects that only look similar. The pair is noise.",
    }),
    "severity": ("statement_pairs.severity, statement_relations.severity, conflicts.severity", {
        "3": "Material to a policy, legal or investment judgment and hard to reconcile.",
        "2": "Clear, but narrower or partly explicable.", "1": "Minor or mostly rhetorical.",
    }),
    "conflict.scope": ("conflicts.scope", {
        "hearing": "Both statements were made in the sworn hearing.", "within": "Both statements were made in the same earlier appearance.",
        "cross": "The statements come from different appearances.",
    }),
    "question.q_type": ("questions_answers.q_type", {
        "open": "Open question.", "yes_no": "Asks for yes or no.", "leading": "Suggests its own answer.", "accusation": "A charge put as a statement.",
        "hypothetical": "Asks about an imagined case.", "clarification": "Follows up to pin down an earlier answer.", "invitation": "An invitation to talk.",
    }),
    "question.q_tone": ("questions_answers.q_tone (q_tone_score is the same scale as a number)", {
        "hostile": "−2: accuses, belittles, interrupts to score points.", "adversarial": "−1: presses against him.", "skeptical": "−1: doubts him.",
        "neutral": "0: businesslike.", "friendly": "+1.", "admiring": "+2: deferential.",
    }),
    "question.q_challenge": ("questions_answers.q_challenge", {
        "1": "Softball, or an invitation to talk.", "3": "A real question with some pushback.",
        "5": "Specific, evidence-based, hard to answer without conceding something.",
    }),
    "question.q_quality": ("questions_answers.q_quality", {
        "1": "A speech with no real question, or uninformed.", "3": "A fair question.", "5": "Sharp, fair and well researched, whatever its tone.",
    }),
    "answer.a_responsiveness": ("questions_answers.a_responsiveness", {
        "direct": "Answers the question asked. Scores 1.0.", "partial": "Answers part of it, or a narrower version. Scores 0.6.",
        "deflect": "Reframes, answers a different question, or runs the clock. Scores 0.2.",
        "no_recall": "Does not recall, does not know, or defers to staff. Scores 0.2.", "refusal": "Declines to answer. Scores 0.",
        "cut_off": "Interrupted before he could answer. Not scored.", "none": "No opportunity to respond. Not scored.",
    }),
    "answer.a_tone": ("questions_answers.a_tone (a_tone_score: −2 combative to +2 effusive)", {
        k: "" for k in ("calm", "contrite", "defensive", "combative", "evasive", "enthusiastic", "humorous", "emotional")
    }),
    "letter_grade": ("questions_answers.question_grade, questioners.*_grade, appearances.*_grade", {
        "A … F": "Question insight (0.65 × quality + 0.35 × difficulty, 1–5): 4.5 A, 4.2 A−, 3.7 B+, 3.4 B, 3.1 B−, 2.8 C+, 2.5 C, 2.2 C−, 1.8 D. Answers and interactions (0–1): 0.85 A, 0.78 B+, 0.70 B, 0.62 B−, 0.55 C+, 0.48 C, 0.40 C−, 0.30 D.",
    }),
    "question_pair.verdict": ("question_pairs.verdict, question_groups.verdict", {
        "consistent": "The same substantive answer both times.", "evolved": "The answer changed in emphasis, candour or detail.",
        "inconsistent": "The answers conflict.", "different_question": "Not really the same question. Noise.",
    }),
    "topic.drift": ("topics.drift", {"": "How his position on the topic moved across the five appearances, in a word or two (free text written by the reviewer)."}),
}


# ------------------------------------------------------------------ tables
def exchange_of():
    """The question each statement answers: the exchange whose answer contains it, else the latest question in the 150 s before it."""
    out = {}
    for key in V:
        qa = sorted((x for x in D["qa"] if x["video"] == key), key=lambda x: x["q_start"])
        for s in (s for s in D["statements"] if s["video"] == key):
            x = next((q for q in qa if q.get("a_start") is not None and q["a_start"] - 2 <= s["start"] <= q["a_end"] + 2), None)
            if not x:
                x = next((q for q in reversed(qa) if q["q_start"] <= s["start"] and s["start"] - q["q_start"] < 150), None)
            if x:
                out[s["sid"]] = x
    return out


EX = exchange_of()
AFFIL = {(v["key"], q["name"]): q for v in D["videos"] for q in (v.get("interactions") or {}).get("questioners", [])}


def t_appearances():
    rows = []
    for v in D["videos"]:
        m, s, g = v.get("metrics") or {}, v.get("summary") or {}, (v.get("metrics") or {}).get("grades") or {}
        rv, al = v.get("review") or {}, v.get("align") or {}
        rows.append({
            "key": v["key"], "label": v["label"], "title": v.get("title"), "channel": v.get("channel"), "host": v.get("host"), "date": v["date"], "venue": v["venue"],
            "sworn": v["key"] == ANCHOR, "youtube_id": v["id"], "youtube_url": f"https://www.youtube.com/watch?v={v['id']}", "duration_seconds": v.get("duration"),
            "recency_weight": v.get("recency_weight"), "venue_weight": v.get("venue_weight"), "weight": v.get("weight"),
            "n_statements": v.get("n_statements"), "n_questions": v.get("n_qa"), **{f"statements_grade_{k}": (v.get("grades") or {}).get(k, 0) for k in "ABCDF"},
            "one_line": s.get("one_line"), "abstract": s.get("abstract"), "setting": s.get("setting"), "marketing_pct": s.get("marketing_pct"),
            "reference_for": "; ".join(s.get("reference_for") or []) if isinstance(s.get("reference_for"), list) else s.get("reference_for"),
            "huang_words": m.get("words"), "huang_words_per_minute": m.get("wpm"), "hedges_per_1k_words": m.get("hedges_per_1k"), "absolutes_per_1k_words": m.get("absolutes_per_1k"),
            "norecall_per_1k_words": m.get("norecall_per_1k"), "i_we_ratio": m.get("i_we_ratio"), "direct_answer_rate": m.get("direct_rate"), "norecall_answer_rate": m.get("norecall_rate"),
            "mean_question_tone": m.get("mean_tone"), "mean_question_difficulty": m.get("mean_challenge"), "mean_question_quality": m.get("mean_quality"),
            "questions_grade": g.get("questions"), "questions_score": g.get("questions_score"), "answers_grade": g.get("answers"), "answers_score": g.get("answers_score"),
            "interaction_grade": g.get("interaction"), "interaction_score": g.get("interaction_score"), "questions_answered": g.get("answered"), "questions_answerable": g.get("answerable"),
            "speaker_units": rv.get("units"), "speaker_labels_changed_by_review": rv.get("overrides"), "speaker_units_split_by_review": rv.get("units_split"),
            "statements_extracted": al.get("extracted"), "statements_verified": al.get("verified"),
        })
    cols = [
        ("key", "string", "Short id of the appearance; joins to every other table's `video` column."), ("label", "string", "Display name."), ("title", "string", "Title of the video on YouTube."),
        ("channel", "string", "Publishing channel."), ("host", "string", "Interviewer or chair."), ("date", "date", "Date of the appearance."), ("venue", "string", "Kind of venue."),
        ("sworn", "boolean", "True for the Senate hearing, the only appearance under oath and the anchor of the analysis."), ("youtube_id", "string", "YouTube video id."), ("youtube_url", "string", "Link to the video."),
        ("duration_seconds", "number", "Length of the recording."), ("recency_weight", "number", f"0.5 ^ (days before the hearing / {META['half_life_days']})."), ("venue_weight", "number", "Weight for how considered the setting is (sworn testimony 1.0)."),
        ("weight", "number", "recency_weight × venue_weight: how much a statement from this appearance counts when others are scored against it."),
        ("n_statements", "integer", "Statements catalogued from this appearance."), ("n_questions", "integer", "Question-and-answer exchanges catalogued."),
        *[(f"statements_grade_{k}", "integer", f"Statements graded {k} ({GRADE_WORD[k]}).") for k in "ABCDF"],
        ("one_line", "string", "One-sentence summary."), ("abstract", "string", "Paragraph summary."), ("setting", "string", "Background to the appearance."), ("marketing_pct", "number", "Reviewer's estimate of the share of the talk that is product marketing."),
        ("reference_for", "string", "What this appearance is a good source for."), ("huang_words", "integer", "Words spoken by Huang."), ("huang_words_per_minute", "number", "His speaking rate."),
        ("hedges_per_1k_words", "number", "Hedging phrases per 1,000 of his words."), ("absolutes_per_1k_words", "number", "Absolute words (never, always, every…) per 1,000."), ("norecall_per_1k_words", "number", "“Don't recall / don't know” phrases per 1,000."),
        ("i_we_ratio", "number", "“I” divided by “we”."), ("direct_answer_rate", "number", "Share of exchanges answered directly."), ("norecall_answer_rate", "number", "Share of exchanges answered “don't recall / don't know”."),
        ("mean_question_tone", "number", "Mean q_tone_score (−2 hostile … +2 admiring)."), ("mean_question_difficulty", "number", "Mean q_challenge (1–5)."), ("mean_question_quality", "number", "Mean q_quality (1–5)."),
        ("questions_grade", "string", "Letter grade for the questions he was asked (see labels.csv: letter_grade)."), ("questions_score", "number", "Mean question insight, 1–5."),
        ("answers_grade", "string", "Letter grade for how he answered."), ("answers_score", "number", "Difficulty-weighted mean answer score, 0–1."),
        ("interaction_grade", "string", "Letter grade for what the exchanges produced."), ("interaction_score", "number", "Mean exchange score, 0–1."),
        ("questions_answered", "integer", "Exchanges answered directly or partially."), ("questions_answerable", "integer", "Exchanges where he had a chance to answer."),
        ("speaker_units", "integer", "Sentence-level units the recording was cut into for speaker labelling."), ("speaker_labels_changed_by_review", "integer", "Units whose speaker label was changed by the line-by-line review."),
        ("speaker_units_split_by_review", "integer", "Units the review split because two people spoke in them."), ("statements_extracted", "integer", "Statements proposed by the extraction pass."),
        ("statements_verified", "integer", "Statements whose quote was found verbatim in the transcript and kept."),
    ]
    return rows, cols, "key"


def t_statements():
    rows = []
    for s in D["statements"]:
        v, x, rel = V[s["video"]], EX.get(s["sid"]), s.get("rel") or []
        th = (T.get(s["topic"]) or {}).get("theme")
        rows.append({
            "sid": s["sid"], "video": s["video"], "date": v["date"], "venue": v["venue"], "sworn": s["video"] == ANCHOR, "speaker": "Jensen Huang",
            "start_seconds": s["start"], "end_seconds": s["end"], "timecode": ts(s["start"]), "youtube_url": url(s["video"], s["start"]), "pid": s.get("pid"),
            "quote": s["quote"], "claim": s["claim"], "context": s.get("context"), "domain": s.get("domain"), "topic": s.get("topic"), "topic_label": (T.get(s["topic"]) or {}).get("label"),
            "theme": th, "theme_label": THEME.get(th), "type": s.get("type"), "importance": s.get("importance"), "certainty": s.get("certainty"), "self_interest": s.get("self_interest"), "checkable": s.get("checkable"),
            "consistency_score": s.get("score"), "grade": s.get("grade"), "grade_label": GRADE_WORD.get(s.get("grade")), "grade_reason": s.get("why"),
            "n_supporting": sum(1 for r in rel if r["kind"] in SUPPORT), "n_conflicting": sum(1 for r in rel if r["kind"] in CONFLICT),
            "sworn_ledger": s.get("ledger"), "sworn_ledger_label": LEDGER.get(s.get("ledger")), "appearance_weight": v.get("weight"),
            "answers_qid": x["qid"] if x else None, "questioner": x["questioner"] if x else None, "thread_id": s.get("thread"),
            "sentiment": s.get("sent"), "voice_match": s.get("vm"), "quote_match_pct": s.get("match"), "map_x": s.get("x"), "map_y": s.get("y"),
        })
    cols = [
        ("sid", "string", "Statement id (appearance key + running number)."), ("video", "string", "Appearance it was made in; joins to appearances.key."), ("date", "date", "Date of the appearance."), ("venue", "string", "Kind of venue."),
        ("sworn", "boolean", "True if made under oath in the Senate hearing."), ("speaker", "string", "Always Jensen Huang: only his own statements are catalogued."),
        ("start_seconds", "number", "Where the quoted words begin in the recording."), ("end_seconds", "number", "Where they end."), ("timecode", "string", "start_seconds as h:mm:ss."), ("youtube_url", "string", "Link that opens the video at that second."),
        ("pid", "string", "Transcript paragraph the quote is in; joins to transcript_paragraphs.pid."), ("quote", "string", "His words, verbatim from the transcript (machine-checked)."),
        ("claim", "string", "The statement restated as one self-contained sentence."), ("context", "string", "What prompted it."), ("domain", "string", "Broad area (see labels.csv)."),
        ("topic", "string", "Topic slug; joins to topics.slug."), ("topic_label", "string", "Topic name."), ("theme", "string", "One of eight broad themes."), ("theme_label", "string", "Theme name."),
        ("type", "string", "Kind of statement (see labels.csv)."), ("importance", "integer", "1–5. 5 = a defining position or sworn claim with legal, policy or investment consequences; 3 = substantive; 1 = colour."),
        ("certainty", "string", "How firmly he said it (see labels.csv)."), ("self_interest", "string", "Whether the position serves his or NVIDIA's interest (see labels.csv)."), ("checkable", "boolean", "True if an outsider could verify it against records."),
        ("consistency_score", "integer", "0–100: how well the statement holds up against everything else he said. Starts at 72, rises with independent support, falls with conflicts; other statements count by their appearance weight. It measures consistency, not truth."),
        ("grade", "string", "Letter for consistency_score (see labels.csv)."), ("grade_label", "string", "The grade in words."), ("grade_reason", "string", "One line on why it got that score."),
        ("n_supporting", "integer", "Related statements that support it."), ("n_conflicting", "integer", "Related statements in conflict with it (contradiction, reversal, shift or tension)."),
        ("sworn_ledger", "string", "Sworn statements only: how it stands against the rest of the record (see labels.csv)."), ("sworn_ledger_label", "string", "The ledger category in words."),
        ("appearance_weight", "number", "Weight of the appearance it comes from."), ("answers_qid", "string", "The exchange it was said in; joins to questions_answers.qid. Empty for prepared remarks and keynotes."),
        ("questioner", "string", "Who asked the question it answers."), ("thread_id", "string", "Recurring line of thought it belongs to; joins to threads.tid."),
        ("sentiment", "number", "−1 negative … +1 positive, from a sentiment model run on the quote."), ("voice_match", "number", "0–1: how closely the audio of the quote matches Huang's voiceprint."),
        ("quote_match_pct", "number", "How exactly the quote matched the transcript (100 = character for character)."), ("map_x", "number", "Position on the topic map (t-SNE of the claim's embedding)."), ("map_y", "number", "Position on the topic map."),
    ]
    return rows, cols, "sid"


def stmt_side(prefix, sid):
    if isinstance(sid, dict):  # a passage quoted straight from the transcript that is not a catalogued statement
        s, sid = sid, None
    else:
        s = ST.get(sid) or {}
    return {f"{prefix}_sid": sid, f"{prefix}_video": s.get("video"), f"{prefix}_date": V[s["video"]]["date"] if s else None, f"{prefix}_claim": s.get("claim"), f"{prefix}_quote": s.get("quote"),
            f"{prefix}_youtube_url": url(s["video"], s["start"]) if s else None}


SIDE_COLS = lambda p, who: [(f"{p}_sid", "string", f"{who} statement; joins to statements.sid. Empty where a conflict quotes a passage that is not a catalogued statement."), (f"{p}_video", "string", "Its appearance."), (f"{p}_date", "date", "Its date."),
                             (f"{p}_claim", "string", "Its claim."), (f"{p}_quote", "string", "Its verbatim quote."), (f"{p}_youtube_url", "string", "Link to the second.")]


def t_statement_pairs():
    store = [dict(p, origin="similarity queue") for p in json.loads((ANALYSIS / "verdicts.json").read_text())["statements"]]
    for f in sorted(glob.glob(str(ANALYSIS / "leads*.json"))):
        store += [dict(p, origin="close-reading lead") for p in json.loads(open(f).read())]
    machine = {frozenset((p["a"], p["b"])): p for p in json.loads((ANALYSIS / "pairs.json").read_text())}
    rows = []
    for i, p in enumerate((p for p in store if p["a"] in ST and p["b"] in ST), 1):
        a, b, mp = ST[p["a"]], ST[p["b"]], machine.get(frozenset((p["a"], p["b"]))) or {}
        rows.append({
            "pair_id": f"p{i:04d}", **stmt_side("a", p["a"]), **stmt_side("b", p["b"]), "same_appearance": a["video"] == b["video"], "involves_sworn": ANCHOR in (a["video"], b["video"]),
            "relation": p["relation"], "relation_group": group(p["relation"]), "severity": p.get("severity"), "note": p.get("note"), "origin": p["origin"],
            "similarity": mp.get("sim"), "nli_contradiction": mp.get("contra"), "nli_entailment": mp.get("entail"),
        })
    cols = [("pair_id", "string", "Id of the reviewed pair."), *SIDE_COLS("a", "First"), *SIDE_COLS("b", "Second"),
            ("same_appearance", "boolean", "True if both statements come from the same appearance."), ("involves_sworn", "boolean", "True if at least one was made under oath."),
            ("relation", "string", "The reviewer's label for how the two statements relate (see labels.csv)."), ("relation_group", "string", "support, conflict or unrelated."),
            ("severity", "integer", "1–3, conflicts only (see labels.csv)."), ("note", "string", "The reviewer's reasoning: what each statement asserts and where they diverge."),
            ("origin", "string", "How the pair came to be reviewed: proposed by embedding similarity, or found by close reading."),
            ("similarity", "number", "Cosine similarity of the two claims' embeddings (BGE base)."), ("nli_contradiction", "number", "Contradiction probability from a cross-encoder NLI model (max of both directions). Noisy: do not use it as a label."),
            ("nli_entailment", "number", "Entailment probability from the same model.")]
    return rows, cols, "pair_id"


def t_statement_relations():
    rows = []
    for s in D["statements"]:
        for r in s.get("rel") or []:
            o = ST.get(r["sid"])
            if o:
                rows.append({"sid": s["sid"], "video": s["video"], "related_sid": r["sid"], "related_video": o["video"], "relation": r["kind"], "relation_group": group(r["kind"]),
                             "severity": r.get("sev"), "related_weight": r.get("w"), "note": r.get("note"), "claim": s["claim"], "related_claim": o["claim"]})
    cols = [("sid", "string", "The statement being scored; joins to statements.sid."), ("video", "string", "Its appearance."), ("related_sid", "string", "The other statement."), ("related_video", "string", "The other statement's appearance."),
            ("relation", "string", "How the other statement relates to this one (see labels.csv)."), ("relation_group", "string", "support or conflict."), ("severity", "integer", "1–3, conflicts only."),
            ("related_weight", "number", "How much the other statement counts toward this one's score (its appearance weight)."), ("note", "string", "Reviewer's reasoning."), ("claim", "string", "This statement's claim."), ("related_claim", "string", "The other statement's claim.")]
    return rows, cols, None


def t_conflicts():
    rows = [{"id": c["id"], "kind": c["kind"], "severity": c.get("sev"), "scope": c.get("scope"), "topic": c.get("topic"), "topic_label": (T.get(c.get("topic")) or {}).get("label"),
             **stmt_side("a", c["a"]), **stmt_side("b", c["b"]), "note": c.get("note"), "source": c.get("source")} for c in D["conflicts"]]
    cols = [("id", "string", "Conflict id."), ("kind", "string", "contradiction, reversal, shift or tension (see labels.csv: relation)."), ("severity", "integer", "1–3 (see labels.csv)."), ("scope", "string", "Where the two statements were made (see labels.csv)."),
            ("topic", "string", "Topic slug."), ("topic_label", "string", "Topic name."), *SIDE_COLS("a", "First"), *SIDE_COLS("b", "Second"), ("note", "string", "What each statement asserts and why they conflict."),
            ("source", "string", "Whether the conflict came from the semantic comparison or from close reading of one transcript.")]
    return rows, cols, "id"


def t_machine_pairs():
    rows = [{"a_sid": p["a"], "b_sid": p["b"], "similarity": p.get("sim"), "nli_contradiction": p.get("contra"), "nli_entailment": p.get("entail"), "across_appearances": p.get("cross_video"),
             "involves_sworn": p.get("anchor"), "proposed": p.get("proposed")} for p in json.loads((ANALYSIS / "pairs.json").read_text()) if p["a"] in ST and p["b"] in ST]
    cols = [("a_sid", "string", "First statement."), ("b_sid", "string", "Second statement."), ("similarity", "number", "Cosine similarity of the claims' embeddings."),
            ("nli_contradiction", "number", "Cross-encoder NLI contradiction probability (max of both directions)."), ("nli_entailment", "number", "NLI entailment probability."),
            ("across_appearances", "boolean", "True if the statements come from different appearances."), ("involves_sworn", "boolean", "True if one is sworn."),
            ("proposed", "string", "What the machine signals suggested before review. Unreviewed: a signal, not a label.")]
    return rows, cols, None


def t_questions_answers():
    rows = []
    for x in D["qa"]:
        v, q = V[x["video"]], AFFIL.get((x["video"], x["questioner"])) or {}
        rows.append({
            "qid": x["qid"], "video": x["video"], "date": v["date"], "venue": v["venue"], "sworn": x["video"] == ANCHOR, "questioner": x["questioner"], "questioner_affiliation": q.get("affiliation"), "questioner_role": q.get("role"),
            "question": x["question"], "question_quote": x.get("q_quote"), "q_start_seconds": x.get("q_start"), "q_end_seconds": x.get("q_end"), "q_timecode": ts(x.get("q_start")), "q_youtube_url": url(x["video"], x.get("q_start")), "q_pid": x.get("q_pid"),
            "answer": x.get("answer"), "answer_quote": x.get("a_quote"), "a_start_seconds": x.get("a_start"), "a_end_seconds": x.get("a_end"), "a_youtube_url": url(x["video"], x.get("a_start")), "a_pid": x.get("a_pid"),
            "topic": x.get("topic"), "topic_label": (T.get(x.get("topic")) or {}).get("label"), "q_type": x.get("q_type"), "q_tone": x.get("q_tone"), "q_tone_score": x.get("q_tone_score"),
            "q_challenge": x.get("q_challenge"), "q_quality": x.get("q_quality"), "question_insight": x.get("insight"), "question_grade": x.get("q_grade"),
            "a_responsiveness": x.get("a_responsiveness"), "answer_score": x.get("a_score"), "exchange_score": x.get("x_score"), "a_tone": x.get("a_tone"), "a_tone_score": x.get("a_tone_score"),
            "answer_latency_seconds": x.get("latency"), "question_sentiment": x.get("sent_q"), "question_anger": x.get("anger_q"), "answer_sentiment": x.get("sent_a"), "answer_voice_match": x.get("a_vm"), "notable": x.get("notable"),
        })
    cols = [
        ("qid", "string", "Exchange id."), ("video", "string", "Appearance; joins to appearances.key."), ("date", "date", "Date."), ("venue", "string", "Kind of venue."), ("sworn", "boolean", "True if in the Senate hearing."),
        ("questioner", "string", "Who asked."), ("questioner_affiliation", "string", "Party and state, or outlet."), ("questioner_role", "string", "Their role."),
        ("question", "string", "The question, summarised."), ("question_quote", "string", "The questioner's words, verbatim."), ("q_start_seconds", "number", "Where the question starts."), ("q_end_seconds", "number", "Where it ends."),
        ("q_timecode", "string", "q_start_seconds as h:mm:ss."), ("q_youtube_url", "string", "Link to the question."), ("q_pid", "string", "Transcript paragraph of the question."),
        ("answer", "string", "His answer, summarised."), ("answer_quote", "string", "His words, verbatim."), ("a_start_seconds", "number", "Where the answer starts."), ("a_end_seconds", "number", "Where it ends."),
        ("a_youtube_url", "string", "Link to the answer."), ("a_pid", "string", "Transcript paragraph of the answer."), ("topic", "string", "Topic slug."), ("topic_label", "string", "Topic name."),
        ("q_type", "string", "Form of the question (see labels.csv)."), ("q_tone", "string", "Tone of the question (see labels.csv)."), ("q_tone_score", "integer", "−2 hostile … +2 admiring."),
        ("q_challenge", "integer", "Difficulty, 1–5 (see labels.csv)."), ("q_quality", "integer", "Quality, 1–5 (see labels.csv)."), ("question_insight", "number", "0.65 × q_quality + 0.35 × q_challenge."),
        ("question_grade", "string", "Letter for question_insight."), ("a_responsiveness", "string", "Whether and how he answered (see labels.csv)."), ("answer_score", "number", "1.0 direct, 0.6 partial, 0.2 deflected or don't recall, 0 declined; empty if he had no chance to answer."),
        ("exchange_score", "number", "sqrt(question_insight / 5 × answer_score): what the exchange produced. 0 when he had no chance to answer."), ("a_tone", "string", "Tone of his answer."), ("a_tone_score", "integer", "−2 combative … +2 effusive."),
        ("answer_latency_seconds", "number", "Pause between the end of the question and the start of his answer."), ("question_sentiment", "number", "Sentiment model score of the question, −1 … +1."),
        ("question_anger", "number", "Emotion model's anger probability for the question."), ("answer_sentiment", "number", "Sentiment model score of the answer."), ("answer_voice_match", "number", "How closely the answer's audio matches Huang's voiceprint."),
        ("notable", "string", "Why the exchange matters, where the reviewer noted it."),
    ]
    return rows, cols, "qid"


def t_question_pairs():
    machine = {frozenset((p["a"], p["b"])): p for p in json.loads((ANALYSIS / "qa_pairs.json").read_text())}
    rows = []
    for p in json.loads((ANALYSIS / "verdicts.json").read_text()).get("qa", []):
        a, b = QA.get(p["a"]), QA.get(p["b"])
        if a and b:
            mp = machine.get(frozenset((p["a"], p["b"]))) or {}
            rows.append({"a_qid": p["a"], "b_qid": p["b"], "a_video": a["video"], "b_video": b["video"], "shared_question": p.get("label"), "verdict": p.get("verdict"), "note": p.get("note"),
                         "a_questioner": a["questioner"], "a_question": a["question"], "a_answer": a.get("answer"), "b_questioner": b["questioner"], "b_question": b["question"], "b_answer": b.get("answer"),
                         "question_similarity": mp.get("q_sim")})
    cols = [("a_qid", "string", "First exchange; joins to questions_answers.qid."), ("b_qid", "string", "Second exchange."), ("a_video", "string", "Its appearance."), ("b_video", "string", "Its appearance."),
            ("shared_question", "string", "The question both exchanges ask, in plain words."), ("verdict", "string", "Whether his two answers agree (see labels.csv)."), ("note", "string", "Reviewer's comparison of the two answers."),
            ("a_questioner", "string", "Who asked the first."), ("a_question", "string", "First question."), ("a_answer", "string", "His first answer."), ("b_questioner", "string", "Who asked the second."),
            ("b_question", "string", "Second question."), ("b_answer", "string", "His second answer."), ("question_similarity", "number", "Cosine similarity of the two questions' embeddings.")]
    return rows, cols, None


def t_question_groups():
    rows = [{"id": g["id"], "shared_question": g["label"], "verdict": g.get("verdict"), "across_appearances": g.get("cross"), "n_exchanges": len(g.get("members") or []),
             "qids": "; ".join(g.get("members") or []), "note": g.get("note")} for g in D.get("qa_groups") or []]
    cols = [("id", "string", "Group id."), ("shared_question", "string", "A question he was asked more than once."), ("verdict", "string", "Whether his answers agree (see labels.csv)."),
            ("across_appearances", "boolean", "True if the question came up in more than one appearance."), ("n_exchanges", "integer", "Exchanges in the group."), ("qids", "string", "Their ids, separated by “; ”."), ("note", "string", "How the answers compare.")]
    return rows, cols, "id"


def t_questioners():
    rows = []
    for v in D["videos"]:
        by = (v.get("metrics") or {}).get("by_questioner") or {}
        for q in (v.get("interactions") or {}).get("questioners", []):
            m = by.get(q["name"]) or {}
            g = m.get("grades") or {}
            rows.append({"video": v["key"], "name": q["name"], "role": q.get("role"), "affiliation": q.get("affiliation"), "n_exchanges": m.get("n") or q.get("n_exchanges"), "overall_tone": q.get("overall_tone"),
                         "tone_score": q.get("tone_score"), "difficulty": q.get("challenge"), "quality": q.get("quality"), "questions_grade": g.get("questions"), "questions_score": g.get("questions_score"),
                         "answers_grade": g.get("answers"), "answers_score": g.get("answers_score"), "interaction_grade": g.get("interaction"), "interaction_score": g.get("interaction_score"),
                         "turns": g.get("turns"), "real_questions": g.get("real_questions"), "answerable": g.get("answerable"), "answered": g.get("answered"), "answered_directly": g.get("direct"),
                         "dont_recall": g.get("no_recall"), "deflected": g.get("deflected"), "declined": g.get("declined"), "no_chance_to_answer": g.get("no_chance"),
                         "style": q.get("style"), "focus": q.get("focus"), "what_they_got": q.get("what_they_got"), "huang_demeanor": q.get("huang_demeanor"), "best_question": q.get("best_question") if isinstance(q.get("best_question"), str) else json.dumps(q.get("best_question"), ensure_ascii=False) if q.get("best_question") else None})
    cols = [("video", "string", "Appearance."), ("name", "string", "The questioner."), ("role", "string", "Their role."), ("affiliation", "string", "Party and state, or outlet."), ("n_exchanges", "integer", "Exchanges with Huang."),
            ("overall_tone", "string", "Tone across their questions."), ("tone_score", "number", "−2 hostile … +2 admiring."), ("difficulty", "number", "How hard their questions were, 1–5."), ("quality", "number", "How good their questions were, 1–5."),
            ("questions_grade", "string", "Letter grade for the insight of their questions."), ("questions_score", "number", "Mean question insight, 1–5."), ("answers_grade", "string", "Letter grade for how he answered them."),
            ("answers_score", "number", "Difficulty-weighted mean answer score, 0–1."), ("interaction_grade", "string", "Letter grade for what the interaction produced."), ("interaction_score", "number", "Mean exchange score, 0–1."),
            ("turns", "integer", "Their turns."), ("real_questions", "integer", "Turns that were questions, not accusations put as statements."), ("answerable", "integer", "Turns he had a chance to answer."), ("answered", "integer", "Answered directly or partially."),
            ("answered_directly", "integer", "Answered directly."), ("dont_recall", "integer", "“Don't recall / don't know”."), ("deflected", "integer", "Deflected."), ("declined", "integer", "Declined."),
            ("no_chance_to_answer", "integer", "Turns where he was cut off or asked nothing."), ("style", "string", "How they questioned."), ("focus", "string", "What they asked about."), ("what_they_got", "string", "What their questioning produced."),
            ("huang_demeanor", "string", "How he behaved with them."), ("best_question", "string", "Their best question.")]
    return rows, cols, None


def t_topics():
    rows = [{"slug": t["slug"], "label": t["label"], "theme": t.get("theme"), "theme_label": THEME.get(t.get("theme")), "n_statements": t.get("n"), **{f"n_{k}": (t.get("by_video") or {}).get(k, 0) for k in V},
             "headline": t.get("headline"), "drift": t.get("drift"), "current_position": t.get("current")} for t in D["topics"]]
    cols = [("slug", "string", "Topic id."), ("label", "string", "Topic name."), ("theme", "string", "Broad theme."), ("theme_label", "string", "Theme name."), ("n_statements", "integer", "Statements on the topic."),
            *[(f"n_{k}", "integer", f"Statements on the topic in the {V[k]['label']} appearance.") for k in V], ("headline", "string", "His position in a sentence."),
            ("drift", "string", "How the position moved across appearances, in a word or two."), ("current_position", "string", "Where he stands now, weighting the sworn testimony most.")]
    return rows, cols, "slug"


def t_topic_positions():
    rows = []
    for t in D["topics"]:
        stance = {x["video"]: x for x in t.get("timeline") or []}
        candle = {x["video"]: x for x in t.get("candles") or []}
        for k in V:
            if k in stance or k in candle:
                s, c = stance.get(k) or {}, candle.get(k) or {}
                cert = c.get("certainty") or {}
                rows.append({"topic": t["slug"], "topic_label": t["label"], "video": k, "date": V[k]["date"], "stance": s.get("stance"), "n_statements": c.get("n"),
                             "sentiment_open": c.get("open"), "sentiment_close": c.get("close"), "sentiment_high": c.get("high"), "sentiment_low": c.get("low"), "sentiment_mean": c.get("mean"),
                             **{f"n_{x}": cert.get(x) for x in ("absolute", "confident", "hedged", "uncertain")}, "sids": "; ".join(c.get("sids") or s.get("sids") or [])})
    cols = [("topic", "string", "Topic slug; joins to topics.slug."), ("topic_label", "string", "Topic name."), ("video", "string", "Appearance."), ("date", "date", "Date."), ("stance", "string", "What he said on the topic in that appearance."),
            ("n_statements", "integer", "Statements on the topic in that appearance."), ("sentiment_open", "number", "Sentiment of his first statement on the topic there (−1 … +1)."), ("sentiment_close", "number", "Sentiment of his last."),
            ("sentiment_high", "number", "Most positive."), ("sentiment_low", "number", "Most negative."), ("sentiment_mean", "number", "Mean."),
            *[(f"n_{x}", "integer", f"Statements made with {x} certainty.") for x in ("absolute", "confident", "hedged", "uncertain")], ("sids", "string", "The statements, separated by “; ”.")]
    return rows, cols, None


def t_threads():
    rows = [{"tid": t["tid"], "title": t.get("title"), "topic": t.get("topic"), "topic_label": (T.get(t.get("topic")) or {}).get("label"), "consistent": t.get("consistent"), "includes_sworn": t.get("anchor"),
             "n_statements": len(t.get("members") or []), "videos": "; ".join(t.get("videos") or []), "sids": "; ".join(t.get("members") or [])} for t in D.get("threads") or []]
    cols = [("tid", "string", "Thread id."), ("title", "string", "The recurring line of thought."), ("topic", "string", "Topic slug."), ("topic_label", "string", "Topic name."),
            ("consistent", "boolean", "True if no statement in the thread conflicts with another."), ("includes_sworn", "boolean", "True if he also said it under oath."), ("n_statements", "integer", "Statements in the thread."),
            ("videos", "string", "Appearances it shows up in."), ("sids", "string", "The statements, separated by “; ”.")]
    return rows, cols, "tid"


def t_transcript():
    rows = []
    for k in (k for k in V if k in FULL_TRANSCRIPTS):
        folder = vfolder(k)
        full = json.loads(open(folder + "/transcript.json").read()) if folder and glob.glob(folder + "/transcript.json") else {}
        vm = {p["pid"]: p.get("voice_match") for p in full.get("paragraphs", [])}
        for p in json.loads((APP_DATA / "transcripts" / f"{k}.json").read_text())["paragraphs"]:
            rows.append({"pid": p["pid"], "video": k, "start_seconds": p["s"], "end_seconds": p["e"], "timecode": ts(p["s"]), "speaker": p["name"], "is_huang": p["name"] == "Jensen Huang",
                         "voice_match": vm.get(p["pid"]), "text": p["text"], "youtube_url": url(k, p["s"])})
    cols = [("pid", "string", "Paragraph id."), ("video", "string", "Appearance."), ("start_seconds", "number", "Where the paragraph starts."), ("end_seconds", "number", "Where it ends."), ("timecode", "string", "start_seconds as h:mm:ss."),
            ("speaker", "string", "Who is speaking: voiceprint clustering, then a line-by-line review of the language that has the final say."), ("is_huang", "boolean", "True if the speaker is Jensen Huang."),
            ("voice_match", "number", "0–1: how closely the audio matches Huang's voiceprint."), ("text", "string", "Automatic transcription (Whisper large-v3-turbo). Expect misheard names and rough punctuation."), ("youtube_url", "string", "Link to the second.")]
    return rows, cols, "pid"


def t_speakers():
    rows = [{"video": v["key"], "speaker": s["name"], "seconds": s.get("seconds"), "share_of_speech": s.get("share"), "units": s.get("units")} for v in D["videos"] for s in v.get("speakers") or []]
    cols = [("video", "string", "Appearance."), ("speaker", "string", "Speaker."), ("seconds", "number", "Time they spoke."), ("share_of_speech", "number", "Their share of all speech in the recording."), ("units", "integer", "Sentence-level units attributed to them.")]
    return rows, cols, None


def t_profile():
    P, rows = D.get("profile") or {}, []
    names = {"verdicts": "The questions people ask", "character": "Character", "policy_beliefs": "Policy beliefs", "philosophies": "Philosophies", "drives": "What drives him", "patterns": "Patterns of speech", "pressure": "Under pressure"}
    j = lambda x: "; ".join(map(str, x)) if isinstance(x, list) else x
    for sec, title in names.items():
        for i, it in enumerate(P.get(sec) or [], 1):
            rows.append({"id": f"{sec}-{i:02d}", "section": sec, "section_title": title, "heading": it.get("q") or it.get("trait") or it.get("area") or it.get("title"),
                         "finding": it.get("a") or it.get("assessment") or it.get("belief") or it.get("text"), "rating": it.get("rating") or it.get("held"), "basis": it.get("basis") or it.get("consistency"),
                         "points_for": j(it.get("for")), "points_against": j(it.get("against")), "self_interest": it.get("interest"), "in_his_words_sid": it.get("in_his_words"), "evidence_ids": j(it.get("evidence"))})
    cols = [("id", "string", "Finding id."), ("section", "string", "Part of the profile."), ("section_title", "string", "Its name."), ("heading", "string", "The question, trait, policy area or title."),
            ("finding", "string", "What the record shows."), ("rating", "string", "The reviewer's rating, where one was given."), ("basis", "string", "What the finding rests on."), ("points_for", "string", "Evidence for."),
            ("points_against", "string", "Evidence against."), ("self_interest", "string", "Policy beliefs: whether the belief serves NVIDIA's interest."), ("in_his_words_sid", "string", "A statement that puts it in his own words."),
            ("evidence_ids", "string", "Statement and exchange ids the finding cites, separated by “; ”.")]
    return rows, cols, "id"


def t_words():
    rows = []
    for k in (k for k in V if k in FULL_TRANSCRIPTS):
        folder = vfolder(k)
        if not folder or not glob.glob(folder + "/words.json"):
            continue
        for i, w in enumerate(json.loads(open(folder + "/words.json").read())["words"]):
            rows.append({"video": k, "n": i, "start_seconds": w["s"], "end_seconds": w["e"], "word": w["w"].strip(), "confidence": w.get("p")})
    cols = [("video", "string", "Appearance."), ("n", "integer", "Position of the word in the recording."), ("start_seconds", "number", "Where the word starts."), ("end_seconds", "number", "Where it ends."),
            ("word", "string", "The word as transcribed."), ("confidence", "number", "The transcription model's probability for the word.")]
    return rows, cols, None


TABLES = [
    ("appearances", "The five appearances", "One row per recording: date, venue, weights, counts, summaries and the grades for its questions and answers.", t_appearances),
    ("statements", "Every statement", "Every major statement Huang made, with its verbatim quote, the second it starts, and every label: kind, topic, certainty, consistency score and grade, and for sworn statements how it stands against the rest of the record.", t_statements),
    ("statement_pairs", "Reviewed statement pairs", "Pairs of statements that were read side by side and labelled contradiction, reversal, shift, tension, refinement, consistent or unrelated, with the reviewer's reasoning and the machine scores for the same pair.", t_statement_pairs),
    ("statement_relations", "Relations used in scoring", "For each statement, every other statement that supports it or conflicts with it. This is what the consistency score is computed from.", t_statement_relations),
    ("conflicts", "Conflicts", "The contradictions, reversals, shifts and tensions shown in the app, with both statements and the explanation.", t_conflicts),
    ("questions_answers", "Every question and answer", "Every exchange: who asked, the question and answer with verbatim quotes and timecodes, tone, difficulty, quality, how Huang answered, and the grades.", t_questions_answers),
    ("question_pairs", "Reviewed question pairs", "Pairs of exchanges that ask the same thing, labelled for whether Huang's answers agree.", t_question_pairs),
    ("question_groups", "Repeated questions", "Questions Huang was asked more than once, with the verdict on whether the answers agree.", t_question_groups),
    ("questioners", "Questioners", "One row per questioner per appearance: tone, difficulty, quality, and the three interaction grades.", t_questioners),
    ("topics", "Topics", "The topic vocabulary, with Huang's position on each and how it moved.", t_topics),
    ("topic_positions", "Positions over time", "For each topic in each appearance: what Huang said, how many statements, and the range of sentiment.", t_topic_positions),
    ("threads", "Recurring threads", "Lines of thought Huang repeats across appearances.", t_threads),
    ("profile_findings", "Character, beliefs and philosophies", "The findings of the profile, each with the statements it cites.", t_profile),
    ("transcript_paragraphs", "Hearing transcript with speakers", "Every paragraph of the sworn Senate hearing with its speaker and timecode. Full transcripts of the other four recordings are not published; their statements carry verbatim quotes and links to the second.", t_transcript),
    ("speakers", "Speaking time", "How long each person spoke in each recording.", t_speakers),
    ("machine_pairs", "Machine-compared pairs", "Every pair of statements the similarity and NLI models scored, before any review.", t_machine_pairs),
    ("word_timings", "Word-level timings", "Every transcribed word of the sworn Senate hearing with start and end time.", t_words),
]


def cell(x):
    if x is None:
        return ""
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, (list, dict)):
        return json.dumps(x, ensure_ascii=False)
    return x


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "json").mkdir(parents=True)
    built, files, dictionary, resources = META["built"], [], [], []

    for name, title, desc, fn in TABLES:
        rows, cols, key = fn()
        names = [c[0] for c in cols]
        extra = {k for r in rows for k in r} - set(names)
        assert not extra, (name, extra)
        with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(names)
            w.writerows([cell(r.get(c)) for c in names] for r in rows)
        heavy = name == "word_timings"   # too large to be worth a second copy
        if not heavy:
            (OUT / "json" / f"{name}.json").write_text(json.dumps([{c: r.get(c) for c in names} for r in rows], ensure_ascii=False))
        files.append({"path": f"{name}.csv", "table": name, "title": title, "description": desc, "rows": len(rows), "columns": len(names), "key": key, "json": None if heavy else f"json/{name}.json",
                      "bytes": (OUT / f"{name}.csv").stat().st_size})
        dictionary += [{"file": f"{name}.csv", "column": c, "type": t, "description": d} for c, t, d in cols]
        resources.append({"name": name, "path": f"{name}.csv", "format": "csv", "mediatype": "text/csv", "encoding": "utf-8", "title": title, "description": desc,
                          "schema": {"fields": [{"name": c, "type": t, "description": d} for c, t, d in cols], **({"primaryKey": key} if key else {})}})
        print(f"{name:<24}{len(rows):>7} rows  {len(names):>3} columns")

    # codebook: every label value, its definition and how often it occurs
    counts = {}
    for r in json.loads((OUT / "json" / "statements.json").read_text()):
        for f, col in (("statement.type", "type"), ("statement.domain", "domain"), ("statement.certainty", "certainty"), ("statement.self_interest", "self_interest"), ("statement.grade", "grade"), ("statement.sworn_ledger", "sworn_ledger")):
            counts[(f, str(r[col]))] = counts.get((f, str(r[col])), 0) + 1
    for r in json.loads((OUT / "json" / "questions_answers.json").read_text()):
        for f, col in (("question.q_type", "q_type"), ("question.q_tone", "q_tone"), ("question.q_challenge", "q_challenge"), ("question.q_quality", "q_quality"), ("answer.a_responsiveness", "a_responsiveness"), ("answer.a_tone", "a_tone")):
            counts[(f, str(r[col]))] = counts.get((f, str(r[col])), 0) + 1
    for r in json.loads((OUT / "json" / "statement_pairs.json").read_text()):
        counts[("relation", r["relation"])] = counts.get(("relation", r["relation"]), 0) + 1
    labels = [{"field": f, "used_in": used, "value": v, "definition": d, "rows_with_this_value": counts.get((f, v), "")} for f, (used, vals) in LABELS.items() for v, d in vals.items()]
    for path, rows in (("labels.csv", labels), ("data_dictionary.csv", dictionary)):
        with open(OUT / path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    (OUT / "json" / "labels.json").write_text(json.dumps(labels, ensure_ascii=False))
    (OUT / "json" / "data_dictionary.json").write_text(json.dumps(dictionary, ensure_ascii=False))

    # the transcripts as documents a person can read: one text file per video
    (OUT / "transcripts").mkdir()
    transcript_files = []
    for k, v in ((k, v) for k, v in V.items() if k in FULL_TRANSCRIPTS):
        paras = json.loads((APP_DATA / "transcripts" / f"{k}.json").read_text())["paragraphs"]
        name = f"transcripts/{v['date']}_{k}.txt"
        head = [v["label"], v.get("title") or "", f"{v.get('channel') or ''} · {v['date']} · {v['venue']}" + (" · under oath" if k == ANCHOR else ""), f"https://www.youtube.com/watch?v={v['id']}", "",
                "Transcribed automatically (Whisper large-v3-turbo): expect misheard names and rough punctuation.",
                "Speakers were labelled by voiceprint and then checked line by line. Each paragraph starts with its timecode.", "", "=" * 72, ""]
        body = [f"[{ts(p['s'])}] {p['name']}\n{p['text']}\n" for p in paras]
        (OUT / name).write_text("\n".join(head + body), encoding="utf-8")
        transcript_files.append((name, v, len(paras)))
    with zipfile.ZipFile(OUT / TRANSCRIPTS_ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, _, _ in transcript_files:
            z.write(OUT / name, f"huang-record-transcripts/{name.split('/')[1]}")
        z.write(OUT / "transcript_paragraphs.csv", "huang-record-transcripts/transcript_paragraphs.csv")
        z.write(OUT / "speakers.csv", "huang-record-transcripts/speakers.csv")

    # the Judge's saved rulings (pipeline/12_judge_claims.py), if any have been prepared
    judge_dir, judge_files = APP_DATA / "judge", []
    if (judge_dir / "index.json").exists():
        (OUT / "judge").mkdir()
        for c in json.loads((judge_dir / "index.json").read_text())["claims"]:
            shutil.copy(judge_dir / f"{c['id']}.json", OUT / "judge" / f"{c['id']}.json")
            judge_files.append((f"judge/{c['id']}.json", c))
        shutil.copy(judge_dir / "index.json", OUT / "judge" / "index.json")

    # nested originals
    shutil.copy(APP_DATA / "data.json", OUT / "huang_record.json")
    (OUT / "profile.json").write_text(json.dumps(D.get("profile") or {}, ensure_ascii=False, indent=1))
    (OUT / "benchmark.json").write_text(json.dumps(META.get("benchmark") or {}, ensure_ascii=False, indent=1))
    (OUT / "method.json").write_text(json.dumps({"built": built, "anchor": ANCHOR, "half_life_days": META["half_life_days"], "appearance_weights": {k: v.get("weight") for k, v in V.items()},
                                                 "consistency_score": "72 + 26 × (1 − e^(−support / 0.9)) − 55 × (1 − e^(−conflict)); support and conflict are sums of the related statements' appearance weights (conflicts also scaled by severity). Grades: A ≥ 86, B ≥ 66, C ≥ 48, D ≥ 30, F below 30.",
                                                 "counts": META.get("counts"), "method": META.get("method")}, ensure_ascii=False, indent=1))
    extras = [("labels.csv", "Codebook", f"Every label value and what it means ({len(labels)} values)."), ("data_dictionary.csv", "Data dictionary", f"Every column of every table: type and meaning ({len(dictionary)} columns)."),
              ("huang_record.json", "Everything, nested", "The app's complete data in one JSON file, for developers."), ("profile.json", "Profile", "The character evaluation, policy beliefs and philosophies, nested."),
              ("benchmark.json", "Benchmark", "How the retrieval and NLI models score against the reviewers' labels."), ("method.json", "Method", "The pipeline steps, weights and scoring formula.")]

    c = META.get("counts") or {}
    by_table = {f["table"]: f for f in files}
    readme = f"""# HuangJury dataset — Jensen Under Oath

Built {built}. Everything catalogued from five public appearances by NVIDIA CEO Jensen Huang,
anchored on his sworn testimony to the U.S. Senate Banking Committee on {V[ANCHOR]['date']}.

- {by_table['statements']['rows']} statements, each with a verbatim quote, the second it starts and a link to it
- {by_table['questions_answers']['rows']} question-and-answer exchanges
- {by_table['statement_pairs']['rows']} pairs of statements read side by side and labelled, and {by_table['question_pairs']['rows']} pairs of repeated questions
- the full transcript of the sworn hearing: {by_table['transcript_paragraphs']['rows']} paragraphs with speaker labels, and {by_table['word_timings']['rows']:,} word timings

## Files

| File | Rows | What it is |
|---|---:|---|
""" + "\n".join(f"| `{f['path']}` | {f['rows']:,} | {f['description']} |" for f in files) + "\n" + "\n".join(f"| `{p}` | | {d} |" for p, _, d in extras) + f"""
| `transcripts/` | | Each video's transcript as a readable text file: timecode, speaker, words. |
| `judge/` | | The Judge's saved rulings on the prepared claims, one JSON file per claim. |
| `datapackage.json` | | The schema of every table in Frictionless Data format. |
| `json/` | | The same tables as JSON arrays (all except word timings). |

CSV files are UTF-8 with a header row. Empty cells mean "not applicable" or "not recorded".
Lists inside a cell are separated by "; ". Tables join on `sid` (statements), `qid`
(exchanges), `video` / `key` (appearances), `topic` / `slug` (topics) and `pid` (transcript
paragraphs).

## How the labels were made

1. **Transcripts**: Whisper large-v3-turbo, with word timings. Expect misheard names.
2. **Speakers**: voiceprint clustering proposed who spoke; a line-by-line review of the
   language then had the final say on every recording.
3. **Statements and exchanges**: extracted by language-model reviewers following written
   rubrics (`pipeline/prompts/` in the project). Every quote was then machine-checked
   against the transcript, and anything that did not match was thrown away.
4. **Relations between statements**: an embedding model proposed which statements are about
   the same thing; a reviewer read each proposed pair in context and labelled it. The NLI
   model's scores are included, but they are a weak signal and were never used as labels.
5. **Scores and grades**: computed by fixed rules from those labels (`method.json`,
   `labels.csv`).

## What to keep in mind

- **The grades measure consistency, not truth.** A statement graded A is one he has repeated
  and never contradicted. It may still be false. A statement graded F cannot stand alongside
  something else he said. This dataset cannot say which of the two is wrong.
- **The labels are judgments.** They were made by language-model reviewers under written
  rubrics and have not been independently checked by human annotators. The `note` columns
  give the reasoning so that each label can be checked against the quotes.
- **{by_table['statements']['rows'] and sum(1 for s in D['statements'] if s.get('ledger') == 'no_prior')} of the {sum(1 for s in D['statements'] if s['video'] == ANCHOR)} sworn statements** cover
  ground he had not discussed in the earlier appearances, so there is nothing earlier to
  test them against.
- **Five appearances are a sample**, not everything he has said.

## Sources and rights

The recordings are public videos on YouTube; `appearances.csv` lists each one, and every row
links to the second it refers to. The words belong to the speakers and the recordings to
their publishers. Audio is not included. The full transcript is published for the sworn Senate
hearing only; for the three podcasts and the keynote only the quoted statements are included. The labels, scores and notes are this project's
analysis. Check the publishers' terms before republishing transcripts in full.
"""
    (OUT / "README.md").write_text(readme)
    extras.insert(0, ("README.md", "Read me first", "What the dataset is, how the labels were made and what to keep in mind."))
    (OUT / "datapackage.json").write_text(json.dumps({"name": "huang-record", "title": "HuangJury dataset: Jensen Under Oath", "version": built, "created": built,
                                                      "description": "Statements, question-and-answer exchanges, labelled statement pairs and speaker-labelled transcripts from five public appearances by Jensen Huang, anchored on his sworn Senate testimony.",
                                                      "resources": resources}, ensure_ascii=False, indent=1))
    extras.append(("datapackage.json", "Schema", "The schema of every table, machine-readable."))
    as_table = {"labels.csv": ("labels", len(labels)), "data_dictionary.csv": ("data_dictionary", len(dictionary))}
    for name, v, n in transcript_files:
        files.append({"path": name, "table": None, "group": "transcripts", "title": f"Transcript: {v['label']}", "description": f"{v['label']}, {v['date']}: the full transcript with speakers and timecodes, as readable text.", "rows": n, "key": None, "json": None, "bytes": (OUT / name).stat().st_size})
    for name, c in judge_files:
        files.append({"path": name, "table": None, "group": "judge", "title": f"Judge ruling: {c['title']}", "description": f"The Judge's saved ruling ({c['verdict'].replace('_', ' ')}) on the claim: {c['claim']}", "rows": None, "key": None, "json": None, "bytes": (OUT / name).stat().st_size})
    for p, title, desc in extras:
        tab, n = as_table.get(p, (None, None))
        files.append({"path": p, "table": tab, "title": title, "description": desc, "rows": n, "key": None, "json": f"json/{tab}.json" if tab else None, "bytes": (OUT / p).stat().st_size})

    with zipfile.ZipFile(OUT / ZIP_NAME, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(OUT.rglob("*")):
            if p.is_file() and p.name not in (ZIP_NAME, TRANSCRIPTS_ZIP):
                z.write(p, f"huang-record-dataset/{p.relative_to(OUT)}")
    manifest = {"built": built, "zip": {"path": ZIP_NAME, "bytes": (OUT / ZIP_NAME).stat().st_size}, "transcripts_zip": {"path": TRANSCRIPTS_ZIP, "bytes": (OUT / TRANSCRIPTS_ZIP).stat().st_size, "videos": len(transcript_files)}, "files": files,
                "counts": {"statements": by_table["statements"]["rows"], "exchanges": by_table["questions_answers"]["rows"], "pairs": by_table["statement_pairs"]["rows"], "tables": len(TABLES)}}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"\n{len(files)} files → {OUT.relative_to(ROOT)}   zip {manifest['zip']['bytes'] / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
