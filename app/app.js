/* HuangJury (Jensen Under Oath) — single-page app. No build step, no framework.
   Data: data/data.json (statements, Q&A, conflicts, topics, profile) + data/transcripts/<key>.json */
"use strict";

const $ = (sel, el = document) => el.querySelector(sel);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const ts = (sec) => {
  sec = Math.max(0, Math.floor(sec || 0));
  const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
  return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
};
const fmtDate = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });
const monthYear = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("en-US", { year: "numeric", month: "short" });
const pct = (x) => `${Math.round((x || 0) * 100)}%`;
const titleCase = (s) => String(s || "").replace(/[-_]/g, " ").replace(/^\w/, (c) => c.toUpperCase());
const by = (k, dir = 1) => (a, b) => (a[k] > b[k] ? dir : a[k] < b[k] ? -dir : 0);

const S = { d: null, V: {}, ST: {}, QA: {}, T: {}, clips: [], f: {}, lim: {}, tr: {}, route: ["overview"] };
/* Counterweights (see the block further down): outside videos are kept in S.CV, never in S.d.videos, and the
   overlay with its two sets of grades in S.cw. With no overlay, or the toggle off, the app is as it always was. */
S.CV = {};
S.cw = { ready: false, on: false, d: null, base: null, alt: null };
/* The reader's on/off button for counterweights. false (owner, 5 December 2026): no button, and every visit is
   counterweighted. true brings back the scales button in the header, the remembered choice and the wording about
   switching. Both sets of grades are loaded either way (S.cw.base, S.cw.alt) and cwSet() still works. */
const CW_SWITCH = false;
const cwOn = () => S.cw.ready && S.cw.on;
const vidOf = (key) => S.V[key] || S.CV[key] || null;

/* Counterweights, in words: one definition per term, used by the tooltips and by the guide (#help), so the two
   never drift apart. Text only; nothing here changes a grade. */
const cwTip = (html) => ` data-tip="${esc(html)}"`;
const CW_HELP = {
  relation: {
    contradicts: "The point asserts a specific fact that cannot be true if Huang’s statement is true. The strongest link there is.",
    undermines: "The point does not flatly conflict with the statement but, if true, makes it hard to believe or takes away what it rests on.",
    disputes: "The speaker rejects or doubts the statement without giving a fact or a reason that bears on it. It counts lightly, and never as reporting.",
    supports: "The point asserts a fact or gives a reason that backs the statement. It raises the grade. Huang’s own side (NVIDIA, its lawyers and spokespeople) never counts as support.",
    background_against: "Reviewers found that the point does not conflict with the statement, but two further readers each judged that, if true, it sits badly with it. It counts lightly: as analysis, at the weight of a dispute. Background alone can cost at most one letter.",
    background_for: "Reviewers found that the point does not by itself back the statement, but two further readers each judged that, if true, it makes the statement more believable. It counts lightly, as analysis.",
    context: "On the same matter, with no bearing on whether the statement is true. It is listed so the reader has it; it never changes a grade.",
  },
  q_relation: {
    backs_premise: "The point asserts what the question takes for granted. If it comes from reporting or records it raises the question’s grade.",
    undercuts_premise: "The point contradicts what the question takes for granted. From an independent source this lowers the question’s grade.",
    same_issue: "The point is about the matter the question raises, without bearing on what the question asserts.",
  },
  standing: {
    reporting_contradicts: "At least one independent report or record asserts a fact that cannot be true if the statement is.",
    reporting_undermines: "At least one independent report or record makes the statement hard to believe, without flatly conflicting with it.",
    analysis_disputes: "Expert analysis or reasoning from public facts cuts against the statement; no reporting or record does.",
    background_against: "Nothing outside conflicts with the statement, but background reporting sits badly with it. Counted lightly.",
    mixed: "Outside reporting or analysis carries weight on both sides of the statement.",
    reporting_backs: "At least one independent report or record backs the statement and nothing of weight cuts against it.",
    analysis_backs: "Expert analysis or reasoning from public facts backs the statement and nothing of weight cuts against it.",
    background_for: "Nothing outside backs the statement directly, but background reporting sits well with it. Counted lightly.",
    commentary_only: "Only opinion has been voiced against it: disbelief or ridicule with no stated basis. Shown and counted, but it never changes a letter.",
    none: "None of the outside videos carries a point that reviewers matched to this statement with any weight. Its grade is the grade as is.",
  },
  basis: {
    cites_record: "The speaker points to a document, filing, law, court record or on-the-record official statement. Counts as reporting and records, at full weight.",
    own_reporting: "The speaker’s own or their newsroom’s reporting. Counts as reporting and records when it comes from a news report, broadcast or documentary; from a commentary channel it counts as analysis.",
    relayed_reporting: "The speaker passes on reporting by a named outlet or person. Counts as reporting, at reduced weight, and once per original report however many channels repeat it. With no named source it counts as opinion.",
    stated_fact: "A checkable fact stated flatly with no source given. Counts as reporting only from a newsroom; otherwise as weak analysis.",
    expert_analysis: "A reasoned assessment by someone presented with relevant expertise. Counts as analysis.",
    inference: "The speaker’s own reasoning from stated facts. Counts as analysis, at half weight.",
    opinion: "Assertion, disbelief or ridicule with no stated basis. Shown and counted; never changes a letter by itself.",
    rhetorical: "A joke, flourish or sarcasm. Never counts.",
    prediction: "A forecast. Never counts.",
    speculation: "A guess about what may be true. Never counts.",
  },
  cls: {
    H: ["Reporting and records", "A cited record, a newsroom’s own reporting, or named reporting passed on. The heaviest kind: one independent source can cost a letter, two can cost two."],
    R: ["Analysis", "Expert assessment, or reasoning from public facts. Also where an interested party’s account lands (a lawmaker who questioned Huang, a short seller). Lighter than reporting."],
    V: ["Opinion", "Disbelief or ridicule with no stated basis. Listed and counted, but opinion alone never changes a letter."],
  },
  bank: {
    puts_counterpoint: "The question raises a matter that outside sources also raise against Huang’s account, so the senator is putting an outside counterpoint to Huang.",
    favourable: "The question raises a matter on which outside sources back Huang’s account.",
  },
  premise: {
    grounded: "Outside reporting or records back what the question asserts. This raises the question’s grade (up to half a point on the 1–5 insight scale).",
    off_base: "Independent outside sources contradict what the question asserts. This lowers the question’s grade (up to one point).",
    mixed: "Outside sources both back and contradict what the question asserts.",
  },
  tag: {
    elicited_contested: "The question drew an answer that reporting or analysis from before the hearing contests. Counted, not scored.",
    pressed: "After an answer that sources from before the hearing contest, the senator followed up on it. Counted, not scored.",
    passed: "After an answer that sources from before the hearing contest, the senator moved on. Counted, not scored.",
  },
  judge: {
    backs: "Outside sources assert every element of the claim.",
    disputes: "Outside reporting contradicts at least one element of the claim.",
    mixed: "Outside sources back some of the claim and dispute some of it, or split on the same element.",
    partial: "Outside sources assert part of the claim and are silent on the rest. A claim about what Huang knew or intended can reach no further than this.",
    silent: "The outside videos do not bear on this claim as worded.",
  },
  element: {
    backed: "Outside sources assert this element or facts that support it.",
    disputed: "Outside sources assert facts that contradict this element, or give reasons against it.",
    mixed: "Outside sources split on this element.",
    voiced: "Only opinion has been voiced on this element.",
    silent: "No outside point bears on this element.",
  },
  strength: {
    measured: "What the site shows. One independent source costs at most one letter; two independent reports or records can cost two; outside evidence alone cannot produce an F; opinion alone never changes a letter.",
    hard_line: "For comparison. Reporting and analysis weigh about 40% and 70% more, opinion may cost one letter, and outside evidence alone may fail a statement.",
    facts_only: "For comparison. Only reporting and records move a grade; analysis and opinion count for nothing.",
    measured_strict: "For comparison. Measured, but background never counts, whichever way two readers say it leans.",
  },
  tone: {
    adv: ["Red", "Red: the point cuts against Huang’s account."],
    sup: ["Green", "Green: the point backs Huang’s account."],
    ctx: ["Grey", "Grey: neutral background."],
  },
};
/* The scales mark everything that comes from an outside video (the same sign as the header button). The tag puts
   which way the point cuts into a word, so colour is never the only signal. */
const CW_ICON = `<svg class="cw-ico" viewBox="0 0 24 24" width="12" height="12" aria-hidden="true"><path d="M12 3v18M7 21h10M5 7h14M5 7l-3 7a3.2 3.2 0 0 0 6 0L5 7zm14 0l-3 7a3.2 3.2 0 0 0 6 0l-3-7z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const CW_TAG = {
  adv: ["Counterpoint", "An outside voice, not Huang. This point cuts against Huang’s account."],
  sup: ["Backs Huang", "An outside voice, not Huang. This point backs Huang’s account."],
  ctx: ["Outside background", "An outside voice, not Huang. Neutral background: it takes neither side."],
};
const cwTagFor = (tone) => `<span class="cw-tag ${tone}"${cwTip(`<b>${CW_TAG[tone][0]}</b><span>${CW_TAG[tone][1]} The chip after it says how the point bears on this particular statement, and whether it counts.</span>`)}>${CW_ICON}${CW_TAG[tone][0]}</span>`;
const CW_TONE_TITLE = { adv: "Play these seconds of the outside video. Red: the point cuts against Huang’s account", sup: "Play these seconds of the outside video. Green: the point backs Huang’s account", ctx: "Play these seconds of the outside video. Grey: neutral background" };

// Three doors: watch the hearing, analyze the evidence, put a claim to the Judge.
const MODES = [
  ["mobile", "Hearing", "the video, the timeline and Huang’s statements under oath", [["mobile", "The hearing"]]],
  ["analyze", "Analyze", "the evidence behind what Huang said", [
    ["overview", "Overview"], ["hearing", "The hearing"], ["conflicts", "Contradictions"], ["counter", "Counterpoints"], ["positions", "Positions over time"], ["map", "Topic map"],
    ["statements", "All statements"], ["qa", "Questions & answers"], ["interactions", "Interactions"], ["talks", "The five talks"], ["profile", "What makes Huang tick"], ["method", "Method"]]],
  ["judge", "Judge", "different claims put to the test", [["judge", "The Judge"]]],
];
const TABS = MODES.flatMap((m) => m[3]);
const modeOf = (name) => (MODES.find((m) => m[3].some(([k]) => k === name)) || MODES[1])[0];
const GRADE_WORD = { A: "Corroborated", B: "Consistent", C: "In tension", D: "Heavily contested", F: "Contradicted" };
const REL_WORD = {
  contradiction: "Contradicts", reversal: "Reversed", shift: "Shifted", tension: "In tension",
  consistent: "Consistent", support: "Corroborates", refinement: "Refines",
};
const LEDGER_COLOR = {
  contradicts_prior: "var(--gF)", conflict_within: "var(--gD)", shifted_prior: "var(--gC)",
  tension_within: "color-mix(in srgb, var(--gC) 50%, var(--surface-2))", matches_prior: "var(--gA)", no_prior: "var(--s8)",
};
const RESP = {
  direct: ["Direct answer", "var(--gA)"], partial: ["Partial", "var(--gB)"], deflect: ["Deflected", "var(--gC)"],
  no_recall: ["No recall / don’t know", "var(--gD)"], refusal: ["Declined", "var(--gF)"],
  cut_off: ["Cut off", "var(--ink-3)"], none: ["No chance to answer", "var(--line)"],
};

/* ------------------------------------------------------------------ player */
const Player = {
  yt: null, api: false, failed: false, pending: null, clip: null, watch: null,
  init() {
    const tag = document.createElement("script");
    tag.src = "https://www.youtube.com/iframe_api";
    tag.onerror = () => { this.failed = true; renderNow(); };
    document.head.appendChild(tag);
    window.onYouTubeIframeAPIReady = () => { this.api = true; if (this.pending) this.play(this.pending); else if (this.pendingCue) { const c = this.pendingCue; this.pendingCue = null; this.cue(c[0], c[1]); } };
  },
  play(clip) {
    if (!vidOf(clip.video)) return;
    this.clip = { ...clip };
    this.failed = false;
    $("#dock").classList.remove("idle");
    $("#player-empty").hidden = true;
    renderNow();
    if (!this.api) { this.pending = clip; return; }
    this.pending = null;
    const id = vidOf(clip.video).id;
    const opts = { videoId: id, startSeconds: Math.max(0, clip.start) };
    if (!this.yt) {
      this.loadedId = id;
      this.yt = new YT.Player("yt", {
        videoId: id,
        playerVars: { autoplay: 1, start: Math.floor(Math.max(0, clip.start)), rel: 0, playsinline: 1, modestbranding: 1 },
        events: { onReady: (e) => { e.target.loadVideoById(opts); this.arm(); }, onError: () => { this.failed = true; renderNow(); } },
      });
    } else if (typeof this.yt.seekTo !== "function") {
      this.pending = clip;  // the player exists but is not ready yet: its onReady picks this up
    } else if (this.loadedId === id) {
      // same video. Once it has been started, a jump is a seek with no reload. A player that has never been started
      // (only cued, as on a phone before the first tap on play) ignores seeks, so load it at the new point instead:
      // it then starts there, or, where the phone will not start it without a tap on the video, waits there.
      let st = null; try { st = this.yt.getPlayerState(); } catch (e) { /* not ready */ }
      if (st === 1 || st === 2 || st === 3) { this.yt.seekTo(opts.startSeconds, true); this.yt.playVideo(); } else this.yt.loadVideoById(opts);
      this.arm();
    } else {
      this.loadedId = id;
      this.yt.loadVideoById(opts);
      this.arm();
    }
  },
  // Load a video paused at a moment, without autoplay (phones only start playback from a tap).
  cue(video, start) {
    const id = vidOf(video).id;
    this.clip = { video, start, end: null, baseStart: start, baseEnd: null, who: vidOf(video).label, quote: "" };
    this.failed = false;
    $("#dock").classList.remove("idle");
    $("#player-empty").hidden = true;
    renderNow();
    if (!this.api) { this.pendingCue = [video, start]; return; }
    if (!this.yt) {
      this.loadedId = id;
      this.yt = new YT.Player("yt", {
        videoId: id,
        playerVars: { start: Math.floor(Math.max(0, start)), rel: 0, playsinline: 1, modestbranding: 1 },
        events: { onReady: () => { if (this.pending) { const c = this.pending; this.pending = null; this.play(c); } }, onError: () => { this.failed = true; renderNow(); } },
      });
    } else if (this.loadedId !== id && typeof this.yt.cueVideoById === "function") {
      this.loadedId = id;
      this.yt.cueVideoById({ videoId: id, startSeconds: Math.max(0, start) });
    }
  },
  arm() {
    clearInterval(this.watch);
    if (!this.clip || !this.clip.end) return;
    const end = this.clip.end;
    let started = false;
    this.watch = setInterval(() => {
      try {
        const t = this.yt.getCurrentTime();
        if (t >= this.clip.start - 1 && t < end) started = true;
        if (started && t >= end) { this.yt.pauseVideo(); clearInterval(this.watch); }
      } catch (e) { /* player not ready yet */ }
    }, 120);
  },
  context() { if (this.clip) this.play({ ...this.clip, start: Math.max(0, this.clip.baseStart - 20), end: this.clip.baseEnd + 15 }); },
  replay() { if (this.clip) this.play({ ...this.clip, start: this.clip.baseStart, end: this.clip.baseEnd }); },
  keep() { clearInterval(this.watch); if (this.clip) this.clip.end = null; try { this.yt.playVideo(); } catch (e) {} },
};

function clipBtn(c, label, tone) {  // tone: "adv" | "sup" | "ctx" for a clip from an outside video (counterweights); none for Huang's own recordings
  if (c.start == null) return "";
  const clip = { ...c, baseStart: c.start, baseEnd: c.end };
  S.clips.push(clip);
  const range = label || (c.end ? `${ts(c.start)}–${ts(c.end).slice(-5)}` : ts(c.start));
  return `<button class="play${tone ? " " + tone : ""}" data-clip="${S.clips.length - 1}" title="${tone ? CW_TONE_TITLE[tone] : "Play these seconds from the source video"}">${range}</button>`;
}
const ytLink = (video, start) => `https://www.youtube.com/watch?v=${vidOf(video).id}&t=${Math.floor(start)}s`;

function renderNow() {
  if (document.body.classList.contains("mview") && typeof mRenderNow === "function") return mRenderNow();
  const c = Player.clip;
  const el = $("#now");
  if (!c) return;
  const v = vidOf(c.video);
  if (!v) return;
  if (c.tone) el.dataset.tone = c.tone; else el.removeAttribute("data-tone");
  const vm = c.vm != null ? `<div title="How closely the voice in this clip matches Jensen Huang's voiceprint"><div class="spread small muted"><span>Voice match to Huang</span><span class="mono">${pct(c.vm)}</span></div><div class="meter"><i style="width:${Math.round(c.vm * 100)}%"></i></div></div>` : "";
  el.innerHTML = `
    <div class="now-label"><span>${c.tone ? cwTagFor(c.tone) + " " : ""}${c.end ? "Now playing" : "Playing on"}</span><span>${ts(c.baseStart)}${c.baseEnd ? "–" + ts(c.baseEnd) : ""}</span></div>
    <div class="now-src">${c.who === v.label ? "" : esc(c.who || "Jensen Huang") + " · "}${esc(v.label)} <span class="muted">· ${fmtDate(v.date)}</span></div>
    ${c.quote ? `<div class="now-quote">${esc(c.quote)}</div>` : ""}
    ${vm}
    ${Player.failed ? `<div class="caveat">The embedded player could not load. Use “Open on YouTube” to hear this clip.</div>` : ""}
    <div class="now-actions">
      <button class="btn" data-act="replay">Replay</button>
      <button class="btn" data-act="context">Wider context</button>
      <button class="btn opt" data-act="keep">Keep playing</button>
      <a class="btn" href="${ytLink(c.video, c.baseStart)}" target="_blank" rel="noopener">Open on YouTube ↗</a>
      ${c.pid ? `<a class="btn opt" href="#talks/${c.video}/${c.pid}">In transcript</a>` : ""}
    </div>`;
}

/* ------------------------------------------------------------------ shared pieces */
function srcChips(video) {
  const v = S.V[video];
  return `<a class="chip src" href="#talks/${video}">${esc(v.short || v.label)} · ${monthYear(v.date)}</a>${video === S.d.meta.anchor ? `<span class="chip oath">under oath</span>` : ""}`;
}
// `was`: the as-is grade, shown as a small badge when counterweights are on and changed it
const gradeBox = (g, sm, was) => was ? `<span class="grade ${g || ""} ${sm ? "sm" : ""}" data-was="${was}"${cwTip(`<b>${g}: ${GRADE_WORD[g] || ""} (as is: ${was})</b><span>The large letter is the grade with counterweights: Huang’s own record, adjusted for what outside reporting and analysis say. The small badge is the grade as is, from Huang’s own record alone. Open the statement to see the arithmetic.</span>`)}>${g || "–"}</span>` : `<span class="grade ${g || ""} ${sm ? "sm" : ""}" title="${esc(GRADE_WORD[g] || "Not graded")} — ${cwOn() ? `consistency with Huang’s own record, adjusted for what outside sources say${was ? ` (as is: ${was})` : ""}` : "consistency with Huang’s own record"}">${g || "–"}</span>`;
const letterBox = (g, title, sm, was) => `<span class="grade ${g ? g[0] : ""} ${sm ? "sm" : ""}"${was ? ` data-was="${was}"${cwTip(`<b>${g} with counterweights (as is: ${was})</b><span>${title ? esc(title) + ". " : ""}The grade changed because outside reporting backs or contradicts what the question asserts, or contests the answer. The small badge is the grade as is.</span>`)}` : ` title="${esc(title || "")}"`}>${g || "–"}</span>`;
const dots = (n, max = 5) => `<span class="dots" aria-label="${n} of ${max}">${Array.from({ length: max }, (_, i) => `<i class="${i < Math.round(n) ? "f" : ""}"></i>`).join("")}</span>`;
const stmtClip = (s) => ({ video: s.video, start: s.start, end: s.end, quote: s.quote, who: "Jensen Huang", vm: s.vm, pid: s.pid });

function relItems(s, max = 6) {
  const rel = (s.rel || []).slice().sort((a, b) => (b.sev || 0) - (a.sev || 0) || (b.w || 0) - (a.w || 0));
  if (!rel.length) return "";
  const shown = rel.slice(0, max);
  return `<div class="rel">${shown.map((r) => {
    const o = S.ST[r.sid];
    if (!o) return "";
    return `<div class="rel-item"><span class="rel-kind ${r.kind}">${esc(REL_WORD[r.kind] || r.kind)}</span>
      <div class="stack" style="gap:6px">
        <div class="quote">${esc(o.quote)}</div>
        ${r.note ? `<div class="note">${esc(r.note)}</div>` : ""}
        <div class="metaline">${clipBtn(stmtClip(o))}${srcChips(o.video)}<a class="sid" href="#s/${o.sid}">${o.sid}</a></div>
      </div></div>`;
  }).join("")}${rel.length > max ? `<div class="small muted">+ ${rel.length - max} more related statements — <a href="#s/${s.sid}">open ${s.sid}</a></div>` : ""}</div>`;
}

function stmtCard(s, o = {}) {
  const nConf = (s.rel || []).filter((r) => ["contradiction", "reversal", "shift", "tension"].includes(r.kind)).length;
  const nSup = (s.rel || []).filter((r) => ["consistent", "support", "refinement"].includes(r.kind)).length;
  return `<article class="card ${o.hl ? "hl" : ""}" id="c-${s.sid}">
    <div class="card-top">
      ${gradeBox(s.grade, false, cwWas(s))}
      <div class="card-body">
        <div class="quote">${esc(s.quote)}</div>
        <div class="claim"><b>In plain terms:</b> ${esc(s.claim)}</div>
        <div class="metaline">
          ${clipBtn(stmtClip(s))}
          ${srcChips(s.video)}
          <a class="chip" href="#positions/${s.topic}">${esc(S.T[s.topic]?.label || titleCase(s.topic))}</a>
          <span class="chip">${esc(titleCase(s.type))}</span>
          ${s.ledger && s.ledger !== "no_prior" ? `<span class="chip" style="background:color-mix(in srgb, ${LEDGER_COLOR[s.ledger]} 26%, transparent);color:var(--ink)">${esc((S.d.meta.ledger || []).find((x) => x.key === s.ledger)?.label || "")}</span>` : ""}
          ${s.certainty === "hedged" || s.certainty === "uncertain" ? `<span class="chip warn">${esc(s.certainty)}</span>` : ""}
          ${s.self_interest === "against" ? `<span class="chip pos" title="This position cuts against NVIDIA's or Huang’s own interest">against interest</span>` : ""}
          ${nConf ? `<span class="chip neg">${nConf} conflict${nConf > 1 ? "s" : ""}</span>` : ""}
          ${nSup ? `<span class="chip pos">${nSup} corroborating</span>` : ""}${cwOn() ? cwMarks(s.sid) + cwStandChip(s.sid) : ""}
          <a class="sid" href="#s/${s.sid}">${s.sid}</a>
        </div>
        ${s.context ? `<div class="small muted">Context: ${esc(s.context)}</div>` : ""}
      </div>
    </div>
    ${o.rel === false ? "" : relItems(s, o.maxRel || 3)}${cwOn() ? cwItems(s.sid, o.maxRel || 3) : ""}
  </article>`;
}

function more(key, total, shown) {
  return shown < total ? `<button class="btn loadmore" data-more="${key}">Show more (${total - shown} left)</button>` : "";
}
function limit(key, base = 30) { return S.lim[key] || (S.lim[key] = base); }
function selectF(key, label, options, cur) {
  return `<select data-f="${key}" id="f-${key}" aria-label="${esc(label)}"><option value="">${esc(label)}: all</option>${options.map(([v, t]) => `<option value="${esc(v)}" ${cur === v ? "selected" : ""}>${esc(t)}</option>`).join("")}</select>`;
}
// Every chart segment is a link: it sets the matching filters and opens the list behind the number.
const setf = (reset, obj) => `data-setf='${esc(JSON.stringify({ _reset: reset, ...obj }))}'`;
function gradeBar(counts, video) {
  const tot = "ABCDF".split("").reduce((n, g) => n + (counts[g] || 0), 0) || 1;
  return `<div class="bar" aria-label="Consistency grades">${"ABCDF".split("").map((g) => counts[g] ? `<a href="#statements" ${setf("s", { s_video: video || "", s_grade: g })} style="width:${(counts[g] / tot) * 100}%;background:var(--g${g})" title="${g} ${GRADE_WORD[g]}: ${counts[g]} statements — click to list them"></a>` : "").join("")}</div>`;
}
const gradeLegend = () => `<div class="legend">${"ABCDF".split("").map((g) => `<span><i style="background:var(--g${g})"></i>${g} ${GRADE_WORD[g]}</span>`).join("")}</div>`;

function matches(text, q) {
  if (!q) return true;
  const t = text.toLowerCase();
  return q.toLowerCase().split(/\s+/).filter(Boolean).every((w) => t.includes(w));
}

/* ------------------------------------------------------------------ views */
const Views = {};

Views.overview = () => {
  const d = S.d, m = d.meta, P = d.profile || {};
  const anchor = S.V[m.anchor];
  const top = d.conflicts.filter((c) => c.sev >= 2).slice(0, 4);
  pageSet("The five appearances, and every conflict found between Huang’s statements.", [["appearances"], ["conflicts"]]);
  const resp = anchor.metrics?.responsiveness || {};
  const respTot = Object.values(resp).reduce((a, b) => a + b, 0) || 1;
  return `
  <div class="page-h">
    <span class="eyebrow">${m.hours} hours of video · ${d.videos.length} appearances · ${fmtDate(d.videos[0].date)} – ${fmtDate(anchor.date)}</span>
    <h1>What Jensen Huang said, when it was said, and whether it holds up against Huang’s own record</h1>
    <p>${esc(P.headline || "")}</p>
  </div>
  <div class="grid g3">
    <a class="door" href="#mobile"><span class="eyebrow">Hearing</span><b>The video, the timeline and Huang’s statements under oath</b><span>Watch the hearing with a timeline of who is asking, progress bars for Huang’s answers, statements and record, and every statement as a card that follows the video.</span></a>
    <a class="door" href="#hearing"><span class="eyebrow">Analyze</span><b>The evidence behind what Huang said</b><span>Every sworn statement set against Huang’s earlier record, contradictions, positions over time, the full Q&amp;A catalog, and how it was all built.</span></a>
    <a class="door" href="#judge"><span class="eyebrow">Judge</span><b>Different claims put to the test</b><span>Write a claim about Huang and get a ruling from Huang's own recorded statements, element by element, with the clips.</span></a>
  </div>
  <div class="grid g4">
    <a class="stat" href="#statements" ${setf("s", {})}><b>${m.counts.statements}</b><span>statements, each verified against the audio to the second</span></a>
    <a class="stat" href="#qa" ${setf("q", {})}><b>${m.counts.qa}</b><span>questions put to Huang, with the answers and how responsive they were</span></a>
    <a class="stat" href="#conflicts"><b>${m.counts.conflicts}</b><span>places where Huang’s own statements conflict or shift</span></a>
    <a class="stat" href="#qa" ${setf("q", { q_video: m.anchor, q_resp: "no_recall" })}><b>${pct(anchor.metrics?.direct_rate)}</b><span>of Huang’s answers to senators were direct; ${pct(anchor.metrics?.norecall_rate)} were “don’t recall / don’t know” (${resp.no_recall || 0} answers — click to read them)</span></a>
  </div>
  <section class="panel stack">
    <div class="spread"><h2>The sworn ledger</h2><a class="linkbtn" href="#hearing">Open the hearing →</a></div>
    <p class="lede">Each of Huang’s ${anchor.n_statements} statements under oath, set against everything said in the four earlier appearances and against the rest of the testimony. Where a sworn statement conflicts with an earlier one, both cannot stand: either the testimony is accurate and the earlier statement was not, or the reverse. Where it matches, the account has been the same all along. Click a segment to read those statements.</p>
    <div class="bar tall">${(m.ledger || []).map((x) => x.n ? `<a href="#hearing" ${setf("h", { h_ledger: x.key })} style="width:${(x.n / anchor.n_statements) * 100}%;background:${LEDGER_COLOR[x.key]}" title="${esc(x.label)}: ${x.n} statements — click to read them">${x.n / anchor.n_statements > 0.05 ? `<span>${x.n}</span>` : ""}</a>` : "").join("")}</div>
    <div class="legend">${(m.ledger || []).map((x) => `<a href="#hearing" ${setf("h", { h_ledger: x.key })} style="color:inherit;text-decoration:none"><i style="background:${LEDGER_COLOR[x.key]}"></i>${esc(x.label)} <b class="mono">${x.n}</b></a>`).join("")}</div>
  </section>${cwOn() ? cwLedgerPanel() : ""}
  <section class="panel stack">
    <div class="spread"><h2>The short version</h2><a class="linkbtn" href="#profile">Full profile and evidence →</a></div>
    <div class="grid g2">${(P.verdicts || []).map((v) => `
      <div class="panel verdict stack" style="gap:8px">
        <h3>${esc(v.q)}</h3>
        <div class="answer">${esc(v.a)}</div>
        <p class="note">${esc(v.basis)}</p>
        <div class="metaline">${(v.evidence || []).slice(0, 4).map((sid) => S.ST[sid] ? clipBtn(stmtClip(S.ST[sid])) : "").join("")}</div>
      </div>`).join("")}</div>
    <div class="caveat"><b>Read this first.</b> Grades measure whether a statement is consistent with <em>Huang’s own</em> other statements, weighted toward recent and sworn ones. They are not a finding that something is true or false, and nothing here is a clinical or legal judgment. Every item links to the seconds of video it came from so you can check it yourself.</div>
  </section>
  <section class="panel stack">
    <div class="spread"><h2>The record: five appearances, one anchor</h2><span class="small muted">Weight = recency (half-life ${m.half_life_days} days before the hearing) × venue</span></div>
    <div class="tablewrap"><table class="t">
      <thead><tr><th>Date</th><th>Appearance</th><th>Venue</th><th class="num">Weight</th><th class="num">Statements</th><th>Consistency grades</th></tr></thead>
      <tbody>${d.videos.map((v) => `<tr>
        <td class="mono">${fmtDate(v.date)}</td>
        <td><a href="#talks/${v.key}"><b>${esc(v.label)}</b></a>${v.key === m.anchor ? ` <span class="chip oath">anchor · under oath</span>` : ""}<div class="small muted">${esc(v.summary?.one_line || "")}</div></td>
        <td class="small">${esc(v.venue)}</td>
        <td class="num">${v.weight.toFixed(2)}</td>
        <td class="num">${v.n_statements}</td>
        <td style="min-width:140px">${gradeBar(v.grades || {}, v.key)}</td></tr>`).join("")}</tbody></table></div>
    ${gradeLegend()}
  </section>
  <section class="panel stack">
    <div class="spread"><h2>Where Huang’s own words collide</h2><a class="linkbtn" href="#conflicts">All ${d.conflicts.length} →</a></div>
    ${top.map(conflictCard).join("") || `<div class="empty">No conflicts recorded.</div>`}
  </section>
  <section class="panel stack">
    <h2>Use it for the decision in front of you</h2>
    <div class="grid g3">${Object.entries(P.lenses || {}).map(([k, l]) => `
      <div class="stack" style="gap:8px"><span class="eyebrow">${esc(l.audience || k)}</span><p><b>${esc(l.summary)}</b></p>
      <ul class="clean small">${(l.points || []).slice(0, 3).map((p) => `<li>${esc(p.text)}</li>`).join("")}</ul>
      <a class="linkbtn" href="#profile">See the evidence →</a></div>`).join("")}</div>
  </section>`;
};

