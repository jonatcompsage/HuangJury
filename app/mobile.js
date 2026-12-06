/* HuangJury (Jensen Under Oath) — the hearing view.
   A graded report card; one sticky video with a compact card under it (who is speaking, a timeline bar and two
   dropdowns: the category the bar shows, and any number of its values, which also filter the cards); then
   Huang's statements as cards, in order, swiped sideways and following the video. Tapping a card opens that
   statement's own page (#mobile/<sid>) with everything the record holds about it. Reference clips open in a
   pop-up player so the hearing keeps its place. Uses the globals defined in app.js. */
"use strict";

S.m = { subOpen: false, t: null, lenses: ["senator"], pick: {}, touchedAt: 0, playKey: null, pst: null, open: new Set(), flipped: false, backY: null, backSid: null, lastY: 0, cur: null, nowCat: undefined, data: null };

const M_KIND = { admission: ["Admissions", "var(--s1)"], denial: ["Denials", "var(--s2)"], non_answer: ["“Don’t recall”", "var(--s4)"], factual_claim: ["Factual claims", "var(--s7)"], position: ["Positions", "var(--s3)"], commitment: ["Commitments", "var(--s5)"], other: ["Other", "var(--s8)"] };
const mAnswerKey = (x) => (!x.a_responsiveness || x.a_responsiveness === "cut_off" || x.a_responsiveness === "none" ? "none" : x.a_responsiveness);

function mData() {
  if (S.m.data) return S.m.data;
  const key = S.d.meta.anchor, v = S.V[key], dur = v.duration || 1;
  const sts = S.d.statements.filter((s) => s.video === key).sort(by("start"));
  const qa = S.d.qa.filter((x) => x.video === key).sort(by("q_start"));
  const rev = qa.slice().reverse();
  const exOf = {}, byQ = {};
  sts.forEach((s) => {
    const x = qa.find((q) => q.a_start != null && s.start >= q.a_start - 2 && s.start <= q.a_end + 2) || rev.find((q) => q.q_start <= s.start && s.start - q.q_start < 150);
    if (x) { exOf[s.sid] = x; (byQ[x.qid] = byQ[x.qid] || []).push(s); }
  });
  // a senator's line of questioning: consecutive turns by the same questioner
  const runs = [];
  qa.forEach((x) => { const e = x.a_end || x.q_end, r = runs[runs.length - 1]; if (r && r.name === x.questioner) r.e = Math.max(r.e, e); else runs.push({ name: x.questioner, s: x.q_start, e }); });
  const who = Object.fromEntries((v.interactions?.questioners || []).map((q) => [q.name, q]));
  const firstQ = qa.length ? qa[0].q_start : Infinity;
  const runAt = (t) => { let r = null; for (const g of runs) { if (g.s <= t) r = g; else break; } return r; };
  // every statement's place in every lens (see mLens)
  const attr = {};
  sts.forEach((s) => {
    const x = exOf[s.sid];
    attr[s.sid] = {
      senator: x ? x.questioner : s.start < firstQ ? "opening" : runAt(s.start)?.name || "opening",
      qgrade: x && x.q_grade ? x.q_grade[0] : null, answer: x ? mAnswerKey(x) : null,
      grade: s.grade, kind: M_KIND[s.type] ? s.type : "other", record: s.ledger, theme: S.T[s.topic]?.theme || "other",
      podcast: (s.rel || []).filter((r) => isConflict(r) && S.ST[r.sid] && S.ST[r.sid].video !== key).map((r) => S.ST[r.sid].video).sort((p, q) => (S.V[q].date > S.V[p].date ? 1 : -1))[0] || "none",
    };
    if (cwOn()) { attr[s.sid].outside = (S.cw.d.statements[s.sid] || {}).standing || "none"; attr[s.sid].disputed = mDisputeKey(attr[s.sid].outside); }
  });
  // when a card becomes "the current one": at its question, if it is the first statement of the answer, otherwise when Huang says it
  const cstart = {};
  sts.forEach((s) => { const x = exOf[s.sid]; cstart[s.sid] = x && byQ[x.qid][0] === s && x.q_start <= s.start && s.start - x.q_start < 150 ? x.q_start : s.start; });
  return (S.m.data = { key, v, dur, sts, qa, exOf, byQ, runs, who, attr, cstart, firstQ, lens: {} });
}

/* ---------------------------------------------------------------- report card */
const M_GP = { A: 4, "A−": 3.7, "B+": 3.3, B: 3, "B−": 2.7, "C+": 2.3, C: 2, "C−": 1.7, D: 1, F: 0 };
const mFromGP = (g) => (g >= 3.85 ? "A" : g >= 3.5 ? "A−" : g >= 3.15 ? "B+" : g >= 2.85 ? "B" : g >= 2.5 ? "B−" : g >= 2.15 ? "C+" : g >= 1.85 ? "C" : g >= 1.35 ? "C−" : g >= 0.5 ? "D" : "F");
const mFive = (x) => (x >= 4.5 ? "A" : x >= 4.2 ? "A−" : x >= 3.7 ? "B+" : x >= 3.4 ? "B" : x >= 3.1 ? "B−" : x >= 2.8 ? "C+" : x >= 2.5 ? "C" : x >= 2.2 ? "C−" : x >= 1.8 ? "D" : "F");
const mShare = (p) => (p >= 0.85 ? "A" : p >= 0.78 ? "B+" : p >= 0.7 ? "B" : p >= 0.62 ? "B−" : p >= 0.55 ? "C+" : p >= 0.48 ? "C" : p >= 0.4 ? "C−" : p >= 0.3 ? "D" : "F");
const mScore = (x) => (x >= 86 ? "A" : x >= 80 ? "A−" : x >= 75 ? "B+" : x >= 68 ? "B" : x >= 62 ? "B−" : x >= 56 ? "C+" : x >= 50 ? "C" : x >= 44 ? "C−" : x >= 30 ? "D" : "F");
const mTone = (g) => (/^A/.test(g) ? "A" : /^B/.test(g) ? "B" : /^C/.test(g) ? "C" : g);

function hearingGrades() {  // with counterweights on: the first three tiles read the recomputed aggregates, and a sixth tile is added
  const D = mData(), m = D.v.metrics || {}, VG = m.grades || {}, L = Object.fromEntries((S.d.meta.ledger || []).map((x) => [x.key, x.n]));
  const inHearing = S.d.conflicts.filter((c) => c.scope === "hearing");
  const nContra = inHearing.filter((c) => c.kind === "contradiction").length, nRev = inHearing.filter((c) => c.kind === "reversal").length;
  // sworn statements that a reviewer found in conflict with another answer given the same day
  const clash = D.sts.filter((s) => (s.rel || []).some((r) => isConflict(r) && S.ST[r.sid]?.video === D.key)).length;
  const cleanShare = 1 - clash / Math.max(D.sts.length, 1);
  const STEPS = ["A", "A−", "B+", "B", "B−", "C+", "C", "C−", "D", "F"];
  const within = STEPS[Math.min(STEPS.length - 1, STEPS.indexOf(mShare(cleanShare)) + (nContra + nRev > 0 ? 1 : 0))];
  const comparable = (L.matches_prior || 0) + (L.shifted_prior || 0) + (L.contradicts_prior || 0);
  const priorShare = comparable ? ((L.matches_prior || 0) + 0.5 * (L.shifted_prior || 0)) / comparable : 0;
  const tiles = [
    { label: "The senators’ questions", short: "Questions", long: "Senators’ questions", grade: VG.questions || mFive(m.mean_quality || 0), line: `Insight ${(VG.questions_score || 0).toFixed(1)} of 5. ${VG.real_questions ?? "–"} of ${VG.turns || D.qa.length} turns were real questions.`, href: "#interactions", rule: "Insight of each question is 65% quality and 35% difficulty on the 1–5 rubric, averaged: 4.5 and up is A, 4.2 A−, 3.7 B+, 3.4 B, 3.1 B−, 2.8 C+, 2.5 C." },
    { label: "How Huang answered", short: "Answers", long: "How Huang answered", grade: VG.answers || mShare(m.direct_rate || 0), line: `Answered ${VG.answered ?? "–"} of ${VG.answerable ?? "–"}, ${VG.direct ?? "–"} directly. ${VG.no_recall ?? 0} “don’t recall”, ${VG.deflected ?? 0} deflected.`, href: "#qa", set: { q_video: D.key, q_resp: "no_recall" }, rule: "A direct answer scores 1, a partial one 0.6, a deflection or “don’t recall” 0.2 and a refusal 0, averaged with hard questions weighted more: 85% and up is A, 78% B+, 70% B, 62% B−, 55% C+, 48% C, 40% C−. Turns where Huang was cut off or given no opening are left out. On the friendly podcasts Huang scored 83–86%." },
    { label: "What the interactions produced", short: "Interactions", long: "What the exchanges produced", grade: VG.interaction || "–", line: `${VG.no_chance ?? 0} of ${VG.turns ?? "–"} turns were speeches or cut-offs Huang could not answer.`, href: "#interactions", rule: "An insightful question that gets a real answer scores high. For every turn, the square root of (insight of the question ÷ 5 × the answer score), averaged, with speeches and cut-offs counting as zero; same letter scale as the answers." },
    { label: "Consistency within the hearing", short: "Consistency", long: "Consistency within the hearing", grade: within, line: `${clash} of ${D.sts.length} sworn statements conflict with another answer that day: ${nContra} contradiction${nContra === 1 ? "" : "s"}, ${nRev} reversal${nRev === 1 ? "" : "s"}.`, href: "#conflicts", set: { c_scope: "hearing" }, rule: `Share of sworn statements not in conflict with any other answer given the same day (${Math.round(cleanShare * 100)}%), on the same scale as straight answers, then one step lower because the conflicts include a direct contradiction or a reversal.` },
    { label: "Against what Huang said before", short: "Vs. record", long: "Against earlier statements", grade: mShare(priorShare), line: `Of ${comparable} with an earlier counterpart: ${L.matches_prior || 0} match, ${L.shifted_prior || 0} shifted, ${L.contradicts_prior || 0} contradict.`, href: "#hearing", set: { h_ledger: "shifted_prior" }, rule: "A match counts in full and a shift or tension counts half, as a share of the sworn statements that have an earlier counterpart; graded on the same scale as straight answers." },
  ];
  const six = cwOn() ? S.cw.d.agg.sixth_tile : null;
  if (six) tiles.push({ label: "Against the outside record", short: "Outside", long: "Against the outside record", grade: six.grade, line: six.line, href: "#counter", rule: six.rule, out: true });
  // with counterweights on, every grade counts a statement or an exchange by the importance of its topic (worked out with the overlay)
  const W = cwOn() ? S.cw.d.agg.report_card.weighted : null;
  if (W && W.tiles.length === tiles.length) tiles.forEach((t, i) => { t.grade = W.tiles[i]; });
  const graded = tiles.filter((t) => M_GP[t.grade] != null);
  const gp = graded.reduce((n, t) => n + M_GP[t.grade], 0) / Math.max(graded.length, 1);
  return { tiles, overall: mFromGP(gp), gp, nNoPrior: L.no_prior || 0 };
}

function mReport() {
  const D = mData(), G = hearingGrades(), s = D.v.summary || {};
  return `<section class="m-report">
    <div class="m-rtop"><span class="eyebrow">U.S. Senate · ${fmtDate(D.v.date)} · ${ts(D.dur)} · under oath</span>
      <button class="m-info" data-minfo aria-haspopup="dialog" aria-label="About this report card: what happened, the best questions and how the grades are worked out"><span aria-hidden="true">i</span></button></div>
    <div class="m-rhead"><h1>Overall${cwOn() ? `<small class="m-ogp">${G.gp.toFixed(2)} of 4 · was ${S.cw.d.agg.report_card.as_is.gpa.toFixed(2)}</small>` : ""}</h1>
      <div class="m-overall grade ${mTone(G.overall)}"${cwOn() && S.cw.d.agg.report_card.as_is.overall !== G.overall ? ` data-was="${S.cw.d.agg.report_card.as_is.overall}"` : ""}${cwOn() ? cwTip(cwOverallTip(G)) : ' title="Average of the grades below"'}><b>${G.overall}</b></div></div>
    <p class="m-oneline">${esc(s.one_line || "")}</p>
    <div class="m-sub"><span class="m-sub-strip${G.tiles.length > 5 ? " six" : ""}">${G.tiles.map((t) => `<span title="${esc(t.label)}: ${esc(t.line)}"><span class="grade sm ${mTone(t.grade)}${t.out ? " out" : ""}">${t.grade}</span><span class="sub-s">${t.short}</span><span class="sub-l">${t.long}</span></span>`).join("")}</span></div>
  </section>`;
}

/* ---------------------------------------------------------------- info sheet behind the (i) on the report card */
document.body.insertAdjacentHTML("beforeend", `<div id="minfo" class="popup" hidden role="dialog" aria-modal="true" aria-labelledby="minfo-title">
  <div class="popup-card sheet">
    <div class="popup-head sheet-head"><b id="minfo-title">About this report card</b><button class="btn sheet-x" data-minfo-close aria-label="Close" title="Close">✕</button></div>
    <div class="sheet-body" id="minfo-body"></div>
  </div></div>`);
