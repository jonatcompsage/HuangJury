#!/usr/bin/env python3
"""Search-engine pages for the site, generated from the same data the app shows.

The app is a single page that draws itself with JavaScript, so on its own it gives a search engine one address and
very little text. This script adds plain, static pages that say what the site holds, in words people search for:

  app/senate-testimony.html      the hearing in summary, with questions and answers people ask about it
  app/senators/<name>.html       one page per senator: every question that senator asked and what Huang answered
  app/sitemap.xml, app/robots.txt
  app/index.html                 description, structured data, a text introduction shown while the app loads, footer links

Everything stated on these pages comes from app/data/data.json. Nothing here asserts guilt: a hearing is not a trial,
and the pages say so. Run it after 09_score_and_build.py; it is safe to run again.
"""
import collections
import datetime
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = ROOT / "app"
SITE = "https://huangjury.ai"
NAME = "HuangJury"
TODAY = datetime.date.today().isoformat()

d = json.loads((APP / "data" / "data.json").read_text())
# The site shows counterweighted grades (docs/counterweights.md), so these pages state the same ones. The overlay is
# used only if it was built for this data.json, the same test the app applies.
CW = None
_cw = APP / "data" / "counter.json"
if _cw.exists():
    _o = json.loads(_cw.read_text())
    if _o.get("meta", {}).get("base", {}).get("data_built") == d["meta"]["built"]:
        CW = _o
        for _s in d["statements"]:
            _g = CW["statements"].get(_s["sid"])
            if _g:
                _s["grade"], _s["score"] = _g["grade"], _g["score"]
        for _x in d["qa"]:
            _g = CW["qa"].get(_x["qid"])
            if _g and _g.get("q_grade"):
                _x["q_grade"] = _g["q_grade"]
KEY = d["meta"]["anchor"]
V = next(v for v in d["videos"] if v["key"] == KEY)
QA = sorted((x for x in d["qa"] if x["video"] == KEY), key=lambda x: x["q_start"] or 0)
ST = [s for s in d["statements"] if s["video"] == KEY]
TOPIC = {t["slug"]: t["label"] for t in d["topics"]}
WHO = {q["name"]: q for q in V["interactions"]["questioners"]}
S = V.get("summary") or {}
DATE = datetime.date.fromisoformat(V["date"])
DATE_TXT = f"{DATE:%B} {DATE.day}, {DATE.year}"
N_EARLIER = len(d["videos"]) - 1

RESP = {"direct": "Direct answer", "partial": "Partial answer", "deflect": "Deflected", "no_recall": "Did not recall / did not know",
        "refusal": "Declined to answer", "cut_off": "Cut off", "none": "No chance to answer"}
PARTY = {"R": "Republican", "D": "Democrat", "I": "Independent"}

e = html.escape


def ts(t):
    t = int(t or 0)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.replace("Sen. ", "").lower()).strip("-")


def trim(text, n=158):
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def yt(t):
    return f"https://www.youtube.com/watch?v={V['id']}&t={int(t or 0)}s"


# senators in the order they first spoke
ORDER = list(dict.fromkeys(x["questioner"] for x in QA))
BY = collections.defaultdict(list)
for x in QA:
    BY[x["questioner"]].append(x)
ANSWERED = [x for x in QA if x["a_responsiveness"] not in ("none", "cut_off", None)]
RC = collections.Counter(x["a_responsiveness"] for x in QA)
TC = collections.Counter(s["topic"] for s in ST)
GC = collections.Counter(s["grade"] for s in ST)
MEGA = sum("megaspeed" in " ".join(str(x.get(k) or "") for k in ("question", "q_quote", "answer", "a_quote")).lower().replace("mega speed", "megaspeed") for x in QA)
DUR = V["duration"]
DUR_TXT = f"{DUR // 3600} hours {DUR % 3600 // 60} minutes"