/* ---- topic map: every statement is a point; nearby points mean similar things ---- */
const SRC_GROUP = (video) => (video === S.d.meta.anchor ? 0 : video === "gtc" ? 2 : 1);
const SRC_LABEL = ["Senate hearing (sworn)", "Interviews (Rogan, Fridman, Dwarkesh)", "GTC keynote (scripted)"];
function mapXY(s) { return [30 + s.x * 940, 26 + s.y * 588]; }

Views.map = () => {
  const d = S.d, f = S.f;
  const pts = d.statements.filter((s) => s.x != null);
  const mode = f.m_color || "source";
  const on = (s) => (!f.m_video || s.video === f.m_video) && (!f.m_theme || S.T[s.topic]?.theme === f.m_theme) && (!f.m_grade || s.grade === f.m_grade);
  pageSet("The statements shown on the map, with their map positions (map_x, map_y).", [["statements", { ids: pts.filter(on).map((s) => s.sid) }]]);
  const fill = (s) => (mode === "grade" ? `var(--g${s.grade})` : `var(--s${SRC_GROUP(s.video) + 1})`);
  // topic labels at the median position of each topic's points, nudged apart
  const placed = [];
  const labels = d.topics.filter((t) => t.n >= 4).map((t) => {
    const ps = pts.filter((s) => s.topic === t.slug).map(mapXY);
    if (!ps.length) return null;
    const med = (i) => ps.map((p) => p[i]).sort((a, b) => a - b)[Math.floor(ps.length / 2)];
    let x = med(0), y = med(1);
    const w = t.label.length * 6.4 + 12;
    x = Math.max(w / 2 + 4, Math.min(1000 - w / 2 - 4, x));
    for (let k = 0; k < 12 && placed.some((b) => Math.abs(b.x - x) < (b.w + w) / 2 && Math.abs(b.y - y) < 20); k++) y += 20;
    placed.push({ x, y, w });
    return { t, x, y, w };
  }).filter(Boolean);
  const themeCounts = (key) => (d.themes || []).map((th) => [th, d.statements.filter((s) => (!key || s.video === key) && (S.T[s.topic]?.theme || "other") === th.key).length]);
  const sel = f.m_sel && S.ST[f.m_sel];
  return `
  <div class="page-h"><span class="eyebrow">What Huang talks about</span><h1>Topic map</h1>
    <p>Each point is one verified statement. Points that sit close together mean similar things (sentence-embedding similarity, pulled gently into topic regions). Hover for the quote; click a point to see the statement with its source and play it.</p></div>
  <section class="panel stack">
    <div class="filters">
      <select data-f="m_color" id="f-m_color" aria-label="Colour points by"><option value="source" ${mode === "source" ? "selected" : ""}>Colour: where Huang said it</option><option value="grade" ${mode === "grade" ? "selected" : ""}>Colour: consistency grade</option></select>
      ${selectF("m_video", "Appearance", d.videos.map((v) => [v.key, v.label]), f.m_video)}
      ${selectF("m_theme", "Theme", (d.themes || []).map((x) => [x.key, x.label]), f.m_theme)}
      ${selectF("m_grade", "Grade", "ABCDF".split("").map((g) => [g, `${g} — ${GRADE_WORD[g]}`]), f.m_grade)}
      <span class="count">${pts.filter(on).length} of ${pts.length} statements shown</span>
    </div>
    <div class="legend">${mode === "grade" ? "ABCDF".split("").map((g) => `<span><i style="background:var(--g${g})"></i>${g} ${GRADE_WORD[g]}</span>`).join("") : SRC_LABEL.map((l, i) => `<span><i style="background:var(--s${i + 1})"></i>${l}</span>`).join("")}<span class="muted">Larger point = more important statement</span></div>
    <div class="mapwrap" id="mapwrap">
      <svg viewBox="0 0 1000 640" class="map" role="img" aria-label="Map of ${pts.length} statements arranged by meaning. The same statements are listed under All statements.">
        ${pts.map((s) => { const [x, y] = mapXY(s); return `<circle data-dot="${s.sid}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(3.6 + (s.importance || 3) * 0.75).toFixed(1)}" fill="${fill(s)}" class="dot ${on(s) ? "" : "dim"} ${f.m_sel === s.sid ? "sel" : ""}"></circle>`; }).join("")}
        ${labels.map((l) => `<a href="#positions/${l.t.slug}"><rect class="maplabel-bg" x="${(l.x - l.w / 2).toFixed(1)}" y="${(l.y - 11).toFixed(1)}" width="${l.w.toFixed(1)}" height="18" rx="4"></rect><text class="maplabel" x="${l.x.toFixed(1)}" y="${(l.y + 2).toFixed(1)}" text-anchor="middle">${esc(l.t.label)}</text></a>`).join("")}
      </svg>
    </div>
    <div id="map-sel">${sel ? stmtCard(sel, { hl: true, maxRel: 3 }) : `<div class="empty">Click a point to see the statement, its source and its clip here. Click a topic name to open that position over time.</div>`}</div>
  </section>
  <section class="panel stack"><h2>What each appearance was about</h2>
    <p class="lede">Share of Huang’s statements by theme. Click any segment to list those statements.</p>
    ${[{ key: "", label: "All five appearances" }, ...d.videos].map((v) => { const tc = themeCounts(v.key); const tot = tc.reduce((n, x) => n + x[1], 0); if (!tot) return ""; return `
      <div class="stack" style="gap:4px"><div class="spread small"><b>${esc(v.label)}</b><span class="mono muted">${tot} statements</span></div>
      <div class="bar tall">${tc.map(([th, n], i) => n ? `<a href="#statements" ${setf("s", { s_video: v.key, s_theme: th.key })} style="width:${(n / tot) * 100}%;background:var(--s${i + 1})" title="${esc(th.label)}: ${n} statements (${Math.round((n / tot) * 100)}%) — click to list them">${n / tot > 0.07 ? `<span>${Math.round((n / tot) * 100)}%</span>` : ""}</a>` : "").join("")}</div></div>`; }).join("")}
    <div class="legend">${(d.themes || []).map((th, i) => `<span><i style="background:var(--s${i + 1})"></i>${esc(th.label)}</span>`).join("")}</div>
  </section>`;
};