const Info = {
  open() {
    const D = mData(), G = hearingGrades(), s = D.v.summary || {}, O = D.v.interactions?.overall || {};
    const best = (O.best_questions || []).slice(0, 3).map((b) => (S.QA[b.qid] ? { b, x: S.QA[b.qid] } : null)).filter(Boolean);
    $("#minfo-body").innerHTML = `
      <p>These grades measure how good the questions were, how Huang answered them, and how well the sworn account agrees with itself and with the earlier appearances. Whether an answer is true cannot be graded from the words alone. ${G.nNoPrior} of the ${D.sts.length} sworn statements cover ground not discussed in the earlier appearances, so there is nothing earlier to test them against.</p>${cwOn() ? `<p><b>${CW_SWITCH ? "Counterweights are on." : "These grades are counterweighted."}</b> The grades shown also weigh what ${S.cw.d.meta.bank.videos} outside videos say: reporting and records can lower or raise a statement’s grade, expert analysis less so, and opinion alone never changes a letter. ${esc(S.cw.d.meta.bank.selection)} ${CW_SWITCH ? "Switch the scales button off for the grades as is." : "A small badge on a grade shows the letter as is wherever it changed."} <a href="#help" data-minfo-close>How to use counterweights</a></p>` : ""}
      <section><h3>What happened, in a paragraph</h3><p>${esc(s.abstract || "")}</p>${s.setting ? `<p><b>Background.</b> ${esc(s.setting)}</p>` : ""}${O.temperature ? `<p><b>The room.</b> ${esc(O.temperature)}</p>` : ""}</section>
      ${best.length ? `<section><h3>The ${best.length === 3 ? "three " : ""}best questions</h3>${best.map(({ b, x }) => `<div class="mrel-item"><p><b>${esc(x.questioner)}:</b> ${esc(x.question)}</p>${b.why ? `<p class="small muted">${esc(b.why)}</p>` : ""}<div class="metaline"><button class="play" data-mseek="${Math.max(0, x.q_start - 0.5)}" aria-label="Play this question in the hearing from ${ts(x.q_start)}">${ts(x.q_start)}</button><span class="small muted">plays in the hearing</span></div></div>`).join("")}</section>` : ""}
      <section><h3>How the grades are worked out</h3>${G.tiles.map((t) => `<div class="sheet-rule">${letterBox(t.grade, "", true)}<p><b>${t.label}.</b> ${esc(t.rule)}</p></div>`).join("")}
        <div class="sheet-rule">${letterBox(G.overall, "", true)}<p><b>Overall.</b> The average of the grades above.${cwOn() ? ` ${cwOverallLine(G)}` : ""} Tap a grade on the card to see the evidence behind it.</p></div></section>`;
    $("#minfo").hidden = false;
    document.body.classList.add("sheet-open");
    $("#minfo .popup-card").scrollTop = 0;
    $("#minfo [data-minfo-close]").focus();
  },
  close() {
    if ($("#minfo").hidden) return;
    $("#minfo").hidden = true;
    document.body.classList.remove("sheet-open");
    const b = $("[data-minfo]"); if (b) b.focus();
  },
};

/* ---------------------------------------------------------------- statement card, and the page behind it */
function mRelItem(r) {
  const o = S.ST[r.sid];
  if (!o) return "";
  return `<div class="mrel-item"><div class="metaline"><span class="rel-kind ${r.kind}">${esc(REL_WORD[r.kind] || r.kind)}</span>${srcChips(o.video)}</div>
    <div class="quote">${esc(o.quote)}</div>${r.note ? `<p class="note">${esc(r.note)}</p>` : ""}
    <div class="metaline">${clipBtn(stmtClip(o))}<span class="small muted">opens in a pop-up player</span>${o.video === mData().key ? `<a class="linkbtn" href="#mobile/${o.sid}">its page ›</a>` : ""}</div></div>`;
}
/* where "play the exchange" starts: at the question, when the statement follows it closely */
function mFrom(s) { const x = mData().exOf[s.sid]; return x && x.q_start <= s.start && s.start - x.q_start < 150 ? Math.max(0, x.q_start - 0.5) : Math.max(0, s.start - 1); }

/* the card in the carousel: every card is the same size. What does not fit is cut off with a fade and a "Show the rest"
   button; tapping the card itself opens the statement's own page. */
function mCard(s) {
  const D = mData(), x = D.exOf[s.sid], who = x && D.who[x.questioner], pod = D.attr[s.sid].podcast;
  const led = (S.d.meta.ledger || []).find((l) => l.key === s.ledger), rel = s.rel || [], nConf = rel.filter(isConflict).length, nSup = rel.length - nConf;
  const r = x ? RESP[x.a_responsiveness] || [titleCase(x.a_responsiveness), "var(--ink-3)"] : null;
  const tone = x ? (x.q_tone_score <= -1.5 ? "neg" : x.q_tone_score < 0 ? "warn" : x.q_tone_score > 0 ? "pos" : "") : "";
  const open = S.m.open.has(s.sid);
  return `<article class="mcard ${open ? "open" : ""}" data-sid="${s.sid}" data-start="${D.cstart[s.sid]}">
    <div class="mcard-top">${gradeBox(s.grade, false, cwWas(s))}
      <div class="mcard-meta"><b>${esc(GRADE_WORD[s.grade] || "")}</b><span>${s.score ?? "–"} of 100 · ${esc(titleCase(s.type))} · ${ts(s.start)}</span></div>
      <button class="mplay" data-mplay="${s.sid}" aria-label="Play this exchange from ${ts(mFrom(s))}"><span aria-hidden="true">▶</span><em>Play</em></button></div>
    <div class="mcard-clip">
      ${pod !== "none" ? `<span class="chip warn mcard-flag">At odds with ${esc(S.V[pod].short)}, ${monthYear(S.V[pod].date)}</span>` : ""}${cwOn() ? cwStandChip(s.sid).replace('class="chip ', 'class="chip mcard-flag ') : ""}
      <div class="quote">${esc(s.quote)}</div>
      ${x ? `<div class="mq"><span class="eyebrow">${esc(x.questioner)}${who?.affiliation ? " · " + esc(who.affiliation) : ""} asked</span><p>${esc(x.question)}</p>
        <div class="metaline">${x.q_grade ? `${letterBox(x.q_grade, "Insight of this question", true)}<span class="small muted">question</span>` : ""}<span class="chip ${tone}">${esc(titleCase(x.q_tone))}</span><span class="small muted">difficulty ${dots(x.q_challenge)}</span></div></div>`
        : `<div class="mq"><span class="eyebrow">From Huang’s prepared statement</span></div>`}
      <p class="claim"><b>In plain terms:</b> ${esc(s.claim)}</p>
      <div class="metaline">${r ? `<span class="chip" style="background:color-mix(in srgb, ${r[1]} 24%, transparent);color:var(--ink)">${esc(r[0])}</span>` : ""}
        ${led && s.ledger !== "no_prior" && pod === "none" ? `<span class="chip" style="background:color-mix(in srgb, ${LEDGER_COLOR[s.ledger]} 26%, transparent);color:var(--ink)">${esc(led.label)}</span>` : ""}
        <span class="chip">${esc(S.T[s.topic]?.label || titleCase(s.topic))}</span></div>
    </div>
    <button class="mcard-more" data-mexpand="${s.sid}" aria-expanded="${open}">${open ? "Show less ▴" : "Show the rest ▾"}</button>
    <a class="mcard-open" href="#mobile/${s.sid}"><span>${[nConf ? `${nConf} conflict${nConf > 1 ? "s" : ""}` : "", nSup ? `${nSup} corroborating` : ""].filter(Boolean).concat(cwLinks(s.sid).length ? [`${cwLinks(s.sid).length} outside point${cwLinks(s.sid).length > 1 ? "s" : ""}`] : []).join(" · ") || "Nothing else matched to it"}</span><b>Everything about this statement ›</b></a>
  </article>`;
}

/* the statement's own page (#mobile/<sid>): everything the record holds about it. The video stays on top. */
function mDetail(s) {
  const D = mData(), x = D.exOf[s.sid], who = x && D.who[x.questioner], qg = x && (D.v.metrics?.by_questioner?.[x.questioner]?.grades || null);
  const led = (S.d.meta.ledger || []).find((l) => l.key === s.ledger);
  const rel = (s.rel || []).slice().sort((a, b) => isConflict(b) - isConflict(a) || (b.sev || 0) - (a.sev || 0) || (b.w || 0) - (a.w || 0));
  const conf = rel.filter(isConflict), sup = rel.filter((r) => !isConflict(r));
  const list = mList().some((o) => o.sid === s.sid) ? mList() : D.sts, i = list.findIndex((o) => o.sid === s.sid), prev = list[i - 1], next = list[i + 1];
  const same = x ? (D.byQ[x.qid] || []).filter((o) => o.sid !== s.sid) : [];
  const thread = s.thread ? (S.d.threads || []).find((t) => t.tid === s.thread) : null;
  const topic = S.T[s.topic], related = new Set(rel.map((r) => r.sid)), near = (s.near || []).map((id) => S.ST[id]).filter((o) => o && !related.has(o.sid));
  const paras = S.tr[D.key]?.paragraphs || [], pi = paras.findIndex((p) => p.pid === s.pid), ctx = pi >= 0 ? paras.slice(Math.max(0, pi - 1), pi + 2) : [];
  const r = x ? RESP[x.a_responsiveness] || [titleCase(x.a_responsiveness), "var(--ink-3)"] : null;
  const fact = (k, v) => (v == null || v === "" ? "" : `<div><dt>${k}</dt><dd>${v}</dd></div>`);
  const mini = (o) => `<div class="mrel-item"><div class="metaline">${gradeBox(o.grade)}${srcChips(o.video)}</div><div class="quote">${esc(o.quote)}</div><p class="note">${esc(o.claim)}</p>
    <div class="metaline">${clipBtn(stmtClip(o))}${o.video === D.key ? `<a class="linkbtn" href="#mobile/${o.sid}">its page ›</a>` : ""}</div></div>`;
  const sec = (title, body, n) => (body ? `<section class="md-sec"><h2>${title}${n != null ? ` <span>${n}</span>` : ""}</h2>${body}</section>` : "");
  return `<div class="md">
    <nav class="md-nav" aria-label="Statement pages"><a class="btn" href="#mobile">‹ All cards</a><span class="mono small">${i + 1} of ${list.length}</span>
      <span class="row">${prev ? `<a class="btn" href="#mobile/${prev.sid}" aria-label="Previous statement">‹</a>` : ""}${next ? `<a class="btn" href="#mobile/${next.sid}" aria-label="Next statement">›</a>` : ""}</span></nav>
    <section class="md-sec md-main"><div class="mcard-top">${gradeBox(s.grade, false, cwWas(s))}
        <div class="mcard-meta"><b>${esc(GRADE_WORD[s.grade] || "")}</b><span>${s.score ?? "–"} of 100 · ${esc(titleCase(s.type))} · ${ts(s.start)}–${ts(s.end)}</span></div></div>
      <div class="quote">${esc(s.quote)}</div>
      <p class="claim"><b>In plain terms:</b> ${esc(s.claim)}</p>
      ${s.context ? `<p class="small muted">${esc(s.context)}</p>` : ""}
      <div class="row"><button class="mplay" data-mplay="${s.sid}" aria-label="Play this exchange from ${ts(mFrom(s))}"><span aria-hidden="true">▶</span><em>Play</em></button></div></section>
    ${sec("Why it has this grade", `<p>${esc(s.why || "")}</p>${led ? `<p><b>Against the rest of the record:</b> ${esc(led.label)}.</p>` : ""}
      <p class="small muted">${conf.length} statement${conf.length === 1 ? "" : "s"} in conflict with it, ${sup.length} in support. ${cwOn() ? "As is, the grade measures how consistent it is with Huang’s other statements; with counterweights it also weighs what outside sources say. Neither says whether it is true." : "The grade measures how consistent it is with Huang’s other statements, not whether it is true."}</p>${cwOn() ? cwWhy(s) : ""}`)}${cwOn() ? sec("What outside voices say", cwOutside(s.sid, "mrel-item"), cwLinks(s.sid).length || null) : ""}
    ${x ? sec("The question", `<p class="eyebrow">${esc(x.questioner)}${who?.affiliation ? " · " + esc(who.affiliation) : ""}${who?.role ? " · " + esc(who.role) : ""}</p>
      <p><b>${esc(x.question)}</b></p>${x.q_quote ? `<div class="quote q">${esc(x.q_quote)}</div>` : ""}
      <dl class="md-facts">${fact("Question grade", x.q_grade ? `${letterBox(x.q_grade, "", true)} insight ${(x.insight ?? 0).toFixed(1)} of 5` : "")}${fact("Tone", esc(titleCase(x.q_tone)))}${fact("Form", esc(titleCase(x.q_type)))}${fact("Difficulty", dots(x.q_challenge))}${fact("Quality", dots(x.q_quality))}</dl>
      ${qg ? `<p class="small muted">${esc(x.questioner)} overall: questions ${qg.questions}, Huang’s answers ${qg.answers || "–"}, the interaction ${qg.interaction}; ${qg.answered} of ${qg.answerable} questions answered.</p>` : ""}${cwQBlock(x, "mrel-item")}`) : ""}
    ${x ? sec("How Huang answered", `<p>${r ? `<span class="chip" style="background:color-mix(in srgb, ${r[1]} 24%, transparent);color:var(--ink)">${esc(r[0])}</span> ` : ""}${esc(x.answer || "")}</p>
      ${x.a_quote ? `<div class="quote q">${esc(x.a_quote)}</div>` : ""}
      <dl class="md-facts">${fact("Tone of the answer", esc(titleCase(x.a_tone)))}${fact("Pause before answering", x.latency != null ? `${x.latency.toFixed(1)} s` : "")}${fact("Answer score", x.a_score != null ? `${x.a_score} of 1` : "no chance to answer")}</dl>
      ${x.notable ? `<p class="note">${esc(x.notable)}</p>` : ""}`) : ""}
    ${sec("In conflict with it", conf.map(mRelItem).join(""), conf.length)}
    ${sec("In support of it", sup.map(mRelItem).join(""), sup.length)}
    ${!rel.length ? sec("What else Huang said on this", `<p class="muted">No other statement in the five appearances was matched to this one, so there is nothing to test it against.</p>`) : ""}
    ${sec("From the same answer", same.map(mini).join(""), same.length || null)}
    ${thread ? sec("A line Huang repeats", `<p><b>${esc(thread.title)}</b></p>${thread.members.filter((id) => id !== s.sid).map((id) => S.ST[id]).filter(Boolean).map(mini).join("")}`, thread.members.length) : ""}
    ${topic ? sec("The topic: " + esc(topic.label), `${topic.current ? `<p><b>Where Huang stands now:</b> ${esc(topic.current)}</p>` : topic.headline ? `<p>${esc(topic.headline)}</p>` : ""}${topic.drift ? `<p class="small muted">Across the five appearances: ${esc(topic.drift)}.</p>` : ""}`) : ""}
    ${sec("Closest other statements by meaning", near.map(mini).join(""), near.length || null)}
    ${sec("Labels", `<dl class="md-facts">${fact("Kind", esc(titleCase(s.type)))}${fact("Area", esc(titleCase(s.domain)))}${fact("Importance", dots(s.importance))}${fact("Certainty", esc(titleCase(s.certainty)))}${fact("Whose interest", s.self_interest === "against" ? "Cuts against Huang or NVIDIA" : s.self_interest === "aligned" ? "Serves Huang or NVIDIA" : "Neutral")}
      ${fact("Checkable against records", s.checkable ? "Yes" : "No")}${fact("Voice match to Huang", s.vm != null ? pct(s.vm) : "")}${fact("Tone of the words", s.sent != null ? `${s.sent > 0 ? "+" : ""}${s.sent.toFixed(2)} (−1 to +1)` : "")}${fact("Statement id", `<span class="mono">${s.sid}</span>`)}</dl>`)}
    ${ctx.length ? sec("In the transcript", ctx.map((p) => `<div class="md-para ${p.pid === s.pid ? "on" : ""}"><span class="mono small">${ts(p.s)} · ${esc(p.name)}</span><p>${esc(p.text)}</p></div>`).join("")) : ""}
  </div>`;
}