CSS = """
:root{--bg:#eef1f6;--surface:#fff;--ink:#141a26;--ink2:#465064;--ink3:#6b7488;--line:#d5dbe6;--accent:#1c3f94;--rep:#c62828;--dem:#1f5fd0;--tint:#f4f6fa}
@media (prefers-color-scheme: dark){:root{--bg:#0d1118;--surface:#161c27;--ink:#e9edf5;--ink2:#b5bfd1;--ink3:#8a94a8;--line:#2a3344;--accent:#8fb0ff;--rep:#ef6b6b;--dem:#6ea2ff;--tint:#1b2330;color-scheme:dark}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--accent)}
.wrap{max-width:860px;margin:0 auto;padding:0 max(16px,env(safe-area-inset-right,0px)) 56px max(16px,env(safe-area-inset-left,0px))}
header.bar{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;justify-content:space-between;padding:14px 0;border-bottom:1px solid var(--line);margin-bottom:22px}
header.bar a.brand{font-weight:800;font-size:18px;text-decoration:none;color:var(--ink)}header.bar a.brand span{font-weight:500;color:var(--ink3);font-size:13px;margin-left:8px}
.cta{display:inline-block;background:var(--accent);color:#fff;text-decoration:none;font-weight:700;font-size:14.5px;padding:10px 16px;border-radius:10px}
@media (prefers-color-scheme: dark){.cta{color:#0d1118}}
h1{font-size:clamp(24px,4.6vw,34px);line-height:1.18;margin:0 0 10px;text-wrap:balance}h2{font-size:20px;margin:34px 0 10px}h3{font-size:16px;margin:0 0 4px}
.lede{font-size:17.5px;color:var(--ink2);margin:0 0 14px}.meta{color:var(--ink3);font-size:13.5px}
.card{background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:12px 0}
.tag{display:inline-block;font-size:12px;font-weight:700;padding:2px 8px;border-radius:999px;border:1px solid var(--line);color:var(--ink2);margin-right:6px}
.tag.R{color:var(--rep);border-color:var(--rep)}.tag.D{color:var(--dem);border-color:var(--dem)}
.q{font-weight:650}.qq,.aq{margin:6px 0 0;padding-left:12px;border-left:3px solid var(--line);color:var(--ink2);font-style:italic}
.a{margin-top:10px}.who{font-size:12px;font-weight:700;letter-spacing:.05em;text-transform:uppercase;color:var(--ink3)}
ul.cols{columns:2 240px;padding-left:18px;margin:8px 0}ul.cols li{break-inside:avoid;margin-bottom:4px}
.facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:16px 0}.facts div{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:10px 12px}.facts b{display:block;font-size:22px}
.note{background:var(--tint);border-radius:10px;padding:12px 14px;font-size:14.5px;color:var(--ink2)}
footer{margin-top:40px;padding-top:16px;border-top:1px solid var(--line);font-size:13.5px;color:var(--ink3)}footer a{margin-right:10px;white-space:nowrap}
"""


def page(path, title, desc, body, ld, crumbs):
    url = f"{SITE}/{path}"
    graph = [{"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]}] + ld
    senators = " ".join(f'<a href="/senators/{slug(n)}.html">{e(n)}</a>' for n in ORDER)
    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{NAME}">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE}/share.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{SITE}/share.jpg">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)}</script>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header class="bar"><a class="brand" href="/">{NAME}<span>Jensen Under Oath</span></a><a class="cta" href="/">Open the interactive hearing ›</a></header>
{body}
<footer>
<p><b>Senators at the hearing:</b> {senators}</p>
<p><a href="/senate-testimony.html">The hearing in summary</a> <a href="/">Interactive hearing, analysis and the Judge</a></p>
<p>{NAME} shows what was said under oath and how it compares with Huang’s earlier statements. It makes no finding of guilt or innocence.</p>
</footer>
</div>
</body>
</html>
"""
    out = APP / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc)


PERSON = {"@type": "Person", "@id": f"{SITE}/#jensen-huang", "name": "Jensen Huang", "jobTitle": "Chief executive officer", "worksFor": {"@type": "Organization", "name": "NVIDIA"}, "sameAs": "https://en.wikipedia.org/wiki/Jensen_Huang"}
EVENT = {"@type": "Event", "@id": f"{SITE}/#hearing", "name": "Senate Banking Committee hearing: sworn testimony of NVIDIA CEO Jensen Huang", "startDate": V["date"], "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
         "location": {"@type": "Place", "name": "United States Senate", "address": {"@type": "PostalAddress", "addressLocality": "Washington", "addressRegion": "DC", "addressCountry": "US"}},
         "organizer": {"@type": "GovernmentOrganization", "name": "U.S. Senate Committee on Banking, Housing, and Urban Affairs"}, "performer": {"@id": f"{SITE}/#jensen-huang"},
         "description": S.get("one_line", "")}
WEBSITE = {"@type": "WebSite", "@id": f"{SITE}/#site", "url": f"{SITE}/", "name": NAME, "alternateName": "HuangJury: Jensen Under Oath", "inLanguage": "en"}


# ------------------------------------------------------------------ one page per senator
def senator_page(name):
    w = WHO.get(name, {})
    xs = BY[name]
    aff = w.get("affiliation") or ""
    party = PARTY.get(aff[:1], "")
    state = aff[2:] if "-" in aff else ""
    rc = collections.Counter(x["a_responsiveness"] for x in xs)
    topics = [TOPIC.get(k, k) for k, _ in collections.Counter(x["topic"] for x in xs).most_common(3)]
    answers = ", ".join(f"{rc[k]} {RESP[k].lower()}" for k in ("direct", "partial", "deflect", "no_recall", "refusal") if rc[k])
    role = "" if w.get("role") in (None, "committee member") else f", the committee’s {w['role']}"
    title = f"{name} questions Jensen Huang: Senate testimony Q&A | {NAME}"
    desc = trim(f"{name} ({aff}) put {len(xs)} questions and statements to NVIDIA CEO Jensen Huang at the Senate Banking Committee hearing on {DATE_TXT}, on {', '.join(t.lower() for t in topics)}. Each answer, graded.")
    best = (w.get("best_question") or {}).get("qid")
    rows = []
    for x in xs:
        r = x["a_responsiveness"] or "none"
        rows.append(f"""<article class="card" id="{e(x['qid'])}">