function selectDot(sid, boxId) {
  if (boxId === "map-sel") S.f.m_sel = sid;
  document.querySelectorAll(".dot.sel").forEach((x) => x.classList.remove("sel"));
  document.querySelectorAll(`[data-dot="${sid}"]`).forEach((c) => c.classList.add("sel"));
  const box = document.getElementById(boxId);
  if (box && S.ST[sid]) { box.innerHTML = stmtCard(S.ST[sid], { hl: true, maxRel: 3 }); box.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
}
// one tooltip for every chart: statement dots, candles, bar segments with data-tip
const TIP = document.createElement("div");
TIP.className = "maptip"; TIP.hidden = true; TIP.style.position = "fixed";
document.body.appendChild(TIP);
document.addEventListener("pointermove", (e) => {
  const el = e.target.closest && e.target.closest("[data-dot],[data-tip]");
  if (!el) { TIP.hidden = true; return; }
  if (el.dataset.dot) {
    const s = S.ST[el.dataset.dot];
    TIP.innerHTML = `<b>${esc(S.V[s.video].short)} · ${monthYear(S.V[s.video].date)} · grade ${s.grade}</b><div>“${esc(s.quote.length > 190 ? s.quote.slice(0, 190) + "…" : s.quote)}”</div><span>${esc(S.T[s.topic]?.label || "")} · ${ts(s.start)}${s.sent != null ? ` · tone ${s.sent > 0 ? "+" : ""}${s.sent.toFixed(2)}` : ""} · click to open</span>`;
  } else TIP.innerHTML = el.dataset.tip;
  TIP.hidden = false;
  const w = TIP.offsetWidth, h = TIP.offsetHeight;
  TIP.style.left = Math.max(8, Math.min(innerWidth - w - 8, e.clientX + 14)) + "px";
  TIP.style.top = (e.clientY + h + 24 > innerHeight ? e.clientY - h - 12 : e.clientY + 16) + "px";
});
document.addEventListener("scroll", () => { TIP.hidden = true; }, true);

/* ---- tone candles: one candle per appearance for a topic ---- */
function candleChart(t, o = {}) {
  const mini = o.mini, W = mini ? 260 : 760, H = mini ? 120 : 300;
  const padL = mini ? 8 : 98, padR = mini ? 8 : 16, padT = mini ? 8 : 16, padB = mini ? 22 : 54;
  const vids = S.d.videos, slot = (W - padL - padR) / vids.length;
  const y = (v) => padT + ((1 - v) / 2) * (H - padT - padB);
  const cx = (i) => padL + slot * (i + 0.5);
  const bw = mini ? 14 : 30;
  const by = Object.fromEntries((t.candles || []).map((c) => [c.video, c]));
  const grid = [1, 0.5, 0, -0.5, -1].map((g) => `<line x1="${padL}" x2="${W - padR}" y1="${y(g)}" y2="${y(g)}" class="cgrid ${g === 0 ? "zero" : ""}"></line>${mini ? "" : `<text x="${padL - 8}" y="${y(g) + 4}" text-anchor="end" class="caxis">${g === 1 ? "positive +1" : g === -1 ? "negative −1" : g === 0 ? "neutral 0" : g > 0 ? "+0.5" : "−0.5"}</text>`}`).join("");
  const candles = vids.map((v, i) => {
    const c = by[v.key], x = cx(i);
    const label = mini ? `<text x="${x}" y="${H - 7}" text-anchor="middle" class="caxis">${esc(v.short.slice(0, 3))}</text>` : `<text x="${x}" y="${H - 34}" text-anchor="middle" class="clabel">${esc(v.short)}</text><text x="${x}" y="${H - 19}" text-anchor="middle" class="caxis">${monthYear(v.date)}${v.key === S.d.meta.anchor ? " · sworn" : ""}</text><text x="${x}" y="${H - 5}" text-anchor="middle" class="caxis">${c ? c.n + (c.n === 1 ? " statement" : " statements") : "not discussed"}</text>`;
    if (!c) return label + (mini ? "" : `<line x1="${x - 10}" x2="${x + 10}" y1="${y(0)}" y2="${y(0)}" class="cnone"></line>`);
    const up = c.close >= c.open, top = y(Math.max(c.open, c.close)), bot = y(Math.min(c.open, c.close));
    const tip = `<b>${esc(t.label)} · ${esc(v.short)}, ${monthYear(v.date)}</b><span>${c.n} statement${c.n > 1 ? "s" : ""}. Opened ${c.open.toFixed(2)}, closed ${c.close.toFixed(2)} (${up ? "ended more positive" : "ended more negative"}); range ${c.low.toFixed(2)} to ${c.high.toFixed(2)}; average ${c.mean.toFixed(2)}. Click to list them.</span>`;
    const dots = mini ? "" : c.sids.map((sid, k) => { const s = S.ST[sid]; if (!s || s.sent == null) return ""; const off = (k % 2 ? 1 : -1) * (bw / 2 + 9 + (Math.floor(k / 2) % 3) * 7); return `<circle data-dot="${sid}" data-box="pick-box" class="dot cdot" cx="${(x + off).toFixed(1)}" cy="${y(s.sent).toFixed(1)}" r="4"></circle>`; }).join("");
    return `${label}<a href="#statements" ${setf("s", { s_video: v.key, s_topic: t.slug })} data-tip="${esc(tip)}">
      <line x1="${x}" x2="${x}" y1="${y(c.high)}" y2="${y(c.low)}" class="cwick ${up ? "up" : "down"}"></line>
      <rect x="${x - bw / 2}" y="${top}" width="${bw}" height="${Math.max(3, bot - top)}" rx="2" class="cbody ${up ? "up" : "down"}"></rect>
      <line x1="${x - bw / 2 - 4}" x2="${x + bw / 2 + 4}" y1="${y(c.mean)}" y2="${y(c.mean)}" class="cmean"></line></a>${dots}`;
  }).join("");
  return `<svg viewBox="0 0 ${W} ${H}" class="candles ${mini ? "mini" : ""}" role="img" aria-label="Tone of Huang’s statements on ${esc(t.label)} in each appearance">${grid}${candles}</svg>`;
}
const CERT = [["absolute", "Absolute"], ["confident", "Confident"], ["hedged", "Hedged"], ["uncertain", "Uncertain"]];
const certColor = (i) => `color-mix(in srgb, var(--accent) ${[100, 66, 36, 16][i]}%, var(--surface-2))`;
function certBars(t) {
  return `<div class="grid" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,120px),1fr));gap:10px">${S.d.videos.map((v) => { const c = (t.candles || []).find((x) => x.video === v.key); if (!c) return `<div class="stack" style="gap:3px"><span class="small muted">${esc(v.short)}</span><div class="bar"></div><span class="small muted">not discussed</span></div>`; const tot = CERT.reduce((n, [k]) => n + (c.certainty[k] || 0), 0) || 1; return `<div class="stack" style="gap:3px"><span class="small"><b>${esc(v.short)}</b></span><div class="bar">${CERT.map(([k, l], i) => c.certainty[k] ? `<a href="#statements" ${setf("s", { s_video: v.key, s_topic: t.slug, s_cert: k })} style="width:${(c.certainty[k] / tot) * 100}%;background:${certColor(i)}" data-tip="<b>${l}: ${c.certainty[k]} of ${tot}</b><span>${esc(v.short)} — click to list them</span>"></a>` : "").join("")}</div><span class="small muted">${Math.round((((c.certainty.hedged || 0) + (c.certainty.uncertain || 0)) / tot) * 100)}% hedged or uncertain</span></div>`; }).join("")}</div>
  <div class="legend">${CERT.map(([k, l], i) => `<span><i style="background:${certColor(i)}"></i>${l}</span>`).join("")}</div>`;
}
function threadCard(th) {
  return `<div class="card"><div class="spread"><div class="metaline"><span class="rel-kind ${th.consistent ? "consistent" : "tension"}">${th.consistent ? "Consistent" : "Contested"}</span><a class="chip" href="#positions/${th.topic}">${esc(S.T[th.topic]?.label || titleCase(th.topic))}</a><span class="small muted">${th.members.length} statements · ${th.videos.length} appearances</span></div></div>
    <p style="font-weight:600">${esc(th.title)}</p>
    <div class="stack" style="gap:6px">${th.videos.map((vk) => { const ms = th.members.filter((m) => S.ST[m]?.video === vk); const s = S.ST[ms[0]]; return s ? `<div class="rel-item"><div class="stack" style="gap:4px;min-width:104px;align-items:flex-start">${srcChips(vk)}</div><div class="stack" style="gap:5px"><div class="quote" style="font-size:15px">${esc(s.quote.length > 230 ? s.quote.slice(0, 230) + "…" : s.quote)}</div><div class="metaline">${ms.slice(0, 4).map((m) => clipBtn(stmtClip(S.ST[m]))).join("")}${ms.length > 4 ? `<span class="small muted">+${ms.length - 4} more</span>` : ""}${cwOn() ? cwMarkTags(ms.flatMap(cwLinks), "#s/" + (ms.find((m) => cwLinks(m).length) || ms[0]), ms.length > 1 ? "these statements" : "this statement", true) : ""}</div></div></div>` : ""; }).join("")}</div></div>`;
}

function sideHtml(x) {
  const s = typeof x === "string" ? S.ST[x] : x;
  if (!s) return "";
  return `<div class="side"><div class="metaline">${srcChips(s.video)}${s.sid ? gradeBox(s.grade, true, cwWas(s)) : ""}</div>
    <div class="quote">${esc(s.quote)}</div>
    ${s.claim ? `<div class="claim">${esc(s.claim)}</div>` : ""}
    <div class="metaline">${clipBtn(s.sid ? stmtClip(s) : { video: s.video, start: s.start, end: s.end, quote: s.quote, pid: s.pid })}${s.sid ? `<a class="sid" href="#s/${s.sid}">${s.sid}</a>` : ""}${s.sid && cwOn() ? cwMarks(s.sid) : ""}</div></div>`;
}
function eitherOr(c) {
  const va = typeof c.a === "string" ? S.ST[c.a]?.video : c.a.video, vb = typeof c.b === "string" ? S.ST[c.b]?.video : c.b.video;
  const anchor = S.d.meta.anchor, hard = c.kind === "contradiction" || c.kind === "reversal";
  if (!hard || !va || !vb) return "";
  if (va === anchor && vb === anchor) return `<div class="caveat"><b>Both under oath, the same day.</b> These two answers cannot both be accurate as given; which one stands is not something Huang’s own words settle.</div>`;
  if (va === anchor || vb === anchor) { const other = S.V[va === anchor ? vb : va]; return `<div class="caveat"><b>Both cannot stand.</b> If the sworn testimony is accurate, what Huang said on ${esc(other.short)} in ${monthYear(other.date)} was not; if that earlier statement was accurate, the sworn testimony is not.</div>`; }
  return "";
}
function conflictCard(c) {
  return `<article class="card">
    <div class="spread"><div class="row"><span class="rel-kind ${c.kind}">${esc(REL_WORD[c.kind] || c.kind)}</span>
      <span class="chip">${c.scope === "cross" ? "across appearances" : c.scope === "hearing" ? "within the hearing" : "within one talk"}</span>
      ${c.topic ? `<a class="chip" href="#positions/${c.topic}">${esc(S.T[c.topic]?.label || titleCase(c.topic))}</a>` : ""}</div>
      <span class="small muted">Severity ${dots(c.sev, 3)}</span></div>
    <p>${esc(c.note)}</p>
    ${eitherOr(c)}
    <div class="pair">${sideHtml(c.a)}${sideHtml(c.b)}</div>
  </article>`;
}

Views.hearing = () => {
  const a = S.d.meta.anchor, v = S.V[a];
  const f = S.f;
  const all = S.d.statements.filter((s) => s.video === a);
  const topics = [...new Set(all.map((s) => s.topic))].map((t) => [t, S.T[t]?.label || titleCase(t)]).sort(by(1));
  const types = [...new Set(all.map((s) => s.type))].map((t) => [t, titleCase(t)]);
  let list = all.filter((s) => (!f.h_topic || s.topic === f.h_topic) && (!f.h_type || s.type === f.h_type) && (!f.h_grade || s.grade === f.h_grade) && (!f.h_ledger || s.ledger === f.h_ledger) && cwOutPass(f.h_out, s.sid)
    && (!f.h_rel || (f.h_rel === "conflict" ? (s.rel || []).some((r) => ["contradiction", "reversal", "shift", "tension"].includes(r.kind)) : (s.rel || []).some((r) => S.ST[r.sid]?.video !== a))));
  if (f.h_sort === "importance") list = list.slice().sort((x, y) => (y.importance || 0) - (x.importance || 0) || x.start - y.start);
  const n = limit("hearing", 25);
  pageSet("The sworn statements listed on this page, with the filters you have set.", [["statements", { ids: list.map((s) => s.sid) }]]);
  return `
  <div class="page-h"><span class="eyebrow">${fmtDate(v.date)} · ${esc(v.venue)} · the anchor of this record</span>
    <h1>The Senate hearing, statement by statement</h1>
    <p>${esc(v.summary?.abstract || "")}</p></div>
  <section class="panel stack">
    <div class="spread"><h2>Every sworn statement, with what Huang said before</h2><span class="count">${list.length} of ${all.length}</span></div>
    <p class="lede">Under each statement are Huang’s closest earlier (and same-day) statements on the same point: green corroborates, amber is in tension, red contradicts. Press a timecode to hear either side.</p>
    <div class="filters">
      ${selectF("h_ledger", "Against Huang’s record", (S.d.meta.ledger || []).map((x) => [x.key, `${x.label} (${x.n})`]), f.h_ledger)}
      ${selectF("h_topic", "Topic", topics, f.h_topic)}
      ${selectF("h_type", "Kind", types, f.h_type)}
      ${selectF("h_grade", "Grade", "ABCDF".split("").map((g) => [g, `${g} — ${GRADE_WORD[g]}`]), f.h_grade)}
      ${selectF("h_rel", "Show", [["conflict", "Only statements with a conflict"], ["prior", "Only statements with earlier receipts"]], f.h_rel)}
      ${selectF("h_sort", "Order", [["importance", "Most important first"]], f.h_sort)}${cwOn() ? selectF("h_out", "Outside record", cwOutOpts(), f.h_out) : ""}
    </div>
    <div class="stack">${list.slice(0, n).map((s) => stmtCard(s, { maxRel: 4 })).join("") || `<div class="empty">Nothing matches these filters.</div>`}</div>
    ${more("hearing", list.length, n)}
  </section>`;
};

Views.positions = (slug) => {
  const d = S.d;
  if (slug && S.T[slug]) return topicDetail(S.T[slug]);
  pageSet("Huang’s position on every topic, and how it moved across the five appearances.", [["topics"], ["topic_positions"]]);
  const driftChip = (t) => t.drift ? `<span class="chip ${/revers|contradict/.test(t.drift) ? "neg" : /shift|soften|harden|mixed/.test(t.drift) ? "warn" : "pos"}">${esc(titleCase(t.drift))}</span>` : "";
  return `
  <div class="page-h"><span class="eyebrow">Policy, company, moral and personal positions</span>
    <h1>Huang’s positions, and how they moved between December 2025 and the hearing</h1>
    <p>Each topic collects everything Huang said on it across the five appearances, in date order, with the most recent and sworn statement treated as the current position.</p></div>
  ${trendChart()}
  <section class="panel stack"><h2>Where Huang spent the most words</h2>
    <div class="tablewrap"><table class="t"><thead><tr><th>Topic</th>${d.videos.map((v) => `<th class="num" title="${esc(v.label)}">${esc(v.short || v.key)}</th>`).join("")}<th>Movement</th></tr></thead>
    <tbody>${d.topics.map((t) => `<tr><td><a href="#positions/${t.slug}"><b>${esc(t.label)}</b></a></td>
      ${d.videos.map((v) => { const n = t.by_video?.[v.key] || 0; return `<td>${n ? `<a class="heat" href="#statements" ${setf("s", { s_video: v.key, s_topic: t.slug })} title="${n} statements on ${esc(t.label)} in ${esc(v.label)} — click to list them" style="background:color-mix(in srgb, var(--accent) ${Math.min(70, 8 + n * 5)}%, transparent)">${n}</a>` : `<span class="heat muted">·</span>`}</td>`; }).join("")}
      <td>${driftChip(t)}</td></tr>`).join("")}</tbody></table></div></section>
  <section class="panel stack"><h2>Tone on each topic, appearance by appearance</h2>
    <p class="lede">Each small chart is one topic; each candle one appearance (Rogan, GTC, Fridman, Dwarkesh, Senate, left to right). A gap means Huang did not address the topic there. Click a chart to open the topic with every statement behind it.</p>
    <div class="grid" style="grid-template-columns:repeat(auto-fill,minmax(min(100%,230px),1fr));gap:12px">${d.topics.filter((t) => (t.candles || []).length >= 2).map((t) => `<a class="card" href="#positions/${t.slug}" style="text-decoration:none;color:inherit;padding:12px;gap:4px"><div class="spread"><b class="small">${esc(t.label)}</b><span class="small muted mono">${t.n}</span></div>${candleChart(t, { mini: true })}</a>`).join("")}</div>
    <div class="legend"><span><i style="border:2px solid var(--gA);background:transparent"></i>Ended more positive than it began</span><span><i style="background:var(--gF)"></i>Ended more negative</span></div>
  </section>
  ${(d.threads || []).length ? `<section class="panel stack"><div class="spread"><h2>The lines Huang repeats in every room</h2><span class="small muted">${d.threads.length} recurring threads, matched by meaning</span></div>
    <p class="lede">The same proposition restated in different appearances. “Consistent” means none of the versions conflict with each other; “contested” means a reviewer found a conflict between two of them.</p>
    <div class="stack">${d.threads.slice(0, limit("threads", 8)).map(threadCard).join("")}</div>${more("threads", d.threads.length, limit("threads", 8))}</section>` : ""}
  <div class="grid g2">${d.topics.filter((t) => t.headline).map((t) => `
    <a class="card" href="#positions/${t.slug}" style="text-decoration:none;color:inherit">
      <div class="spread"><h3 style="font-size:16px">${esc(t.label)}</h3>${driftChip(t)}</div>
      <p class="note">${esc(t.headline)}</p>
      <div class="small muted">${t.n} statements · ${Object.keys(t.by_video || {}).length} appearances</div></a>`).join("")}</div>`;
};

function topicDetail(t) {
  const list = S.d.statements.filter((s) => s.topic === t.slug).sort((a, b) => (S.V[a.video].date > S.V[b.video].date ? 1 : S.V[a.video].date < S.V[b.video].date ? -1 : a.start - b.start));
  const n = limit("topic-" + t.slug, 30);
  pageSet(`Everything Huang said on “${t.label}”, and the position taken in each appearance.`, [["statements", { ids: list.map((s) => s.sid) }], ["topic_positions", { where: { topic: t.slug } }]]);
  return `
  <div class="page-h"><a class="linkbtn" href="#positions">← All positions</a>
    <h1>${esc(t.label)}</h1><p>${esc(t.headline || "")}</p></div>
  ${t.timeline?.length ? `<section class="panel stack"><div class="spread"><h2>How it moved</h2>${t.drift ? `<span class="chip warn">${esc(titleCase(t.drift))}</span>` : ""}</div>
    <div class="tl">${t.timeline.map((r) => { const v = S.V[r.video]; return `<div class="tl-row ${r.video === S.d.meta.anchor ? "oath" : ""}">
      <div class="tl-date"><b>${esc(v.short || v.label)}</b>${fmtDate(v.date)}</div><div class="tl-dot"></div>
      <div class="tl-body"><p>${esc(r.stance)}</p><div class="metaline">${(r.sids || []).slice(0, 4).map((sid) => S.ST[sid] ? clipBtn(stmtClip(S.ST[sid])) : "").join("")}</div></div></div>`; }).join("")}</div>
    ${t.current ? `<div class="caveat"><b>Current position (most recent, most weight):</b> ${esc(t.current)}</div>` : ""}</section>` : ""}
  ${(t.candles || []).length ? `<section class="panel stack"><h2>How Huang sounds on this topic, room by room</h2>
    <p class="lede">One candle per appearance, as on a price chart. The body runs from the tone of the first statement on this topic in that room to the last; the wick is the full range; the tick is the average. Hollow green means the tone ended more positive than it began, solid red more negative. Each dot is one statement: hover to read it, click to open it. Tone is a sentiment model's score of Huang’s words (−1 negative to +1 positive). It shows whether Huang is expansive or guarded, not whether Huang is right.</p>
    <div class="tablewrap">${candleChart(t)}</div>
    <div id="pick-box"></div>
    <div class="stack" style="gap:6px"><span class="eyebrow">How sure Huang sounds: share of statements that are absolute, confident, hedged or uncertain</span>${certBars(t)}</div></section>` : ""}
  ${(S.d.threads || []).filter((th) => th.topic === t.slug).length ? `<section class="panel stack"><h2>Lines Huang repeats on this topic</h2><div class="stack">${(S.d.threads || []).filter((th) => th.topic === t.slug).slice(0, 6).map(threadCard).join("")}</div></section>` : ""}
  <section class="panel stack"><div class="spread"><h2>Every statement on this topic, in date order</h2><span class="count">${list.length}</span></div>
    <div class="stack">${list.slice(0, n).map((s) => stmtCard(s, { maxRel: 2 })).join("")}</div>${more("topic-" + t.slug, list.length, n)}</section>`;
}

Views.conflicts = () => {
  const f = S.f;
  const all = S.d.conflicts;
  const list = all.filter((c) => (!f.c_scope || c.scope === f.c_scope) && (!f.c_kind || c.kind === f.c_kind) && (!f.c_topic || c.topic === f.c_topic));
  const topics = [...new Set(all.map((c) => c.topic).filter(Boolean))].map((t) => [t, S.T[t]?.label || titleCase(t)]);
  const n = limit("conflicts", 20);
  pageSet("The conflicts listed on this page, with the filters you have set.", [["conflicts", { ids: list.map((c) => c.id) }]]);
  return `
  <div class="page-h"><span class="eyebrow">Self-consistency</span><h1>Where Huang contradicts himself</h1>
    <p>Pairs of Huang’s own statements that cannot both stand, that reverse over time, or that pull against each other. Candidates were found by semantic similarity and a contradiction-detection model, then each was reviewed in context; the explanation says why it was kept. Ordered by severity.</p></div>
  <section class="panel stack">
    <div class="filters">
      ${selectF("c_scope", "Where", [["cross", "Across appearances"], ["hearing", "Within the hearing"], ["within", "Within another talk"]], f.c_scope)}
      ${selectF("c_kind", "Kind", [["contradiction", "Contradiction"], ["reversal", "Reversal over time"], ["shift", "Shift in position"], ["tension", "Tension"]], f.c_kind)}
      ${selectF("c_topic", "Topic", topics, f.c_topic)}
      <span class="count">${list.length} of ${all.length}</span>
    </div>
    <div class="stack">${list.slice(0, n).map(conflictCard).join("") || `<div class="empty">Nothing matches these filters.</div>`}</div>
    ${more("conflicts", list.length, n)}
  </section>`;
};

Views.statements = () => {
  const f = S.f, d = S.d;
  const q = f.q || "";
  let list = d.statements.filter((s) => (!f.s_video || s.video === f.s_video) && (!f.s_topic || s.topic === f.s_topic) && (!f.s_domain || s.domain === f.s_domain)
    && (!f.s_type || s.type === f.s_type) && (!f.s_grade || s.grade === f.s_grade) && (!f.s_int || s.self_interest === f.s_int) && (!f.s_theme || S.T[s.topic]?.theme === f.s_theme) && (!f.s_cert || s.certainty === f.s_cert) && cwOutPass(f.s_out, s.sid) && matches(s.quote + " " + s.claim + " " + (s.context || ""), q));
  const sort = f.s_sort || "importance";
  if (sort === "importance") list = list.slice().sort((a, b) => (b.importance || 0) - (a.importance || 0) || (S.V[b.video].weight - S.V[a.video].weight));
  if (sort === "worst") list = list.slice().sort((a, b) => (a.score ?? 99) - (b.score ?? 99));
  if (sort === "recent") list = list.slice().sort((a, b) => (S.V[b.video].date > S.V[a.video].date ? 1 : -1) || a.start - b.start);
  const n = limit("statements", 30);
  pageSet("The statements listed on this page, with the filters and search you have set.", [["statements", { ids: list.map((s) => s.sid) }]]);
  const uniq = (k) => [...new Set(d.statements.map((s) => s[k]).filter(Boolean))];
  return `
  <div class="page-h"><span class="eyebrow">The full index</span><h1>All ${d.statements.length} statements</h1>
    <p>Filter by appearance, topic, kind of claim or consistency grade. Search looks at the quote, the plain-terms restatement and the context.</p></div>
  <section class="panel stack">
    <div class="filters">
      <input type="search" data-f="q" id="f-q" placeholder="Search…" value="${esc(q)}" aria-label="Search statements">
      ${selectF("s_video", "Appearance", d.videos.map((v) => [v.key, v.label]), f.s_video)}
      ${selectF("s_theme", "Theme", (d.themes || []).map((x) => [x.key, x.label]), f.s_theme)}
      ${selectF("s_topic", "Topic", d.topics.map((t) => [t.slug, t.label]), f.s_topic)}
      ${selectF("s_domain", "Domain", uniq("domain").map((x) => [x, titleCase(x)]), f.s_domain)}
      ${selectF("s_type", "Kind", uniq("type").map((x) => [x, titleCase(x)]), f.s_type)}
      ${selectF("s_grade", "Grade", "ABCDF".split("").map((g) => [g, `${g} — ${GRADE_WORD[g]}`]), f.s_grade)}
      ${selectF("s_cert", "Certainty", CERT.map(([k, l]) => [k, l]), f.s_cert)}
      ${selectF("s_int", "Interest", [["aligned", "Aligned with NVIDIA / self"], ["neutral", "Neutral"], ["against", "Against interest"]], f.s_int)}${cwOn() ? selectF("s_out", "Outside record", cwOutOpts(), f.s_out) : ""}
      <select data-f="s_sort" id="f-s_sort" aria-label="Sort"><option value="importance" ${sort === "importance" ? "selected" : ""}>Most important first</option><option value="worst" ${sort === "worst" ? "selected" : ""}>Lowest consistency first</option><option value="recent" ${sort === "recent" ? "selected" : ""}>Most recent first</option></select>
      <span class="count" id="s-count">${list.length} shown</span>
    </div>
    <div class="stack" id="list">${list.slice(0, n).map((s) => stmtCard(s, { maxRel: 2 })).join("") || `<div class="empty">Nothing matches. Try fewer filters.</div>`}</div>
    ${more("statements", list.length, n)}
  </section>`;
};

function qaCard(x) {
  const r = RESP[x.a_responsiveness] || [titleCase(x.a_responsiveness), "var(--ink-3)"];
  const toneCls = x.q_tone_score <= -1.5 ? "neg" : x.q_tone_score < 0 ? "warn" : x.q_tone_score > 0 ? "pos" : "";
  return `<article class="card" id="c-${x.qid}">
    <div class="metaline"><b>${esc(x.questioner)}</b>${srcChips(x.video)}<span class="chip ${toneCls}">${esc(titleCase(x.q_tone))}</span>
      ${x.q_grade ? `<span class="row" style="gap:5px">${letterBox(x.q_grade, "Insight of this question: 65% quality, 35% difficulty", true, cwWasQ(x))}<span class="small muted">question</span></span>` : ""}
      <span class="small muted">challenge ${dots(x.q_challenge)}</span><span class="small muted">quality ${dots(x.q_quality)}</span><span class="sid">${x.qid}</span>${cwOn() ? cwQMarks(x.qid) : ""}</div>
    <div><span class="eyebrow">Question</span><p style="font-weight:600;margin-top:3px">${esc(x.question)}</p>
      <div class="metaline" style="margin-top:6px">${clipBtn({ video: x.video, start: x.q_start, end: x.q_end, quote: x.q_quote, who: x.questioner, pid: x.q_pid })}<span class="small muted">“${esc((x.q_quote || "").slice(0, 150))}${(x.q_quote || "").length > 150 ? "…" : ""}”</span></div></div>
    <div><span class="eyebrow">Huang’s answer</span> <span class="chip" style="background:color-mix(in srgb, ${r[1]} 22%, transparent);color:var(--ink)">${esc(r[0])}</span> <span class="chip">${esc(titleCase(x.a_tone))}</span>
      <p style="margin-top:4px">${esc(x.answer || "No answer given.")}</p>
      ${x.a_quote ? `<div class="quote" style="font-size:15.5px;margin-top:6px">${esc(x.a_quote)}</div><div class="metaline" style="margin-top:6px">${clipBtn({ video: x.video, start: x.a_start, end: x.a_end, quote: x.a_quote, who: "Jensen Huang", vm: x.a_vm, pid: x.a_pid })}</div>` : ""}</div>
    ${x.notable ? `<div class="note"><b>Why it matters:</b> ${esc(x.notable)}</div>` : ""}${cwQBlock(x, "rel-item")}
  </article>`;
}

Views.qa = () => {
  const f = S.f, d = S.d;
  const q = f.qq || "";
  const pool = d.qa.filter((x) => !f.q_video || x.video === f.q_video);
  const who = [...new Set(pool.map((x) => x.questioner))].sort();
  const list = pool.filter((x) => (!f.q_who || x.questioner === f.q_who) && (!f.q_topic || x.topic === f.q_topic) && (!f.q_resp || x.a_responsiveness === f.q_resp)
    && (!f.q_tone || x.q_tone === f.q_tone) && (!f.q_hard || x.q_challenge >= +f.q_hard) && cwQPass(f.q_out, x.qid) && matches(x.question + " " + x.answer + " " + (x.q_quote || "") + " " + (x.a_quote || ""), q));
  const n = limit("qa", 25);
  pageSet("The exchanges listed on this page, with the filters you have set, and the questions Huang was asked more than once.", [["questions_answers", { ids: list.map((x) => x.qid) }], ["question_groups"]]);
  const groups = d.qa_groups || [];
  return `
  <div class="page-h"><span class="eyebrow">Catalog</span><h1>Every question put to Huang, and what Huang did with it</h1>
    <p>${d.qa.length} exchanges across four appearances (the keynote has no questions). Each answer is rated for responsiveness; each question for tone, difficulty and quality, on the same scale in every room.</p></div>
  ${groups.length ? `<section class="panel stack"><h2>Same question, different rooms</h2>
    <p class="lede">Questions that were asked more than once — by different hosts, or by different senators — matched by meaning. Does the answer survive the change of audience?</p>
    <div class="stack">${groups.slice(0, limit("qag", 6)).map((g) => `<div class="card"><div class="spread"><h3 style="font-size:15.5px">${esc(g.label)}</h3><span class="rel-kind ${g.verdict === "consistent" ? "consistent" : g.verdict === "inconsistent" ? "contradiction" : "tension"}">${esc(titleCase(g.verdict))}</span></div>
      <p class="note">${esc(g.note)}</p>
      ${g.members.map((id) => { const x = S.QA[id]; return x ? `<div class="rel-item"><div class="stack" style="gap:4px;min-width:96px;align-items:flex-start">${srcChips(x.video)}<span class="small muted">${esc(x.questioner)}</span></div>
        <div class="stack" style="gap:5px"><p class="small"><b>Q.</b> ${esc(x.question)}</p><p class="small"><b>A.</b> ${esc(x.answer)}</p><div class="metaline">${clipBtn({ video: x.video, start: x.a_start ?? x.q_start, end: x.a_end ?? x.q_end, quote: x.a_quote || x.q_quote, who: x.a_start != null ? "Jensen Huang" : x.questioner, pid: x.a_pid || x.q_pid })}<a class="sid" href="#qa/${x.qid}">${x.qid}</a>${cwOn() ? cwQMarks(x.qid, true) : ""}</div></div></div>` : ""; }).join("")}</div>`).join("")}</div>
    ${more("qag", groups.length, limit("qag", 6))}</section>` : ""}
  <section class="panel stack"><div class="spread"><h2>The catalog</h2><span class="count">${list.length} of ${d.qa.length}</span></div>
    <div class="filters">
      <input type="search" data-f="qq" id="f-qq" placeholder="Search questions and answers…" value="${esc(q)}" aria-label="Search questions and answers">
      ${selectF("q_video", "Appearance", d.videos.filter((v) => v.n_qa).map((v) => [v.key, v.label]), f.q_video)}
      ${selectF("q_who", "Asked by", who.map((w) => [w, w]), f.q_who)}
      ${selectF("q_topic", "Topic", d.topics.map((t) => [t.slug, t.label]), f.q_topic)}
      ${selectF("q_resp", "Answer", Object.entries(RESP).map(([k, v]) => [k, v[0]]), f.q_resp)}
      ${selectF("q_tone", "Question tone", ["hostile", "adversarial", "skeptical", "neutral", "friendly", "admiring"].map((x) => [x, titleCase(x)]), f.q_tone)}
      ${selectF("q_hard", "Difficulty", [["4", "Hard questions only (4–5)"], ["5", "Hardest only (5)"]], f.q_hard)}${cwOn() ? selectF("q_out", "Outside record", cwQOpts(), f.q_out) : ""}
    </div>
    <div class="stack" id="list">${list.slice(0, n).map(qaCard).join("") || `<div class="empty">Nothing matches these filters.</div>`}</div>
    ${more("qa", list.length, n)}</section>`;
};

function respBar(counts, video, who) {
  const tot = Object.values(counts || {}).reduce((a, b) => a + b, 0) || 1;
  return `<div class="bar" aria-label="How Huang answered">${Object.keys(RESP).map((k) => counts?.[k] ? `<a href="#qa" ${setf("q", { q_video: video || "", q_who: who || "", q_resp: k })} style="width:${(counts[k] / tot) * 100}%;background:${RESP[k][1]}" title="${RESP[k][0]}: ${counts[k]} answers — click to read them"></a>` : "").join("")}</div>`;
}
const respLegend = () => `<div class="legend">${Object.entries(RESP).map(([, v]) => `<span><i style="background:${v[1]}"></i>${v[0]}</span>`).join("")}</div>`;
const tonePos = (score) => `${Math.max(2, Math.min(98, ((score + 2) / 4) * 100))}%`;

Views.interactions = (key) => {
  const d = S.d;
  const withQa = d.videos.filter((v) => v.n_qa);
  const v = S.V[key] || S.V[d.meta.anchor];
  const I = v.interactions || {}, O = I.overall || {};
  pageSet(`${v.label}: every questioner with their grades, and every exchange.`, [["questioners", { where: { video: v.key } }], ["questions_answers", { where: { video: v.key } }]]);
  const BQ = v.metrics?.by_questioner || {}, VG = v.metrics?.grades || {};
  const sortKey = S.f.i_sort || "interaction";
  const sorters = { interaction: (q) => -(BQ[q.name]?.grades?.interaction_score ?? -1), questions: (q) => -(BQ[q.name]?.grades?.questions_score ?? -1), answers: (q) => -(BQ[q.name]?.grades?.answers_score ?? -1), dodged: (q) => (BQ[q.name]?.grades?.answers_score ?? 2), tone: (q) => q.tone_score ?? 0, order: (q) => d.qa.find((x) => x.video === v.key && x.questioner === q.name)?.q_start ?? 0 };
  const qs = (I.questioners || []).slice().sort((a, b) => sorters[sortKey](a) - sorters[sortKey](b));
  const ansLine = (g) => !g || !g.answerable ? "Never put a question Huang could answer" : `answered ${g.answered} of ${g.answerable} (${g.direct} directly)${g.no_recall ? `, ${g.no_recall} “don’t recall”` : ""}${g.deflected ? `, ${g.deflected} deflected` : ""}${g.declined ? `, ${g.declined} declined` : ""}`;
  const gradeTrio = (g, big) => g && g.turns ? `<div class="trio ${big ? "big" : ""}">
      <div>${letterBox(g.questions, "Insight of the questions")}<span><b>Their questions</b><i>insight ${g.questions_score.toFixed(1)} of 5 · ${g.real_questions} of ${g.turns} turns were questions</i></span></div>
      <div>${letterBox(g.answers, "How Huang answered")}<span><b>Huang’s answers</b><i>${ansLine(g)}${g.no_chance ? ` · ${g.no_chance} turn${g.no_chance > 1 ? "s" : ""} gave Huang no chance` : ""}</i></span></div>
      <div>${letterBox(g.interaction, "What the exchange produced")}<span><b>The interaction</b><i>${g.interaction_score >= 0.7 ? "real questions, real answers" : g.interaction_score >= 0.55 ? "some of what was asked got answered" : g.answerable ? "little came out of it" : "statements, not questions"}</i></span></div></div>` : "";
  const qRow = (b) => { const x = S.QA[b.qid] || d.qa.find((y) => y.video === v.key && y.q_pid === b.q_pid); return `<li><b>${esc(b.questioner || "")}</b>${b.questioner ? ": " : ""}${esc(b.question || x?.question || "")} ${x ? clipBtn({ video: x.video, start: x.q_start, end: x.q_end, quote: x.q_quote, who: x.questioner, pid: x.q_pid }) : ""}${b.why ? `<div class="small muted">${esc(b.why)}</div>` : ""}${b.how_avoided ? `<div class="small muted">How it was avoided: ${esc(b.how_avoided)}</div>` : ""}</li>`; };
  return `
  <div class="page-h"><span class="eyebrow">Who pressed Huang, how hard, and how Huang took it</span><h1>Interaction ratings</h1>
    <p>Tone runs from −2 (hostile) to +2 (admiring). Difficulty and quality run 1–5 and are separate: a hostile speech with no real question scores low on quality; a sharp, fair, well-researched question scores high whatever its tone. A sentiment model scored the same quotes independently as a cross-check.</p></div>
  <div class="row">${withQa.map((x) => `<a class="chip ${x.key === v.key ? "on" : ""}" href="#interactions/${x.key}">${esc(x.label)}</a>`).join("")}</div>
  <section class="panel stack"><h2>${esc(v.label)}: the temperature in the room</h2>
    <p>${esc(O.temperature || "")}</p>
    <div class="grid g3">
      <a class="stat" href="#qa" ${setf("q", { q_video: v.key })}><b>${(v.metrics?.mean_tone ?? 0).toFixed(2)}</b><span>average question tone (−2 hostile … +2 admiring)</span></a>
      <a class="stat" href="#qa" ${setf("q", { q_video: v.key, q_hard: "4" })}><b>${(v.metrics?.mean_challenge ?? 0).toFixed(1)}</b><span>average difficulty of questions (1–5) — click for the hard ones</span></a>
      <a class="stat" href="#qa" ${setf("q", { q_video: v.key, q_resp: "direct" })}><b>${pct(v.metrics?.direct_rate)}</b><span>of Huang’s answers were direct</span></a>
    </div>
    <div class="stack" style="gap:6px"><span class="eyebrow">How Huang answered (${v.n_qa} exchanges) — click a segment to read those answers</span>${respBar(v.metrics?.responsiveness, v.key)}${respLegend()}</div>
  </section>
  ${VG.turns ? `<section class="panel stack"><div class="spread"><h2>The interactions, graded</h2>
      <div class="filters"><select data-f="i_sort" id="f-i_sort" aria-label="Order">${[["interaction", "Best interaction first"], ["questions", "Most insightful questions first"], ["answers", "Best-answered first"], ["dodged", "Least-answered first"], ["tone", "Most hostile first"], ["order", "Order they spoke"]].map(([k, l]) => `<option value="${k}" ${sortKey === k ? "selected" : ""}>${l}</option>`).join("")}</select></div></div>
    <p class="lede">Three grades for every interaction. <b>Their questions</b>: how insightful they were (quality and difficulty). <b>Huang’s answers</b>: whether Huang answered at all and how directly, with hard questions counting more; turns where Huang was cut off or given no opening are not counted. <b>The interaction</b>: what it produced, which takes an insightful question <em>and</em> a real answer; speeches, cut-offs and dodges produce nothing.</p>
    <div class="stack" style="gap:6px"><span class="eyebrow">${esc(v.label)} as a whole</span>${gradeTrio(VG, true)}</div>
    ${qs.length > 1 ? `<div class="tablewrap"><table class="t t-grades"><thead><tr><th>Questioner</th><th>Their questions</th><th>Huang’s answers</th><th>Interaction</th><th class="num">Tone</th></tr></thead><tbody>${qs.map((q) => { const g = BQ[q.name]?.grades || {}; return `<tr><td><a href="#qa" ${setf("q", { q_video: v.key, q_who: q.name })}><b>${esc(q.name)}</b></a>${q.affiliation ? ` <span class="small muted">${esc(q.affiliation)}</span>` : ""}</td>
        <td><div class="row">${letterBox(g.questions, "", true)}<span class="small muted mono">${g.questions_score != null ? g.questions_score.toFixed(1) : "–"}</span></div></td>
        <td><div class="row">${letterBox(g.answers, "", true)}${g.answerable ? `<a class="small mono" href="#qa" ${setf("q", { q_video: v.key, q_who: q.name })} title="Huang answered ${g.answered} of the ${g.answerable} questions there was a chance to answer">${g.answered}/${g.answerable}</a>` : `<span class="small muted">no questions</span>`}</div></td>
        <td>${letterBox(g.interaction, "", true)}</td>
        <td class="num">${(q.tone_score ?? 0).toFixed(1)}</td></tr>`; }).join("")}</tbody></table></div>
    <p class="small muted">Beside each grade: the insight score out of 5, and how many questions Huang answered of those there was a chance to answer. Tone runs from −2 (hostile) to +2 (friendly). Tap a name for every exchange.</p>` : ""}
  </section>` : ""}
  <section class="panel stack"><div class="spread"><h2>Questioner by questioner</h2><span class="small muted">${{ interaction: "best interaction first", questions: "most insightful questions first", answers: "best-answered first", dodged: "least-answered first", tone: "most hostile first", order: "in the order they spoke" }[sortKey]}</span></div>
    <div class="stack">${qs.map((qr) => { const m = v.metrics?.by_questioner?.[qr.name] || {}; return `
      <div class="card"><div class="spread"><div class="row"><h3 style="font-size:16px">${esc(qr.name)}</h3>${qr.affiliation ? `<span class="chip">${esc(qr.affiliation)}</span>` : ""}<span class="chip">${esc(qr.role || "")}</span><span class="chip">${esc(qr.style || "")}</span></div>
        <span class="small muted mono">${m.n ?? qr.n_exchanges ?? 0} exchanges</span></div>
        ${gradeTrio(m.grades)}
        <div class="grid g3" style="align-items:end">
          <div class="stack" style="gap:5px"><div class="spread small"><span>Tone toward Huang</span><b class="mono">${(qr.tone_score ?? 0).toFixed(1)}</b></div><a class="tone" href="#qa" ${setf("q", { q_video: v.key, q_who: qr.name })} title="Click to read ${esc(qr.name)}'s questions"><i style="left:${tonePos(qr.tone_score ?? 0)}"></i></a><div class="scale-ends"><span>hostile</span><span>admiring</span></div></div>
          <div class="stack" style="gap:5px"><div class="small">Difficulty ${dots(qr.challenge)} <b class="mono">${(qr.challenge ?? 0).toFixed(1)}</b></div><div class="small">Question quality ${dots(qr.quality)} <b class="mono">${(qr.quality ?? 0).toFixed(1)}</b></div>${m.sent != null ? `<div class="small muted">Sentiment model on their words: ${m.sent > 0.25 ? "positive" : m.sent < -0.25 ? "negative" : m.sent < -0.1 ? "leans negative" : m.sent > 0.1 ? "leans positive" : "neutral"} (${m.sent.toFixed(2)})${m.anger != null ? ` · anger ${pct(m.anger)}` : ""}</div>` : ""}</div>
          <div class="stack" style="gap:5px"><span class="small">How Huang answered them</span>${respBar(m.responsiveness, v.key, qr.name)}${m.latency != null ? `<span class="small muted">Median pause before answering: ${m.latency.toFixed(1)} s</span>` : ""}</div>
        </div>
        <p class="note"><b>Pressed on:</b> ${esc(qr.focus || "")}</p>
        <p class="note"><b>What they got:</b> ${esc(qr.what_they_got || "")}</p>
        <p class="note"><b>Huang’s demeanor:</b> ${esc(qr.huang_demeanor || "")}</p>
        <div class="metaline"><a class="linkbtn" href="#qa" ${setf("q", { q_video: v.key, q_who: qr.name })}>See their ${m.n ?? ""} questions →</a></div>
      </div>`; }).join("")}</div></section>
  <div class="grid g2">
    <section class="panel stack"><h2>The best questions</h2><ol class="clean">${(O.best_questions || []).map(qRow).join("")}</ol></section>
    <section class="panel stack"><h2>The questions Huang did not answer</h2><ul class="clean">${(O.unanswered || []).map(qRow).join("") || "<li class='muted'>None recorded.</li>"}</ul>
      <h2 style="margin-top:8px">The softest questions</h2><ul class="clean">${(O.softest_questions || []).map(qRow).join("") || "<li class='muted'>None recorded.</li>"}</ul></section>
  </div>
  ${(O.patterns || []).length ? `<section class="panel stack"><h2>Patterns</h2><ul class="clean">${O.patterns.map((p) => `<li>${esc(p)}</li>`).join("")}</ul></section>` : ""}`;
};

Views.talks = (key, pid) => {
  const d = S.d;
  if (key && S.V[key]) return talkDetail(S.V[key], pid);
  pageSet("The five appearances, and how long each person spoke.", [["appearances"], ["speakers"]]);
  return `
  <div class="page-h"><span class="eyebrow">Sources</span><h1>The five talks: what each one is good for</h1>
    <p>Summaries by broad category, how much of each is marketing, and what a researcher can cite it for. Open a talk for chapters and the full speaker-labelled transcript.</p></div>
  <div class="stack">${d.videos.slice().reverse().map((v) => { const s = v.summary || {}; return `
    <a class="card" href="#talks/${v.key}" style="text-decoration:none;color:inherit">
      <div class="spread"><div class="row"><h3 style="font-size:18px">${esc(v.label)}</h3>${v.key === d.meta.anchor ? `<span class="chip oath">anchor · under oath</span>` : ""}</div><span class="mono small muted">${fmtDate(v.date)} · ${ts(v.duration)}</span></div>
      <p>${esc(s.one_line || "")}</p>
      <div class="stack" style="gap:5px"><div class="bar">${(s.categories || []).map((c, i) => `<i style="width:${c.share_pct}%;background:color-mix(in srgb, var(--accent) ${90 - i * 13}%, var(--surface-2))" title="${esc(c.name)} ${c.share_pct}%"></i>`).join("")}</div>
      <div class="legend">${(s.categories || []).map((c, i) => `<span><i style="background:color-mix(in srgb, var(--accent) ${90 - i * 13}%, var(--surface-2))"></i>${esc(c.name)} ${c.share_pct}%</span>`).join("")}</div></div>
      <div class="metaline"><span class="chip ${s.marketing_pct >= 50 ? "warn" : ""}">${s.marketing_pct ?? "–"}% marketing</span><span class="chip">${v.n_statements} statements</span>${v.n_qa ? `<span class="chip">${v.n_qa} questions</span>` : ""}<span class="chip">weight ${v.weight.toFixed(2)}</span></div>
    </a>`; }).join("")}</div>`;
};

function talkDetail(v, pid) {
  const s = v.summary || {}, m = v.metrics || {};
  loadTranscript(v.key, pid);
  pageSet(`Everything from ${v.label}: its summary row, statements, exchanges and the transcript with speakers.`, [["appearances", { where: { key: v.key } }], ["statements", { where: { video: v.key } }], ["questions_answers", { where: { video: v.key } }], ["transcript_paragraphs", { where: { video: v.key } }], ["speakers", { where: { video: v.key } }]]);
  return `
  <div class="page-h"><a class="linkbtn" href="#talks">← All talks</a><span class="eyebrow">${fmtDate(v.date)} · ${esc(v.venue)} · ${ts(v.duration)} · <a href="https://www.youtube.com/watch?v=${v.id}" target="_blank" rel="noopener">source video ↗</a></span>
    <h1>${esc(v.label)}</h1><p>${esc(s.abstract || "")}</p></div>
  <div class="grid g2">
    <section class="panel stack"><h2>What it covers</h2>
      ${(s.categories || []).map((c) => `<details class="cat"><summary><div class="spread small"><b>${esc(c.name)}</b><span class="mono">${c.share_pct}%</span></div><div class="meter"><i style="width:${c.share_pct}%;background:var(--accent)"></i></div><span class="small muted">${esc(c.what || "")} <u>Show the statements behind this</u></span></summary>
        <div class="stack" style="gap:8px;margin-top:8px">${(c.sids || []).map((sid) => S.ST[sid] ? `<div class="rel-item">${clipBtn(stmtClip(S.ST[sid]))}<div><div class="quote" style="font-size:15px">${esc(S.ST[sid].quote)}</div><a class="sid" href="#s/${sid}">${sid}</a></div></div>` : "").join("") || `<span class="small muted">No statements matched closely.</span>`}</div></details>`).join("")}
      <div class="caveat"><b>${s.marketing_pct ?? "–"}% marketing.</b> ${esc(s.setting || "")}</div></section>
    <section class="panel stack"><h2>What you can cite it for</h2><ul class="clean">${(s.reference_for || []).map((r) => `<li>${esc(r)}</li>`).join("")}</ul>
      <h2 style="margin-top:6px">Who spoke</h2>${(v.speakers || []).slice(0, 8).map((p) => `<div class="spread small"><span>${esc(p.name)}</span><span class="mono">${Math.round(p.seconds / 60)} min · ${pct(p.share)}</span></div>`).join("")}
      ${m.words ? `<div class="small muted">Huang: ${m.words.toLocaleString()} words at ${Math.round(m.wpm)} words/min · ${m.hedges_per_1k?.toFixed(1)} hedges and ${m.absolutes_per_1k?.toFixed(1)} absolutes per 1,000 words</div>` : ""}</section>
  </div>
  <section class="panel stack"><h2>Chapters</h2><div class="stack" style="gap:8px">${(s.chapters || []).map((c) => `<div class="rel-item">${c.start != null ? clipBtn({ video: v.key, start: c.start, end: null, quote: c.title, who: v.label, pid: c.start_pid }, ts(c.start)) : "<span></span>"}<div><b>${esc(c.title)}</b><div class="note">${esc(c.summary || "")}</div></div></div>`).join("")}</div></section>
  ${(s.internal_tensions || []).length ? `<section class="panel stack"><h2>Where Huang pulls against himself in this talk</h2>${s.internal_tensions.map((t) => `<div class="card"><div class="row"><span class="rel-kind ${t.severity === "major" ? "contradiction" : "tension"}">${esc(titleCase(t.severity))}</span></div><p>${esc(t.explanation)}</p>
    <div class="pair">${sideHtml({ video: v.key, quote: t.a_quote, start: t.a_start, end: t.a_end, pid: t.a_pid })}${sideHtml({ video: v.key, quote: t.b_quote, start: t.b_start, end: t.b_end, pid: t.b_pid })}</div></div>`).join("")}</section>` : ""}
  ${(s.notable_quotes || []).length ? `<section class="panel stack"><h2>Lines worth knowing</h2>${s.notable_quotes.map((q) => `<div class="rel-item">${clipBtn({ video: v.key, start: q.start, end: q.end, quote: q.quote, pid: q.pid }) || "<span></span>"}<div><div class="quote" style="font-size:15.5px">${esc(q.quote)}</div><div class="note">${esc(q.why || "")}</div></div></div>`).join("")}</section>` : ""}
  <section class="panel stack"><div class="spread"><h2>Transcript with speakers</h2>
      <div class="filters"><input type="search" id="trq" placeholder="Find in transcript…" aria-label="Find in transcript"><label class="small"><input type="checkbox" id="trj"> Huang only</label></div></div>
    <p class="small muted">Speaker names come from voiceprint matching${v.key === S.d.meta.anchor ? " plus a review that used the hearing’s formal recognition of each senator" : ""}. Click any paragraph to play it.</p>
    <div id="transcript" class="stack" style="gap:0"><div class="empty">Loading transcript…</div></div></section>`;
}

async function loadTranscript(key, pid) {
  await null;  // let the page be drawn first: when the transcript is already in memory there is no fetch to wait for
  if (!S.tr[key] || (S.tr[key].error && !S.tr[key].checked)) {
    try { const r = await fetch(`data/transcripts/${key}.json`); if (!r.ok) throw new Error("not published"); S.tr[key] = await r.json(); } catch (e) { S.tr[key] = { paragraphs: [], error: true, checked: true }; }
  }
  renderTranscript(key, pid);
  const q = $("#trq"), j = $("#trj");
  if (q) q.oninput = () => renderTranscript(key);
  if (j) j.onchange = () => renderTranscript(key);
}
function renderTranscript(key, pid) {
  const box = $("#transcript");
  if (!box || S.route[1] !== key) return;
  const tr = S.tr[key];
  if (tr.error) { box.innerHTML = `<div class="empty">The full transcript of this recording is not published here. Every statement and exchange from it above carries the verbatim quote and a link to the exact second of the video. The full transcript of the sworn Senate hearing is on its own page.</div>`; return; }
  const q = ($("#trq")?.value || "").trim().toLowerCase(), jOnly = $("#trj")?.checked;
  let ps = tr.paragraphs.filter((p) => (!jOnly || p.name === "Jensen Huang") && (!q || p.text.toLowerCase().includes(q)));
  const total = ps.length;
  let cap = limit("tr-" + key, 120);
  if (pid) { const i = ps.findIndex((p) => p.pid === pid); if (i >= cap) cap = S.lim["tr-" + key] = i + 40; }
  ps = ps.slice(0, cap);
  const hl = (t) => q ? esc(t).replace(new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"), (m) => `<mark>${m}</mark>`) : esc(t);
  box.innerHTML = ps.map((p) => `<div class="tr-para ${p.name === "Jensen Huang" ? "j" : ""} ${p.pid === pid ? "active" : ""}" id="p-${p.pid}" data-para="${key}|${p.s}|${p.e}|${p.pid}" tabindex="0" role="button">
      <div><div class="tr-time">${ts(p.s)}</div></div><div><div class="tr-name">${esc(p.name)}</div><div class="tr-text">${hl(p.text)}</div></div></div>`).join("") + more("tr-" + key, total, cap);
  if (pid) { const el = $("#p-" + pid); if (el) el.scrollIntoView({ block: "center" }); }
}

Views.profile = () => {
  const P = S.d.profile || {}, d = S.d;
  pageSet("The findings on this page, each with the statements it cites.", [["profile_findings"]]);
  const ev = (sids) => (sids || []).map((sid) => S.ST[sid] ? clipBtn(stmtClip(S.ST[sid])) : S.QA[sid] ? clipBtn({ video: S.QA[sid].video, start: S.QA[sid].a_start ?? S.QA[sid].q_start, end: S.QA[sid].a_end ?? S.QA[sid].q_end, quote: S.QA[sid].a_quote || S.QA[sid].q_quote, pid: S.QA[sid].a_pid || S.QA[sid].q_pid }) : "").join("");
  const block = (title, items, lede) => items?.length ? `<section class="panel stack"><h2>${esc(title)}</h2>${lede ? `<p class="lede">${esc(lede)}</p>` : ""}<div class="grid g2">${items.map((x) => `<div class="card"><h3 style="font-size:15.5px">${esc(x.title)}</h3><p class="note">${esc(x.text)}</p><div class="metaline">${ev(x.evidence)}</div></div>`).join("")}</div></section>` : "";
  const R = d.rhetoric || {};
  const cols = [["words", "Words (Huang)", 0], ["wpm", "Words / min", 0], ["hedges_per_1k", "Hedges / 1k", 1], ["absolutes_per_1k", "Absolutes / 1k", 1], ["i_we_ratio", "“I” : “we”", 2], ["norecall_per_1k", "“Don’t recall” / 1k", 2], ["direct_rate", "Direct answers", "p"], ["marketing_pct", "Marketing", "m"]];
  return `
  <div class="page-h"><span class="eyebrow">A behavioural profile built only from what Huang says on tape</span><h1>What makes Huang tick</h1><p>${esc(P.headline || "")}</p></div>
  <div class="caveat"><b>What this is and is not.</b> ${esc(P.caveat || "This is an analysis of public statements: patterns of consistency, emphasis and evasion that anyone can verify by playing the clips. It is not a psychological diagnosis and it does not establish whether any individual claim is true.")}</div>
  <section class="panel stack"><h2>The questions people actually ask</h2><div class="stack">${(P.verdicts || []).map((v) => `<div class="panel verdict stack" style="gap:8px"><h3>${esc(v.q)}</h3><div class="answer">${esc(v.a)}</div><p class="note">${esc(v.basis)}</p>${(v.for || []).length ? `<div class="grid g2"><div><span class="eyebrow">Evidence for</span><ul class="clean small">${v.for.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div><div><span class="eyebrow">Evidence against</span><ul class="clean small">${(v.against || []).map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div></div>` : ""}<div class="metaline">${ev(v.evidence)}</div></div>`).join("")}</div></section>
  ${(P.character || []).length ? `<section class="panel stack"><h2>Character evaluation</h2><p class="lede">Traits as Huang’s own statements show them, with the evidence on both sides. A rating describes Huang’s conduct in speech across these five recordings.</p><div class="grid g2">${P.character.map((c) => `<div class="card"><div class="spread"><h3 style="font-size:15.5px">${esc(c.trait)}</h3><span class="chip ${c.rating === "strong" ? "pos" : c.rating === "weak" ? "neg" : c.rating === "mixed" ? "warn" : ""}">${esc(titleCase(c.rating))}</span></div><p class="note">${esc(c.assessment)}</p>
      ${(c.for || []).length ? `<div><span class="eyebrow">Shows it</span><ul class="clean small">${c.for.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}${(c.against || []).length ? `<div><span class="eyebrow">Cuts against it</span><ul class="clean small">${c.against.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></div>` : ""}
      <div class="metaline">${ev(c.evidence)}</div></div>`).join("")}</div></section>` : ""}
  ${(P.policy_beliefs || []).length ? `<section class="panel stack"><h2>What Huang believes about policy</h2><p class="lede">Policy positions, stated as Huang states them, with how firmly each has held across the five appearances and whether it serves NVIDIA commercially.</p><div class="stack">${P.policy_beliefs.map((b) => `<div class="card"><div class="metaline"><span class="eyebrow">${esc(b.area)}</span><span class="chip ${/revers/.test(b.held) ? "neg" : /shift|condition/.test(b.held) ? "warn" : /firm/.test(b.held) ? "pos" : ""}">${esc(titleCase(b.held))}</span><span class="chip ${b.interest === "against" ? "pos" : ""}">${b.interest === "aligned" ? "serves NVIDIA's interest" : b.interest === "against" ? "against NVIDIA's interest" : "interest-neutral"}</span></div>
      <p style="font:500 16.5px/1.45 var(--serif)">${esc(b.belief)}</p><p class="note">${esc(b.consistency)}</p><div class="metaline">${ev(b.evidence)}</div></div>`).join("")}</div></section>` : ""}
  ${(P.philosophies || []).length ? `<section class="panel stack"><h2>The philosophies Huang lives by</h2><div class="grid g2">${P.philosophies.map((x) => { const q = S.ST[x.in_his_words]; return `<div class="card"><h3 style="font-size:15.5px">${esc(x.title)}</h3><p class="note">${esc(x.text)}</p>${q ? `<div class="quote" style="font-size:15.5px">${esc(q.quote)}</div><div class="metaline">${clipBtn(stmtClip(q))}${srcChips(q.video)}</div>` : ""}<div class="metaline">${ev((x.evidence || []).filter((id) => id !== x.in_his_words))}</div></div>`; }).join("")}</div></section>` : ""}
  ${block("What drives Huang", P.drives, "Themes Huang returns to unprompted, in every room.")}
  ${block("How Huang argues", P.patterns, "Recurring moves in how Huang persuades, reframes and defends.")}
  ${block("How Huang behaves under pressure", P.pressure, "What changes when the questions turn hostile and the answers are sworn.")}
  ${Object.keys(R).length ? `<section class="panel stack"><h2>The same man in five rooms, by the numbers</h2>
    <p class="lede">Computed from Huang’s own words in each transcript. Hedges are words like “I think”, “probably”, “to my knowledge”; absolutes are “never”, “always”, “every”, “no evidence”. Shifts between rooms are signals of register, not proof of anything.</p>
    <div class="tablewrap"><table class="t"><thead><tr><th>Appearance</th>${cols.map((c) => `<th class="num">${c[1]}</th>`).join("")}</tr></thead>
    <tbody>${d.videos.map((v) => { const r = R[v.key] || {}; return `<tr><td><b>${esc(v.short || v.label)}</b><div class="small muted">${monthYear(v.date)}</div></td>${cols.map(([k, , f]) => { const x = k === "marketing_pct" ? v.summary?.marketing_pct : r[k]; const txt = x == null ? "–" : f === "p" ? pct(x) : f === "m" ? x + "%" : Number(x).toLocaleString(undefined, { maximumFractionDigits: f, minimumFractionDigits: f });
      const link = x == null ? "" : k === "norecall_per_1k" ? `href="#statements" ${setf("s", { s_video: v.key, s_type: "non_answer" })}` : k === "direct_rate" ? `href="#qa" ${setf("q", { q_video: v.key, q_resp: "direct" })}` : k === "marketing_pct" ? `href="#statements" ${setf("s", { s_video: v.key, s_type: "promotion" })}` : k === "words" || k === "wpm" ? `href="#talks/${v.key}"` : "";
      return `<td class="num">${link ? `<a ${link}>${txt}</a>` : txt}</td>`; }).join("")}</tr>`; }).join("")}</tbody></table></div></section>` : ""}
  <section class="panel stack"><h2>If you have a decision to make</h2><div class="grid g3">${Object.entries(P.lenses || {}).map(([k, l]) => `<div class="card"><span class="eyebrow">${esc(l.audience || k)}</span><p><b>${esc(l.summary)}</b></p><ul class="clean small">${(l.points || []).map((p) => `<li>${esc(p.text)} <span class="metaline" style="display:inline-flex">${ev(p.evidence)}</span></li>`).join("")}</ul></div>`).join("")}</div></section>`;
};


/* ---- trends: one line per theme (or per topic within a theme) across the five appearances ---- */
const CERT_SCORE = { absolute: 1, confident: 0.75, hedged: 0.4, uncertain: 0.15 };
const isConflict = (r) => ["contradiction", "reversal", "shift", "tension"].includes(r.kind);
const TREND_METRICS = {
  strength: { label: "Strength of Huang’s statements", lo: 0, hi: 1, ticks: [[0.15, "uncertain"], [0.4, "hedged"], [0.75, "confident"], [1, "absolute"]], fmt: (v) => v.toFixed(2),
    note: "Strength is how firmly Huang states things: each statement is scored absolute 1.0, confident 0.75, hedged 0.4 or uncertain 0.15 and averaged, weighting important statements more.",
    val: (xs) => { const w = xs.reduce((n, s) => n + (s.importance || 3), 0); return w ? xs.reduce((n, s) => n + (s.importance || 3) * (CERT_SCORE[s.certainty] ?? 0.6), 0) / w : null; } },
  tone: { label: "Tone of Huang’s statements", lo: -1, hi: 1, ticks: [[-1, "negative −1"], [0, "neutral 0"], [1, "positive +1"]], fmt: (v) => (v > 0 ? "+" : "") + v.toFixed(2),
    note: "Tone is a sentiment model's score of Huang’s words, averaged per appearance (−1 negative to +1 positive).",
    val: (xs) => { const ys = xs.filter((s) => s.sent != null); return ys.length ? ys.reduce((n, s) => n + s.sent, 0) / ys.length : null; } },
  conflict: { label: "Share of statements in conflict", lo: 0, hi: 1, ticks: [[0, "0%"], [0.25, "25%"], [0.5, "50%"], [0.75, "75%"], [1, "100%"]], fmt: (v) => Math.round(v * 100) + "%",
    note: "The share of Huang’s statements on the theme that a reviewer found in conflict with another of Huang’s statements (contradiction, reversal, shift or tension).",
    val: (xs) => (xs.length ? xs.filter((s) => (s.rel || []).some(isConflict)).length / xs.length : null) },
};
function trendChart() {
  const d = S.d, f = S.f, metric = TREND_METRICS[f.t_metric] || TREND_METRICS.strength, mk = f.t_metric || "strength";
  const theme = f.t_theme || "";
  const series = theme
    ? d.topics.filter((tp) => tp.theme === theme).slice(0, 8).map((tp, i) => ({ key: tp.slug, label: tp.label, color: `var(--s${i + 1})`, pick: (s) => s.topic === tp.slug, link: { s_topic: tp.slug } }))
    : (d.themes || []).filter((th) => th.key !== "other").map((th, i) => ({ key: th.key, label: th.label, color: `var(--s${i + 1})`, pick: (s) => (S.T[s.topic]?.theme || "other") === th.key, link: { s_theme: th.key } }));
  const hide = new Set((f.t_hide || "").split(",").filter(Boolean));
  const W = 900, H = 340, padL = 86, padR = 210, padT = 18, padB = 46;
  // appearances are evenly spaced in date order: three of the five fall within six weeks, so a true time axis would stack them
  const xi = Object.fromEntries(d.videos.map((v, i) => [v.date + v.key, padL + 20 + (i / (d.videos.length - 1)) * (W - padL - padR - 40)]));
  const x = (iso, key) => xi[iso + (key || d.videos.find((v) => v.date === iso).key)];
  const y = (v) => padT + (1 - (v - metric.lo) / (metric.hi - metric.lo)) * (H - padT - padB);
  const grid = metric.ticks.map(([v, l]) => `<line class="cgrid ${v === 0 && metric.lo < 0 ? "zero" : ""}" x1="${padL}" x2="${W - padR}" y1="${y(v)}" y2="${y(v)}"></line><text class="caxis" x="${padL - 8}" y="${y(v) + 4}" text-anchor="end">${l}</text>`).join("");
  const xl = d.videos.map((v) => `<line class="cgrid" x1="${x(v.date, v.key)}" x2="${x(v.date, v.key)}" y1="${padT}" y2="${H - padB}"></line><text class="clabel" x="${x(v.date, v.key)}" y="${H - padB + 18}" text-anchor="middle">${esc(v.short)}</text><text class="caxis" x="${x(v.date, v.key)}" y="${H - padB + 33}" text-anchor="middle">${fmtDate(v.date)}${v.key === d.meta.anchor ? " · sworn" : ""}</text>`).join("");
  const ends = [];
  const lines = series.map((se) => {
    if (hide.has(se.key)) return "";
    const pts = d.videos.map((v, vi) => { const xs = d.statements.filter((s) => s.video === v.key && se.pick(s)); const val = metric.val(xs); return val == null ? null : { v, vi, val, n: xs.length }; }).filter(Boolean);
    if (!pts.length) return "";
    const segs = pts.slice(1).map((p, i) => `<line x1="${x(pts[i].v.date, pts[i].v.key)}" y1="${y(pts[i].val)}" x2="${x(p.v.date, p.v.key)}" y2="${y(p.val)}" stroke="${se.color}" stroke-width="2" ${p.vi - pts[i].vi > 1 ? 'stroke-dasharray="5 5"' : ""}></line>`).join("");
    const dots = pts.map((p) => `<a href="#statements" ${setf("s", { s_video: p.v.key, ...se.link })} data-tip="${esc(`<b>${se.label}</b><span>${p.v.short}, ${monthYear(p.v.date)}: ${metric.label.toLowerCase()} ${metric.fmt(p.val)} across ${p.n} statement${p.n > 1 ? "s" : ""}. Click to read them.</span>`)}"><circle cx="${x(p.v.date, p.v.key)}" cy="${y(p.val)}" r="5.5" fill="${se.color}" stroke="var(--surface)" stroke-width="2"></circle></a>`).join("");
    const last = pts[pts.length - 1];
    ends.push({ y: y(last.val), x: x(last.v.date, last.v.key), label: se.label, color: se.color });
    return segs + dots;
  }).join("");
  ends.sort((p, q) => p.y - q.y);
  for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
  const labels = ends.map((e) => `<line x1="${e.x + 7}" x2="${W - padR + 8}" y1="${e.y}" y2="${e.y}" stroke="${e.color}" stroke-width="1" opacity="0.5"></line><text class="caxis" x="${W - padR + 12}" y="${e.y + 4}" style="fill:var(--ink-2)">${esc(e.label.length > 30 ? e.label.slice(0, 29) + "…" : e.label)}</text>`).join("");
  return `<section class="panel stack"><h2>${metric.label} over time, theme by theme</h2>
    <p class="lede">${metric.note} The five appearances are in date order, evenly spaced. A dashed stretch means Huang did not address the theme in an appearance in between. Hover a point for the number; click it to read the statements behind it; click a name in the legend to hide or show its line.</p>
    <div class="filters">
      <select data-f="t_metric" id="f-t_metric" aria-label="Measure">${Object.entries(TREND_METRICS).map(([k, m]) => `<option value="${k}" ${mk === k ? "selected" : ""}>Measure: ${m.label.toLowerCase()}</option>`).join("")}</select>
      <select data-f="t_theme" id="f-t_theme" aria-label="Lines"><option value="">Lines: the seven themes</option>${(d.themes || []).filter((th) => th.key !== "other").map((th) => `<option value="${th.key}" ${theme === th.key ? "selected" : ""}>Lines: topics within ${esc(th.label)}</option>`).join("")}</select>
    </div>
    <div class="tablewrap"><svg viewBox="0 0 ${W} ${H}" class="candles" role="img" aria-label="${metric.label} by theme across the five appearances">${grid}${xl}${lines}${labels}</svg></div>
    <div class="legend">${series.map((se) => `<button class="chip ${hide.has(se.key) ? "" : "on-line"}" data-toggle-line="${se.key}" style="${hide.has(se.key) ? "opacity:.5" : ""}"><i style="background:${se.color}"></i>${esc(se.label)}</button>`).join("")}</div>
  </section>`;
}

/* ---- watch live: the video drives a moving tracker ---- */
S.watch = { key: null, t: 0, speaker: "", topic: "", timer: null, lastPara: null };
const W_W = 1000;
function watchData(key) {
  const v = S.V[key], dur = v.duration || 1;
  const sts = S.d.statements.filter((s) => s.video === key).sort(by("start"));
  const qa = S.d.qa.filter((x) => x.video === key).sort(by("q_start"));
  const blocks = {};
  qa.forEach((x) => { const b = blocks[x.questioner] || (blocks[x.questioner] = { name: x.questioner, s: x.q_start, e: x.a_end || x.q_end, n: 0 }); b.s = Math.min(b.s, x.q_start); b.e = Math.max(b.e, x.a_end || x.q_end); b.n++; });
  return { v, dur, sts, qa, blocks: Object.values(blocks).sort(by("s")) };
}
const wx = (t, dur) => (t / dur) * W_W;
Views.watch = (key) => {
  const d = S.d;
  key = S.V[key] ? key : d.meta.anchor;
  const Wd = watchData(key), v = Wd.v, Wt = S.watch;
  pageSet(`${v.label}: every exchange, every statement and the transcript with speakers.`, [["questions_answers", { where: { video: key } }], ["statements", { where: { video: key } }], ["transcript_paragraphs", { where: { video: key } }]]);
  if (Wt.key !== key) { Wt.key = key; Wt.t = Wd.sts[0] ? Math.max(0, Wd.sts[0].start - 5) : 0; Wt.speaker = ""; Wt.topic = ""; }
  if (!S.tr[key]) loadTranscriptFor(key);
  const paras = S.tr[key]?.paragraphs || [];
  const topics = [...new Set(Wd.sts.map((s) => s.topic))].map((tp) => [tp, S.T[tp]?.label || titleCase(tp), Wd.sts.filter((s) => s.topic === tp).length]).sort((p, q) => q[2] - p[2]);
  const lane = paras.map((p) => { const isJ = p.name === "Jensen Huang", sel = Wt.speaker && p.name === Wt.speaker; return `<rect x="${wx(p.s, Wd.dur).toFixed(1)}" y="${isJ ? 46 : 24}" width="${Math.max(0.6, wx(p.e - p.s, Wd.dur)).toFixed(1)}" height="16" fill="${isJ ? "var(--accent)" : sel ? "var(--s2)" : "var(--ink-3)"}" opacity="${isJ || sel ? 0.95 : Wt.speaker ? 0.25 : 0.6}"></rect>`; }).join("");
  const blockLabels = Wd.blocks.map((b, i) => `<g class="wblock" data-seek="${b.s}" data-tip="${esc(`<b>${b.name}</b><span>${b.n} exchanges, ${ts(b.s)}–${ts(b.e)}. Click to jump there.</span>`)}"><rect x="${wx(b.s, Wd.dur).toFixed(1)}" y="2" width="${Math.max(3, wx(b.e - b.s, Wd.dur)).toFixed(1)}" height="16" rx="3" fill="${Wt.speaker === b.name ? "var(--s2)" : i % 2 ? "var(--surface-2)" : "var(--line)"}"></rect>${wx(b.e - b.s, Wd.dur) > b.name.split(" ").pop().length * 6.6 + 6 ? `<text x="${(wx(b.s, Wd.dur) + 3).toFixed(1)}" y="14" class="caxis" style="fill:var(--ink)">${esc(b.name.split(" ").pop())}</text>` : ""}</g>`).join("");
  const marks = Wd.sts.map((s) => { const conf = (s.rel || []).some(isConflict), dim = Wt.topic && s.topic !== Wt.topic; return `<circle data-dot="${s.sid}" data-box="watch-pick" class="dot" cx="${wx(s.start, Wd.dur).toFixed(1)}" cy="${conf ? 76 : 90}" r="${conf ? 4.5 : 3.5}" fill="var(--g${s.grade})" opacity="${dim ? 0.12 : 0.95}"></circle>`; }).join("");
  // cumulative lines: what kinds of statement pile up as the session runs
  const kinds = [["admission", "Admissions", "var(--s3)"], ["denial", "Denials", "var(--s1)"], ["non_answer", "“Don’t recall / don’t know”", "var(--s2)"], ["conflict", "Statements later found in conflict", "var(--s8)"]];
  const CH = 150, cmax = Math.max(4, ...kinds.map(([k]) => Wd.sts.filter((s) => (k === "conflict" ? (s.rel || []).some(isConflict) : s.type === k)).length));
  const cy = (n) => CH - 16 - (n / cmax) * (CH - 30);
  const cum = kinds.map(([k, label, color]) => { let n = 0; const pts = [`0,${cy(0)}`]; Wd.sts.forEach((s) => { if (k === "conflict" ? (s.rel || []).some(isConflict) : s.type === k) { pts.push(`${wx(s.start, Wd.dur).toFixed(1)},${cy(n).toFixed(1)}`); n++; pts.push(`${wx(s.start, Wd.dur).toFixed(1)},${cy(n).toFixed(1)}`); } }); pts.push(`${W_W},${cy(n).toFixed(1)}`); return { k, label, color, n, path: pts.join(" ") }; });
  return `
  <div class="page-h"><span class="eyebrow">${fmtDate(v.date)} · ${esc(v.venue)}</span><h1>Watch ${v.key === d.meta.anchor ? "the hearing" : esc(v.label)} with a live tracker</h1>
    <p>Press play and everything below follows the video: who is speaking, the exchange in progress, each statement as it is made, with what Huang said before, and the running totals. Click anywhere on the timeline, a senator, a topic or a dot to jump the video there.</p></div>
  <div class="row">${d.videos.map((x) => `<a class="chip ${x.key === key ? "on" : ""}" href="#watch/${x.key}">${esc(x.short)}</a>`).join("")}<button class="btn primary" data-watch-play>▶ Play from ${ts(Wt.t)}</button><span class="small muted" id="w-clock">${ts(Wt.t)} / ${ts(Wd.dur)}</span></div>
  <section class="panel stack" style="gap:10px">
    <div class="spread"><h2>Timeline</h2><div class="legend"><span><i style="background:var(--accent)"></i>Huang speaking</span><span><i style="background:var(--ink-3)"></i>others</span><span>dots = Huang’s statements, coloured by consistency grade; upper row = found in conflict</span></div></div>
    <div class="tablewrap"><svg viewBox="0 0 ${W_W} 104" class="wtl" id="w-tl" preserveAspectRatio="none" role="img" aria-label="Timeline of speakers and statements; click to seek">
      <rect x="0" y="0" width="${W_W}" height="104" fill="transparent" data-seekbar="1"></rect>${blockLabels}<g style="pointer-events:none">${lane}</g>${marks}
      <line id="w-head" x1="${wx(Wt.t, Wd.dur)}" x2="${wx(Wt.t, Wd.dur)}" y1="0" y2="104" stroke="var(--ink)" stroke-width="2" style="pointer-events:none"></line></svg></div>
    <div class="filters">
      ${selectF("w_speaker", "Speaker", Wd.blocks.map((b) => [b.name, `${b.name} (${b.n})`]), Wt.speaker)}
      ${selectF("w_topic", "Topic", topics.map(([k, l, n]) => [k, `${l} (${n})`]), Wt.topic)}
      <span class="small muted">Choosing a speaker jumps to their first question; choosing a topic highlights its statements.</span></div>
    <div id="watch-pick"></div>
  </section>
  <div class="grid g2" style="align-items:start">
    <section class="panel stack"><h2>Now</h2><div id="w-now" class="stack"></div></section>
    <section class="panel stack"><h2>Just said</h2><p class="small muted">Statements as the video passes them, newest first, with what else Huang has said on the point.</p><div id="w-feed" class="stack"></div></section>
  </div>
  <section class="panel stack"><h2>Running totals</h2>
    <div class="tablewrap"><svg viewBox="0 0 ${W_W} ${CH}" class="wtl" preserveAspectRatio="none" style="height:150px" role="img" aria-label="Cumulative counts of admissions, denials, non-answers and conflicted statements">
      <defs><clipPath id="w-clip"><rect id="w-clip-rect" x="0" y="0" width="${wx(Wt.t, Wd.dur)}" height="${CH}"></rect></clipPath></defs>
      ${[0, 0.5, 1].map((g) => `<line class="cgrid" x1="0" x2="${W_W}" y1="${cy(cmax * g)}" y2="${cy(cmax * g)}"></line>`).join("")}
      ${cum.map((c) => `<polyline points="${c.path}" fill="none" stroke="${c.color}" stroke-width="1.5" opacity="0.22" vector-effect="non-scaling-stroke"></polyline><polyline points="${c.path}" fill="none" stroke="${c.color}" stroke-width="2.5" clip-path="url(#w-clip)" vector-effect="non-scaling-stroke"></polyline>`).join("")}
      <line id="w-head2" x1="${wx(Wt.t, Wd.dur)}" x2="${wx(Wt.t, Wd.dur)}" y1="0" y2="${CH}" stroke="var(--ink)" stroke-width="2" vector-effect="non-scaling-stroke"></line>
      <rect x="0" y="0" width="${W_W}" height="${CH}" fill="transparent" data-seekbar="1"></rect></svg></div>
    <div class="grid g4" id="w-counts">${cum.map((c) => `<a class="stat" href="#statements" ${setf("s", c.k === "conflict" ? { s_video: key } : { s_video: key, s_type: c.k })}><b style="color:${c.color}"><span data-count="${c.k}">0</span><span class="muted" style="font-size:14px"> / ${c.n}</span></b><span>${c.label}</span></a>`).join("")}</div>
    ${Wd.qa.length ? `<div class="stack" style="gap:6px"><span class="eyebrow">How Huang has answered so far</span><div id="w-resp"></div>${respLegend()}</div>` : ""}
    <div class="stack" style="gap:6px"><span class="eyebrow">What Huang has talked about so far</span><div id="w-topics" class="stack" style="gap:4px"></div></div>
  </section>`;
};
async function loadTranscriptFor(key) {
  try { S.tr[key] = await (await fetch(`data/transcripts/${key}.json`)).json(); } catch (e) { S.tr[key] = { paragraphs: [], error: true }; }
  if (S.route[0] === "watch") render();
}
function watchSeek(t, play = true) {
  const Wt = S.watch, v = S.V[Wt.key];
  Wt.t = Math.max(0, Math.min((v.duration || 1) - 1, t));
  if (play) Player.play({ video: Wt.key, start: Wt.t, end: null, baseStart: Wt.t, baseEnd: null, quote: "", who: v.label });
  watchTick(true);
}
function watchTick(force) {
  if (S.route[0] !== "watch" || !S.d) return;
  const Wt = S.watch, key = Wt.key, Wd = watchData(key);
  let live = false;
  try { if (Player.yt && Player.clip && Player.clip.video === key && Player.yt.getPlayerState && [1, 3].includes(Player.yt.getPlayerState())) { const ct = Player.yt.getCurrentTime(); if (ct > 0) { Wt.t = ct; live = true; } } } catch (e) {}
  if (!live && !force) return;
  const t = Wt.t, hx = wx(t, Wd.dur);
  ["w-head", "w-head2"].forEach((id) => { const el = document.getElementById(id); if (el) { el.setAttribute("x1", hx); el.setAttribute("x2", hx); } });
  const clip = document.getElementById("w-clip-rect"); if (clip) clip.setAttribute("width", hx);
  const clock = $("#w-clock"); if (clock) clock.textContent = `${ts(t)} / ${ts(Wd.dur)}${live ? " · live" : ""}`;
  // now speaking + current exchange
  const paras = S.tr[key]?.paragraphs || [];
  const p = paras.find((x) => x.s <= t && t < x.e + 1.5) || [...paras].reverse().find((x) => x.s <= t);
  const ex = [...Wd.qa].reverse().find((x) => x.q_start <= t + 0.5);
  const qr = ex && (S.V[key].interactions?.questioners || []).find((q) => q.name === ex.questioner);
  const now = $("#w-now");
  if (now && (force || Wt.lastPara !== (p && p.pid) + "|" + (ex && ex.qid))) {
    Wt.lastPara = (p && p.pid) + "|" + (ex && ex.qid);
    S.clips = S.clips.slice(0, 4000);
    const r = ex ? RESP[ex.a_responsiveness] || [titleCase(ex.a_responsiveness), "var(--ink-3)"] : null;
    now.innerHTML = `${p ? `<div class="rel-item" style="grid-template-columns:minmax(0,1fr)"><div><span class="eyebrow">Speaking now · ${ts(p.s)}</span><p style="margin-top:4px"><b style="color:${p.name === "Jensen Huang" ? "var(--accent)" : "var(--ink)"}">${esc(p.name)}</b></p><p class="tr-text" style="font-size:15px;max-height:7.6em;overflow:auto">${esc(p.text)}</p></div></div>` : `<p class="muted">Nothing spoken at this point.</p>`}
      ${ex ? `<div class="rel-item" style="grid-template-columns:minmax(0,1fr)"><div class="stack" style="gap:6px"><span class="eyebrow">Exchange in progress</span><p><b>${esc(ex.questioner)}</b> asks: ${esc(ex.question)}</p><div class="metaline"><span class="chip ${ex.q_tone_score <= -1.5 ? "neg" : ex.q_tone_score < 0 ? "warn" : ex.q_tone_score > 0 ? "pos" : ""}">${esc(titleCase(ex.q_tone))}</span><span class="small muted">difficulty ${dots(ex.q_challenge)}</span><span class="small muted">quality ${dots(ex.q_quality)}</span></div>
        ${ex.a_start != null && ex.a_start <= t + 1 ? `<p><b>Huang answers:</b> ${esc(ex.answer || "")} <span class="chip" style="background:color-mix(in srgb, ${r[1]} 22%, transparent);color:var(--ink)">${esc(r[0])}</span></p>` : `<p class="muted">Answer coming…</p>`}
        ${qr ? `<div class="small muted">${esc(ex.questioner)} overall: tone ${(qr.tone_score ?? 0).toFixed(1)} (−2 hostile … +2 admiring), difficulty ${(qr.challenge ?? 0).toFixed(1)}, ${esc(qr.style || "")}. <a href="#interactions/${key}">All interactions →</a></div>` : ""}</div></div>` : ""}`;
  }
  // feed of statements already made
  const said = Wd.sts.filter((s) => s.start <= t);
  const feed = $("#w-feed");
  if (feed && (force || feed.dataset.n !== String(said.length))) {
    feed.dataset.n = said.length;
    feed.innerHTML = said.slice(-3).reverse().map((s) => stmtCard(s, { maxRel: 2 })).join("") || `<p class="muted">No statements yet at this point.</p>`;
  }
  const cnt = (k) => said.filter((s) => (k === "conflict" ? (s.rel || []).some(isConflict) : s.type === k)).length;
  document.querySelectorAll("[data-count]").forEach((el) => { el.textContent = cnt(el.dataset.count); });
  const resp = $("#w-resp");
  if (resp) { const c = {}; Wd.qa.filter((x) => (x.a_start ?? x.q_end) <= t).forEach((x) => { c[x.a_responsiveness || "none"] = (c[x.a_responsiveness || "none"] || 0) + 1; }); resp.innerHTML = Object.keys(c).length ? respBar(c, key) : `<div class="bar"></div>`; }
  const tp = $("#w-topics");
  if (tp && (force || tp.dataset.n !== String(said.length))) {
    tp.dataset.n = said.length;
    const c = {}; said.forEach((s) => { c[s.topic] = (c[s.topic] || 0) + 1; });
    const tot = {}; Wd.sts.forEach((s) => { tot[s.topic] = (tot[s.topic] || 0) + 1; });
    const max = Math.max(1, ...Object.values(tot));
    tp.innerHTML = Object.entries(tot).sort((p, q) => q[1] - p[1]).slice(0, 10).map(([k, n]) => `<a href="#positions/${k}" class="wbar" title="${c[k] || 0} of ${n} statements so far"><span>${esc(S.T[k]?.label || titleCase(k))}</span><div class="meter"><i style="width:${((c[k] || 0) / max) * 100}%;background:var(--accent)"></i></div><b class="mono">${c[k] || 0}</b></a>`).join("");
  }
}
setInterval(() => watchTick(false), 500);
document.addEventListener("click", (e) => {
  const bar = e.target.closest("[data-seekbar]");
  if (bar) { const svg = bar.ownerSVGElement, r = svg.getBoundingClientRect(); watchSeek(((e.clientX - r.left) / r.width) * (S.V[S.watch.key].duration || 1)); return; }
  const blk = e.target.closest("[data-seek]");
  if (blk) { watchSeek(+blk.dataset.seek); return; }
  if (e.target.closest("[data-watch-play]")) { watchSeek(S.watch.t); return; }
  const tl = e.target.closest("[data-toggle-line]");
  if (tl) { const h = new Set((S.f.t_hide || "").split(",").filter(Boolean)); h.has(tl.dataset.toggleLine) ? h.delete(tl.dataset.toggleLine) : h.add(tl.dataset.toggleLine); S.f.t_hide = [...h].join(","); const yy = window.scrollY; render(); window.scrollTo(0, yy); }
});

/* ---- the Judge: prepared claims tested against Huang’s own recorded statements ---- */
const VERDICT_STYLE = { sustained: ["Sustained by Huang’s own words", "var(--gA)"], contradicted: ["Contradicted by Huang’s own words", "var(--gF)"], conflicted: ["Huang’s own record conflicts on this", "var(--gC)"], not_established: ["Not established by Huang’s statements", "var(--s8)"] };
S.judge = { index: null, id: null, cache: {}, loading: false };
function evClips(ids) {
  return (ids || []).map((id) => S.ST[id] ? clipBtn(stmtClip(S.ST[id])) + `<a class="sid" href="#s/${id}">${id}</a>` : S.QA[id] ? clipBtn({ video: S.QA[id].video, start: S.QA[id].a_start ?? S.QA[id].q_start, end: S.QA[id].a_end ?? S.QA[id].q_end, quote: S.QA[id].a_quote || S.QA[id].q_quote, who: S.QA[id].a_start != null ? "Jensen Huang" : S.QA[id].questioner, pid: S.QA[id].a_pid || S.QA[id].q_pid }) + `<a class="sid" href="#qa/${id}">${id}</a>` : "").join("");
}
const STATUS_STYLE = { admitted: ["Admitted", "pos"], asserted: ["Asserted by Huang", "pos"], denied: ["Denied by Huang", "neg"], conceded_false: ["Huang concedes it is not so", "neg"], conflicting: ["Huang’s statements conflict", "warn"], not_recalled: ["Not recalled", ""], not_addressed: ["Not addressed", ""] };
function judgeResult(r) {
  const R = r.ruling, P = r.panel, C = r.checks || {}, sig = r.evidence?.signals || {};
  const vs = P ? VERDICT_STYLE[P.verdict] || [P.verdict, "var(--s8)"] : null;
  const pts = (title, list) => `<div class="stack" style="gap:8px"><span class="eyebrow">${title}</span>${list && list.length ? list.map((p) => `<div class="rel-item" style="grid-template-columns:minmax(0,1fr)"><div class="stack" style="gap:6px"><p>${esc(p.point)}</p><div class="metaline">${evClips(p.evidence)}</div></div></div>`).join("") : `<p class="muted">Nothing Huang said.</p>`}</div>`;
  const sts = (r.evidence?.statements || []).map((id) => S.ST[id]).filter(Boolean);
  const nliChip = (g) => !g || g.nli_entail == null ? "" : g.nli_entail >= 0.5 ? `<span class="chip pos" title="Cross-encoder NLI model: probability that this statement entails the claim">model: entails ${g.nli_entail.toFixed(2)}</span>` : g.nli_contra >= 0.5 ? `<span class="chip neg" title="Cross-encoder NLI model: probability that this statement contradicts the claim">model: contradicts ${g.nli_contra.toFixed(2)}</span>` : `<span class="chip" title="Cross-encoder NLI model found neither entailment nor contradiction">model: neutral</span>`;
  const el = R ? R.claim_analysis.elements : [];
  const q = R ? R.claim_analysis.qualifiers : null;
  return `<article class="card" style="gap:16px">
    <div><span class="eyebrow">The claim</span><p style="font:500 19px/1.4 var(--serif);margin-top:4px">${esc(r.claim)}</p></div>
    ${R ? `<div class="verdict-banner" style="border-color:${vs[1]}"><div class="spread"><b style="font-size:18px">${esc(vs[0])}</b><div class="row"><span class="chip">${P.votes.length > 1 ? `bench: ${esc(P.agreement)} agree` : "single judge"}</span><span class="chip">confidence: ${esc(P.confidence)}</span></div></div><p style="font:500 17px/1.45 var(--serif)">${esc(R.ruling)}</p>${P.split ? `<p class="note"><b>Split bench:</b> the judges did not agree; the full ruling is shown and confidence is low.</p>` : ""}</div>
      <p>${esc(R.reasoning)}</p>${cwOn() ? cwJudgePanel(r.id) : ""}
      <div class="stack" style="gap:8px"><span class="eyebrow">The claim, element by element</span>
        <p class="small muted">A claim holds only if each of its parts holds. ${esc(R.claim_analysis.restated)}${q && (q.negation || /\w/.test((q.temporal + q.numeric + q.modal).replace(/none/gi, ""))) ? ` <b>Watch for:</b> ${[q.negation ? "negation" : "", /none|^$/i.test(q.temporal) ? "" : "timing — " + q.temporal, /none|^$/i.test(q.numeric) ? "" : "numbers — " + q.numeric, /^none|^$/i.test(q.modal) ? "" : "wording — " + q.modal].filter(Boolean).map(esc).join("; ")}.` : ""}</p>
        <div class="tablewrap"><table class="t t-stack"><thead><tr><th>Element</th><th>Kind</th><th>What Huang’s words show</th><th>Evidence</th></tr></thead><tbody>${el.map((e) => { const f = R.findings.find((x) => x.element === e.id) || {}; const ss = STATUS_STYLE[f.status] || [f.status || "–", ""]; return `<tr><td data-l="Element"><b>${esc(e.id)}</b> ${esc(e.element)}</td><td class="small" data-l="Kind">${esc(titleCase(e.kind))}</td><td data-l="What Huang’s words show"><span class="chip ${ss[1]}">${esc(ss[0])}</span><div class="small" style="margin-top:4px">${esc(f.note || "")}</div></td><td data-l="Evidence"><div class="metaline">${evClips(f.evidence)}</div></td></tr>`; }).join("")}</tbody></table></div></div>
      ${R.timeline.length ? `<div class="stack" style="gap:8px"><span class="eyebrow">Timeline in the evidence</span><div class="tl">${R.timeline.map((x) => `<div class="tl-row"><div class="tl-date"><b>${esc(x.when)}</b></div><div class="tl-dot"></div><div class="tl-body"><p>${esc(x.what)}</p><div class="metaline">${evClips(x.evidence)}</div></div></div>`).join("")}</div></div>` : ""}
      <div class="grid g2">${pts("In Huang’s own words: what supports the claim", R.supports)}${pts("In Huang’s own words: what cuts against it", R.undercuts)}</div>
      <div class="caveat"><b>What Huang’s words cannot settle.</b> ${esc(R.record_gaps)}</div>
      <div class="stack" style="gap:8px"><span class="eyebrow">How the ruling was checked</span>
        <div class="grid g2">
          ${P.votes.length > 1 ? `<div class="rel-item" style="grid-template-columns:minmax(0,1fr)"><div class="stack" style="gap:6px"><b>Three independent rulings</b>${P.votes.map((v) => `<div class="small"><span class="chip" style="background:color-mix(in srgb, ${(VERDICT_STYLE[v.verdict] || [0, "var(--s8)"])[1]} 28%, transparent);color:var(--ink)">${esc((VERDICT_STYLE[v.verdict] || [v.verdict])[0])}</span> <b>${esc(v.judge)}.</b> ${esc(v.ruling)}</div>`).join("")}</div></div>` : ""}
          <div class="rel-item" style="grid-template-columns:minmax(0,1fr)"><div class="stack" style="gap:6px"><b>Consistency checks</b>
            <div class="small">${C.rule_agrees ? "✓" : "✗"} <b>Element rule.</b> Applying a fixed rule to the element findings gives “${esc((VERDICT_STYLE[C.rule_verdict] || [C.rule_verdict])[0])}”${C.rule_agrees ? ", the same as the bench." : ", which differs from the bench; confidence is reduced."}</div>
            ${C.negation ? `<div class="small">${C.negation.consistent ? "✓" : "✗"} <b>Negation test.</b> A separate judge ruled on the opposite claim (“${esc(C.negation.negation)}”) and found it “${esc((VERDICT_STYLE[C.negation.verdict_on_negation] || [C.negation.verdict_on_negation])[0])}”, which ${C.negation.consistent ? "is consistent with" : "does not square with"} the ruling.</div>` : ""}
            <div class="small">${C.quotes && C.quotes.missing.length ? "✗" : "✓"} <b>Quote check.</b> ${C.quotes ? `${C.quotes.found} of ${C.quotes.quoted} quoted fragments in the ruling were found word for word in the evidence.${C.quotes.missing.length ? " Not found: " + C.quotes.missing.map((x) => "“" + esc(x) + "”").join("; ") : ""}` : ""}</div>
            <div class="small muted">Evidence was retrieved by BM25 keyword match and sentence-embedding similarity (rank-fused), then every statement was scored against the claim by an entailment model.</div></div></div>
        </div></div>` : `<div class="caveat"><b>No written ruling.</b> ${esc(r.note || r.error || "")}</div>`}
    <details><summary>The ${sts.length} statements${(r.evidence?.qa || []).length ? ` and ${r.evidence.qa.length} exchanges` : ""} the judges were shown, with the machine entailment score for each</summary>
      <div class="stack" style="margin-top:10px">${sts.map((s) => { const g = sig[s.sid] || {}; return `<div class="rel-item">${gradeBox(s.grade, true, cwWas(s))}<div class="stack" style="gap:5px"><div class="quote" style="font-size:15px">${esc(s.quote)}</div><div class="metaline">${clipBtn(stmtClip(s))}${srcChips(s.video)}<a class="sid" href="#s/${s.sid}">${s.sid}</a>${nliChip(g)}${g.expanded ? `<span class="small muted">added because it conflicts with a retrieved statement</span>` : `<span class="small muted mono">embedding #${g.rank_dense} · keyword #${g.rank_bm25}</span>`}</div></div></div>`; }).join("")}
      ${(r.evidence?.qa || []).map((id) => S.QA[id]).filter(Boolean).map((x) => `<div class="rel-item"><span class="chip">Q&amp;A</span><div class="stack" style="gap:4px"><p class="small"><b>${esc(x.questioner)}:</b> ${esc(x.question)}</p><p class="small"><b>Huang answered:</b> ${esc(x.answer || "")}</p><div class="metaline">${evClips([x.qid])}${srcChips(x.video)}</div></div></div>`).join("")}</div></details>
    ${r.usage ? `<div class="small muted">${r.usage.calls} ruling${r.usage.calls > 1 ? "s" : ""} by ${esc(r.usage.model)}, from the evidence shown above only (${r.usage.input_tokens.toLocaleString()} tokens read, ${r.usage.output_tokens.toLocaleString()} written).</div>` : ""}
  </article>`;
}
/* The Judge page shows rulings prepared offline (pipeline/12_judge_claims.py): a fixed list of claims, each put to the
   full bench once and saved to app/data/judge/. Choosing a claim loads its saved ruling. The page makes no API calls. */
const VERDICT_WORD = { sustained: "Sustained", contradicted: "Contradicted", conflicted: "Conflicted", not_established: "Not established" };
async function judgeLoad(id) {
  const J = S.judge;
  J.id = id;
  if (!J.cache[id]) { try { J.cache[id] = await (await fetch(`data/judge/${id}.json`)).json(); } catch (e) { J.cache[id] = { claim: (J.index.find((c) => c.id === id) || {}).claim, error: "This ruling could not be loaded." }; } }
  if (S.route[0] === "judge") render();
}
async function judgeInit() {
  const J = S.judge;
  J.loading = true;
  try { J.index = (await (await fetch("data/judge/index.json")).json()).claims || []; } catch (e) { J.index = []; }
  J.loading = false;
  if (J.index.length) await judgeLoad(J.id && J.index.some((c) => c.id === J.id) ? J.id : J.index[0].id); else if (S.route[0] === "judge") render();
}
Views.judge = (pick) => {
  const J = S.judge;
  if (!J.index && !J.loading) judgeInit();
  if (pick && J.index && J.index.some((c) => c.id === pick) && pick !== J.id) judgeLoad(pick);
  pageSet("The Judge’s saved rulings on the prepared claims, and the statements they draw on.", () => [{ name: "judge_rulings", title: "The rulings loaded on this page", data: Object.values(J.cache) }, ["statements"], ["statement_pairs"]]);
  const list = J.index || [], cur = list.find((c) => c.id === J.id), r = cur && J.cache[cur.id];
  const themes = [...new Set(list.map((c) => c.theme))];
  return `
  <div class="page-h"><span class="eyebrow">Claims put to the record</span><h1>The Judge</h1>
    <p>${list.length || "Ten"} claims about Huang, NVIDIA and China, each tested against Huang’s own recorded statements. For each claim the closest statements were retrieved by keyword and by meaning, the claim was broken into its elements, and a bench of three ruled independently, one of them on the opposite claim: sustained, contradicted, conflicted, or not established. The rulings were prepared in advance; choosing a claim loads its saved ruling.</p></div>
  <div class="caveat"><b>What a ruling means.</b> ${cwOn() ? "Each ruling was made on one kind of evidence only: what Huang said. With counterweights, a panel under the ruling adds what outside sources assert; it does not change the verdict. In the ruling itself, the" : "The"} only evidence is what Huang said, and where reviewers found those statements in conflict. A ruling tells you whether those words support a claim. It cannot establish facts Huang disputes, what was in Huang’s mind, or whether anyone broke a law, and it is not a finding of guilt or innocence.</div>
  ${list.length ? `<section class="panel stack">
    <label for="jpick" class="sec-h" style="font-size:15px">The claim</label>
    <select id="jpick" class="jpick" data-jpick>${themes.map((th) => `<optgroup label="${esc(th)}">${list.filter((c) => c.theme === th).map((c) => `<option value="${c.id}" ${c.id === J.id ? "selected" : ""}>${esc(c.title)} — ${VERDICT_WORD[c.verdict] || "no ruling"}</option>`).join("")}</optgroup>`).join("")}</select>
    ${cur ? `<p class="quote" style="font-size:17px">${esc(cur.claim)}</p><p class="small muted">${esc(cur.theme)} · ruled ${esc(cur.ran || "")} by ${cur.mode === "single" ? "a single judge" : "the full bench of three"}</p>` : ""}
  </section>
  <div class="stack" id="judge-results">${r ? judgeResult(r) : `<div class="empty">Loading the ruling…</div>`}</div>`
  : `<div class="empty">${J.loading || !J.index ? "Loading the rulings…" : `No rulings have been prepared yet. Run <span class="mono">.venv/bin/python pipeline/12_judge_claims.py</span> in the project folder.`}</div>`}`;
};
document.addEventListener("change", (e) => { const s = e.target.closest("select[data-jpick]"); if (s) judgeLoad(s.value); });

Views.method = () => {
  const m = S.d.meta, M = m.method || {};
  pageSet("The definition of every label and the meaning of every column.", [["labels"], ["data_dictionary"]]);
  return `
  <div class="page-h"><span class="eyebrow">How this was built</span><h1>Method, weights and limits</h1><p>Everything here was produced by a reproducible pipeline that is kept alongside this app (see the <span class="mono">pipeline/</span> folder and README). Built ${esc(m.built || "")}.</p></div>
  <section class="panel stack"><h2>Pipeline</h2><ol class="clean">${(M.steps || []).map((s) => `<li><b>${esc(s.name)}.</b> ${esc(s.what)}</li>`).join("")}</ol></section>
  <div class="grid g2">
    <section class="panel stack"><h2>How a statement gets its grade</h2><p class="note">${esc(M.grading || "")}</p>
      <table class="t"><tbody>${"ABCDF".split("").map((g) => `<tr><td>${gradeBox(g, true)}</td><td><b>${GRADE_WORD[g]}</b><div class="small muted">${esc((M.grades || {})[g] || "")}</div></td></tr>`).join("")}</tbody></table></section>
    <section class="panel stack"><h2>Weights</h2><p class="note">${esc(M.weights || "")}</p>
      <table class="t"><thead><tr><th>Appearance</th><th class="num">Recency</th><th class="num">Venue</th><th class="num">Weight</th></tr></thead><tbody>${S.d.videos.map((v) => `<tr><td>${esc(v.label)}</td><td class="num">${v.recency_weight.toFixed(2)}</td><td class="num">${v.venue_weight.toFixed(2)}</td><td class="num">${v.weight.toFixed(2)}</td></tr>`).join("")}</tbody></table></section>
  </div>
  ${m.benchmark && m.benchmark.retrieval ? `<section class="panel stack"><h2>How good are the machine signals? A benchmark against the reviewers</h2>
    <p class="lede">The ${Object.values(m.benchmark.gold_pairs).reduce((a, b) => a + b, 0)} statement pairs that were reviewed in context serve as a gold standard (${m.benchmark.gold_pairs.support} support, ${m.benchmark.gold_pairs.conflict} conflict, ${m.benchmark.gold_pairs.unrelated} unrelated). Retrieval is measured the way legal-entailment benchmarks measure it: given one statement of a related pair, how highly is its partner ranked among all ${m.counts.statements}?</p>
    <div class="tablewrap"><table class="t"><thead><tr><th>Retrieval method</th><th class="num">P@1</th><th class="num">Recall@5</th><th class="num">Recall@10</th><th class="num">Recall@26</th><th class="num">MRR</th></tr></thead><tbody>${[["bm25", "Keyword (BM25)"], ["dense", "Sentence embeddings (BGE)"], ["hybrid", "Equal-weight fusion"], ["hybrid_dense_x3", "Embedding-weighted fusion (used by the Judge)"]].filter(([k]) => m.benchmark.retrieval[k]).map(([k, l]) => { const r = m.benchmark.retrieval[k]; return `<tr><td>${l}</td><td class="num">${pct(r.p_at_1)}</td><td class="num">${pct(r.recall_at_5)}</td><td class="num">${pct(r.recall_at_10)}</td><td class="num">${pct(r.recall_at_26)}</td><td class="num">${r.mrr.toFixed(2)}</td></tr>`; }).join("")}</tbody></table></div>
    <p class="note">The reviewed pairs were first proposed by embedding similarity, so this test favours the embedding ranker; keyword search is kept for exact names and figures typed into the Judge.</p>
    <div class="tablewrap"><table class="t"><thead><tr><th>Entailment model (DeBERTa NLI) as a classifier</th><th class="num">Flagged</th><th class="num">Precision</th><th class="num">Recall</th><th class="num">F1</th></tr></thead><tbody>
      <tr><td>“Contradiction” flag vs pairs reviewers found in conflict</td><td class="num">${m.benchmark.nli.contradiction_flag_vs_reviewed_conflict.predicted}</td><td class="num">${pct(m.benchmark.nli.contradiction_flag_vs_reviewed_conflict.precision)}</td><td class="num">${pct(m.benchmark.nli.contradiction_flag_vs_reviewed_conflict.recall)}</td><td class="num">${m.benchmark.nli.contradiction_flag_vs_reviewed_conflict.f1.toFixed(2)}</td></tr>
      <tr><td>“Entailment” flag vs pairs reviewers found supporting</td><td class="num">${m.benchmark.nli.entailment_flag_vs_reviewed_support.predicted}</td><td class="num">${pct(m.benchmark.nli.entailment_flag_vs_reviewed_support.precision)}</td><td class="num">${pct(m.benchmark.nli.entailment_flag_vs_reviewed_support.recall)}</td><td class="num">${m.benchmark.nli.entailment_flag_vs_reviewed_support.f1.toFixed(2)}</td></tr></tbody></table></div>
    <p class="note">Three-way accuracy of the entailment model is ${pct(m.benchmark.nli.three_way_accuracy)}, below the ${pct(m.benchmark.nli.majority_baseline_accuracy)} you would get by always answering “unrelated”. Its contradiction flag is right about one time in twenty. That is why no conflict in this app rests on the model alone: every one was reviewed in context, and the Judge uses a language model with a three-way vote and a negation test on top of retrieval.</p></section>` : ""}
  <section class="panel stack"><h2>What to keep in mind</h2><ul class="clean">${(M.limits || []).map((l) => `<li>${esc(l)}</li>`).join("")}</ul></section>${cwOn() ? cwMethod() : ""}
  <section class="panel stack"><h2>Attribution checks, by appearance</h2>
    <p class="lede">Speakers were assigned in two independent ways — by voiceprint and by a line-by-line reading of who is asking, answering and being addressed — and the reading has the final say. A statement is kept only if its quote is found in the audio transcript and the speaker in that span is Huang.</p>
    <div class="tablewrap"><table class="t"><thead><tr><th>Appearance</th><th class="num">Sentences</th><th class="num">Corrected by reading</th><th class="num">Split (two speakers)</th><th class="num">Quotes extracted</th><th class="num">Verified</th><th class="num">Dropped</th></tr></thead><tbody>${S.d.videos.map((v) => `<tr><td><a href="#talks/${v.key}">${esc(v.label)}</a></td><td class="num">${v.review?.units ?? "–"}</td><td class="num">${v.review?.overrides ?? "–"}</td><td class="num">${v.review?.units_split ?? "–"}</td><td class="num">${v.align?.extracted ?? "–"}</td><td class="num"><a href="#statements" ${setf("s", { s_video: v.key })}>${v.align?.verified ?? "–"}</a></td><td class="num">${v.align?.dropped ?? "–"}</td></tr>`).join("")}</tbody></table></div></section>`;
};

Views.s = (sid) => {
  const s = S.ST[sid];
  if (!s) return `<div class="empty">No statement ${esc(sid)}.</div>`;
  const near = (s.near || []).map((x) => S.ST[x]).filter(Boolean);
  pageSet(`Statement ${sid} and every statement it was compared with.`, [["statements", { ids: [sid, ...(s.rel || []).map((r) => r.sid), ...(s.near || [])] }], ["statement_relations", { where: { sid } }]]);
  return `
  <div class="page-h"><a class="linkbtn" href="javascript:history.back()">← Back</a><span class="eyebrow">${s.sid} · ${esc(S.V[s.video].label)} · ${fmtDate(S.V[s.video].date)}</span><h1>${esc(s.claim)}</h1></div>
  ${stmtCard(s, { hl: true, maxRel: 50 })}
  <section class="panel stack"><h2>Why this grade</h2><p class="note">${esc(s.why || `Score ${s.score ?? "–"} of 100. ${GRADE_WORD[s.grade] || ""}.`)}</p>${cwOn() ? cwWhy(s) : ""}</section>
  ${near.length ? `<section class="panel stack"><h2>Closest statements by meaning</h2><div class="stack">${near.map((x) => stmtCard(x, { rel: false })).join("")}</div></section>` : ""}`;
};


/* ------------------------------------------------------------------ counterweights
   An optional overlay, data/counter.json, holds what outside videos (news reports, commentary) assert about the same
   matters, each point reviewed against Huang's statements, and a second set of grades computed with those links taken
   into account. The header toggle chooses which set the whole app shows. Rather than touch every place a grade is read,
   the chosen values are written onto the live objects (cwApply) from two snapshots kept on the side, so with the toggle
   off S.d is exactly the data as loaded. A missing, stale or malformed overlay hides the feature completely. */
const cwFetch = () => fetch("data/counter.json", { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
function cwInit(o) {
  if (!o || !o.meta || o.meta.schema !== 1 || !o.statements || !o.points) return;
  if (o.meta.base.data_built !== S.d.meta.built) return;              // computed for a different build of the data
  if ((o.sources || []).some((s) => S.V[s.k])) return;                // an outside video may never shadow one of Huang's
  const C = S.cw, st = S.d.statements, agg = (o.agg && o.agg.videos) || {};
  C.d = o;
  o.sources.forEach((s) => { S.CV[s.k] = { key: s.k, id: s.id, label: s.label, short: s.short, date: s.date, channel: s.channel, title: s.title, format: s.format, when: s.when, outside: true }; });
  C.base = { st: {}, qa: {}, v: {} };
  C.alt = { st: {}, qa: {}, v: {} };
  st.forEach((s) => { const a = o.statements[s.sid]; C.base.st[s.sid] = [s.grade, s.score]; C.alt.st[s.sid] = a ? [a.grade, a.score] : [s.grade, s.score]; });
  S.d.qa.forEach((x) => { const a = (o.qa || {})[x.qid]; C.base.qa[x.qid] = [x.insight, x.q_grade, x.a_score, x.x_score]; C.alt.qa[x.qid] = a ? [a.insight, a.q_grade, a.a_score, a.x_score] : C.base.qa[x.qid]; });
  S.d.videos.forEach((v) => {
    const m = v.metrics || {}, bq = m.by_questioner || {}, a = agg[v.key] || {}, counts = {};
    st.forEach((s) => { if (s.video === v.key) { const g = C.alt.st[s.sid][0]; counts[g] = (counts[g] || 0) + 1; } });
    C.base.v[v.key] = { grades: v.grades, mg: m.grades, bq: Object.fromEntries(Object.keys(bq).map((n) => [n, bq[n].grades])) };
    C.alt.v[v.key] = { grades: counts, mg: a.grades && m.grades ? Object.assign({}, m.grades, a.grades) : m.grades,
      bq: Object.fromEntries(Object.keys(bq).map((n) => [n, (a.by_questioner || {})[n] ? Object.assign({}, bq[n].grades, a.by_questioner[n]) : bq[n].grades])) };
  });
  C.ready = true;
  // with the button: on unless the reader switched them off. Without it: always on, whatever an earlier visit stored
  let stored = null;
  try { stored = localStorage.getItem("cw-v1"); } catch (err) {}
  C.on = CW_SWITCH ? stored !== "off" : true;
  C.first = stored == null;
  const b = $("#cw");
  if (b) b.hidden = !CW_SWITCH;
  if (CW_SWITCH) document.documentElement.dataset.cwsw = "1";  // the header makes room for the button only when there is one
  cwApply();
}
/* write the as-is values or the counterweighted ones onto the live objects (assigns from the snapshots; never swaps) */
function cwApply() {
  const C = S.cw;
  if (!C.ready) return;
  const src = C.on ? C.alt : C.base;
  S.d.statements.forEach((s) => { const a = src.st[s.sid]; s.grade = a[0]; s.score = a[1]; });
  S.d.qa.forEach((x) => { const a = src.qa[x.qid]; x.insight = a[0]; x.q_grade = a[1]; x.a_score = a[2]; x.x_score = a[3]; });
  S.d.videos.forEach((v) => {
    const a = src.v[v.key];
    v.grades = a.grades;
    if (!v.metrics) return;
    if ("grades" in v.metrics) v.metrics.grades = a.mg;
    Object.keys(a.bq).forEach((n) => { v.metrics.by_questioner[n].grades = a.bq[n]; });
  });
  document.documentElement.dataset.cw = C.on ? "on" : "off";
  const b = $("#cw");
  if (b) { b.setAttribute("aria-pressed", String(C.on)); b.removeAttribute("title"); b.dataset.tip = cwBtnTip(); }
}
function cwSet(on) {
  const C = S.cw;
  if (!C.ready) return;
  C.on = !!on;
  try { localStorage.setItem("cw-v1", C.on ? "on" : "off"); } catch (err) {}
  cwApply();
  if (typeof mCwReset === "function") mCwReset();
  cwRedraw();
}
/* redraw whatever is on screen without moving it: the video keeps playing, the page keeps its place */
function cwRedraw() {
  TIP.hidden = true;
  const name = S.route[0];
  if (name === "counter" && !cwOn()) { location.hash = "#overview"; return; }
  if (name === "mobile" && typeof mCwRedraw === "function") return mCwRedraw();
  if (name === "talks" || name === "profile") { paintNav(name, modeOf(name)); return; }  // no grades on these pages; keep what is typed and open
  const y = window.scrollY;
  render();
  window.scrollTo(0, y);
}
const cwD = () => S.cw.d;
const cwBaseOf = (s) => (S.cw.ready ? S.cw.base.st[s.sid] : null);
/* the as-is grade, only when counterweights are on and it differs from the one now shown */
const cwWas = (s) => (cwOn() && S.cw.base.st[s.sid][0] !== s.grade ? S.cw.base.st[s.sid][0] : "");
const cwWasQ = (x) => (cwOn() && S.cw.base.qa[x.qid][1] !== x.q_grade ? S.cw.base.qa[x.qid][1] : "");

/* ---- counterweights: what the pages show when the toggle is on */
const CW_REL_TONE = { contradicts: "adv", undermines: "adv", disputes: "adv", background_against: "adv", supports: "sup", background_for: "sup", context: "ctx", backs: "sup", backs_premise: "adv", undercuts_premise: "sup", same_issue: "ctx" };
const CW_STAND_TONE = { reporting_contradicts: "adv", reporting_undermines: "adv", analysis_disputes: "adv", background_against: "adv", mixed: "ctx", reporting_backs: "sup", analysis_backs: "sup", background_for: "sup", commentary_only: "ctx" };
const CW_STAND_COLOR = { reporting_contradicts: "var(--adv)", reporting_undermines: "color-mix(in srgb, var(--adv) 70%, var(--surface-2))", analysis_disputes: "color-mix(in srgb, var(--adv) 45%, var(--surface-2))",
  background_against: "color-mix(in srgb, var(--adv) 24%, var(--surface-2))", mixed: "var(--gC)", reporting_backs: "var(--sup)", analysis_backs: "color-mix(in srgb, var(--sup) 60%, var(--surface-2))",
  background_for: "color-mix(in srgb, var(--sup) 30%, var(--surface-2))", commentary_only: "color-mix(in srgb, var(--ctx) 55%, var(--surface-2))", none: "var(--s8)" };
const cwLab = (group, key) => { const l = ((S.cw.d.meta.labels || {})[group] || {})[key]; return Array.isArray(l) ? l[0] : l || titleCase(key); };
const cwStandOf = (sid) => (S.cw.d.statements[sid] || {}).standing || "none";
const cwOutPass = (v, sid) => !v || !cwOn() || (v === "any" ? cwStandOf(sid) !== "none" : v === "against" ? /contradicts|undermines|disputes/.test(cwStandOf(sid)) : cwStandOf(sid) === v);
const cwOutOpts = () => [["any", "Any outside source addresses it"], ["against", "Contested outside (reporting or analysis)"], ...Object.keys(CW_STAND_COLOR).map((k) => [k, cwLab("standing", k)])];
const cwQPass = (v, qid) => { if (!v || !cwOn()) return true; const q = S.cw.d.qa[qid] || {}; return v === "puts_counterpoint" || v === "favourable" ? q.bank === v : v === "grounded" || v === "off_base" ? q.premise === v : (q.tags || []).includes(v); };
const cwQOpts = () => [["puts_counterpoint", cwLab("bank", "puts_counterpoint")], ["favourable", cwLab("bank", "favourable")], ["grounded", cwLab("premise", "grounded")], ["off_base", cwLab("premise", "off_base")], ["elicited_contested", cwLab("tag", "elicited_contested")], ["pressed", cwLab("tag", "pressed")], ["passed", cwLab("tag", "passed")]];
const cwStOf = (sid) => (cwOn() ? S.cw.d.statements[sid] || null : null);
const cwP = (pid) => S.cw.d.points[pid];
/* colour follows the point, not the place it is shown: red if it cuts against Huang's account, green if it backs it */
const cwTone = (p) => (p.stance === "adverse" ? "adv" : p.stance === "favourable" ? "sup" : "ctx");
const cwPlay = (pid) => { const p = cwP(pid); return p ? clipBtn({ video: p.v, start: p.t[0], end: p.t[1], quote: p.q || p.pt, who: p.sp || "Outside speaker", tone: cwTone(p) }, `<b>${esc(S.CV[p.v].short)}</b> ${ts(p.t[0])}–${ts(p.t[1]).slice(-5)}`, cwTone(p)) : ""; };
const cwSrc = (p) => `<a class="chip ${cwTone(p)}" href="#counter/${p.v}"${cwTip(`<b>${esc(S.CV[p.v].title || S.CV[p.v].label)}</b><span>${esc(cwLab("format", S.CV[p.v].format))} from ${esc(S.CV[p.v].channel || S.CV[p.v].short)}, ${fmtDate(S.CV[p.v].date)}, ${p.when === "before" ? "published before the hearing" : "published on or after the day of the hearing"}. ${CW_HELP.tone[cwTone(p)][1]} Click for every point taken from this video.</span>`)}>${esc(S.CV[p.v].short)} · ${monthYear(S.CV[p.v].date)}</a>`;
function cwStandChip(sid) {
  const o = cwStOf(sid);
  return o && CW_STAND_TONE[o.standing] ? `<span class="chip cw-st ${CW_STAND_TONE[o.standing]}"${cwTip(`<b>${esc(cwLab("standing", o.standing))}</b><span>How this statement stands against the outside videos. ${CW_HELP.standing[o.standing] || ""} Independent sources behind it: ${o.origins[0]} against, ${o.origins[1]} for${o.origins[2] ? `, ${o.origins[2]} voicing opinion only` : ""}.</span>`)}>${CW_ICON}${esc(cwLab("standing", o.standing))}</span>` : "";
}
/* one outside point set against a statement (l.r), a question (l.q) or a claim element */
function cwRow(l, cls) {
  const p = cwP(l.p);
  if (!p) return "";
  const rel = l.r ? cwLab("relation", l.r) : l.q ? titleCase(cwLab("q_relation", l.q)) : "";
  const relTip = l.r ? `<b>${esc(rel)}</b><span>${CW_HELP.relation[l.r] || ""}${l.cls ? ` Here it counts as ${esc(cwLab("class", l.cls))}, weight ${l.w.toFixed(2)} of 1.` : l.r === "context" || l.w === 0 ? " It carries no weight in the grade." : ""}</span>` : l.q ? `<b>${esc(rel)}</b><span>${CW_HELP.q_relation[l.q] || ""}</span>` : "";
  const basisTip = `<b>${esc(titleCase(cwLab("basis", p.basis)))}</b><span>What the speaker rests the point on. ${CW_HELP.basis[p.basis] || ""}${p.detail ? ` In this case: ${esc(p.detail)}.` : ""}</span>`;
  return `<div class="${cls} cw ${cwTone(p)}"><div class="metaline">${cwTagFor(cwTone(p))}${rel ? `<span class="chip ${CW_REL_TONE[l.r || l.q] || "ctx"}"${cwTip(relTip)}>${esc(rel)}</span>` : ""}${cwSrc(p)}<span class="small muted">${esc(p.sp)} · <span class="cw-term"${cwTip(basisTip)}>${esc(cwLab("basis", p.basis))}</span>${p.when === "before" ? " · said before the hearing" : ""}</span></div>
    ${p.q ? `<div class="quote">${esc(p.q)}</div>` : ""}<p class="claim"><b>The point:</b> ${esc(p.pt)}</p>${l.note ? `<p class="note">${esc(l.note)}</p>` : ""}
    <div class="metaline">${cwPlay(l.p)}<span class="small muted">${esc(cwLab("format", S.CV[p.v].format))} · ${fmtDate(S.CV[p.v].date)}</span></div></div>`;
}
const cwLinks = (sid) => (cwOn() ? S.cw.d.links.st[sid] || [] : []);
/* a marker at the top of a card: how many outside points are set against this statement or question and which way each
   cuts, in the words and colours of the tag on each point. Solid when at least one carries weight here, soft when all
   of them are background to this card, so a page of cards can be scanned for the red ones. */
const CW_MARK = { adv: ["counterpoint", "counterpoints", "that cut against Huang’s account"], sup: ["backs Huang", "back Huang", "that back Huang’s account"], ctx: ["outside background", "outside background", "that take neither side"] };
const cwCounts = (l) => l.w > 0 || /premise/.test(l.q || "") || /contradicts|undermines|disputes|supports/.test(l.a || "");
function cwMarkTags(ls, href, what, tight) {
  const n = { adv: 0, sup: 0, ctx: 0 }, w = { adv: 0, sup: 0, ctx: 0 };
  ls.forEach((l) => { const pt = cwP(l.p); if (!pt) return; const t = cwTone(pt); n[t]++; if (cwCounts(l)) w[t]++; });
  return ["adv", "sup", "ctx"].filter((t) => n[t]).map((t) => `<a class="cw-tag cw-n ${t}${w[t] ? "" : " soft"}${tight ? " tight" : ""}" href="${href}" aria-label="${n[t]} ${CW_MARK[t][n[t] === 1 ? 0 : 1]}"${cwTip(`<b>${n[t]} ${CW_MARK[t][n[t] === 1 ? 0 : 1]}</b><span>Points from the outside videos ${CW_MARK[t][2]}, set against ${what} by reviewers: ${n[t]}. ${w[t] ? `Carrying weight here: ${w[t]}${w[t] < n[t] ? "; the rest are background" : ""}.` : "All background here: listed for the reader, with no effect on the grade."} Click to read ${n[t] === 1 ? "it" : "them"}.</span>`)}>${CW_ICON}${n[t]}<span class="cw-w">${CW_MARK[t][n[t] === 1 ? 0 : 1]}</span></a>`).join("");
}
const cwMarks = (sid) => cwMarkTags(cwLinks(sid), "#s/" + sid, "this statement");
const cwQMarks = (qid, tight) => cwMarkTags((cwOn() && S.cw.d.links.qa[qid]) || [], "#qa/" + qid, "this question", tight);
const CW_ORDER = { contradicts: 0, undermines: 1, disputes: 2, background_against: 3, supports: 4, background_for: 5, context: 6 };
/* everything outside sources say about one statement, strongest first; `max` cuts the list for cards */
function cwOutside(sid, cls, max) {
  const ls = cwLinks(sid).slice().sort((x, z) => CW_ORDER[x.r] - CW_ORDER[z.r] || z.w - x.w);
  if (!ls.length) return "";
  return ls.slice(0, max || ls.length).map((l) => cwRow(l, cls)).join("") + (max && ls.length > max ? `<div class="small muted">+ ${ls.length - max} more outside points — <a href="#s/${sid}">open ${sid}</a></div>` : "");
}
const cwItems = (sid, max) => { const h = cwOutside(sid, "rel-item", max); return h ? `<div class="cw-list"><span class="eyebrow cw-eye">${CW_ICON}What outside voices say <a class="cw-q-mark" href="#help/read" aria-label="How to read an outside point"${cwTip("<b>What outside voices say</b><span>Points made in the outside videos that reviewers set against this statement, strongest first. Red cuts against Huang’s account, green backs it, grey is background. Click for the guide.</span>")}>?</a></span>${h}</div>` : ""; };
/* the arithmetic behind a counterweighted grade */
function cwWhy(s) {
  const o = cwStOf(s.sid), b = cwBaseOf(s);
  if (!o) return `<p class="cw-why"><b>With counterweights:</b> unchanged. No outside reporting or analysis in the fifteen videos was matched to this statement.</p>`;
  return `<div class="cw-why"><p><b>With counterweights:</b> ${esc(o.why)}${o.fragile ? " The letter is sensitive to how individual links were labelled." : ""}</p>
    <ul>${o.parts.map((p) => `<li><span>${esc(p.label)}</span><b>${p.v != null ? `${b[0]} ${p.v}` : `${p.delta > 0 ? "+" : "−"}${Math.abs(p.delta).toFixed(1)}`}</b></li>`).join("")}<li class="tot"><span>With counterweights</span><b>${o.grade} ${o.score}</b></li></ul>
    <p class="small muted">A counterweighted grade says how the statement stands once these outside videos are weighed in. It is not a finding of fact. <a href="#help/grade">How this is worked out</a></p></div>`;
}
/* a question rated against the outside record */
function cwQBlock(x, cls) {
  if (!cwOn()) return "";
  const o = S.cw.d.qa[x.qid], ls = S.cw.d.links.qa[x.qid] || [];
  if (!o) return "";
  const qt = (g, k) => cwTip(`<b>${esc(cwLab(g, k))}</b><span>${CW_HELP[g][k] || ""}</span>`);
  const chips = [o.bank && o.bank !== "none" ? `<span class="chip ${o.bank === "puts_counterpoint" ? "adv" : "sup"}"${qt("bank", o.bank)}>${esc(cwLab("bank", o.bank))}</span>` : "", o.premise ? `<span class="chip ${o.premise === "grounded" ? "adv" : o.premise === "off_base" ? "sup" : "ctx"}"${qt("premise", o.premise)}>${esc(cwLab("premise", o.premise))}</span>` : "",
    ...(o.tags || []).map((t) => `<span class="chip ctx"${qt("tag", t)}>${esc(cwLab("tag", t))}</span>`)].join("");
  const adj = (o.adj || []).map((a) => `<li><span>${esc(a.label)}. ${esc(a.why)}</span><b>${a.delta > 0 ? "+" : "−"}${Math.abs(a.delta).toFixed(2)}</b></li>`).join("");
  if (!chips && !adj && !ls.length) return "";
  return `<div class="cw-q"><span class="eyebrow">Against the outside record <a class="cw-q-mark" href="#help/questions" aria-label="How questions are rated against the outside record"${cwTip("<b>Against the outside record</b><span>How this question and its answer stand against the outside videos: whether the question puts an outside point to Huang, whether reporting backs what it asserts, and whether sources contest the answer. Click for the guide.</span>")}>?</a></span><div class="metaline">${chips || `<span class="small muted">No outside point bears on this question.</span>`}</div>${adj ? `<ul class="cw-adj">${adj}</ul>` : ""}${ls.slice(0, 4).map((l) => cwRow(l, cls)).join("")}</div>`;
}
function cwJudgePanel(id) {
  const o = S.cw.d.judge[id], L = (S.cw.d.links.judge || {})[id] || {};
  if (!o) return "";
  const tone = { backs: "sup", disputes: "adv", mixed: "ctx", partial: "ctx", silent: "" }[o.outside];
  const rows = Object.keys(L).map((e) => L[e].filter((l) => l.r !== "context").map((l) => cwRow({ p: l.p, note: `Element ${e}: ${l.r === "backs" ? "backs it" : "disputes it"}. ${l.note || ""}` }, "rel-item")).join("")).join("");
  return `<div class="cw-judge"><div class="spread"><b>With counterweights <a class="cw-q-mark" href="#help/judge" aria-label="What this panel means">?</a></b><span class="chip ${tone}"${cwTip(`<b>${esc(cwLab("judge", o.outside))}</b><span>${CW_HELP.judge[o.outside] || ""} The verdict above is not changed by this.</span>`)}>${esc(cwLab("judge", o.outside))}</span></div>
    <p>${esc(o.line || "The fifteen outside videos do not bear on this claim as worded. The ruling above stands on Huang’s words alone.")}</p>
    <p class="small muted">The ruling above uses only what Huang said. This panel adds what outside sources assert about each element; it does not change the verdict and is not a finding of fact.</p>
    ${Object.keys(o.elements).some((e) => o.elements[e].outside !== "silent") ? `<div class="metaline">${Object.keys(o.elements).map((e) => `<span class="chip ${{ backed: "sup", disputed: "adv", mixed: "ctx", voiced: "ctx" }[o.elements[e].outside] || ""}"${cwTip(`<b>Element ${e}: ${esc(o.elements[e].outside)}</b><span>${CW_HELP.element[o.elements[e].outside] || ""}${o.elements[e].cls ? ` “${esc(o.elements[e].cls)}” says whether that rests on reporting or on argument.` : ""}</span>`)}>${e}: ${esc(o.elements[e].outside)}${o.elements[e].cls ? ` (${o.elements[e].cls})` : ""}</span>`).join("")}</div>` : ""}
    ${rows ? `<details><summary>The outside points behind this</summary><div class="cw-list">${rows}</div></details>` : ""}</div>`;
}
/* the Counterpoints page (Analyze): the outside record as a whole */
function cwPointCard(pid, extra) {
  const p = cwP(pid);
  return p ? `<div class="rel-item cw ${cwTone(p)}"><div class="metaline">${cwTagFor(cwTone(p))}${cwSrc(p)}<span class="small muted">${esc(p.sp)} · ${esc(cwLab("basis", p.basis))}${p.when === "before" ? " · said before the hearing" : ""}</span></div>
    ${p.q ? `<div class="quote">${esc(p.q)}</div>` : ""}<p class="claim"><b>The point:</b> ${esc(p.pt)}</p><div class="metaline">${cwPlay(pid)}${extra || ""}</div></div>` : "";
}
/* Overall with counterweights on: the number behind the letter, what it was, and how topics are counted */
const cwImp = () => S.cw.d.agg.importance || null;
const cwTopicLabel = (slug) => S.T[slug]?.label || titleCase(slug);
function cwOverallLine(G) {
  const card = S.cw.d.agg.report_card, I = cwImp();
  return `With counterweights it is worked out again: ${G.gp.toFixed(2)} of 4 (${G.overall}), against ${card.as_is.gpa.toFixed(2)} (${card.as_is.overall}) as is. A sixth grade, the outside record, joins the average${I && I.on ? `, and within every grade a sworn statement or an exchange counts by the importance of its topic: ${I.tiers.map((t) => `${t.w === 1 ? "once" : t.w === 2 ? "twice" : t.w + " times"} for ${t.label.charAt(0).toLowerCase() + t.label.slice(1)}`).join(", ")}` : ""}.`;
}
const cwOverallTip = (G) => `<b>Overall ${G.overall}: ${G.gp.toFixed(2)} of 4, was ${S.cw.d.agg.report_card.as_is.gpa.toFixed(2)}</b><span>${esc(cwOverallLine(G))} A letter covers a band, so the number can move while the letter stays.</span>`;
function cwImportancePanel() {
  const I = cwImp(), card = S.cw.d.agg.report_card;
  if (!I || !I.on || !card.weighted) return "";
  const V = I.variants, row = (lab, c, note) => `<tr><td>${lab}<br><span class="small muted">${note}</span></td>${c.tiles.concat(Array(6).fill("–")).slice(0, 6).map((g) => `<td class="num">${g}</td>`).join("")}<td class="num"><b>${c.overall}</b> ${c.gpa.toFixed(2)}</td></tr>`;
  return `<section class="panel stack" id="cw-importance"><div class="spread"><h2>Overall, weighted by the importance of the topic</h2><a class="linkbtn" href="#help/importance">How this works</a></div>
    <p>With counterweights on, the hearing’s report card counts each sworn statement and each exchange by how much its topic matters. It changes the report card only; no single statement or question is graded differently because of its topic.</p>
    <div class="tablewrap"><table class="t"><thead><tr><th>Counts</th><th>Topics</th><th class="num">Sworn statements</th><th class="num">Exchanges</th></tr></thead><tbody>
      ${I.tiers.map((t) => `<tr><td><b>× ${t.w}</b><br><span class="small muted">${esc(t.label)}</span></td><td>${t.topics.map((k) => `<a class="chip" href="#positions/${k}">${esc(cwTopicLabel(k))}</a>`).join(" ")}</td><td class="num">${t.statements}</td><td class="num">${t.exchanges}</td></tr>`).join("")}</tbody></table></div>
    <div class="tablewrap"><table class="t"><thead><tr><th>Report card</th><th class="num">Questions</th><th class="num">Answers</th><th class="num">Interactions</th><th class="num">Consistency</th><th class="num">Vs. record</th><th class="num">Outside</th><th class="num">Overall</th></tr></thead><tbody>
      ${row("As is", card.as_is, "Huang’s own record only, every topic counted once")}
      ${row("With counterweights, every topic counted once", V.unweighted, "the outside record weighed in")}
      ${row("<b>With counterweights, weighted by importance</b>", card.weighted, "what the site shows")}
      ${row("Top tier counted 5 times", V.top_x5, "for comparison")}
      ${row("Top tier counted 10 times", V.top_x10, "for comparison")}
      ${row("Top tier alone", V.top_only, "for comparison: the other topics left out")}</tbody></table></div>
    <p class="note">The weighting moves the overall little because the hearing was already about the weightiest matters: ${I.tiers[0].statements} of ${I.tiers.reduce((n, t) => n + t.statements, 0)} sworn statements are in the top tier. Overall is the average of six letters (A 4, B 3, C 2, D 1, F 0, with a third of a point for plus and minus); B− covers 2.50 to 2.84.</p>
    <div class="tablewrap"><table class="t"><thead><tr><th>Topic</th><th class="num">Counts</th><th class="num">Statements</th><th class="num">C or lower</th><th class="num">Answers</th><th class="num">Stand outside</th></tr></thead><tbody>
      ${I.by_topic.filter((r) => r.statements).map((r) => `<tr><td><a href="#positions/${r.slug}">${esc(cwTopicLabel(r.slug))}</a></td><td class="num">× ${r.w}</td><td class="num">${r.statements}</td><td class="num">${r.low}</td><td class="num">${r.answers || "–"}</td><td class="num">${r.addressed ? `${r.stands % 1 ? r.stands.toFixed(1) : r.stands} of ${r.addressed}` : "–"}</td></tr>`).join("")}</tbody></table></div>
    <p class="small muted">Sworn statements only, graded with counterweights. “Answers” is the grade for how directly Huang answered the questions on that topic (shown where there are at least five). “Stand outside” counts the statements that outside reporting or analysis addresses: backed counts in full, split counts half.</p></section>`;
}
/* the pages under the Counterpoints tab: the outside record, and the guide to counterweights */
const cwSub = (cur) => (cwOn() ? `<nav class="cw-sub" aria-label="Under Counterpoints">${[["counter", "The outside record"], ["help", "Guide: how to use counterweights"]].map(([k, t]) => `<a href="#${k}"${k === cur ? ' aria-current="page"' : ""}>${k === "help" ? '<span aria-hidden="true">?</span>' : CW_ICON}${t}</a>`).join("")}</nav>` : "");
function cwSourcePage(key) {
  const C = S.cw.d, s = C.sources.find((x) => x.k === key), back = {};
  Object.keys(C.links.st).forEach((sid) => C.links.st[sid].forEach((l) => { (back[l.p] = back[l.p] || []).push(sid); }));
  const pids = Object.keys(C.points).filter((p) => C.points[p].v === key).sort((p, q) => C.points[p].t[0] - C.points[q].t[0]);
  return `${cwSub("counter")}<div class="page-h"><a class="linkbtn" href="#counter">← All outside sources</a><span class="eyebrow">${esc(cwLab("format", s.format))} · ${fmtDate(s.date)} · ${s.when === "before" ? "before the hearing" : s.when === "after" ? "after the hearing" : "the day of the hearing"}</span><h1>${esc(s.channel)}: ${esc(s.title)}</h1>
    <p>${esc(s.summary || "")}</p><p class="small muted">Speakers: ${s.speakers.map((x) => esc(x.name || "") + (x.role ? ` (${esc(titleCase(x.role))})` : "")).join(", ")}. <a href="https://www.youtube.com/watch?v=${s.id}" target="_blank" rel="noopener">Open on YouTube ↗</a></p></div>
  <section class="panel stack"><h2>${pids.length} points from this video that bear on the record</h2><div class="cw-list">${pids.map((p) => cwPointCard(p, (back[p] || []).slice(0, 4).map((sid) => `<a class="sid" href="#s/${sid}">${sid}</a>`).join(""))).join("")}</div></section>`;
}
const cwLedgerPanel = () => { const L = S.cw.d.agg.outside_ledger, n = L.reduce((t, x) => t + x.n, 0) || 1, b = S.cw.d.meta.bank;
  return `<section class="panel stack"><div class="spread"><h2>The sworn statements against the outside record</h2><a class="linkbtn" href="#counter">Open the counterpoints →</a></div>
    <p class="lede">With counterweights on, each sworn statement is also set against ${b.videos} outside videos: news reports, analysis and commentary. These are what named speakers assert, not findings. Click a segment to read the statements.</p>
    <div class="bar tall">${L.map((x) => (x.n ? `<a href="#hearing" ${setf("h", { h_out: x.key })} style="width:${(x.n / n) * 100}%;background:${CW_STAND_COLOR[x.key]}"${cwTip(`<b>${esc(x.label)}: ${x.n} statements</b><span>${CW_HELP.standing[x.key] || ""} Click to read them.</span>`)}>${x.n / n > 0.05 ? `<span>${x.n}</span>` : ""}</a>` : "")).join("")}</div>
    <div class="legend">${L.filter((x) => x.n).map((x) => `<a href="#hearing" ${setf("h", { h_out: x.key })} style="color:inherit;text-decoration:none"${cwTip(`<b>${esc(x.label)}: ${x.n} statements</b><span>${CW_HELP.standing[x.key] || ""} Click to read them.</span>`)}><i style="background:${CW_STAND_COLOR[x.key]}"></i>${esc(x.label)} <b class="mono">${x.n}</b></a>`).join("")}</div></section>`; };
Views.counter = (key) => {
  const C = S.cw.d;
  if (key && S.CV[key]) return cwSourcePage(key);
  const b = C.meta.bank, L = C.agg.outside_ledger, n = L.reduce((t, x) => t + x.n, 0), card = C.agg.report_card, G = C.digest;
  const lim = (k, d) => S.lim[k] || d;
  const strengths = [["measured", "Measured"], ["hard_line", "Hard-line"], ["facts_only", "Facts only"], ["measured_strict", "Measured, background not counted"]].filter(([k]) => C.strengths[k]);
  return `${cwSub("counter")}
  <div class="page-h"><span class="eyebrow">Counterweights · ${b.videos} outside videos · ${b.points} points · ${b.links} reviewed links</span><h1>What outside sources say, set against the sworn record</h1>
    <p>${esc(b.selection)} Each point below is something a named speaker asserted, quoted from the audio and reviewed against the statements it bears on. They are reporting and argument, not findings. <a href="#help">How to read all this: the counterweights guide</a></p></div>
  <section class="panel stack">
    <div class="spread"><h2>The sworn statements against the outside record</h2></div>
    <div class="bar tall">${L.map((x) => (x.n ? `<span style="width:${(x.n / n) * 100}%;background:${CW_STAND_COLOR[x.key]}"${cwTip(`<b>${esc(x.label)}: ${x.n} statements</b><span>${CW_HELP.standing[x.key] || ""}</span>`)}></span>` : "")).join("")}</div>
    <div class="legend">${L.filter((x) => x.n).map((x) => `<span${cwTip(`<b>${esc(x.label)}: ${x.n} statements</b><span>${CW_HELP.standing[x.key] || ""}</span>`)}><i style="background:${CW_STAND_COLOR[x.key]}"></i>${esc(x.label)} <b class="mono">${x.n}</b></span>`).join("")}</div>
    <div class="tablewrap"><table class="t"><thead><tr><th>Strength</th>${"ABCDF".split("").map((g) => `<th class="num">${g}</th>`).join("")}<th class="num">Letters changed</th></tr></thead><tbody>
      <tr><td>As is (Huang’s own record only)</td>${"ABCDF".split("").map((g) => `<td class="num">${S.cw.base.v[S.d.meta.anchor].grades[g] || 0}</td>`).join("")}<td class="num">–</td></tr>
      ${strengths.map(([k, lab]) => `<tr><td><span class="cw-term"${cwTip(`<b>${lab}</b><span>${CW_HELP.strength[k]}</span>`)}>${lab}</span>${k === C.meta.strength ? " <b>(the one shown)</b>" : ""}</td>${"ABCDF".split("").map((g) => `<td class="num">${C.strengths[k].hearing[g] || 0}</td>`).join("")}<td class="num">${C.strengths[k].changed}</td></tr>`).join("")}</tbody></table></div>
    <p class="small muted">Report card: as is ${card.as_is.tiles.join(", ")} (overall ${card.as_is.overall}, ${card.as_is.gpa.toFixed(2)} of 4); with counterweights ${(card.weighted || card.counter).tiles.join(", ")} (overall ${(card.weighted || card.counter).overall}, ${(card.weighted || card.counter).gpa.toFixed(2)} of 4).</p>
  </section>
  ${cwImportancePanel()}
  ${G.focus.map((f) => `<section class="panel stack"><h2>${esc(f.title)}</h2><p class="note">${esc(f.line)}</p><div class="stack">${f.sids.slice(0, lim("cwf-" + f.key, 3)).map((sid) => stmtCard(S.ST[sid], { rel: false, maxRel: 3 })).join("")}</div>${more("cwf-" + f.key, f.sids.length, lim("cwf-" + f.key, 3))}</section>`).join("")}
  <section class="panel stack"><h2>Most moved by the outside record</h2><div class="stack">${G.top_contested.slice(0, lim("cwtop", 6)).map((sid) => stmtCard(S.ST[sid], { rel: false, maxRel: 3 })).join("")}</div>${more("cwtop", G.top_contested.length, lim("cwtop", 6))}</section>
  <section class="panel stack"><h2>The senators’ questions against the outside record</h2>
    <p class="note">${G.questions.grounded.length} questions rest on a premise outside reporting backs; ${G.questions.off_base.length} on a premise it contradicts; ${G.questions.mixed.length} are disputed both ways. After an answer that sources from before the hearing contest, senators pressed ${G.questions.pressed.length} times and let it pass ${G.questions.passed.length} times.</p>
    <div class="stack">${[...G.questions.off_base, ...G.questions.grounded].slice(0, lim("cwq", 4)).map((q) => qaCard(S.QA[q])).join("")}</div>${more("cwq", G.questions.off_base.length + G.questions.grounded.length, lim("cwq", 4))}</section>
  ${G.unasked.length ? `<section class="panel stack"><h2>Raised outside, not asked at the hearing</h2><p class="note">Points from reporting or analysis that cut against Huang’s account and that no senator’s question was matched to.</p><div class="cw-list">${G.unasked.slice(0, lim("cwun", 6)).map((p) => cwPointCard(p)).join("")}</div>${more("cwun", G.unasked.length, lim("cwun", 6))}</section>` : ""}
  <section class="panel stack"><h2>The ${C.sources.length} outside videos</h2><div class="grid g2">${C.sources.map((s) => `<a class="card src-card" href="#counter/${s.k}" style="text-decoration:none;color:inherit"><span class="eyebrow">${esc(cwLab("format", s.format))} · ${fmtDate(s.date)} · ${s.when === "before" ? "before the hearing" : "after the hearing"}</span>
      <b>${esc(s.channel)}</b><span>${esc(s.title)}</span><div class="metaline"><span class="chip">${s.n} points</span>${s.stance.adverse ? `<span class="chip adv">${s.stance.adverse} against</span>` : ""}${s.stance.favourable ? `<span class="chip sup">${s.stance.favourable} for</span>` : ""}${s.stance.neutral ? `<span class="chip ctx">${s.stance.neutral} background</span>` : ""}</div></a>`).join("")}</div></section>
  ${cwMethod()}`;
};
const cwMethod = () => { const M = S.cw.d.meta.method; return `<section class="panel stack"><div class="spread"><h2>How counterweights work</h2><a class="linkbtn" href="#help">The full guide →</a></div><ol class="clean">${M.rules.map((r) => `<li>${esc(r)}</li>`).join("")}</ol><h2>What to keep in mind about them</h2><ul class="clean">${M.limits.map((r) => `<li>${esc(r)}</li>`).join("")}</ul></section>`; };

/* ------------------------------------------------------------------ counterweights: the button's tooltip, the notice, the guide */
const cwChanged = () => (S.cw.d.strengths[S.cw.d.meta.strength] || {}).changed || 0;
function cwBtnTip() {
  const n = S.cw.d.meta.bank.videos;
  return S.cw.on
    ? `<b>Counterweights are on</b><span>Every grade now also weighs what ${n} outside videos say. Reporting and records count most, analysis less, and opinion alone never changes a letter. A small badge shows the grade as is wherever a letter changed. Click to return to the grades as is.</span>`
    : `<b>Counterweights are off</b><span>Grades use Huang’s own record only. Click to weigh in ${n} outside videos (news reports, analysis, commentary) and see which grades move and why. The video, the transcript and the Judge’s verdicts stay as they are.</span>`;
}
/* a short notice when the scale is pressed: what just changed, and where the guide is. It sits over the page (no
   layout moves) and leaves by itself. ✕ means "I know": after that only a two-word confirmation is shown. */
let cwToastTimer = 0;
function cwToast(show) {
  let el = $("#cw-toast");
  if (show === false) { if (el) el.hidden = true; return; }
  if (!S.cw.ready) return;
  let quiet = false;
  try { quiet = localStorage.getItem("cw-toast-v1") === "x"; } catch (err) {}
  if (!el) { el = document.createElement("div"); el.id = "cw-toast"; el.setAttribute("role", "status"); document.body.appendChild(el); }
  const on = S.cw.on, n = cwChanged();
  el.dataset.on = on ? "1" : "0";
  el.innerHTML = !on ? `<p><b>Counterweights off.</b> Grades as is: Huang’s own record only.</p>`
    : show === "first" ? `<p><b>${CW_SWITCH ? "Counterweights are on." : "These grades are counterweighted."}</b> Grades weigh in ${S.cw.d.meta.bank.videos} outside videos as well as Huang’s own record; ${n} sworn statement${n === 1 ? "" : "s"} change${n === 1 ? "s" : ""} letter. ${CW_SWITCH ? "The scales button at the top gives the grades as is." : "A small badge shows the grade as is wherever a letter changed."} <a href="#help" data-cwtoast="go">How to use counterweights</a></p><button type="button" data-cwtoast="x" aria-label="Close, and keep this notice short from now on" title="Close, and keep this notice short from now on">✕</button>`
    : quiet ? `<p><b>Counterweights on.</b> Grades weigh in the outside videos. <a href="#help" data-cwtoast="go">Guide</a></p>`
    : `<p><b>Counterweights on.</b> Grades now weigh in ${S.cw.d.meta.bank.videos} outside videos; ${n} sworn statement${n === 1 ? "" : "s"} change${n === 1 ? "s" : ""} letter. Look for the small “was” badges and the red, green and grey clips. <a href="#help" data-cwtoast="go">How to use counterweights</a></p><button type="button" data-cwtoast="x" aria-label="Close, and keep this notice short from now on" title="Close, and keep this notice short from now on">✕</button>`;
  el.hidden = false;
  clearTimeout(cwToastTimer);
  cwToastTimer = setTimeout(() => { el.hidden = true; }, show === "first" ? 12000 : on && !quiet ? 9000 : 3000);
}

/* The guide. It can be read with the scale off (it explains how to turn it on); it needs only the overlay. */
Views.help = () => {
  const C = S.cw.d, b = C.meta.bank, on = cwOn(), L = C.agg.outside_ledger, card = C.agg.report_card, G = C.digest;
  const anchor = S.d.meta.anchor, nSworn = S.d.statements.filter((s) => s.video === anchor).length;
  const term = (t, tip) => `<span class="cw-term"${cwTip(tip)}>${t}</span>`;
  const relCount = {};
  Object.values(C.links.st).forEach((ls) => ls.forEach((l) => { relCount[l.r] = (relCount[l.r] || 0) + 1; }));
  const nOpinion = Object.values(C.statements).filter((o) => o.standing === "commentary_only").length;
  // a worked example taken from the data: the statement the outside record moves most, and the strongest point against it
  const exSid = G.top_contested.find((sid) => C.statements[sid] && (C.links.st[sid] || []).some((l) => l.w > 0)) || Object.keys(C.statements)[0];
  const ex = C.statements[exSid], exS = S.ST[exSid], exBase = S.cw.base.st[exSid];
  const exLinks = (C.links.st[exSid] || []).slice().sort((x, z) => CW_ORDER[x.r] - CW_ORDER[z.r] || z.w - x.w);
  const strengths = [["measured", "Measured"], ["hard_line", "Hard-line"], ["facts_only", "Facts only"], ["measured_strict", "Measured, background not counted"]].filter(([k]) => C.strengths[k]);
  const toc = [["start", "Quick start"], ["where", "Where it works"], ["read", "Reading an outside point"], ["colours", "Colours"], ["grade", "How a grade moves"], ["questions", "Questions"], ["judge", "The Judge"], ["terms", "Every term"], ["strengths", "Three strengths"], ["importance", "Overall and topic importance"], ["areas", "The three focus areas"], ["limits", "Limits"], ["faq", "Common questions"]];
  const where = [
    ["Hearing", "Report card", `Questions, Huang’s answers and The interaction are recomputed. A sixth grade appears, “Outside” (now ${card.counter.tiles[5] || "–"}), and Overall is worked out again as the average of six, with each statement and exchange counted by the importance of its topic (now ${(card.weighted || card.counter).overall}, ${(card.weighted || card.counter).gpa.toFixed(2)} of 4; as is ${card.as_is.overall}, ${card.as_is.gpa.toFixed(2)}). The number sits under the letter on a wide screen and in the tip on the Overall box. The <b>i</b> button explains each grade.`, "#mobile"],
    ["Hearing", "Statement cards", "The grade is the counterweighted one, with a small badge showing the grade as is if the letter changed. A coloured chip says how the statement stands outside, and the foot of the card counts the outside points.", "#mobile"],
    ["Hearing", "A statement’s own page", "“Why it has this grade” gains the arithmetic. “What outside voices say” lists every outside point with its clip. The question that drew the statement is rated against the outside record.", `#mobile/${exSid}`],
    ["Hearing", "Timeline and colour lens", "The third progress bar becomes “Outside record”. The Category menu under the video gains “Disputed” (which sworn statements outside reporting, analysis or commentary dispute) and “Vs. outside sources” (how each statement stands outside, backed as well as disputed); either colours the bar under the video and can be used to pick statements.", "#mobile"],
    ["Hearing", "Outside clips", "A red, green or grey play button opens the outside video over the hearing at the quoted seconds. “Back to the hearing” returns you to the moment you left.", "#mobile"],
    ["Analyze", "Overview", "A panel is added under the sworn ledger: all sworn statements sorted by how they stand outside. Click a segment to list them. Grade bars are recounted.", "#overview"],
    ["Analyze", "The hearing", "Counterweighted grades, standing chips and outside points on each card. Beside the chips, a count in red, green or grey says how many outside points are set against the statement. A new filter, “Outside record”.", "#hearing"],
    ["Analyze", "Contradictions", "Each side of a conflict shows its counterweighted grade, with the badge where the letter changed, and a count of the outside points set against it. The conflicts themselves come from Huang’s own record and do not change.", "#conflicts"],
    ["Analyze", "Counterpoints", `${CW_SWITCH ? "Exists only with counterweights on. " : ""}Two pages: this guide, and the outside record as a whole: the ledger, the three strengths, the three focus areas, the statements moved most, the questions, points raised outside that no senator asked about, and a page for each of the videos.`, "#counter"],
    ["Analyze", "Positions over time, Topic map", "Statement cards opened on these pages carry the counterweighted grade and outside points, and each row of a position counts the outside points set against its statements. The charts are unchanged.", "#positions"],
    ["Analyze", "All statements", "As on The hearing, for all five appearances, with the “Outside record” filter. Outside points are matched mostly to the sworn testimony.", "#statements"],
    ["Analyze", "Questions &amp; answers", "Question grades are re-rated where outside reporting backs or contradicts a premise. Each exchange gains “Against the outside record” and, at the top, a count of the outside points set against it. A new filter, “Outside record”.", "#qa"],
    ["Analyze", "Interactions", "Each senator’s grades for questions, answers and the interaction are recomputed from the re-rated exchanges.", "#interactions"],
    ["Analyze", "Method", "A section on how counterweights work is added at the end.", "#method"],
    ["Judge", "Each ruling", "The verdict is never changed. A panel under it says what outside sources assert about each element of the claim, with the points behind it.", "#judge"],
  ];
  const same = ["The video, the transcript and every quote.", "The Judge’s verdicts.", "Which of Huang’s statements conflict with each other, and the sworn ledger.", "The five talks and “What makes Huang tick”.", "Anything at all while the scale is off."];
  const faq = [
    ["Why do so few grades change?", `With counterweights on, ${cwChanged()} of ${nSworn} sworn statements change letter. The outside videos mostly report what happened around Huang, or voice disbelief. They seldom assert a fact that conflicts with what Huang swore to, and a report of events does not conflict with a statement of what Huang believed, knew or recalled. Among the links shown, ${relCount.contradicts || 0} contradict a statement, ${relCount.undermines || 0} undermine one, ${relCount.disputes || 0} dispute one, ${relCount.supports || 0} support one and ${relCount.context || 0} are background.`],
    ["A red clip is listed under a statement, but the grade did not move. Why?", `Red says which way the <i>point</i> cuts: against Huang’s account in general. Whether it moves <i>this</i> grade depends on the link. Background carries no weight, and opinion (${nOpinion} sworn statements have only that against them) never changes a letter. The chip at the start of each row says which it is; hover or tap it.`],
    ["Why did a grade go up?", "Outside support counts on the same scale as outside doubt. Where a report or an expert backs what Huang said, the grade rises. Huang’s own side cannot provide that support."],
    ["Can outside sources fail a statement by themselves?", "Not at the Measured strength. One independent source costs at most one letter, two independent reports or records can cost two, and an F still needs Huang’s own record to conflict. The Hard-line comparison lifts those limits."],
    ["Several channels repeat the same report. Is it counted several times?", `No. Points that trace to one original report or record count once, at the weight of the strongest of them. ${b.origins} separate origins were identified across the ${b.videos} videos. Two videos from one channel count as one voice.`],
    ["A video replays the hearing. Does that count against Huang?", "No. Replays of the hearing or of Huang’s earlier appearances inside an outside video are detected and never count, and a host who only repeats what was said in the room adds nothing."],
    ["Does a senator’s remark outside the hearing count as reporting?", "No. A lawmaker who questioned Huang, or anyone else with a stake such as a short seller, counts as analysis at most."],
    ["Does this decide who is telling the truth?", "No. A counterweighted grade says how a statement stands once these videos are weighed in. A report can be wrong, and a statement nobody has contested can still be untrue. Each link shows its reason and its clip so that you can judge it yourself."],
    ["Who chose the videos?", `${esc(b.selection)} That is why the outside record leans against Huang, and why this site says so wherever its totals are shown.`],
    ["Is my choice remembered?", "Yes, in this browser. Counterweights are on the first time; after that the page opens the way you left it. Nothing is sent anywhere."],
    ["Can I see the grades without counterweights?", "Yes, grade by grade. Wherever the outside record changed a letter, a small badge on the grade shows the letter as is, and a statement’s page shows the arithmetic from one to the other. The report card gives the Overall as is beside the counterweighted one. The grades as is rest on Huang’s own record alone."],
  ].filter(([q]) => (CW_SWITCH ? q !== "Can I see the grades without counterweights?" : q !== "Is my choice remembered?"));
  return `${cwSub("help")}
  <div class="page-h"><span class="eyebrow">${CW_SWITCH ? `Guide · counterweights are ${on ? "on" : "off"}` : "Guide"}</span><h1>How to use counterweights</h1>
    <p>Every grade on this site normally rests on one kind of evidence: Huang’s own words, set against each other. <b>Counterweights</b> add a second kind: what ${b.videos} outside videos (news reports, analysis and commentary) assert about the same matters. ${CW_SWITCH ? "The site opens with them on: each grade is worked out with that outside record weighed in. Switch them off and every grade rests on Huang’s own record alone." : "Every grade shown is worked out with that outside record weighed in. Where that changed a letter, a small badge shows the grade as is: the one that rests on Huang’s own record alone."}</p>${CW_SWITCH ? `
    <div class="row"><button class="btn primary" type="button" data-cwset="${on ? "off" : "on"}">${on ? "Switch counterweights off" : "Switch counterweights on"}</button><span class="small muted">The same as the scales button at the top right of every page.</span></div>` : ""}
    <nav class="help-toc" aria-label="On this page">${toc.map(([k, t]) => `<a class="chip" href="#help/${k}">${t}</a>`).join("")}</nav></div>

  <section class="panel stack" id="help-start"><h2>Quick start</h2>
    <ol class="clean help-steps">
      <li>${CW_SWITCH ? "<b>Counterweights are on when the site opens.</b> The scales button at the top right is filled red while they are on. Press it for the grades as is, and again to come back. The video keeps playing and the page keeps its place." : "<b>Every grade is counterweighted.</b> It weighs what the outside videos say as well as Huang’s own record. There is nothing to switch on."}</li>
      <li><b>Look for the small badge on a grade.</b> A statement graded <span class="help-demo">${gradeBox(ex.grade, false, exBase[0] !== ex.grade ? exBase[0] : "")}</span> with a small “${exBase[0]}” was ${exBase[0]} as is and is ${ex.grade} once the outside record is weighed in. No badge means the letter did not change.</li>
      <li><b>Open a statement</b> to see why: “Why this grade” shows the arithmetic and “What outside voices say” lists each outside point.</li>
      <li><b>Press a solid coloured play button</b> to hear the outside speaker say it. It names the outlet. Red cuts against Huang’s account, green backs it, grey is background. Blue is always Huang.</li>
      <li><b>Hover over, or on a phone tap, any coloured chip</b> for a one-line explanation of what it means and how much it counts.</li>
      <li><b>Open <a href="#counter">Analyze › Counterpoints</a></b> for the whole outside record in one place.</li>
    </ol>
    <p class="small muted">${CW_SWITCH ? "Right now, with counterweights on," : "Right now"} ${cwChanged()} of ${nSworn} sworn statements change letter and the overall grade for the hearing is ${(card.weighted || card.counter).overall}, ${(card.weighted || card.counter).gpa.toFixed(2)} of 4 (as is: ${card.as_is.overall}, ${card.as_is.gpa.toFixed(2)}).</p></section>

  <section class="panel stack" id="help-where"><h2>Where it works</h2>
    <p class="lede">Counterweights reach every page that shows a grade. ${CW_SWITCH ? "This is what changes on each while they are on." : "This is what they add to each."}</p>
    <div class="tablewrap"><table class="t help-where"><thead><tr><th>Part of the site</th><th>Page</th><th>${CW_SWITCH ? "What changes while counterweights are on" : "What counterweights add"}</th></tr></thead><tbody>
      ${where.map(([m, p, w, h]) => `<tr><td>${m}</td><td><a href="${h}">${p}</a></td><td>${w}</td></tr>`).join("")}</tbody></table></div>
    <h3>What never changes</h3><ul class="clean">${same.map((x) => `<li>${x}</li>`).join("")}</ul></section>

  <section class="panel stack" id="help-read"><h2>Reading an outside point</h2>
    <p class="lede">Each row under “What outside voices say” is one assertion by a named speaker in one outside video, set against one statement by Huang. This is a real one, from <a href="#s/${exSid}">${exSid}</a>: “${esc(exS.claim)}”</p>
    ${exLinks.length ? `<div class="cw-list">${cwRow(exLinks[0], "rel-item")}</div>` : ""}
    <ol class="clean help-steps">
      <li><b>The solid tag comes first</b> and says whose voice this is and which way it cuts: ${cwTagFor("adv")} is an outside voice against Huang’s account, ${cwTagFor("sup")} is one in its favour, ${cwTagFor("ctx")} takes neither side. The scales mark everything taken from an outside video.</li>
      <li><b>The next chip is the link</b> between the point and the statement: contradicts, undermines, disputes, supports, or background. A reviewer chose it and wrote the reason. This is what decides whether the grade moves.</li>
      <li><b>Then the source</b>: the channel and the month. Its colour follows the point (red against Huang’s account, green for it, grey neutral). Click it for every point taken from that video.</li>
      <li><b>Then the speaker and the basis</b>: what the speaker rests the point on (a record, their own reporting, someone else’s reporting, expert analysis, reasoning, or opinion). The basis sets how much the point can weigh.</li>
      <li><b>The quote</b> is what was said, word for word, checked against the audio. Outside transcripts are automatic, so names can be misheard: play the clip before relying on a quote.</li>
      <li><b>“The point”</b> is a one-sentence restatement of what is being asserted.</li>
      <li><b>The reviewer’s note</b> says why the link was labelled as it was, in terms of the two texts only.</li>
      <li><b>The play button</b> is solid red, green or grey, never blue, and carries the outlet’s name with the seconds it plays. The line beside it gives the kind of video and its date.</li>
    </ol>
    <p class="small muted">A point appears only where a reviewer found that it bears on that statement. Machine matching only ordered the reading; it decided nothing.</p></section>

  <section class="panel stack" id="help-colours"><h2>Colours</h2>
    <div class="help-key">
      <div><span class="play adv" aria-hidden="true"><b>Outlet</b> 0:00</span><span><b>Red</b> A clip or point from an outside video that cuts against Huang’s account. A point that backs a senator’s hostile premise is red too: the colour follows the point, wherever it is shown.</span></div>
      <div><span class="play sup" aria-hidden="true"><b>Outlet</b> 0:00</span><span><b>Green</b> A clip or point from an outside video that backs Huang’s account.</span></div>
      <div><span class="play ctx" aria-hidden="true"><b>Outlet</b> 0:00</span><span><b>Grey</b> Neutral background from an outside video.</span></div>
      <div><span class="play" aria-hidden="true">0:00</span><span><b>Blue</b> Huang’s own recordings: the hearing and the four earlier appearances. Never an outside voice. These buttons stay outlined, with a blue dot.</span></div>
    </div>
    <p class="small muted">Colour is never the only signal: every outside point also carries a tag in words (${cwTagFor("adv")} ${cwTagFor("sup")} ${cwTagFor("ctx")}) and the scales sign, and every outside play button names its outlet.</p>
    <p><b>Finding them.</b> ${CW_SWITCH ? "The Counterpoints tab (this guide sits under it) and the scales button are red." : "The Counterpoints tab (this guide sits under it) is red."} On the Analyze pages, a card that has outside points carries a count beside its chips: <span class="cw-tag adv">${CW_ICON}2 counterpoints</span> is solid when at least one of them carries weight in that card’s grade, and <span class="cw-tag soft adv">${CW_ICON}1 counterpoint</span> is outlined when they are all background there. Green and grey counts work the same way. Click a count to open the statement or question and read the points.</p></section>

  <section class="panel stack" id="help-grade"><h2>How a grade moves</h2>
    <p class="lede">A statement starts from its grade as is: 72 points, plus credit where Huang has said the same elsewhere, minus a penalty where Huang’s own statements conflict. Counterweights then do three things.</p>
    <ol class="clean help-steps">
      <li><b>Subtract for outside points against it</b>, by kind: ${term("reporting and records", `<b>${CW_HELP.cls.H[0]}</b><span>${CW_HELP.cls.H[1]}</span>`)} most (up to 32 points), ${term("analysis", `<b>${CW_HELP.cls.R[0]}</b><span>${CW_HELP.cls.R[1]}</span>`)} less (up to 14), ${term("opinion", `<b>${CW_HELP.cls.V[0]}</b><span>${CW_HELP.cls.V[1]}</span>`)} least (up to 4, and never enough to change the letter).</li>
      <li><b>Add for outside support</b>: up to 16 points from reporting and 6 from analysis.</li>
      <li><b>Discount repetition.</b> Saying the same thing in several appearances normally lifts a grade. Where outside reporting or analysis contests the statement, up to three quarters of that lift is withheld.</li>
    </ol>
    <p>How much one point weighs is the product of the link (contradicts 1, undermines 0.6, disputes and background 0.35), the basis, the kind of video (a news report counts in full, an explainer 0.7, commentary 0.6) and how firmly it was said (“allegedly” counts 0.8). Sources that retell one original report count once.</p>
    <h3>Limits at the Measured strength</h3>
    <ul class="clean"><li>One independent source costs at most one letter. Two independent reports or records can cost two.</li><li>Outside evidence alone cannot produce an F.</li><li>Opinion alone never changes a letter, however many voices.</li><li>Background alone costs at most one letter.</li><li>A “don’t recall” can be undermined but not contradicted. A position or prediction is not contradicted by a report unless it rests on a fact the report disputes.</li><li>No outside coverage, no change: silence never lowers a grade.</li></ul>
    <h3>A worked example</h3>
    <p><a href="#s/${exSid}">${exSid}</a>: ${esc(ex.why)}</p>
    <div class="cw-why help-sum"><ul>${ex.parts.map((p) => `<li><span>${esc(p.label)}</span><b>${p.v != null ? `${exBase[0]} ${p.v}` : `${p.delta > 0 ? "+" : "−"}${Math.abs(p.delta).toFixed(1)}`}</b></li>`).join("")}<li class="tot"><span>With counterweights</span><b>${ex.grade} ${ex.score}</b></li></ul></div>
    <p class="small muted">Letters: A from 86, B from 66, C from 48, D from 30, F below. The same list appears on every statement page whose score changed.</p></section>

  <section class="panel stack" id="help-questions"><h2>Questions against the outside record</h2>
    <p class="lede">Each exchange at the hearing is rated three ways. Find them under “Against the outside record” on any question, or filter <a href="#qa">Questions &amp; answers</a> by “Outside record”.</p>
    <dl class="help-terms">
      ${["puts_counterpoint", "favourable"].map((k) => `<div><dt><span class="chip ${k === "puts_counterpoint" ? "adv" : "sup"}">${esc(cwLab("bank", k))}</span></dt><dd>${CW_HELP.bank[k]}</dd></div>`).join("")}
      ${["grounded", "off_base", "mixed"].map((k) => `<div><dt><span class="chip ${k === "grounded" ? "adv" : k === "off_base" ? "sup" : "ctx"}">${esc(cwLab("premise", k))}</span></dt><dd>${CW_HELP.premise[k]} <span class="muted">(${(G.questions[k] || []).length} question${(G.questions[k] || []).length === 1 ? "" : "s"})</span></dd></div>`).join("")}
      ${["elicited_contested", "pressed", "passed"].map((k) => `<div><dt><span class="chip ctx">${esc(cwLab("tag", k))}</span></dt><dd>${CW_HELP.tag[k]}</dd></div>`).join("")}
    </dl>
    <p>Only the premise check moves a question’s grade. An answer that outside reporting or analysis contests is discounted by up to half, which feeds the grades for Huang’s answers and for the interaction. The Counterpoints page also lists <a href="#counter">points raised outside that no senator asked about</a>.</p></section>

  <section class="panel stack" id="help-judge"><h2>The Judge</h2>
    <p class="lede">The Judge rules on a claim using Huang’s words only, and counterweights never change a verdict. With them on, each ruling gains a panel headed “With counterweights”.</p>
    <dl class="help-terms">${["backs", "disputes", "mixed", "partial", "silent"].map((k) => `<div><dt><span class="chip ${{ backs: "sup", disputes: "adv" }[k] || "ctx"}">${esc(cwLab("judge", k))}</span></dt><dd>${CW_HELP.judge[k]}</dd></div>`).join("")}</dl>
    <p>Under it, one chip per element of the claim (E1, E2, …) says whether outside sources back it, dispute it, split, or are silent, and whether that rests on reporting or on argument. “The outside points behind this” opens the clips. <a href="#judge">Open the Judge</a></p></section>

  <section class="panel stack" id="help-terms"><h2>Every term</h2>
    <h3>The link between a point and a statement</h3>
    <dl class="help-terms">${["contradicts", "undermines", "disputes", "background_against", "supports", "background_for", "context"].map((k) => `<div><dt><span class="chip ${CW_REL_TONE[k]}">${esc(cwLab("relation", k))}</span></dt><dd>${CW_HELP.relation[k]} <span class="muted">(${relCount[k] || 0} shown)</span></dd></div>`).join("")}</dl>
    <h3>How a statement stands outside</h3>
    <p class="small muted">One label per statement, from the links above. It is the chip on each card, the “Outside record” filter and the coloured bar.</p>
    <dl class="help-terms">${L.map((x) => `<div><dt><i class="help-sw" style="background:${CW_STAND_COLOR[x.key]}"></i>${esc(x.label)}</dt><dd>${CW_HELP.standing[x.key] || ""} <span class="muted">(${x.n} sworn statement${x.n === 1 ? "" : "s"})</span></dd></div>`).join("")}</dl>
    <h3>Three kinds of evidence</h3>
    <dl class="help-terms">${["H", "R", "V"].map((k) => `<div><dt>${CW_HELP.cls[k][0]}</dt><dd>${CW_HELP.cls[k][1]}</dd></div>`).join("")}<div><dt>Never counted</dt><dd>Rhetoric, predictions, speculation and questions; replays of the hearing; anything said by Huang.</dd></div></dl>
    <h3>What a speaker rests a point on</h3>
    <dl class="help-terms">${["cites_record", "own_reporting", "relayed_reporting", "stated_fact", "expert_analysis", "inference", "opinion"].map((k) => `<div><dt>${esc(titleCase(cwLab("basis", k)))}</dt><dd>${CW_HELP.basis[k]}</dd></div>`).join("")}</dl>
    <h3>Other words you will see</h3>
    <dl class="help-terms">
      <div><dt>Was</dt><dd>The small badge on a grade: the letter as is, shown only where counterweights changed it.</dd></div>
      <div><dt>Independent source</dt><dd>An original report, record or voice. Retellings of it by other channels do not add to the count.</dd></div>
      <div><dt>Said before the hearing</dt><dd>The video was published before 3 December 2026, so the speaker cannot be reacting to the testimony.</dd></div>
      <div><dt>Limit applied</dt><dd>One of the limits above held the grade: a single source, opinion alone, background alone, or outside evidence alone.</dd></div>
      <div><dt>Sensitive to labelling</dt><dd>In repeated re-scorings with individual links nudged one step either way, this statement kept its letter less than four times in five.</dd></div>
    </dl></section>

  <section class="panel stack" id="help-strengths"><h2>Three strengths</h2>
    <p class="lede">The site shows one strength, Measured. The others are worked out alongside so you can see how much rests on that choice.</p>
    <div class="tablewrap"><table class="t"><thead><tr><th>Strength</th>${"ABCDF".split("").map((g) => `<th class="num">${g}</th>`).join("")}<th class="num">Letters changed</th></tr></thead><tbody>
      <tr><td>As is</td>${"ABCDF".split("").map((g) => `<td class="num">${S.cw.base.v[anchor].grades[g] || 0}</td>`).join("")}<td class="num">–</td></tr>
      ${strengths.map(([k, lab]) => `<tr><td>${lab}${k === C.meta.strength ? " <b>(shown)</b>" : ""}</td>${"ABCDF".split("").map((g) => `<td class="num">${C.strengths[k].hearing[g] || 0}</td>`).join("")}<td class="num">${C.strengths[k].changed}</td></tr>`).join("")}</tbody></table></div>
    <p class="small muted">Counts are the ${nSworn} sworn statements at the hearing.</p>
    <dl class="help-terms"><div><dt>As is</dt><dd>${CW_SWITCH ? "Huang’s own record only: what the site shows with counterweights off." : "Huang’s own record only, before the outside videos are weighed in. Shown as the small badge on a grade."}</dd></div>${strengths.map(([k, lab]) => `<div><dt>${lab}</dt><dd>${CW_HELP.strength[k]}</dd></div>`).join("")}</dl></section>

  <section class="panel stack" id="help-importance"><h2>Overall and topic importance</h2>
    <p>The hearing’s Overall grade is the average of the grades on the report card. With counterweights it is worked out again in three ways: the grades for the questions, Huang’s answers and the interactions use the re-rated exchanges; a sixth grade, “Against the outside record”, joins the average; and within every grade a sworn statement or an exchange counts by the importance of its topic.</p>
    ${cwImp() && cwImp().on ? `<ul class="clean">${cwImp().tiers.map((t) => `<li><b>Counted ${t.w === 1 ? "once" : t.w === 2 ? "twice" : t.w + " times"}: ${esc(t.label)}.</b> ${t.topics.map((k) => esc(cwTopicLabel(k))).join("; ")}.</li>`).join("")}</ul>
    <p>Right now Overall is <b>${(card.weighted || card.counter).overall}, ${(card.weighted || card.counter).gpa.toFixed(2)} of 4</b> with counterweights, against ${card.as_is.overall}, ${card.as_is.gpa.toFixed(2)} as is. A letter covers a band (B− is 2.50 to 2.84), so the number can move while the letter stays. Counting topics by importance changes little by itself, because ${cwImp().tiers[0].statements} of the ${nSworn} sworn statements are already in the top tier; <a href="#counter">the Counterpoints page</a> shows the report card with heavier weights and topic by topic.</p>
    <p class="small muted">The ranking of topics is the site owner’s judgment. It changes the report card only: no statement or question gets a different grade because of its topic.</p>` : ""}</section>
  <section class="panel stack" id="help-areas"><h2>The three focus areas</h2>
    <p class="lede">The Counterpoints page gives these their own sections. This is where each stands now.</p>
    <ul class="clean">${G.focus.map((f) => `<li><b>${esc(f.title)}.</b> ${esc(f.line)}</li>`).join("")}</ul>
    <p><a href="#counter">Open Counterpoints</a></p></section>

  <section class="panel stack" id="help-limits"><h2>Limits</h2>
    <ul class="clean">${C.meta.method.limits.map((r) => `<li>${esc(r)}</li>`).join("")}</ul></section>

  <section class="panel stack" id="help-faq"><h2>Common questions</h2>
    <div class="help-faq">${faq.map(([q, a]) => `<details><summary>${q}</summary><p>${a}</p></details>`).join("")}</div></section>`;
};

/* ------------------------------------------------------------------ router + events */
function paintNav(tabName, mode) {
  $("#modes").innerHTML = MODES.map(([k, label, sub, tabs]) => `<a class="mode" href="#${tabs[0][0]}" title="${label}: ${sub}" ${k === mode ? 'aria-current="true"' : ""}><b>${label}</b><span>${sub}</span></a>`).join("");
  // the Counterpoints tab exists only while counterweights are switched on; the guide (#help) is a page under it
  if (tabName === "help") tabName = "counter";
  $("#tabs").innerHTML = MODES.find((m) => m[0] === mode)[3].filter(([k]) => k !== "counter" || cwOn()).map(([k, t]) => `<a class="tab${k === "counter" ? " cw" : ""}" href="#${k}" ${k === tabName ? 'aria-current="page"' : ""}>${t}</a>`).join("");
  const cur = $('#tabs [aria-current="page"]');
  if (cur) cur.scrollIntoView({ block: "nearest", inline: "center" });
}
function render() {
  const [name, a, b] = S.route;
  S.clips = [];
  const view = Views[name] || Views.overview;
  S.page = null;  // the view says what data it shows (pageSet), for the Download dataset sheet
  $("#view").innerHTML = view(a, b);
  const tabName = name === "s" ? "statements" : Views[name] ? name : "overview", mode = modeOf(tabName);
  paintNav(tabName, mode);
  if (name === "qa" && a) { const el = $("#c-" + a); if (el) { el.classList.add("hl"); el.scrollIntoView({ block: "center" }); } }
  if (name === "help" && a) { const el = $("#help-" + a); if (el) { el.scrollIntoView({ block: "start" }); window.scrollBy(0, -110); } }
  document.body.classList.toggle("watching", name === "watch");
  const wasM = document.body.classList.contains("mview");
  document.body.classList.toggle("mview", name === "mobile");
  document.body.dataset.view = name;
  if (name !== "mobile") document.body.classList.remove("m-fill");
  if (name === "mobile" && typeof mAfterRender === "function") mAfterRender();
  else if (wasM && Player.clip) renderNow();
  if (name === "watch") watchTick(true);
}
function go() {
  const h = decodeURIComponent(location.hash.replace(/^#\/?/, "")) || "mobile";
  const prev = S.route.join("/");
  S.route = h.split("/");
  if (S.route[0] === "watch") S.route = ["mobile"];  // the Watch view was folded into the hearing view
  if (S.route[0] === "ask") S.route = ["judge"];  // "Ask the record" was removed; old links land on the Judge
  if (S.route[0] === "counter" && !cwOn()) S.route = ["overview"];  // the Counterpoints page exists only with counterweights on
  if (S.route[0] === "help" && !S.cw.ready) S.route = ["overview"];  // the guide needs the outside record; it can be read with the scale off
  if (cwOn()) TIP.hidden = true;  // a tooltip opened by tapping a link does not follow the reader to the next page
  render();
  const withinMobile = S.route[0] === "mobile" && prev.split("/")[0] === "mobile";  // the mobile view places itself (card ↔ its page)
  if (prev !== S.route.join("/") && !withinMobile && !(S.route[0] === "talks" && S.route[2]) && !(S.route[0] === "qa" && S.route[1]) && !(S.route[0] === "help" && S.route[1])) window.scrollTo(0, 0);
}

document.addEventListener("click", (e) => {
  const clip = e.target.closest("[data-clip]");
  if (clip) {
    if (document.body.classList.contains("mview") && typeof Popup !== "undefined") { Popup.play(S.clips[+clip.dataset.clip]); return; }
    Player.play(S.clips[+clip.dataset.clip]); document.querySelectorAll(".play.is-playing").forEach((x) => x.classList.remove("is-playing")); clip.classList.add("is-playing"); return;
  }
  const act = e.target.closest("[data-act]");
  if (act) { Player[act.dataset.act](); return; }
  const mo = e.target.closest("[data-more]");
  if (mo) { const k = mo.dataset.more; S.lim[k] = (S.lim[k] || 30) + (k.startsWith("tr-") ? 200 : 30); const y = window.scrollY; if (k.startsWith("tr-")) renderTranscript(S.route[1]); else render(); window.scrollTo(0, y); return; }
  const sf = e.target.closest("[data-setf]");
  if (sf) {
    const o = JSON.parse(sf.dataset.setf);
    if (o._reset) Object.keys(S.f).forEach((k) => { if (k.startsWith(o._reset + "_") || (o._reset === "s" && k === "q") || (o._reset === "q" && k === "qq")) delete S.f[k]; });
    delete o._reset;
    Object.assign(S.f, o);
    S.lim = {};
    if (sf.getAttribute("href") === location.hash) { e.preventDefault(); render(); window.scrollTo(0, 0); }
    return;
  }
  const dot = e.target.closest("[data-dot]");
  if (dot) { selectDot(dot.dataset.dot, dot.dataset.box || "map-sel"); if (dot.dataset.box === "watch-pick" && S.ST[dot.dataset.dot]) watchSeek(S.ST[dot.dataset.dot].start - 1); return; }
  const para = e.target.closest("[data-para]");
  if (para) { const [video, s, en, pid] = para.dataset.para.split("|"); Player.play({ video, start: +s, end: +en, baseStart: +s, baseEnd: +en, quote: $(".tr-text", para).textContent, who: $(".tr-name", para).textContent, pid }); document.querySelectorAll(".tr-para.active").forEach((x) => x.classList.remove("active")); para.classList.add("active"); }
});
document.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.matches("[data-para]")) e.target.click(); });
document.addEventListener("change", (e) => {
  const el = e.target.closest("select[data-f]");
  if (!el) return;
  S.f[el.dataset.f] = el.value;
  if (el.dataset.f === "q_video") S.f.q_who = "";
  if (el.dataset.f === "t_theme") S.f.t_hide = "";
  if (el.dataset.f === "w_speaker") { S.watch.speaker = el.value; const b = watchData(S.watch.key).blocks.find((x) => x.name === el.value); render(); if (b) watchSeek(b.s); else watchTick(true); return; }
  if (el.dataset.f === "w_topic") { S.watch.topic = el.value; const y0 = window.scrollY; render(); watchTick(true); window.scrollTo(0, y0); return; }
  Object.keys(S.lim).forEach((k) => { if (!k.startsWith("tr-")) delete S.lim[k]; });
  const y = window.scrollY; render(); window.scrollTo(0, y);
});
let deb;
document.addEventListener("input", (e) => {
  const el = e.target.closest('input[data-f]');
  if (!el) return;
  clearTimeout(deb);
  deb = setTimeout(() => { S.f[el.dataset.f] = el.value; const id = el.id, pos = el.selectionStart; render(); const again = document.getElementById(id); if (again) { again.focus(); try { again.setSelectionRange(pos, pos); } catch (err) {} } }, 180);
});
$("#theme").addEventListener("click", () => {
  const root = document.documentElement;
  const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme = dark ? "light" : "dark";
  try { localStorage.setItem("theme-v2", root.dataset.theme); } catch (err) {}
});
if ($("#cw")) $("#cw").addEventListener("click", () => { cwSet(!S.cw.on); TIP.hidden = true; cwToast(); });
document.addEventListener("click", (e) => {
  const t = e.target.closest && e.target.closest("[data-cwtoast]");
  if (t) { if (t.dataset.cwtoast === "x") { try { localStorage.setItem("cw-toast-v1", "x"); } catch (err) {} } cwToast(false); }
  const sw = e.target.closest && e.target.closest("[data-cwset]");
  if (sw) { cwSet(sw.dataset.cwset === "on"); cwToast(); }
});
// the starting theme (light unless the reader has chosen dark) is set by a one-line script in index.html, before the page is drawn
window.addEventListener("hashchange", go);

/* ------------------------------------------------------------------ downloads
   "Download dataset" in the header opens a sheet with (1) the data behind the page being looked at, as CSV or
   JSON, and (2) the complete labelled dataset built by pipeline/11_export_dataset.py (app/data/dataset/).
   The per-page files are cut from the same tables, so their columns and labels match the full dataset exactly.
   A view says what it shows by calling pageSet(sentence, tables): each table is [name], [name, {ids: [...]}],
   [name, {where: {column: value}}], or {name, title, data} for something that only exists in this session. */
const DL = { manifest: null, cache: {}, tables: [], from: null };
function pageSet(what, tables) { S.page = { what, tables }; }
const fmtBytes = (n) => (n >= 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1e3))} KB`);
const csvCell = (x) => { if (x == null) return ""; const s = String(x); return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
const toCSV = (rows, cols) => [cols.join(","), ...rows.map((r) => cols.map((c) => csvCell(r[c])).join(","))].join("\r\n") + "\r\n";
function saveFile(name, text, type) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type }));
  a.download = name;
  document.body.appendChild(a); a.click();
  setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
}
async function dlTable(f) { if (!DL.cache[f.table]) DL.cache[f.table] = await (await fetch(`data/dataset/${f.json}`)).json(); return DL.cache[f.table]; }
function dlRows(rows, spec, key) {
  if (!spec) return rows;
  if (spec.ids) { const by = new Map(rows.map((r) => [r[key], r])); return [...new Set(spec.ids)].map((id) => by.get(id)).filter(Boolean); }
  if (spec.where) return rows.filter((r) => Object.entries(spec.where).every(([k, v]) => r[k] === v));
  return rows;
}
document.body.insertAdjacentHTML("beforeend", `<div id="dl" class="popup" hidden role="dialog" aria-modal="true" aria-labelledby="dl-title">
  <div class="popup-card sheet"><div class="popup-head sheet-head"><b id="dl-title">Download the data</b><button class="btn sheet-x" data-dl-close aria-label="Close" title="Close">✕</button></div>
  <div class="sheet-body" id="dl-body"></div></div></div>`);

async function dlOpen(from) {
  DL.from = from || null;
  $("#dl").hidden = false;
  document.body.classList.add("sheet-open");
  $("#dl-body").innerHTML = `<p>Getting the data ready…</p>`;
  $("#dl [data-dl-close]").focus();
  try { DL.manifest = DL.manifest || await (await fetch("data/dataset/manifest.json")).json(); }
  catch (e) { $("#dl-body").innerHTML = `<div class="caveat">The dataset has not been built yet. Run <span class="mono">.venv/bin/python pipeline/11_export_dataset.py</span> and reload.</div>`; return; }
  const M = DL.manifest, page = S.page || {}, meta = Object.fromEntries(M.files.filter((f) => f.table).map((f) => [f.table, f]));
  const specs = (typeof page.tables === "function" ? page.tables() : page.tables) || [];
  DL.tables = [];
  for (const sp of specs) {
    if (!Array.isArray(sp)) { if (sp.data && (!Array.isArray(sp.data) || sp.data.length)) DL.tables.push({ name: sp.name, title: sp.title, data: sp.data, n: Array.isArray(sp.data) ? sp.data.length : 1 }); continue; }
    const [name, spec] = sp, f = meta[name];
    if (!f || !f.json) continue;
    const all = await dlTable(f), rows = dlRows(all, spec, f.key);
    DL.tables.push({ name, title: f.title, desc: f.description, rows, cols: Object.keys(all[0] || {}), total: all.length });
  }
  if ($("#dl").hidden) return;
  const stale = S.d.meta.built && M.built !== S.d.meta.built;  // the app's data was rebuilt after the dataset was exported
  const tables = M.files.filter((f) => f.table), other = M.files.filter((f) => !f.table);
  const fileRow = (f) => `<a class="dl-file" href="data/dataset/${f.path}" download><b>${esc(f.path)}</b><span>${f.rows != null ? `${f.rows.toLocaleString()} rows · ` : ""}${fmtBytes(f.bytes)}</span><i>${esc(f.description)}</i></a>`;
  $("#dl-body").innerHTML = `
    ${stale ? `<div class="caveat">These files were exported from an earlier build (${esc(M.built)}) than the one on screen (${esc(S.d.meta.built)}). Run <span class="mono">.venv/bin/python pipeline/11_export_dataset.py</span> to bring them up to date.</div>` : ""}
    ${DL.tables.length ? `<section><h3>This page</h3><p>${esc(page.what || "")}</p>
      ${DL.tables.map((t, i) => `<div class="dl-row"><div><b>${esc(t.title)}</b><span>${t.rows ? `${t.rows.length.toLocaleString()} ${t.rows.length === 1 ? "row" : "rows"}${t.rows.length < t.total ? ` of ${t.total.toLocaleString()}` : ""} · ${t.cols.length} labelled columns` : `${t.n} ${t.n === 1 ? "item" : "items"} from this session`}</span></div>
        <div class="row">${t.rows ? `<button class="btn" data-dl="${i}" data-fmt="csv">CSV</button>` : ""}<button class="btn" data-dl="${i}" data-fmt="json">JSON</button></div></div>`).join("")}</section>` : ""}
    <section><h3>Everything</h3>
      <p>The complete labelled dataset: ${M.counts.statements} statements, ${M.counts.exchanges} questions and answers, ${M.counts.pairs} reviewed statement pairs, the full transcript of the sworn hearing with speakers, and its word timings. ${M.counts.tables} tables as CSV and JSON, with a codebook of every label and a dictionary of every column.</p>
      <a class="btn primary dl-all" href="data/dataset/${M.zip.path}" download>Download the complete dataset <span>.zip · ${fmtBytes(M.zip.bytes)}</span></a>
      ${M.transcripts_zip ? `<a class="btn dl-all" href="data/dataset/${M.transcripts_zip.path}" download>Just the hearing transcript <span>.zip · ${fmtBytes(M.transcripts_zip.bytes)}</span></a>` : ""}
      <details class="dl-files"><summary>Or take one file (${M.files.length})</summary>${other.filter((f) => /README/.test(f.path)).map(fileRow).join("")}${other.filter((f) => f.group === "transcripts").map(fileRow).join("")}${tables.map(fileRow).join("")}${other.filter((f) => !/README/.test(f.path) && f.group !== "transcripts").map(fileRow).join("")}</details></section>
    <p class="small muted">Built ${esc(M.built)}. The labels were made by language-model reviewers following written rubrics, with every quote machine-checked against the transcript. Grades measure how consistent a statement is with Huang’s other statements, not whether it is true. The README inside explains how to read it.</p>`;
}
function dlClose() {
  if ($("#dl").hidden) return;
  $("#dl").hidden = true;
  document.body.classList.remove("sheet-open");
  if (DL.from && document.contains(DL.from)) DL.from.focus();
}
document.addEventListener("click", (e) => {
  const open = e.target.closest("[data-dl-open]");
  if (open) { dlOpen(open); return; }
  if (e.target.id === "dl" || e.target.closest("[data-dl-close]")) { dlClose(); return; }
  const b = e.target.closest("[data-dl]");
  if (!b) return;
  const t = DL.tables[+b.dataset.dl], base = `huang-record_${S.route.join("-").replace(/[^a-z0-9-]+/gi, "_")}_${t.name}`;
  if (b.dataset.fmt === "csv") saveFile(`${base}.csv`, toCSV(t.rows, t.cols), "text/csv;charset=utf-8");
  else saveFile(`${base}.json`, JSON.stringify(t.rows || t.data, null, 1), "application/json");
  b.textContent = "Saved ✓";
  setTimeout(() => { b.textContent = b.dataset.fmt.toUpperCase(); }, 1600);
});
document.addEventListener("keydown", (e) => { if (e.key === "Escape") dlClose(); });

(async function boot() {
  try {
    const overlay = cwFetch();  // optional; started alongside the main data
    const d = await (await fetch("data/data.json")).json();
    S.d = d;
    d.videos.forEach((v) => (S.V[v.key] = v));
    d.statements.forEach((s) => (S.ST[s.sid] = s));
    d.qa.forEach((x) => (S.QA[x.qid] = x));
    // topic names are written by reviewers; the app says "Huang", not "he" (the stored data is left as it is)
    const named = (x) => x.replace(/\bhis\b/g, "Huang’s").replace(/\bHis\b/g, "Huang’s").replace(/\b[Hh]e\b/g, "Huang").replace(/\bhim\b/g, "Huang");
    d.topics.forEach((t) => { t.label = named(t.label); S.T[t.slug] = t; });
    (d.themes || []).forEach((th) => { th.label = named(th.label); });
    try { cwInit(await overlay); } catch (err) { console.warn("counterweights overlay ignored:", err); }
    Player.init();
    if (!location.hash) location.hash = "#mobile";  // the hearing view is the front page; it lays itself out for an upright phone, a phone on its side or a laptop
    go();
    // a first visit: say once that the grades are counterweighted (and, with the button, where to switch that off)
    if (S.cw.ready && S.cw.first && S.cw.on) { cwToast("first"); try { localStorage.setItem("cw-v1", "on"); } catch (err) {} }
  } catch (err) {
    $("#view").innerHTML = `<div class="panel"><h2>Could not load the data</h2><p class="lede">This app needs to be served over http so it can read <span class="mono">data/data.json</span>. From the project folder run <span class="mono">./run_app.sh</span> and open the address it prints.</p><p class="small muted">${esc(err.message)}</p></div>`;
  }
})();