/* ---------------------------------------------------------------- lenses: one timeline, one legend, one filter
   A lens is one way of colouring the hearing: by senator, by question grade, by how Huang answered, and so on.
   The bar under the video shows one lens at a time. The lens's categories are the legend chips under the bar.
   Tapping a chip, or the bar, picks a category; every deck below then shows only the statements that match
   all picks. Picks in different lenses combine (Kennedy + denials). The same three pieces - bar, legend chips,
   picks - work identically for every lens. */
/* "Disputed": the outside record reduced to one question, whether anyone outside disputes a sworn statement, and on what footing */
const M_DISPUTED = { reporting: ["By reporting", "var(--adv)", "Disputed by outside reporting or records"], analysis: ["By analysis", "color-mix(in srgb, var(--adv) 55%, var(--surface-2))", "Disputed by outside analysis, or outside reporting sits against it"],
  split: ["Sources split", "var(--gC)", "Outside sources split: some dispute it, some back it"], commentary: ["Commentary only", "color-mix(in srgb, var(--ctx) 55%, var(--surface-2))", "Questioned in commentary only, with no stated basis"], no: ["Not disputed", "var(--s8)", "Not disputed by any outside source"] };
const mDisputeKey = (st) => (/^reporting_(contradicts|undermines)$/.test(st) ? "reporting" : st === "analysis_disputes" || st === "background_against" ? "analysis" : st === "mixed" ? "split" : st === "commentary_only" ? "commentary" : "no");
const mLensDefs = () => (cwOn() ? [...M_LENSES, ["disputed", "Disputed", "Disputed", "Sworn statements that outside reporting, analysis or commentary dispute (counterweights)"], ["outside", "Vs. outside sources", "Outside record", "How each statement stands against outside reporting and analysis (counterweights)"]] : M_LENSES);
const M_LENSES = [
  ["senator", "Senators", "Senator", "Who is asking: one block for each senator’s questions"],
  ["qgrade", "Question grades", "Question grade", "How insightful each question was, A to F"],
  ["answer", "Huang’s answers", "Answer", "Whether Huang answered each question, and how directly"],
  ["grade", "Statement grades", "Statement grade", "How well each thing Huang said holds up against the rest, A to F"],
  ["kind", "Statement kinds", "Kind", "Admissions, denials, “don’t recall”, positions, factual claims"],
  ["podcast", "Vs. recent podcasts", "Earlier appearance", "Sworn statements at odds with what Huang said earlier on Rogan, Fridman, Dwarkesh or at GTC"],
  ["record", "Vs. Huang’s record", "Record", "Whether each statement matches or conflicts with what else Huang has said"],
  ["theme", "Topics", "Topic", "What each statement is about"],
];
const M_ANSWER = { direct: ["Direct", "var(--gA)", "Answered directly"], partial: ["Partial", "var(--gB)", "Partial answers"], deflect: ["Deflected", "var(--gC)", "Deflected"], no_recall: ["“Don’t recall”", "var(--gD)", "“Don’t recall / don’t know”"], refusal: ["Declined", "var(--gF)", "Declined to answer"], none: ["No chance to answer", "var(--s8)", "Cut off, or nothing to answer"] };
const M_RECORD = { contradicts_prior: "Contradicts earlier", conflict_within: "Contradicts same day", shifted_prior: "Shifted from earlier", tension_within: "Tension same day", matches_prior: "Matches earlier", no_prior: "Nothing earlier" };
const mShort = (name) => name.replace(/^Sen\.\s+/, "").split(" ").slice(1).join(" ") || name;
const mTypeMatch = (s, f) => f === "all" || (f === "conflict" ? (s.rel || []).some(isConflict) : s.type === f);

function mLens(key) {
  const D = mData();
  if (D.lens[key]) return D.lens[key];
  const ticks = () => D.sts.map((s) => ({ s: s.start, e: s.end || s.start + 1, cat: D.attr[s.sid][key], sts: [s], tick: true, seek: Math.max(0, s.start - 1) }));
  const turns = (f) => D.qa.map((x) => ({ s: x.q_start, e: x.a_end || x.q_end, cat: f(x), sts: D.byQ[x.qid] || [], qid: x.qid, seek: Math.max(0, x.q_start - 0.5) })).filter((g) => g.cat);
  // the category at time t: the last segment that has started, for `linger` seconds after it ends
  const lastAt = (segs, linger) => (t) => { let r = null; for (const g of segs) { if (g.s <= t + 0.5) r = g; else break; } return r && t <= r.e + linger ? r.cat : null; };
  let L;
  if (key === "senator") {
    const open = D.sts.filter((s) => D.attr[s.sid].senator === "opening" && s.start < D.firstQ);
    const segs = D.runs.map((r) => ({ s: r.s, e: r.e, cat: r.name, seek: Math.max(0, r.s - 0.5), sts: D.sts.filter((s) => D.attr[s.sid].senator === r.name && s.start >= r.s - 2 && s.start <= r.e + 150) }));
    if (open.length) segs.unshift({ s: open[0].start, e: open[open.length - 1].end, cat: "opening", seek: Math.max(0, open[0].start - 2), sts: open });
    const party = (n) => { const a = D.who[n]?.affiliation || ""; return /^R\b/.test(a) ? "var(--rep)" : /^D\b/.test(a) ? "var(--dem)" : "var(--s7)"; };
    const cats = [...new Set(D.runs.map((r) => r.name))].map((n) => ({ key: n, label: mShort(n), sub: D.who[n]?.affiliation || "", color: party(n), full: n }));
    if (open.length) cats.unshift({ key: "opening", label: "Opening", color: "var(--s8)", full: "Huang’s opening statement" });
    L = { kind: "block", gap: true, segs, cats, at: lastAt(segs, 30) };
  } else if (key === "qgrade") {
    const segs = turns((x) => (x.q_grade ? x.q_grade[0] : null));
    L = { kind: "turn", segs, cats: "ABCDF".split("").map((g) => ({ key: g, label: g, color: `var(--g${g})`, full: `${g}-grade questions` })), at: lastAt(segs, 3) };
  } else if (key === "answer") {
    const segs = turns(mAnswerKey);
    L = { kind: "turn", segs, cats: Object.entries(M_ANSWER).map(([k, [label, color, full]]) => ({ key: k, label, color, full })), at: lastAt(segs, 3) };
  } else {
    const segs = ticks();
    const cats = key === "grade" ? "ABCDF".split("").map((g) => ({ key: g, label: `${g} ${GRADE_WORD[g]}`, color: `var(--g${g})`, full: `Grade ${g}: ${GRADE_WORD[g]}` }))
      : key === "kind" ? Object.entries(M_KIND).map(([k, [label, color]]) => ({ key: k, label, color }))
      : key === "podcast" ? [...S.d.videos.filter((v) => v.key !== D.key).sort((p, q) => (q.date > p.date ? 1 : -1)).map((v, i) => ({ key: v.key, label: v.short, sub: monthYear(v.date), color: `var(--s${[2, 1, 3, 7][i] || 4})`, full: `At odds with ${v.short}` })), { key: "none", label: "Not at odds with them", color: "var(--s8)" }]
      : key === "disputed" ? Object.entries(M_DISPUTED).map(([k, [label, color, full]]) => ({ key: k, label, color, full }))
      : key === "outside" ? S.cw.d.agg.outside_ledger.map((l) => ({ key: l.key, label: l.short, color: CW_STAND_COLOR[l.key], full: l.label }))
      : key === "record" ? (S.d.meta.ledger || []).map((l) => ({ key: l.key, label: M_RECORD[l.key] || l.label, color: LEDGER_COLOR[l.key], full: l.label }))
      : (S.d.themes || []).map((th, i) => ({ key: th.key, label: th.label, color: `var(--s${i + 1})` }));
    L = { kind: "tick", segs, cats, at: lastAt(segs, 20) };
  }
  const used = new Set(L.segs.map((g) => g.cat));
  L.cats = L.cats.filter((c) => used.has(c.key));
  L.label = (mLensDefs().find((l) => l[0] === key) || [key, key])[1];
  return (D.lens[key] = L);
}

/* picks: for each category, the values ticked (none ticked = all of them). A statement passes if, in every category
   that has ticks, it has one of the ticked values: "or" within a category, "and" between categories. */
const mPicked = (k) => S.m.pick[k] || [];
const mPicks = () => Object.entries(S.m.pick).filter(([, v]) => v && v.length);
function mPass(s, except) { const a = mData().attr[s.sid]; return mPicks().every(([k, v]) => k === except || v.includes(a[k])); }
const mList = () => mData().sts.filter((s) => mPass(s));
function mCatLabel(lens, cat) { const c = mLens(lens).cats.find((x) => x.key === cat); return c ? c.full || c.label : cat; }