<div class="meta"><a href="{yt(x['q_start'])}" rel="noopener">{ts(x['q_start'])} on the video</a> · {e(TOPIC.get(x['topic'], x['topic']))}{' · question graded ' + e(x['q_grade']) if x.get('q_grade') else ''}{' · <b>rated the best question of this round</b>' if x['qid'] == best else ''}</div>
<div class="who">{e(name)}</div><div class="q">{e(x['question'])}</div>{f'<p class="qq">“{e(x["q_quote"])}”</p>' if x.get('q_quote') else ''}
<div class="a"><div class="who">Jensen Huang · {e(RESP.get(r, r))}</div><div>{e(x['answer'] or '')}</div>{f'<p class="aq">“{e(x["a_quote"])}”</p>' if x.get('a_quote') else ''}</div>
</article>""")
    body = f"""<nav class="meta"><a href="/">{NAME}</a> › <a href="/senate-testimony.html">Senate testimony</a> › {e(name)}</nav>
<h1>{e(name)} questions Jensen Huang under oath</h1>
<p class="lede">{e(name)}{f' ({e(party)}, {e(state)})' if party else ''}{e(role)} put {len(xs)} questions and statements to NVIDIA CEO Jensen Huang at the Senate Banking Committee hearing on {DATE_TXT}. The main subjects: {e(', '.join(t.lower() for t in topics))}.</p>
<p><span class="tag {e(aff[:1])}">{e(aff)}</span>{f'<span class="tag">{e(w["overall_tone"])} tone</span>' if w.get('overall_tone') else ''}<span class="tag">{len(xs)} exchanges</span></p>
<div class="facts">{''.join(f'<div><b>{rc[k]}</b>{RESP[k]}</div>' for k in ('direct', 'partial', 'deflect', 'no_recall', 'none', 'cut_off') if rc[k])}</div>
{f'<h2>What {e(name)} asked about</h2><p>{e(w["focus"])}</p>' if w.get('focus') else ''}
{f'<h2>What the questioning produced</h2><p>{e(w["what_they_got"])}</p>' if w.get('what_they_got') else ''}
{f'<p class="meta"><b>Style:</b> {e(w["style"])}. <b>Huang’s demeanor:</b> {e(w["huang_demeanor"])}</p>' if w.get('style') and w.get('huang_demeanor') else ''}
<p><a class="cta" href="/">Watch these exchanges in the interactive hearing ›</a></p>
<h2>Every question and answer</h2>
<p class="note">Questions and answers are summarised, with the speaker’s own words quoted beneath. Times link to that moment in the hearing video. How Huang answered ({e(answers)}) is a rating of responsiveness, not of truth.</p>
{''.join(rows)}"""
    ld = [WEBSITE, PERSON, EVENT, {"@type": "WebPage", "@id": f"{SITE}/senators/{slug(name)}.html", "url": f"{SITE}/senators/{slug(name)}.html", "name": title, "description": desc, "isPartOf": {"@id": f"{SITE}/#site"}, "inLanguage": "en", "dateModified": TODAY,
                                   "primaryImageOfPage": f"{SITE}/share.jpg", "about": [{"@id": f"{SITE}/#jensen-huang"}, {"@id": f"{SITE}/#hearing"}, {"@type": "Person", "name": name.replace("Sen. ", ""), "jobTitle": "United States Senator"}]}]
    page(f"senators/{slug(name)}.html", title, desc, body, ld, [(NAME, f"{SITE}/"), ("Senate testimony", f"{SITE}/senate-testimony.html"), (name, f"{SITE}/senators/{slug(name)}.html")])


for n in ORDER:
    senator_page(n)

# ------------------------------------------------------------------ the hearing in summary
names = [n.replace("Sen. ", "") for n in ORDER]
FAQ = [
    ("Did Jensen Huang testify under oath before the Senate?",
     f"Yes. On {DATE_TXT} NVIDIA CEO Jensen Huang gave sworn testimony to the Senate Banking Committee. The hearing ran {DUR_TXT} and {len(ORDER)} senators took part. {NAME} breaks it into {len(ST)} sworn statements and {len(QA)} exchanges, each timed to the second on the video."),
    ("Were Nvidia chips smuggled to China, and what did Jensen Huang say about it under oath?",
     f"Huang conceded under oath that computers containing NVIDIA chips are being smuggled, but said that happens downstream of NVIDIA’s direct customers, where no chip company can know its end users. Huang also stated the belief that NVIDIA never sold restricted chips to a customer it believed was diverting them to China. Chip smuggling and diversion is the most-covered subject of the hearing: {TC['chip-smuggling-diversion']} of the {len(ST)} sworn statements are about it."),
    ("What did senators ask Jensen Huang about Megaspeed?",
     f"Megaspeed, an NVIDIA customer, comes up in {MEGA} of the {len(QA)} exchanges. Huang testified that site visits to Megaspeed found no evidence of diversion, and that NVIDIA stopped shipping to Megaspeed after it refused to let staff inspect boxes. Huang could not recall when that decision became known to Huang, or whether the Commerce Department was told."),
    ("Is Jensen Huang guilty?",
     f"A Senate hearing is not a trial and produces no verdict, and {NAME} makes no finding of guilt or innocence. It shows what Huang said under oath, rates how directly each question was answered, and marks where sworn statements sit in tension with each other or with Huang’s {N_EARLIER} earlier recorded appearances. Whether a statement is true cannot be decided from the words alone. The record is laid out so that readers can judge for themselves."),
    ("How often did Jensen Huang say “I don’t recall”?",
     f"Of the {len(ANSWERED)} exchanges in which Huang had the chance to answer, {RC['direct']} were answered directly, {RC['partial']} partially, {RC['deflect']} were deflected, and in {RC['no_recall']} Huang said he did not recall or did not know."),
    ("Which senators questioned Jensen Huang?", "In order of appearance: " + ", ".join(names) + ". Each senator has a page listing every question asked and how Huang answered."),
    ("How consistent was the testimony with what Huang had said before?",
     f"Each of the {len(ST)} sworn statements is graded A to F for consistency with the rest of the testimony and with earlier appearances" + (f", with what {CW['meta']['bank']['videos']} outside videos report and argue weighed in" if CW else "") + ": " + ", ".join(f"{GC[g]} graded {g}" for g in "ABCDF" if GC[g]) + (". A grade measures how a statement stands against Huang’s own record and that outside record, not whether a statement is true." if CW else ". A grade measures agreement between statements, not whether a statement is true.")),
]
topics_html = "".join(f"<li>{e(TOPIC.get(k, k))} <span class='meta'>({n} sworn statements)</span></li>" for k, n in TC.most_common(10))
sen_html = "".join(f'<li><a href="/senators/{slug(n)}.html">{e(n)}</a> <span class="meta">({e(WHO.get(n, {}).get("affiliation", ""))}, {len(BY[n])} exchanges)</span></li>' for n in ORDER)
H_TITLE = f"Jensen Huang Senate testimony recap: every question and answer, graded | {NAME}"
H_DESC = trim(f"NVIDIA CEO Jensen Huang’s sworn Senate Banking Committee testimony of {DATE_TXT} on chip smuggling, Megaspeed and China export controls: {len(ST)} statements, {len(ORDER)} senators, every answer graded.")
body = f"""<nav class="meta"><a href="/">{NAME}</a> › Senate testimony</nav>
<h1>Jensen Huang’s Senate testimony under oath, {DATE_TXT}</h1>
<p class="lede">{e(S.get('one_line', ''))}</p>
<div class="facts"><div><b>{DUR // 3600}h {DUR % 3600 // 60}m</b>of sworn testimony</div><div><b>{len(ORDER)}</b>senators</div><div><b>{len(ST)}</b>sworn statements</div><div><b>{len(QA)}</b>questions and exchanges</div><div><b>{RC['no_recall']}</b>“don’t recall” answers</div></div>
<p><a class="cta" href="/">Watch the hearing with every statement graded ›</a></p>
<h2>Testimony recap: what happened</h2>
<p>{e(S.get('abstract', ''))}</p>
{f'<p><b>Background.</b> {e(S["setting"])}</p>' if S.get('setting') else ''}
<h2>Questions people ask</h2>
{''.join(f'<div class="card"><h3>{e(q)}</h3><p style="margin:0">{e(a)}</p></div>' for q, a in FAQ)}
<h2>The senators</h2>
<ul class="cols">{sen_html}</ul>
<h2>What the hearing covered</h2>
<ul class="cols">{topics_html}</ul>
<h2>Be the judge</h2>
<p>{NAME} has three parts. <b>Hearing</b> plays the video beside every sworn statement, with a timeline you can filter by senator, by how Huang answered, and by grade. <b>Analyze</b> compares the testimony with Huang’s earlier appearances. <b>Judge</b> puts ten claims about Huang, NVIDIA and China to the test against Huang’s own recorded words.</p>
<p><a class="cta" href="/">Open {NAME} ›</a></p>"""
ld = [WEBSITE, PERSON, EVENT,
      {"@type": "WebPage", "@id": f"{SITE}/senate-testimony.html", "url": f"{SITE}/senate-testimony.html", "name": H_TITLE, "description": H_DESC, "isPartOf": {"@id": f"{SITE}/#site"}, "inLanguage": "en", "dateModified": TODAY,
       "primaryImageOfPage": f"{SITE}/share.jpg", "about": [{"@id": f"{SITE}/#jensen-huang"}, {"@id": f"{SITE}/#hearing"}],
       "mentions": [{"@type": "Person", "name": n, "jobTitle": "United States Senator"} for n in names]},
      {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}]
page("senate-testimony.html", H_TITLE, H_DESC, body, ld, [(NAME, f"{SITE}/"), ("Senate testimony", f"{SITE}/senate-testimony.html")])

# ------------------------------------------------------------------ sitemap and robots
urls = [f"{SITE}/", f"{SITE}/senate-testimony.html"] + [f"{SITE}/senators/{slug(n)}.html" for n in ORDER]
(APP / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                 + "".join(f"  <url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>\n" for u in urls) + "</urlset>\n")
(APP / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")

# ------------------------------------------------------------------ the app page itself
idx = APP / "index.html"
h = idx.read_text()
HOME_DESC = trim(f"Jensen Huang under oath: Nvidia’s CEO questioned by {len(ORDER)} senators on chip smuggling, Megaspeed and China. Every sworn answer graded. You be the judge.", 165)
for pat in (r'(<meta name="description" content=")[^"]*(")', r'(<meta property="og:description" content=")[^"]*(")', r'(<meta name="twitter:description" content=")[^"]*(")'):
    h, n = re.subn(pat, lambda m: m.group(1) + e(HOME_DESC) + m.group(2), h, count=1)
    assert n == 1, pat
TITLE_TAIL = " | Jensen Huang Senate Testimony"
h = re.sub(r"<title>(.*?)</title>", lambda m: "<title>" + m.group(1).replace(TITLE_TAIL, "") + TITLE_TAIL + "</title>", h, count=1)
H1 = '<h1 class="sr-only" id="seo-h1">Jensen Huang’s Senate testimony under oath: every statement, question and answer, graded</h1>'
if 'id="seo-h1"' not in h:
    h, n = re.subn(r'(<div class="top-in">\n)', lambda m: m.group(1) + "    " + H1 + "\n", h, count=1)
    assert n == 1, "header not found"
home_ld = {"@context": "https://schema.org", "@graph": [
    {**WEBSITE, "description": HOME_DESC}, PERSON, EVENT,
    {"@type": "WebPage", "@id": f"{SITE}/#page", "url": f"{SITE}/", "name": re.search(r"<title>(.*?)</title>", h).group(1), "description": HOME_DESC, "isPartOf": {"@id": f"{SITE}/#site"}, "inLanguage": "en", "dateModified": TODAY,
     "primaryImageOfPage": f"{SITE}/share.jpg", "about": [{"@id": f"{SITE}/#jensen-huang"}, {"@id": f"{SITE}/#hearing"}],
     "mentions": [{"@type": "Person", "name": n, "jobTitle": "United States Senator", "url": f"{SITE}/senators/{slug('Sen. ' + n)}.html"} for n in names],
     "video": {"@type": "VideoObject", "name": V.get("title") or "Jensen Huang testifies before the Senate Banking Committee", "description": S.get("one_line", ""), "uploadDate": V["date"], "duration": f"PT{DUR // 3600}H{DUR % 3600 // 60}M{DUR % 60}S",
               "thumbnailUrl": f"https://i.ytimg.com/vi/{V['id']}/hqdefault.jpg", "embedUrl": f"https://www.youtube.com/embed/{V['id']}"}}]}
head = f"""<!--seo:head-->
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
<meta name="keywords" content="Jensen Huang testimony, Jensen Huang Senate testimony, Jensen Huang under oath, Nvidia CEO Senate hearing, Jensen Huang testimony recap, Senate Banking Committee, Nvidia chip smuggling, Nvidia chips diverted to China, Megaspeed, China export controls, Nvidia Singapore revenue, national security, {', '.join(names)}">
<link rel="sitemap" type="application/xml" href="/sitemap.xml">
<script type="application/ld+json">{json.dumps(home_ld, ensure_ascii=False)}</script>
<!--/seo:head-->"""
view = f"""<!--seo:view--><div class="seo-intro">
<h2>Jensen Huang under oath: the Senate testimony, statement by statement</h2>
<p>On {DATE_TXT} Nvidia CEO Jensen Huang gave sworn testimony to the Senate Banking Committee on Nvidia chip smuggling, AI chips diverted to China, export controls, Singapore revenue and Megaspeed. {NAME} breaks the {DUR_TXT} of testimony into {len(ST)} sworn statements and {len(QA)} exchanges with {len(ORDER)} senators. Every answer is timed on the video, graded, and checked against what Huang said in {N_EARLIER} earlier appearances.</p>
<p>{e(S.get('one_line', ''))}</p>
<p><b>What the hearing covered:</b> {e(' · '.join(TOPIC.get(k, k) for k, _ in TC.most_common(8)))}.</p>
<p>Guilty or not? No grade or ruling here is a finding of guilt or innocence. The record is laid out so you can be the judge. <a href="/senate-testimony.html">Read the hearing in summary</a>.</p>
<p><b>Senators:</b> {' · '.join(f'<a href="/senators/{slug(n)}.html">{e(n.replace("Sen. ", ""))}</a>' for n in ORDER)}</p>
<p class="empty">Loading the record…</p>
</div><!--/seo:view-->"""
foot = f"""<!--seo:foot--><footer class="site-foot" id="site-foot">
<p><a href="/senate-testimony.html">Jensen Huang’s Senate testimony in summary</a></p>
<p><b>Every question, by senator:</b> {' · '.join(f'<a href="/senators/{slug(n)}.html">{e(n.replace("Sen. ", ""))}</a>' for n in ORDER)}</p>
<p>{NAME} shows what was said under oath. It makes no finding of guilt or innocence.</p>
</footer><!--/seo:foot-->"""


def put(h, tag, block, anchor_pat, where):
    """Replace the block between the markers, or put it in for the first time next to an anchor."""
    pat = re.compile(rf"<!--seo:{tag}-->.*?<!--/seo:{tag}-->", re.S)
    if pat.search(h):
        return pat.sub(lambda m: block, h, count=1)
    m = re.search(anchor_pat, h, re.S)
    assert m, f"anchor for {tag} not found"
    return h[: m.start()] + block + "\n" + h[m.start():] if where == "before" else h[: m.end()] + block + h[m.end():]


h = put(h, "head", head, r"<link rel=\"icon\"", "before")
if "<!--seo:view-->" in h:
    h = put(h, "view", view, "", "")
else:
    h, n = re.subn(r'(<main id="view">)<div class="empty">Loading the record…</div>(</main>)', lambda m: m.group(1) + view + m.group(2), h, count=1)
    assert n == 1, "view placeholder not found"
h = put(h, "foot", foot, r'<script src="app\.js', "before")
idx.write_text(h)
print(f"wrote {len(ORDER)} senator pages, senate-testimony.html, sitemap.xml ({len(urls)} addresses), robots.txt; updated index.html")
print("home description:", HOME_DESC, f"({len(HOME_DESC)} chars)")