/* the bar: the whole hearing, with one row for each category that is switched on; anything outside the picks is faded */
function mBar() {
  const D = mData(), M = S.m, n = M.lenses.length, H = 26 / n, picks = mPicks();
  const X = (t) => ((t / D.dur) * 1000).toFixed(1);
  return M.lenses.map((key, i) => {
    const L = mLens(key), own = mPicked(key), others = picks.some(([k]) => k !== key), col = Object.fromEntries(L.cats.map((c) => [c.key, c.color]));
    const y0 = (2 + i * H).toFixed(1), y1 = (2 + i * H + H - (n > 1 ? 1.5 : 0)).toFixed(1);
    const lit = (g) => (!own.length || own.includes(g.cat)) && (!others || g.sts.some((s) => mPass(s, key)));
    const draw = (g, on) => g.tick
      ? `<line x1="${X(g.s)}" x2="${X(g.s)}" y1="${y0}" y2="${y1}" stroke="${col[g.cat] || "var(--s8)"}" stroke-width="2" vector-effect="non-scaling-stroke" opacity="${on ? 1 : 0.16}"></line>`
      : `<rect x="${X(g.s)}" y="${y0}" width="${Math.max(1.5, ((g.e - g.s) / D.dur) * 1000).toFixed(1)}" height="${(y1 - y0).toFixed(1)}" fill="${col[g.cat] || "var(--s8)"}" opacity="${on ? 1 : 0.16}"${L.gap ? ` stroke="var(--bg)" stroke-width="2" vector-effect="non-scaling-stroke"` : ""}></rect>`;
    return L.segs.filter((g) => !lit(g)).map((g) => draw(g, false)).join("") + L.segs.filter(lit).map((g) => draw(g, true)).join("");
  }).join("") + (!M.lenses.includes("senator") && mPicked("senator").length  // where the ticked senators' questions are, as an underline
    ? mLens("senator").segs.filter((g) => mPicked("senator").includes(g.cat)).map((g) => `<rect x="${X(g.s)}" y="27.5" width="${Math.max(3, ((g.e - g.s) / D.dur) * 1000).toFixed(1)}" height="2.5" fill="var(--ink)"></rect>`).join("") : "");
}

/* how many cards each value of a category would show, given the ticks in the other categories */
function mCounts(key) {
  const D = mData(), n = {}, pool = D.sts.filter((s) => mPass(s, key));
  pool.forEach((s) => { const c = D.attr[s.sid][key]; n[c] = (n[c] || 0) + 1; });
  return { pool, n };
}

/* the two dropdowns under the bar:
   - Category: the one category the timeline is drawn in. Choosing it closes the menu.
   - Value: any number of that category's values, ticked; it stays open until "Done". Its list is also the legend:
     every value is shown with its colour on the bar and the number of cards it has.
   Ticks made in one category are kept when the timeline is switched to another, and combine with the ticks there. */
document.getElementById("dock").insertAdjacentHTML("beforeend", `<div id="m-menu" class="m-menu" role="listbox" aria-multiselectable="true" hidden></div>`);
const Menu = {
  kind: null,
  items(kind) {
    const M = S.m;
    const opt = (lens, val, on, cls, inner) => `<button class="m-opt ${cls} ${on ? "on" : ""}" role="option" aria-selected="${on}" data-mopt="${kind}" data-lens="${lens}" data-val="${esc(val)}"><u class="m-box ${on ? "on" : ""}" aria-hidden="true"></u>${inner}</button>`;
    let list, clear = "";
    if (kind === "lens") {  // one category at a time: choosing it closes the menu
      return `<div class="m-menu-list"><p class="m-menu-cap">What the timeline shows. The second menu lists its colours.</p>`
        + mLensDefs().map(([k, l, , d]) => `<button class="m-opt plain ${M.lenses[0] === k ? "on" : ""}" role="option" aria-selected="${M.lenses[0] === k}" data-mopt="lens" data-lens="${k}" data-val=""><span>${l}<small>${d}</small></span><b>${mPicked(k).length ? `${mPicked(k).length} ticked` : M.lenses[0] === k ? "✓" : ""}</b></button>`).join("") + `</div>`;
    } else {
      list = `<p class="m-menu-cap">The colours on the timeline. Tick any number to see only those cards${M.lenses.includes("senator") ? ". Ticking a senator also jumps to their questions" : ""}.</p>`
        + M.lenses.map((key) => {
          const L = mLens(key), own = mPicked(key), { pool, n } = mCounts(key);
          return (M.lenses.length > 1 ? `<h4 class="m-menu-h">${esc(L.label)}</h4>` : "") + opt(key, "", !own.length, "", `<i class="all"></i><span>All</span><b>${pool.length}</b>`)
            + L.cats.map((c) => opt(key, c.key, own.includes(c.key), n[c.key] ? "" : "zero", `<i style="background:${c.color}"></i><span>${esc(c.full || c.label)}${c.sub ? ` <em>${esc(c.sub)}</em>` : ""}</span><b>${n[c.key] || 0}</b>`)).join("");
        }).join("");
      if (mPicks().length) clear = `<button class="btn" data-mclear>Clear all</button>`;
    }
    return `<div class="m-menu-list">${list}</div><div class="m-menu-foot"><span class="small muted">${mList().length} of ${mData().sts.length} cards</span>${clear}<button class="btn primary" data-mdone>Done</button></div>`;
  },
  open(kind) {
    const el = $("#m-menu"), dock = $("#dock");
    Topics.close();
    this.kind = kind;
    el.innerHTML = this.items(kind);
    el.setAttribute("aria-label", kind === "lens" ? "What the timeline shows" : "Values to show");
    el.setAttribute("aria-multiselectable", kind === "cat");
    el.hidden = false;
    // the list opens over the video, as a see-through grey sheet from the top of the video down to the two dropdowns;
    // the cards stay as they are
    const d = dock.getBoundingClientRect(), f = dock.querySelector(".player-frame").getBoundingClientRect(), l = dock.querySelector(".m-legend").getBoundingClientRect();
    el.classList.remove("side");
    el.style.maxHeight = "";
    el.style.left = `${Math.round(f.left - d.left)}px`; el.style.width = `${Math.round(f.width)}px`;
    el.style.top = `${Math.round(f.top - d.top)}px`; el.style.height = `${Math.round(Math.max(f.height, l.top - f.top - 4))}px`;
    document.querySelectorAll("[data-mdd]").forEach((b) => b.setAttribute("aria-expanded", b.dataset.mdd === kind));
    const list = el.querySelector(".m-menu-list"), cur = [...el.querySelectorAll(".m-opt.on")].find((o) => o.dataset.val !== "" || kind === "lens") || el.querySelector(".m-opt");
    if (cur) { cur.focus({ preventScroll: true }); list.scrollTop = Math.max(0, cur.offsetTop - list.clientHeight / 2 + cur.clientHeight / 2); }
    S.m.nowCat = undefined; mTick(true);
  },
  /* after a tick: redraw the list where it is, keeping the scroll position and the focused row */
  refresh() {
    if (!this.kind) return;
    const el = $("#m-menu"), top = el.querySelector(".m-menu-list")?.scrollTop || 0, a = document.activeElement, was = a && a.dataset && a.dataset.mopt ? [a.dataset.lens, a.dataset.val] : null;
    el.innerHTML = this.items(this.kind);
    el.querySelector(".m-menu-list").scrollTop = top;
    if (was) { const b = [...el.querySelectorAll(".m-opt")].find((o) => o.dataset.lens === was[0] && o.dataset.val === was[1]); if (b) b.focus({ preventScroll: true }); }
  },
  close(refocus) {
    if (!this.kind) return;
    const b = $(`[data-mdd="${this.kind}"]`);
    this.kind = null;
    $("#m-menu").hidden = true;
    document.querySelectorAll("[data-mdd]").forEach((x) => x.setAttribute("aria-expanded", "false"));
    if (refocus && b) b.focus({ preventScroll: true });
  },
  toggle(kind) { if (this.kind === kind) this.close(true); else this.open(kind); },
};

/* tick or untick one value of a category ("" = all of them). Ticking a senator also jumps the video to their questions. */
function mToggleVal(k, c) {
  const M = S.m, own = mPicked(k);
  if (c === "") delete M.pick[k];
  else if (own.includes(c)) { M.pick[k] = own.filter((x) => x !== c); if (!M.pick[k].length) delete M.pick[k]; }
  else { M.pick[k] = [...own, c]; if (k === "senator") { const g = mLens("senator").segs.find((x) => x.cat === c); if (g) mSeek(g.seek); } }
  mApplyPicks();
}

/* ---------------------------------------------------------------- the cards: Huang's statements in order, swiped sideways */

/* above the cards: the bar of how Huang has answered so far (tap a part of it to see only those answers), where the
   reader is in the cards, and one removable chip for each value ticked */
function mDeck() {
  const D = mData(), base = mList();
  const chips = mPicks().filter(([k]) => k !== "grade").flatMap(([k, vals]) => vals.map((v) => `<button class="chip on" data-munpick="${k}" data-val="${esc(v)}" aria-label="Remove the filter ${esc(mCatLabel(k, v))}">${esc(mCatLabel(k, v))} <span aria-hidden="true">✕</span></button>`));
  return `${chips.length ? `<div class="m-scope"><span><b>${base.length}</b> of ${D.sts.length}</span>${chips.join("")}${mPicks().length > 1 ? `<button class="linkbtn" data-mclear>Clear all</button>` : ""}</div>` : ""}
    <div class="m-carousel" id="m-car" tabindex="0" aria-label="Huang’s statements in the order they were made, following the video. Tap a card for everything about it.">${base.map(mCard).join("") || mEmpty()}</div>`;
}
const mEmpty = () => `<div class="empty">No statement cards match.${mPicked("senator").length ? " If this is a senator’s turn, it produced no statement that was catalogued; the video above is at that point, so press play to hear it." : ""} <button class="linkbtn" data-mclear>Clear the filters</button></div>`;

Views.mobile = (sid) => {
  const s = sid && S.ST[sid] && S.ST[sid].video === mData().key ? S.ST[sid] : null;
  if (s) {
    pageSet(`Statement ${s.sid}: its row, the exchange it was said in, and every statement it was compared with.`, () => [["statements", { ids: [s.sid, ...(s.rel || []).map((r) => r.sid), ...(s.near || [])] }], ["statement_relations", { where: { sid: s.sid } }], ...(mData().exOf[s.sid] ? [["questions_answers", { ids: [mData().exOf[s.sid].qid] }]] : [])]);
    return mDetail(s);
  }
  pageSet("The hearing: the statement cards currently shown, every exchange, and each senator's grades.", () => [["statements", { ids: mList().map((o) => o.sid) }], ["questions_answers", { where: { video: mData().key } }], ["questioners", { where: { video: mData().key } }]]);
  return `${mReport()}<section class="m-body">${mDeck()}</section>`;
};

/* ---------------------------------------------------------------- flip card under the video */
function mRenderNow() {
  const el = $("#now");
  if (!el || !S.d) return;
  const D = mData(), M = S.m;
  const kinds = [["admission", "Admissions"], ["denial", "Denials"], ["non_answer", "Don’t recall"], ["conflict", "In conflict"]];
  // one flip button, top right, in the same spot on both sides (it sits outside the two faces, so it does not turn with them)
  el.innerHTML = `<div class="flip ${M.flipped ? "flipped" : ""}" id="m-flip"><button class="m-flipbtn" data-mflip aria-label="${M.flipped ? "Flip back to the timeline" : "Flip to the running totals"}">${M.flipped ? "Timeline" : "Totals"} ⟲</button><div class="flip-inner">
    <div class="flip-face flip-front">
      <div class="m-nowrow"><b id="m-who">Jensen Huang</b><span class="mono" id="m-clock"></span></div>
      <div class="m-tlwrap" data-mseekbar="1"><svg id="m-tl" viewBox="0 0 1000 30" preserveAspectRatio="none" role="img" aria-label=""><g style="pointer-events:none"><g id="m-bar"></g>
        <line id="m-head-bg" x1="0" x2="0" y1="0" y2="30" stroke="var(--surface)" stroke-width="6" vector-effect="non-scaling-stroke"></line><line id="m-head" x1="0" x2="0" y1="0" y2="30" stroke="var(--ink)" stroke-width="2.5" vector-effect="non-scaling-stroke"></line></g></svg></div>
      <div class="m-legend">
        <button class="m-dd" id="m-dd-lens" data-mdd="lens" aria-haspopup="listbox" aria-expanded="false"><small>Category</small><span></span></button>
        <button class="m-dd" id="m-dd-cat" data-mdd="cat" aria-haspopup="listbox" aria-expanded="false"><small></small><span></span></button>
      </div>
    </div>
    <div class="flip-face flip-back">
      <div class="m-ansrow"><span>Answers so far</span><div id="m-resp"></div></div>
      <div class="m-totals">${kinds.map(([k, l]) => `<div><b><span data-mcount="${k}">0</span><i>/${D.sts.filter((s) => mTypeMatch(s, k)).length}</i></b><span>${l}</span></div>`).join("")}</div>
    </div></div></div>
    ${Player.failed ? `<p class="small muted" style="padding:0 2px">The video could not load here. <a href="${ytLink(D.key, M.t || 0)}" target="_blank" rel="noopener">Open it on YouTube ↗</a></p>` : ""}`;
  mPaintBar();
  mTick(true);
}

/* redraw the bar and the two dropdown buttons for the categories that are on and the values ticked */
function mPaintBar() {
  const bar = $("#m-bar");
  if (!bar) return;
  const M = S.m, Ls = M.lenses.map(mLens);
  bar.innerHTML = mBar();
  $("#m-tl").setAttribute("aria-label", `Timeline of the whole hearing, showing ${Ls.map((L) => L.label.toLowerCase()).join(", ")}${Ls.length > 1 ? ", one row each from top to bottom" : ""}. The second menu under it lists what the colours mean. Tap the timeline to jump there.`);
  const a = $("#m-dd-lens"), b = $("#m-dd-cat");
  if (a) {
    a.querySelector("small").textContent = Ls.length > 1 ? `${Ls.length} categories` : "Category";
    a.querySelector("span").textContent = Ls.map((L) => L.label).join(", ");
    a.setAttribute("aria-expanded", Menu.kind === "lens");
  }
  if (b) {
    const ticked = mPicked(M.lenses[0]).map((v) => Ls[0].cats.find((c) => c.key === v)).filter(Boolean), n = mList().length;
    b.querySelector("small").textContent = Ls.length === 1 ? (mLensDefs().find((l) => l[0] === M.lenses[0]) || [])[2] || "Value" : "Values";
    b.querySelector("span").innerHTML = ticked.length ? `<i style="background:${ticked[0].color}"></i>${esc(ticked[0].label)}${ticked.length > 1 ? ` +${ticked.length - 1}` : ticked[0].sub ? ` <em>${esc(ticked[0].sub)}</em>` : ""} <b>${n}</b>` : `All <b>${n}</b>`;
    b.classList.toggle("on", ticked.length > 0);
    b.setAttribute("aria-expanded", Menu.kind === "cat");
  }
  Menu.refresh();
  S.m.nowCat = undefined;  // the values at the playhead are re-marked on the next tick
}

function mSeek(t, key) {
  const D = mData();
  S.m.playKey = key || null;  // which play button, if any, started this
  S.m.t = Math.max(0, Math.min(D.dur - 1, t));
  S.m.seekT = S.m.t; S.m.seekUntil = Date.now() + 2500; S.m.playing = false;
  Player.play({ video: D.key, start: S.m.t, end: null, baseStart: S.m.t, baseEnd: null, who: D.v.label, quote: "" });
  mTick(true);
}

/* a pick changed: repaint the bar and the dropdowns, rebuild the deck, bring the top of the deck up under the video */
function mApplyPicks() {
  mPaintBar();
  mDeckRefresh();
  mSnapDeck();
}

/* one play button per statement. It plays the exchange from the question; while that is what is playing it shows
   a pause sign and pauses; pressed again it carries on from where it stopped. */
/* Every play button in this view works the same way. Each has a key: "s:<statement id>" on a card or a statement's
   page, "t:<seconds>" for a button that plays from a moment. The button whose key is playing shows a pause sign. */
const mKeyOf = (b) => (b.dataset.mplay ? `s:${b.dataset.mplay}` : `t:${b.dataset.mseek}`);
function mPlayToggle(key, t) {
  const M = S.m, mine = key === M.playKey || (key.startsWith("s:") && key.slice(2) === M.cur);
  let st = null; try { st = Player.yt.getPlayerState(); } catch (e) { /* not ready */ }
  if (mine && st === 1) { Player.yt.pauseVideo(); M.playing = false; mPlayUI(false); return; }
  if (key === M.playKey && st === 2) { Player.yt.playVideo(); return; }   // carry on from where it was paused
  mSeek(t, key);
}
function mPlayUI(playing) {
  const M = S.m;
  document.querySelectorAll("[data-mplay], button[data-mseek]").forEach((b) => {
    const key = mKeyOf(b), on = !!playing && (key === M.playKey || (!!b.dataset.mplay && b.dataset.mplay === M.cur));
    if (b.classList.contains("on") === on && b.dataset.painted) return;
    const span = b.querySelector("span"), em = b.querySelector("em");
    if (!b.dataset.painted) { b.dataset.painted = "1"; b.dataset.label = em ? em.textContent : b.textContent; b.dataset.aria = b.getAttribute("aria-label") || b.dataset.label; }
    b.classList.toggle("on", on);
    if (span && b.classList.contains("mplay")) span.textContent = on ? "❚❚" : "▶";
    if (em) em.textContent = on ? "Pause" : b.dataset.label;
    if (b.hasAttribute("title")) b.title = on ? "Pause" : b.dataset.aria;
    b.setAttribute("aria-label", on ? "Pause the video" : b.dataset.aria);
    b.setAttribute("aria-pressed", on);
  });
}

/* ---------------------------------------------------------------- three progress bars across the top
   Huang's answers (by kind), Huang's statements (by grade) and Huang's record (match or conflict). Each is a progress bar for
   the whole hearing: the filled part is what the video has reached so far, stacked by colour, and the empty part of
   the track is what is still to come. They span the full width, above the video and the cards, and stay in view. */
const M_TRK_SHORT = { none: "No chance", no_recall: "No recall", contradicts_prior: "Contradicts earlier", conflict_within: "Contradicts", shifted_prior: "Shifted", tension_within: "Tension", matches_prior: "Matches", no_prior: "No prior" };
const M_TRK = [   // each category: [key, full label, colour, short label]
  { key: "a", label: "Huang’s answers", about: "direct, partial, deflected, “don’t recall”, or given no chance to answer", cats: () => Object.entries(M_ANSWER).map(([k, [label, color]]) => [k, label, color, M_TRK_SHORT[k] || label]), items: (D) => D.qa.map((x) => [x.a_start ?? x.q_end, mAnswerKey(x)]) },
  { key: "s", label: "Huang’s statements", about: "graded A to F on how well each holds up against Huang’s other statements", cats: () => "ABCDF".split("").map((g) => [g, `Grade ${g}: ${GRADE_WORD[g]}`, `var(--g${g})`, g]), items: (D) => D.sts.map((s) => [s.start, s.grade]) },
  { key: "r", label: "Huang’s record", about: "contradicts, shifts from, is in tension with, or matches what else Huang said", cats: () => (S.d.meta.ledger || []).map((l) => [l.key, l.label, LEDGER_COLOR[l.key], M_TRK_SHORT[l.key] || l.label]), items: (D) => D.sts.filter((s) => s.ledger).map((s) => [s.start, s.ledger]) },
];
document.querySelector(".shell").insertAdjacentHTML("afterbegin", `<div id="m-trk" class="m-trk"></div>`);
const mTrkH = () => { const el = $("#m-trk"); return el ? el.offsetHeight : 0; };
const mTopH = () => { const el = $(".top"); return el ? el.offsetHeight : 0; };
// height of what stays anchored above the video: the header row and the three bars, where the layout anchors them
// (a phone on its side lets both scroll away, to leave the height to the video)
const mStickH = () => [$(".top"), $("#m-trk")].reduce((h, el) => h + (el && getComputedStyle(el).position === "sticky" ? el.offsetHeight : 0), 0);
/* every category is its own progress bar: an empty track that fills as the video reaches each one of its items,
   and is full when the last one has gone by */
const mTrkDefs = () => (cwOn() ? [M_TRK[0], M_TRK[1], { key: "r", label: "Outside record", about: "what outside reporting and analysis say about each statement", cats: () => S.cw.d.agg.outside_ledger.map((l) => [l.key, l.label, CW_STAND_COLOR[l.key], l.short]), items: (D) => D.sts.map((s) => [s.start, D.attr[s.sid].outside]) }] : M_TRK);
function mTrackInit() {
  const D = mData(), el = $("#m-trk");
  if (!el || (el.dataset.ready && D.trk)) return;  // rebuilt whenever the data cache has been reset (counterweights toggle)
  el.dataset.ready = "1";
  D.trk = mTrkDefs().map((T) => { const items = T.items(D), tot = {}; items.forEach(([, k]) => { tot[k] = (tot[k] || 0) + 1; }); return { ...T, items, tot, cats: T.cats().filter(([k]) => tot[k]), n: items.length }; });
  el.innerHTML = D.trk.map((T) => `<div class="trk" role="img" id="trk-${T.key}"><div class="trk-l"><span><b>${T.label}</b><em>: ${T.about}</em></span><i class="trk-n"></i></div>
    <div class="trk-cats">${T.cats.map(([k, , color, short]) => `<div class="cat" style="--c:${color};--w:${T.tot[k]}" data-k="${k}"><span class="cat-l">${esc(short)}</span><span class="cat-bar"><u></u><b class="cat-n"></b></span></div>`).join("")}</div></div>`).join("");
}
/* a part is as wide as its share of the total, so its count (inside the bar) and its name (above it, on wide screens)
   are shown only where they fit; a part too small for either still has them in its hover. */
function mTrackFit() {
  const D = mData();
  if (!D.trk) return;
  D.trk.forEach((T) => T.cats.forEach(([k]) => {
    const cat = document.querySelector(`#trk-${T.key} .cat[data-k="${k}"]`), l = cat.querySelector(".cat-l"), n = cat.querySelector(".cat-n"), was = n.textContent;
    cat.classList.remove("l-none", "n-none");
    if (l.scrollWidth > l.clientWidth + 1) cat.classList.add("l-none");          // the name above the part
    n.textContent = `${T.tot[k]}/${T.tot[k]}`;                                    // the count inside it: measure the widest it will ever be
    if (n.offsetWidth > cat.clientWidth - 6) cat.classList.add("n-none");
    n.textContent = was;
  }));
}
function mTrackTick(t) {
  const D = mData();
  if (!D.trk) return;
  D.trk.forEach((T) => {
    const c = {}; let n = 0;
    T.items.forEach(([at, k]) => { if (at <= t + 0.5) { c[k] = (c[k] || 0) + 1; n++; } });
    const sig = T.cats.map(([k]) => c[k] || 0).join(","), el = document.getElementById(`trk-${T.key}`);
    if (!el || el.dataset.sig === sig) return;
    el.dataset.sig = sig;
    el.querySelector(".trk-n").textContent = `${n} of ${T.n}`;
    el.setAttribute("aria-label", `${T.label}, so far: ${T.cats.map(([k, label]) => `${label} ${c[k] || 0} of ${T.tot[k]}`).join("; ")}.`);
    T.cats.forEach(([k, label]) => {
      const cat = el.querySelector(`.cat[data-k="${k}"]`), have = c[k] || 0;
      cat.querySelector("u").style.width = `${(have / T.tot[k]) * 100}%`;
      cat.querySelector(".cat-n").textContent = `${have}/${T.tot[k]}`;
      cat.classList.toggle("done", have === T.tot[k]);
      cat.dataset.tip = `<b>${esc(T.label)}</b><div>${esc(label)}</div><span>${have} of ${T.tot[k]} so far${have === T.tot[k] ? " (all of them)" : `; ${T.tot[k] - have} still to come`}</span>`;
    });
  });
}

/* ---------------------------------------------------------------- "what Huang has talked about": a small button on the video
   The button sits in the top right corner of the video (just under YouTube's own buttons). It opens a see-through panel
   over the video listing the topics of the hearing, each with a bar that fills as the video reaches Huang's statements
   on it. Kept off the page itself so the main view stays uncluttered. */
document.querySelector("#dock .player-frame").insertAdjacentHTML("beforeend", `<button id="m-topbtn" class="m-ovbtn" aria-expanded="false" aria-controls="m-top" aria-label="What Huang has talked about so far" title="What Huang has talked about">
    <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M3 10v4a1 1 0 0 0 1 1h2l1.2 4.3a1 1 0 0 0 1 .7h1.4a1 1 0 0 0 1-1.3L9.5 15H11l6.6 3.4a1 1 0 0 0 1.4-.9V6.5a1 1 0 0 0-1.4-.9L11 9H4a1 1 0 0 0-1 1z" fill="currentColor"/><path d="M21.5 9.2v5.6" stroke="currentColor" stroke-width="2" stroke-linecap="round" fill="none"/></svg></button>
  <div id="m-top" class="m-ov" hidden role="region" aria-label="What Huang has talked about so far"></div>`);
const Topics = {
  open() { const el = $("#m-top"); Menu.close(); el.hidden = false; el.dataset.sig = ""; $("#m-topbtn").setAttribute("aria-expanded", "true"); this.tick(S.m.t || 0); },
  close() { $("#m-top").hidden = true; $("#m-topbtn").setAttribute("aria-expanded", "false"); },
  toggle() { if ($("#m-top").hidden) this.open(); else this.close(); },
  tick(t) {
    const el = $("#m-top");
    if (!el || el.hidden) return;
    const D = mData(), tot = {}, c = {};
    D.sts.forEach((s) => { tot[s.topic] = (tot[s.topic] || 0) + 1; if (s.start <= t + 0.5) c[s.topic] = (c[s.topic] || 0) + 1; });
    const rows = Object.entries(tot).sort((p, q) => q[1] - p[1]), said = Object.values(c).reduce((p, q) => p + q, 0);
    const sig = rows.map(([k]) => c[k] || 0).join(",");
    if (el.dataset.sig === sig) return;
    el.dataset.sig = sig;
    const themes = (S.d.themes || []).map((th) => th.key);
    el.innerHTML = `<div class="m-ov-head"><b>What Huang has talked about</b><span>${said} of ${D.sts.length} statements so far</span><button class="m-ov-x" data-mtop-close aria-label="Close" title="Close">✕</button></div>`
      + rows.map(([k, n]) => `<div class="m-ov-row" title="${c[k] || 0} of ${n} statements so far"><span>${esc(S.T[k]?.label || titleCase(k))}</span>
        <i style="--c:var(--s${Math.max(0, themes.indexOf(S.T[k]?.theme)) + 1})"><u style="width:${((c[k] || 0) / n) * 100}%"></u></i><b>${c[k] || 0}/${n}</b></div>`).join("");
  },
};

/* ---------------------------------------------------------------- the timeline's bars: hover for a summary, click for everything
   Hovering a bar shows what it is (in the senators view: who, when, and the grades for the interaction). Clicking it
   jumps the video to that point and opens a panel over the cards with everything about it; the video stays in view. */
function mSegAt(t) {
  const D = mData(), L = mLens(S.m.lenses[0]), dist = (g) => (t < g.s ? g.s - t : t > g.e ? t - g.e : 0);
  let best = null, bd = Infinity;
  L.segs.forEach((g) => { const d = dist(g); if (d < bd) { bd = d; best = g; } });
  return best && bd <= D.dur * (L.kind === "tick" ? 0.007 : 0.003) ? best : null;
}
const mSenGrades = (name) => mData().v.metrics?.by_questioner?.[name]?.grades || {};
function mSegTip(g) {
  const D = mData(), M = S.m, L = mLens(M.lenses[0]);
  if (g.tick) { const s = g.sts[0], c = L.cats.find((k) => k.key === g.cat); return `<b>${ts(s.start)} · grade ${s.grade} · ${esc(titleCase(s.type))}</b><div>“${esc(s.quote.length > 170 ? s.quote.slice(0, 170) + "…" : s.quote)}”</div><span>${c ? esc(c.full || c.label) + " · " : ""}click for everything about this statement</span>`; }
  if (g.qid) { const x = S.QA[g.qid], a = M_ANSWER[mAnswerKey(x)]; return `<b>${esc(x.questioner)} · ${ts(x.q_start)}</b><div>${esc(x.question)}</div><span>Question graded ${x.q_grade || "–"} · ${esc(a[2])} · click for the exchange</span>`; }
  if (g.cat === "opening") return `<b>Huang’s opening statement</b><div>${ts(g.s)}–${ts(g.e)}</div><span>${g.sts.length} statements · click to list them</span>`;
  const q = D.who[g.cat] || {}, G = mSenGrades(g.cat), n = D.qa.filter((x) => x.questioner === g.cat).length;
  return `<b>${esc(g.cat)}${q.affiliation ? " · " + esc(q.affiliation) : ""}</b><div>${ts(g.s)}–${ts(g.e)} · ${n} turns</div><span>Questions ${G.questions || "–"} · Huang’s answers ${G.answers || "–"} · the interaction ${G.interaction || "–"}${G.answerable ? ` · answered ${G.answered} of ${G.answerable}` : ""}${q.tone_score != null ? ` · tone ${q.tone_score > 0 ? "+" : ""}${(+q.tone_score).toFixed(1)}` : ""}. Click for everything.</span>`;
}

document.body.insertAdjacentHTML("beforeend", `<div id="mseg" class="popup beside" hidden role="dialog" aria-labelledby="mseg-title">
  <div class="popup-card sheet"><div class="popup-head sheet-head"><span id="mseg-play"></span><b id="mseg-title"></b><button class="btn sheet-x" data-mseg-close aria-label="Close" title="Close">✕</button></div><div class="sheet-body" id="mseg-body"></div></div></div>`);
const Seg = {
  open(title, html, play) {
    const el = $("#mseg"), dock = $("#dock");
    Menu.close();
    $("#mseg-play").innerHTML = play ? `<button class="mplay icon" data-mseek="${play.t}" title="${esc(play.tip)}" aria-label="${esc(play.tip)}"><span aria-hidden="true">▶</span></button>` : "";
    $("#mseg-title").textContent = title;
    $("#mseg-body").innerHTML = html;
    // the panel covers the cards, never the video: beside it on a wide screen, under it on an upright phone
    if (mWide()) { const r = dock.getBoundingClientRect(); el.style.paddingLeft = `${Math.round(r.right + 8)}px`; el.style.paddingTop = `${Math.max(8, Math.round(r.top))}px`; }
    else { if (dock.getBoundingClientRect().top > mStickH() + 4) window.scrollBy(0, dock.getBoundingClientRect().top - mStickH()); el.style.paddingLeft = ""; el.style.paddingTop = `${Math.round(dock.getBoundingClientRect().bottom + 6)}px`; }
    el.hidden = false;
    $("#mseg .popup-card").scrollTop = 0;
    $("#mseg [data-mseg-close]").focus({ preventScroll: true });
  },
  close() { $("#mseg").hidden = true; },
};
const mStRow = (s) => `<a class="mseg-st" href="#mobile/${s.sid}">${gradeBox(s.grade, false, cwWas(s))}<span><b>${ts(s.start)} · ${esc(titleCase(s.type))}</b>“${esc(s.quote.length > 150 ? s.quote.slice(0, 150) + "…" : s.quote)}”</span></a>`;
function mExRow(x) {
  const a = M_ANSWER[mAnswerKey(x)], tone = x.q_tone_score <= -1.5 ? "neg" : x.q_tone_score < 0 ? "warn" : x.q_tone_score > 0 ? "pos" : "";
  return `<div class="mrel-item"><div class="metaline"><button class="play" data-mseek="${Math.max(0, x.q_start - 0.5)}" aria-label="Play from ${ts(x.q_start)}">${ts(x.q_start)}</button>${x.q_grade ? letterBox(x.q_grade, "Insight of the question", true, cwWasQ(x)) : ""}<span class="chip ${tone}">${esc(titleCase(x.q_tone))}</span><span class="chip" style="background:color-mix(in srgb, ${a[1]} 26%, transparent);color:var(--ink)">${esc(a[0])}</span></div>
    <p><b>${esc(x.question)}</b></p>${x.answer ? `<p class="note">${esc(x.answer)}</p>` : ""}</div>`;
}
function mSenatorSheet(name) {
  Seg.re = () => mSenatorSheet(name);
  const D = mData(), q = D.who[name] || {}, G = mSenGrades(name), xs = D.qa.filter((x) => x.questioner === name), sts = D.sts.filter((s) => D.attr[s.sid].senator === name);
  const runs = mLens("senator").segs.filter((r) => r.cat === name), c = {};
  xs.forEach((x) => { const k = mAnswerKey(x); c[k] = (c[k] || 0) + 1; });
  const fact = (k, v) => (v == null || v === "" ? "" : `<div><dt>${k}</dt><dd>${v}</dd></div>`), para = (k, v) => (v ? `<p><b>${k}</b> ${esc(typeof v === "string" ? v : v.question || v.text || JSON.stringify(v))}</p>` : "");
  Seg.open(`${name}${q.affiliation ? " · " + q.affiliation : ""}`, `
    <div class="row"><button class="btn" data-mseg-filter="${esc(name)}">Show only these ${sts.length} cards</button></div>
    <p class="small muted">${runs.map((r) => `${ts(r.s)}–${ts(r.e)}`).join(" and ")} · ${xs.length} turns${q.role ? " · " + esc(q.role) : ""}</p>
    ${G.turns ? `<div class="trio"><div>${letterBox(G.questions)}<span><b>Their questions</b><i>insight ${(+G.questions_score).toFixed(1)} of 5 · ${G.real_questions} of ${G.turns} turns were questions</i></span></div>
      <div>${letterBox(G.answers)}<span><b>Huang’s answers</b><i>${G.answerable ? `answered ${G.answered} of ${G.answerable}, ${G.direct} directly` : "no question Huang could answer"}</i></span></div>
      <div>${letterBox(G.interaction)}<span><b>The interaction</b><i>what it produced, 0 to 1: ${(+G.interaction_score).toFixed(2)}</i></span></div></div>` : ""}
    <div class="bar" title="How Huang answered this senator">${Object.entries(M_ANSWER).filter(([k]) => c[k]).map(([k, [label, color]]) => `<i style="flex:${c[k]};background:${color}" title="${esc(label)}: ${c[k]}"></i>`).join("")}</div>
    <dl class="md-facts">${fact("Tone toward Huang", q.tone_score != null ? `${q.tone_score > 0 ? "+" : ""}${(+q.tone_score).toFixed(1)} (−2 hostile to +2 admiring)` : "")}${fact("Difficulty", q.challenge != null ? dots(Math.round(q.challenge)) : "")}${fact("Quality", q.quality != null ? dots(Math.round(q.quality)) : "")}
      ${Object.entries(M_ANSWER).filter(([k]) => c[k]).map(([k, [label]]) => fact(esc(label), c[k])).join("")}</dl>
    ${para("How they questioned.", q.style)}${para("What they asked about.", q.focus)}${para("What it produced.", q.what_they_got)}${para("How Huang behaved.", q.huang_demeanor)}${para("Their best question.", q.best_question)}
    <section><h3>Every exchange (${xs.length})</h3>${xs.map(mExRow).join("")}</section>
    ${sts.length ? `<section><h3>Huang’s statements here (${sts.length})</h3>${sts.map(mStRow).join("")}</section>` : ""}`, { t: runs[0] ? runs[0].seek : 0, tip: "Play from first question" });
}
function mTurnSheet(x) {
  Seg.re = () => mTurnSheet(S.QA[x.qid]);
  const D = mData(), q = D.who[x.questioner] || {}, a = M_ANSWER[mAnswerKey(x)], sts = D.byQ[x.qid] || [];
  const fact = (k, v) => (v == null || v === "" ? "" : `<div><dt>${k}</dt><dd>${v}</dd></div>`);
  Seg.open(`${x.questioner}${q.affiliation ? " · " + q.affiliation : ""} · ${ts(x.q_start)}`, `
    <div class="row"><button class="btn" data-mseg-sen="${esc(x.questioner)}">Everything from this senator</button></div>
    <section><h3>The question</h3><p><b>${esc(x.question)}</b></p>${x.q_quote ? `<div class="quote q">${esc(x.q_quote)}</div>` : ""}
      <dl class="md-facts">${fact("Question grade", x.q_grade ? `${letterBox(x.q_grade, "", true)} insight ${(x.insight ?? 0).toFixed(1)} of 5` : "")}${fact("Tone", esc(titleCase(x.q_tone)))}${fact("Form", esc(titleCase(x.q_type)))}${fact("Difficulty", dots(x.q_challenge))}${fact("Quality", dots(x.q_quality))}</dl>${cwQBlock(x, "mrel-item")}</section>
    <section><h3>How Huang answered</h3><p><span class="chip" style="background:color-mix(in srgb, ${a[1]} 26%, transparent);color:var(--ink)">${esc(a[2])}</span> ${esc(x.answer || "")}</p>${x.a_quote ? `<div class="quote q">${esc(x.a_quote)}</div>` : ""}
      <dl class="md-facts">${fact("Tone of the answer", esc(titleCase(x.a_tone)))}${fact("Pause before answering", x.latency != null ? `${x.latency.toFixed(1)} s` : "")}${fact("Answer score", x.a_score != null ? `${x.a_score} of 1` : "no chance to answer")}</dl>${x.notable ? `<p class="note">${esc(x.notable)}</p>` : ""}</section>
    ${sts.length ? `<section><h3>Huang’s statements in this answer (${sts.length})</h3>${sts.map(mStRow).join("")}</section>` : ""}`, { t: Math.max(0, x.q_start - 0.5), tip: "Play this exchange" });
}
function mOpeningSheet(g) {
  Seg.re = null;
  Seg.open("Huang’s opening statement", `<div class="row"><button class="btn" data-mseg-filter="opening">Show only these ${g.sts.length} cards</button></div>
    <p class="small muted">${ts(g.s)}–${ts(g.e)} · prepared remarks, before any question</p><section><h3>Statements (${g.sts.length})</h3>${g.sts.map(mStRow).join("")}</section>`, { t: g.seek, tip: "Play from the start" });
}

/* a click on the bar: the video jumps to exactly that point, and the bar that was clicked opens */
function mBarTap(t) {
  const g = mSegAt(t);
  mSeek(t);
  if (!g) return;
  if (g.tick) location.hash = `#mobile/${g.sts[0].sid}`;
  else if (g.qid) mTurnSheet(S.QA[g.qid]);
  else if (g.cat === "opening") mOpeningSheet(g);
  else mSenatorSheet(g.cat);
}
/* Tooltips on a touch screen. With a mouse they follow the pointer and leave with it. A finger has no "leave", so
   after a tap a tooltip would stay put: there it gets a ✕, closes on a tap anywhere else, and goes away by itself
   after a few seconds. (app.js owns the tooltip element, TIP; this watches it for new content.) */
let mTouch = false, mTipTimer = 0;
document.addEventListener("pointerdown", (e) => {
  mTouch = e.pointerType === "touch";
  if (mTouch && !TIP.hidden && !e.target.closest(".maptip")) TIP.hidden = true;  // a tap elsewhere closes it
}, true);
document.addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") mTouch = false; }, true);  // a laptop with a touch screen: back to the mouse
new MutationObserver(() => {
  TIP.classList.toggle("touch", mTouch);
  if (!mTouch || TIP.querySelector(".tip-x")) return;
  TIP.insertAdjacentHTML("afterbegin", `<button class="tip-x" type="button" aria-label="Close">✕</button>`);
  clearTimeout(mTipTimer); mTipTimer = setTimeout(() => { TIP.hidden = true; }, 7000);
}).observe(TIP, { childList: true });
document.addEventListener("click", (e) => {
  if (e.target.closest(".tip-x")) { TIP.hidden = true; e.stopPropagation(); e.preventDefault(); return; }
  // a plain tap (no finger movement) on something that has a tooltip shows it, so a phone gets them reliably
  const src = mTouch && e.target.closest && e.target.closest("[data-tip],[data-dot]");
  if (src) src.dispatchEvent(new PointerEvent("pointermove", { bubbles: true, clientX: e.clientX, clientY: e.clientY, pointerType: "touch" }));
}, true);

// with a mouse, a tooltip leaves as soon as the pointer leaves what it describes (also when it moves straight onto the video)
document.addEventListener("pointerout", (e) => {
  const tipped = (n) => n && n.closest && n.closest("[data-tip],[data-dot],[data-mseekbar]");
  if (!mTouch && tipped(e.target) && !tipped(e.relatedTarget)) TIP.hidden = true;
});
// …and a safety net for the cases where the browser reports no leave at all (the pointer crossing into the video's frame)
setInterval(() => { if (!mTouch && !TIP.hidden && !document.querySelector("[data-tip]:hover, [data-dot]:hover, [data-mseekbar]:hover")) TIP.hidden = true; }, 400);

// hovering the bar: a summary of what is under the pointer (mouse only; on a touch screen a tap opens the panel)
document.addEventListener("mousemove", (e) => {
  const bar = e.target.closest && e.target.closest("[data-mseekbar]");
  if (mTouch || !bar || !S.d || S.route[0] !== "mobile") return;
  const r = $("#m-tl").getBoundingClientRect(), g = mSegAt(Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * mData().dur);
  if (!g) { TIP.hidden = true; return; }
  TIP.innerHTML = mSegTip(g);
  TIP.hidden = false;
  const w = TIP.offsetWidth, h = TIP.offsetHeight;
  TIP.style.left = `${Math.max(8, Math.min(window.innerWidth - w - 8, e.clientX - w / 2))}px`;
  TIP.style.top = `${r.top - h - 8 > 4 ? r.top - h - 8 : r.bottom + 8}px`;
});

function mTick(force) {
  if (!S.d || S.route[0] !== "mobile") return;
  const D = mData(), M = S.m;
  let live = false, playing = false;
  try {
    if (Player.yt && Player.loadedId === D.v.id && typeof Player.yt.getPlayerState === "function") {
      const st = Player.yt.getPlayerState(), ct = Player.yt.getCurrentTime();
      if ((st === 1 || st === 3) && ct > 0) { if (!(M.seekUntil > Date.now() && Math.abs(ct - M.seekT) > 4)) M.t = ct; live = true; }
      playing = st === 1;
      M.pst = st;
    }
  } catch (e) { /* player not ready */ }
  if (!playing) { M.playing = false; mPlayUI(false); }  // paused or stopped on the video itself: the buttons go back to play
  if (!live && !force) return;
  const t = M.t ?? 0, hx = (t / D.dur) * 1000;
  ["m-head", "m-head-bg"].forEach((id) => { const h = document.getElementById(id); if (h) { h.setAttribute("x1", hx); h.setAttribute("x2", hx); } });
  const clock = $("#m-clock"); if (clock) clock.textContent = ts(t);
  const paras = S.tr[D.key]?.paragraphs || [];
  const p = paras.find((q) => q.s <= t && t < q.e + 1.5) || paras.slice().reverse().find((q) => q.s <= t);
  const whoEl = $("#m-who");
  if (whoEl && p) { const q = D.who[p.name]; whoEl.textContent = p.name + (q?.affiliation ? ` · ${q.affiliation}` : ""); whoEl.className = p.name === "Jensen Huang" ? "j" : ""; }
  const said = D.sts.filter((s) => s.start <= t + 0.5);
  document.querySelectorAll("[data-mcount]").forEach((el) => { el.textContent = said.filter((s) => mTypeMatch(s, el.dataset.mcount)).length; });
  mTrackTick(t);
  Topics.tick(t);
  // how Huang has answered so far, as a bar: on the back of the card under the video, and beside the card counter
  const resp = $("#m-resp");
  if (resp) {
    const c = {}; let n = 0;
    D.qa.filter((x) => (x.a_start ?? x.q_end) <= t).forEach((x) => { const k = mAnswerKey(x); c[k] = (c[k] || 0) + 1; n++; });
    const own = mPicked("answer"), sig = Object.keys(M_ANSWER).map((k) => c[k] || 0).join(",") + "|" + own.join(",");
    const parts = Object.entries(M_ANSWER).filter(([k]) => c[k]);
    const words = n ? `How Huang has answered the ${n} questions so far: ${parts.map(([k, [label]]) => `${c[k]} ${label.toLowerCase()}`).join(", ")}.` : "No questions yet.";
    if (resp && resp.dataset.sig !== sig) { resp.dataset.sig = sig; resp.title = words; resp.innerHTML = `<div class="bar">${parts.map(([k, [label, color]]) => `<i style="flex:${c[k]};background:${color}" title="${esc(label)}: ${c[k]}"></i>`).join("")}</div>`; }
  }
  // the legend chip for whatever is happening at the playhead
  const nc = M.lenses.map((k) => mLens(k).at(t)), sig = nc.join("|");
  if (force || sig !== M.nowCat) { M.nowCat = sig; document.querySelectorAll('#m-menu [data-mopt="cat"]').forEach((c) => { const i = M.lenses.indexOf(c.dataset.lens); c.classList.toggle("is-now", i >= 0 && nc[i] != null && c.dataset.val === nc[i]); }); }
  // which card is "now": the last one whose question, or whose own words, have started
  let cur = null, cs = -1;
  for (const s of D.sts) { const c = D.cstart[s.sid]; if (c <= t + 0.5 && c >= cs) { cs = c; cur = s.sid; } }
  const changed = force || cur !== M.cur;
  if (changed) {
    M.cur = cur;
    document.querySelectorAll(".mcard.cur").forEach((c) => c.classList.remove("cur"));
    document.querySelectorAll(`.mcard[data-sid="${cur}"]`).forEach((c) => c.classList.add("cur"));
  }
  // the cards always follow the video. A swipe is left alone for a few seconds, then the cards return to the current one.
  const idle = Date.now() - (M.touchedAt || 0) > 4500;
  if (playing && !M.playing) mFocusCurrent();              // play was pressed (on the player, a card or the timeline)
  else if (idle && (changed || playing)) mCarouselTo(t, !force);
  M.playing = playing;
  // the play button that was pressed stops being "the one playing" once the video has moved on to a later statement
  if (M.playKey && M.playKey.startsWith("s:") && cur && cur !== M.playKey.slice(2) && S.ST[cur].start > S.ST[M.playKey.slice(2)].start + 1) M.playKey = null;
  mPlayUI(playing);
}
setInterval(() => mTick(false), 500);

/* three layouts: a phone upright (video on top, cards swiped sideways), a phone on its side, and a laptop. In the
   last two the cards are a column beside the video, scrolled up and down. On a laptop everything fits one screen. */
const mDesk = () => window.matchMedia("(orientation: landscape) and (min-height: 601px)").matches;
const mWide = () => mDesk() || window.matchMedia("(orientation: landscape) and (max-height: 600px)").matches;
/* laptop: how much height is left under the header and the title band, so the video and the cards fill exactly that */
function mFit() {
  const dock = $("#dock");
  document.body.style.setProperty("--trk-h", `${mTrkH()}px`);
  document.body.style.setProperty("--top-h", `${mTopH()}px`);
  if (!dock || !mDesk()) { document.body.style.removeProperty("--m-avail"); return; }
  document.body.style.setProperty("--m-avail", `${Math.max(380, Math.round(window.innerHeight - (dock.getBoundingClientRect().top + window.scrollY) - 12))}px`);
}
/* an upright phone: everything under the video is static. The cards (or a statement's page) fill exactly the space
   left under the video and its timeline, so the page ends there and nothing can slide up underneath the video; a long
   card, or the statement's page, scrolls inside itself. The stylesheet does the sizing from these measurements, in
   units that follow the phone's toolbars as they hide and show. */
function mFitCards() {
  const car = $("#m-car"), dock = $("#dock"), body = $(".m-body"), st = document.body.style;
  st.removeProperty("--card-h");
  if (!dock || mWide()) { document.body.classList.remove("m-fill"); return; }
  st.setProperty("--dock-h", `${dock.offsetHeight}px`);
  st.setProperty("--chips-h", `${car && body ? Math.max(0, Math.round(car.getBoundingClientRect().top - body.getBoundingClientRect().top)) : 0}px`);
  document.body.classList.add("m-fill");
}
const mVert = (car) => getComputedStyle(car).flexDirection === "column";
/* where the carousel must be scrolled to for a card to be the one in view: centred when sideways, at the top when stacked */
const mCardAt = (car, card) => (mVert(car) ? card.offsetTop : card.offsetLeft - (car.clientWidth - card.clientWidth) / 2);
function mCarouselToCard(car, card, smooth) {
  const v = mVert(car), want = mCardAt(car, card), now = v ? car.scrollTop : car.scrollLeft;
  if (Math.abs(want - now) < 3) return;
  // glide to a neighbouring card; jump straight to a distant one
  const near = Math.abs(want - now) < (v ? car.clientHeight : car.clientWidth) * 2.5;
  car.scrollTo({ [v ? "top" : "left"]: want, behavior: smooth && near ? "smooth" : "auto" });
}
function mCarouselTo(t, smooth) {
  const car = $("#m-car");
  if (!car) return;
  const cards = [...car.querySelectorAll(".mcard")];
  let target = null, cs = -1;
  for (const c of cards) { const v = +c.dataset.start; if (v <= t + 0.5 && v >= cs) { cs = v; target = c; } }
  target = target || cards[0];
  if (!target) return;
  mCarouselToCard(car, target, smooth);
  mPos();
}
function mPos() {
  const car = $("#m-car"), pos = $("#m-pos");
  if (!car || !pos) return;
  const cards = [...car.querySelectorAll(".mcard")], now = mVert(car) ? car.scrollTop : car.scrollLeft;
  let best = 0, bd = 1e9;
  cards.forEach((c, i) => { const d = Math.abs(mCardAt(car, c) - now); if (d < bd) { bd = d; best = i; } });
  pos.textContent = cards.length ? `${best + 1} of ${cards.length}` : "";
}
/* playback started: put the current card in view at once, and bring the cards up to the video */
function mFocusCurrent() {
  const M = S.m, car = $("#m-car"), dock = $("#dock");
  if (!car || !dock) return;
  M.touchedAt = 0;
  mCarouselTo(M.t || 0, false);  // placed at once: two animated scrolls started together can cancel each other
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const delta = mWide() ? $(".m-body").getBoundingClientRect().top - (mStickH() + 6) : car.getBoundingClientRect().top - (mStickH() + dock.offsetHeight + 6);
  if (delta > 4 && !mDesk()) window.scrollBy({ top: delta, behavior: calm ? "auto" : "smooth" });  // (on a laptop everything is already on screen)
}

/* a touch on the cards pauses following for a few seconds (see mTick) */
function mBindDeck() {
  const car = $("#m-car");
  if (!car) return;
  const touched = () => { S.m.touchedAt = Date.now(); };
  mFitCards();
  // every card is the same size: the ones whose text does not fit get the fade and the "Show the rest" button
  car.querySelectorAll(".mcard").forEach((c) => { const clip = c.querySelector(".mcard-clip"); c.classList.toggle("over", c.classList.contains("open") || clip.scrollHeight > clip.clientHeight + 4); });
  ["touchstart", "touchmove", "pointerdown", "wheel"].forEach((ev) => car.addEventListener(ev, touched, { passive: true }));
  let deb; car.addEventListener("scroll", () => { clearTimeout(deb); deb = setTimeout(mPos, 80); }, { passive: true });
  // back from a statement's page: show the card that was opened; otherwise the card at the video's position
  const back = S.m.backSid && [...car.querySelectorAll(".mcard")].find((c) => c.dataset.sid === S.m.backSid);
  S.m.backSid = null;
  if (back) { mCarouselToCard(car, back, false); S.m.touchedAt = Date.now(); mPos(); } else mCarouselTo(S.m.t || 0, false);
}
function mDeckRefresh() {
  const body = $(".m-body");
  if (!body) return;
  body.innerHTML = mDeck();
  mBindDeck();
  mTick(true);
}
/* if the reader has scrolled down into the cards, bring their top back up to just under the video */
function mSnapDeck() {
  const body = $(".m-body"), dock = $("#dock");
  if (!body || !dock) return;
  const top = body.getBoundingClientRect().top, under = mWide() ? mStickH() + 6 : dock.getBoundingClientRect().bottom + 8;
  if (top < under && !mDesk()) window.scrollBy(0, top - under);
}

function mAfterRender() {
  const D = mData(), M = S.m, detail = !!$(".md");
  if (M.t == null) M.t = Math.max(0, (D.sts[0]?.start || 0) - 3);
  if (!S.tr[D.key]) fetch(`data/transcripts/${D.key}.json`).then((r) => r.json()).then((j) => { S.tr[D.key] = j; if (S.route[0] === "mobile") { if ($(".md")) { const y = window.scrollY; render(); window.scrollTo(0, y); } else mRenderNow(); } }).catch(() => { S.tr[D.key] = { paragraphs: [] }; });
  if (!Player.yt || Player.loadedId !== D.v.id) Player.cue(D.key, M.t); else mRenderNow();
  Menu.close();
  mTrackInit();
  mFit();
  mTrackFit();
  mFitCards();
  if (detail) {  // a statement's page starts right under the video (beside it, on a wide screen)
    if (M.backY == null) M.backY = M.lastY ?? 0;
    M.backSid = S.route[1];
    if (mDesk()) { window.scrollTo(0, 0); $(".md").scrollTop = 0; } else { window.scrollTo(0, window.scrollY + $("#dock").getBoundingClientRect().top - mStickH()); $(".md").scrollTop = 0; }
    mTick(true);
    return;
  }
  mBindDeck();
  mTick(true);
  if (M.backY != null) { window.scrollTo(0, M.backY); M.backY = null; }
}

/* ---------------------------------------------------------------- counterweights toggle: reset and redraw in place */
function mCardInView() {
  const car = $("#m-car");
  if (!car) return null;
  const vert = mVert(car), at = vert ? car.scrollTop : car.scrollLeft + car.clientWidth / 2;
  let best = null, bd = Infinity;
  car.querySelectorAll(".mcard").forEach((c) => { const d = Math.abs((vert ? c.offsetTop : c.offsetLeft + c.clientWidth / 2) - at); if (d < bd) { bd = d; best = c; } });
  return best ? best.dataset.sid : null;
}
/* everything the hearing view derived from the grades is thrown away; lens choices that exist only with counterweights go too */
function mCwReset() {
  const M = S.m;
  M.data = null;
  M.nowCat = undefined;
  if (!cwOn()) {
    M.lenses = M.lenses.filter((k) => k !== "outside" && k !== "disputed");
    if (!M.lenses.length) M.lenses = ["senator"];
    delete M.pick.outside;
    delete M.pick.disputed;
  }
}
function mCwRedraw() {
  const M = S.m, md = $(".md"), y = window.scrollY, mdTop = md ? md.scrollTop : 0, inView = mCardInView();
  const seg = !$("#mseg").hidden && Seg.re ? { re: Seg.re, top: $("#mseg .popup-card").scrollTop } : null;
  const info = !$("#minfo").hidden;
  if (inView && inView !== M.cur) M.backSid = inView;  // a card the reader had swiped to stays in view
  Seg.close();
  render();  // -> mAfterRender: no player call is made while the hearing video is loaded
  window.scrollTo(0, y);
  if ($(".md")) $(".md").scrollTop = mdTop;
  if (seg) { seg.re(); $("#mseg .popup-card").scrollTop = seg.top; }
  if (info) Info.open();
}

/* ---------------------------------------------------------------- pop-up player for references */
document.body.insertAdjacentHTML("beforeend", `<div id="popup" class="popup" hidden role="dialog" aria-modal="true" aria-label="Reference clip">
  <div class="popup-card">
    <div class="popup-head"><div><b id="popup-title"></b><span id="popup-sub" class="mono"></span></div><button class="btn sheet-x" data-popup-close aria-label="Close the clip" title="Close">✕</button></div>
    <div class="player-frame"><div id="yt2"></div></div>
    <p id="popup-quote" class="popup-quote"></p>
    <div class="row"><button class="btn primary" data-popup-resume>Back to the hearing ▶</button><a class="btn" id="popup-link" target="_blank" rel="noopener">Open on YouTube ↗</a></div>
  </div></div>`);
const Popup = {
  yt: null, clip: null, watch: null, loadedId: null,
  play(clip) {
    this.clip = clip;
    try { if (Player.yt && Player.yt.pauseVideo) Player.yt.pauseVideo(); } catch (e) { /* main player not ready */ }
    const v = vidOf(clip.video);
    if (!v) return;
    if (clip.tone) $("#popup").dataset.tone = clip.tone; else $("#popup").removeAttribute("data-tone");
    $("#popup").hidden = false;
    $("#popup-title").textContent = `${clip.who || "Jensen Huang"} · ${v.label}`;
    $("#popup-sub").textContent = `${fmtDate(v.date)} · ${ts(clip.start)}${clip.end ? "–" + ts(clip.end) : ""}`;
    if (clip.tone) $("#popup-sub").insertAdjacentHTML("afterbegin", cwTagFor(clip.tone) + " ");  // an outside voice: say so in a word, not only by colour
    $("#popup-quote").textContent = clip.quote ? `“${clip.quote}”` : "";
    $("#popup-link").href = ytLink(clip.video, clip.start);
    if (!Player.api) return;  // YouTube script unavailable: the link above still works
    const id = v.id, opts = { videoId: id, startSeconds: Math.max(0, clip.start) };
    if (!this.yt) {
      this.loadedId = id;
      this.yt = new YT.Player("yt2", { videoId: id, playerVars: { autoplay: 1, start: Math.floor(opts.startSeconds), rel: 0, playsinline: 1, modestbranding: 1 }, events: { onReady: (e) => { e.target.loadVideoById(opts); this.arm(); }, onError: () => { $("#popup-quote").textContent = `${$("#popup-quote").textContent} (This clip cannot be played here; use “Open on YouTube”.)`; } } });
    } else if (typeof this.yt.loadVideoById === "function") {
      if (this.loadedId === id) { this.yt.seekTo(opts.startSeconds, true); this.yt.playVideo(); } else { this.loadedId = id; this.yt.loadVideoById(opts); }
      this.arm();
    }
  },
  arm() {
    clearInterval(this.watch);
    const c = this.clip;
    if (!c || !c.end) return;
    let started = false;
    this.watch = setInterval(() => { try { const t = this.yt.getCurrentTime(); if (t >= c.start - 1 && t < c.end) started = true; if (started && t >= c.end) { this.yt.pauseVideo(); clearInterval(this.watch); } } catch (e) { /* not ready */ } }, 150);
  },
  close(resume) {
    clearInterval(this.watch);
    try { if (this.yt && this.yt.pauseVideo) this.yt.pauseVideo(); } catch (e) { /* not ready */ }
    $("#popup").hidden = true;
    if (resume) { try { Player.yt.playVideo(); } catch (e) { /* main player not ready */ } }
  },
};

/* ---------------------------------------------------------------- events */
document.addEventListener("click", (e) => {
  if (e.target.id === "popup" || e.target.closest("[data-popup-close]")) { Popup.close(false); return; }
  if (e.target.closest("[data-popup-resume]")) { Popup.close(true); return; }
  if (e.target.id === "minfo" || e.target.closest("[data-minfo-close]")) { Info.close(); return; }
  if (e.target.closest("[data-mseg-close]")) { Seg.close(); return; }
  if (e.target.closest("[data-mtop-close]")) { Topics.close(); return; }
  if (e.target.closest("#m-topbtn")) { Topics.toggle(); return; }
  if (S.route[0] !== "mobile") return;
  if (e.target.closest("[data-minfo]")) { Info.open(); return; }
  const sf = e.target.closest("[data-mseg-filter]");  // from a senator's panel: show only that senator's cards
  if (sf) { S.m.lenses = ["senator"]; S.m.pick.senator = [sf.dataset.msegFilter]; Seg.close(); mApplyPicks(); return; }
  const ss = e.target.closest("[data-mseg-sen]");
  if (ss) { mSenatorSheet(ss.dataset.msegSen); return; }
  const M = S.m;
  if (Menu.kind && !e.target.closest("#m-menu") && !e.target.closest("[data-mdd]")) Menu.close();  // a tap anywhere else closes an open dropdown
  const pb = e.target.closest("[data-mplay]");
  if (pb) { mPlayToggle(`s:${pb.dataset.mplay}`, mFrom(S.ST[pb.dataset.mplay])); return; }
  const seek = e.target.closest("button[data-mseek]");
  if (seek) { if (seek.closest("#minfo")) { Info.close(); mSeek(+seek.dataset.mseek); } else mPlayToggle(`t:${seek.dataset.mseek}`, +seek.dataset.mseek); return; }
  const fb = e.target.closest("[data-mflip]");
  if (fb) {
    Menu.close(); M.flipped = !M.flipped;
    const f = $("#m-flip"); if (f) f.classList.toggle("flipped", M.flipped);
    fb.textContent = `${M.flipped ? "Timeline" : "Totals"} ⟲`; fb.setAttribute("aria-label", M.flipped ? "Flip back to the timeline" : "Flip to the running totals");
    return;
  }
  // the timeline: jump the video to exactly the point that was tapped
  const bar = e.target.closest("[data-mseekbar]");
  if (bar) { const r = $("#m-tl").getBoundingClientRect(); mBarTap(Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * mData().dur); return; }
  // the two dropdowns: one category at a time; any number of its values (that menu stays open until Done, a tap elsewhere or Escape)
  const dd = e.target.closest("[data-mdd]");
  if (dd) { Menu.toggle(dd.dataset.mdd); return; }
  if (e.target.closest("[data-mdone]")) { Menu.close(true); return; }
  const opt = e.target.closest("[data-mopt]");
  if (opt) {
    if (opt.dataset.mopt === "lens") { M.lenses = [opt.dataset.lens]; Menu.close(true); mPaintBar(); mTick(true); }  // one category: choose and close
    else mToggleVal(opt.dataset.lens, opt.dataset.val);                                                                   // values: tick as many as you like
    return;
  }
  const un = e.target.closest("[data-munpick]");
  if (un) { const k = un.dataset.munpick; M.pick[k] = mPicked(k).filter((x) => x !== un.dataset.val); if (!M.pick[k].length) delete M.pick[k]; mApplyPicks(); return; }
  if (e.target.closest("[data-mclear]")) { M.pick = {}; mApplyPicks(); return; }
  const ex = e.target.closest("[data-mexpand]");
  if (ex) {
    const card = ex.closest(".mcard"), on = !M.open.has(ex.dataset.mexpand);
    on ? M.open.add(ex.dataset.mexpand) : M.open.delete(ex.dataset.mexpand);
    card.classList.toggle("open", on); ex.setAttribute("aria-expanded", on); ex.textContent = on ? "Show less ▴" : "Show the rest ▾";
    M.touchedAt = Date.now();
    return;
  }
  // a tap on a card (not on one of its buttons) opens the statement's own page
  const card = e.target.closest(".m-carousel .mcard");
  if (card && !e.target.closest("button, a")) { location.hash = `#mobile/${card.dataset.sid}`; return; }
});
// remember where the reader was in the cards, so "All cards" comes back to the same place
document.addEventListener("click", (e) => { const a = e.target.closest('a[href^="#mobile/"], .m-carousel .mcard'); if (a && S.route[0] === "mobile" && !S.route[1]) S.m.lastY = window.scrollY; }, true);
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") { if (!$("#m-top").hidden) { Topics.close(); return; } if (!$("#mseg").hidden) { Seg.close(); return; } if (Menu.kind) Menu.close(true); else if (!$("#popup").hidden) Popup.close(false); else Info.close(); return; }
  if (Menu.kind && (e.key === "ArrowDown" || e.key === "ArrowUp")) {  // arrow keys move through an open dropdown
    const o = [...document.querySelectorAll("#m-menu .m-opt")], i = o.indexOf(document.activeElement);
    e.preventDefault(); (o[(i + (e.key === "ArrowDown" ? 1 : -1) + o.length) % o.length] || o[0]).focus();
    return;
  }
  if (e.key !== "Tab" || $("#minfo").hidden) return;  // keep keyboard focus inside the open sheet
  const f = [...$("#minfo").querySelectorAll("button, a[href]")], first = f[0], last = f[f.length - 1];
  if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
  else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
});
window.addEventListener("hashchange", () => Info.close());
window.addEventListener("hashchange", () => { Menu.close(); Seg.close(); });
/* A phone reports a "resize" every time its toolbars slide in or out, which happens while scrolling: only the height
   changes then, and nothing here should move. A real change (turning the phone, resizing a window) changes the width. */
let mLastW = window.innerWidth;
window.addEventListener("resize", () => {
  if (!S.d || S.route[0] !== "mobile") return;
  const toolbarsOnly = mTouch && window.innerWidth === mLastW;
  mLastW = window.innerWidth;
  if (toolbarsOnly) return;
  Menu.close(); mFit(); mTrackFit(); mFitCards(); mCarouselTo(S.m.t || 0, false);
});
if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (S.d && S.route[0] === "mobile") mTrackFit(); });  // turning the phone re-places the cards
document.addEventListener("toggle", (e) => { if (e.target.classList && e.target.classList.contains("m-sub")) { S.m.subOpen = e.target.open; mFit(); } }, true);  // remember whether the sub-grades are open
window.addEventListener("blur", () => Menu.close());  // a tap on the video (another frame) never reaches this page as a click
