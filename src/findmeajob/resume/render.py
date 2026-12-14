"""Turns a resume dict into ATS-safe HTML and plain text.

Single column, standard headings, real text, dates inline after the title,
no letter-spaced headings (both broke ATS parsing in testing).
"""
import html

CSS = """
@page { size: Letter; margin: 0.55in 0.6in; }
* { box-sizing: border-box; }
body { font-family: "Helvetica Neue", Helvetica, Arial, sans-serif; color: #1a1a1a; font-size: 10pt; line-height: 1.38; margin: 0; }
h1 { font-size: 22pt; margin: 0; }
.headline { color: #C2410C; font-size: 12pt; font-weight: 600; margin: 2px 0 6px; }
.contact { font-size: 9pt; color: #444; margin: 0; }
h2 { font-size: 9.5pt; text-transform: uppercase; color: #555; border-bottom: 1px solid #999; padding-bottom: 2px; margin: 14px 0 6px; }
p { margin: 0 0 4px; }
ul { margin: 2px 0 0; padding-left: 16px; }
li { margin: 0 0 3px; }
.job { margin: 0 0 9px; break-inside: avoid; }
.role { font-weight: 600; font-size: 10.5pt; }
.role .org { color: #C2410C; }
.role .date { font-weight: 400; color: #555; font-size: 9.5pt; white-space: nowrap; }
.skills p { margin: 0 0 3px; }
"""


def _e(s: str) -> str:
    return html.escape(s, quote=False)


def to_html(resume: dict, data: dict) -> str:
    facts, name = data["facts"], data["profile"]["name"]
    parts = [f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{_e(name)}, {_e(resume['headline'])}</title><style>{CSS}</style></head><body>",
             f"<h1>{_e(name)}</h1>",
             f"<p class='headline'>{_e(resume['headline'])}</p>",
             f"<p class='contact'>{' | '.join(_e(c) for c in resume['contact'])}</p>",
             "<h2>Summary</h2>", f"<p>{_e(resume['summary'])}</p>",
             "<h2>Key Results</h2><ul>" + "".join(f"<li>{_e(h)}</li>" for h in resume["highlights"]) + "</ul>",
             "<h2>Experience</h2>"]
    for job, keys in resume["jobs"]:
        j = facts["jobs"][job]
        parts.append(f"<div class='job'><div class='role'><span>{_e(j['title'])}, <span class='org'>{_e(j['company'])}</span></span> "
                     f"<span class='date'>| {_e(j['dates'])}</span></div><ul>"
                     + "".join(f"<li>{_e(facts['facts'][k]['text'])}</li>" for k in keys) + "</ul></div>")
    parts.append("<h2>Skills</h2><div class='skills'>" + "".join(f"<p><b>{_e(k)}:</b> {_e(v)}</p>" for k, v in resume["skills"]) + "</div>")
    if facts.get("education"):
        parts.append(f"<h2>Education</h2><p>{_e(facts['education'])}</p>")
    if facts.get("languages"):
        parts.append(f"<h2>Languages</h2><p>{_e(facts['languages'])}</p>")
    parts.append("</body></html>")
    return "".join(parts)


def to_txt(resume: dict, data: dict) -> str:
    facts = data["facts"]
    lines = [data["profile"]["name"], resume["headline"], " | ".join(resume["contact"]), "",
             "SUMMARY", resume["summary"], "", "KEY RESULTS"] + [f"- {h}" for h in resume["highlights"]] + ["", "EXPERIENCE"]
    for job, keys in resume["jobs"]:
        j = facts["jobs"][job]
        lines += ["", f"{j['title']}, {j['company']} ({j['dates']})"] + [f"- {facts['facts'][k]['text']}" for k in keys]
    lines += ["", "SKILLS"] + [f"{k}: {v}" for k, v in resume["skills"]]
    if facts.get("education"):
        lines += ["", "EDUCATION", facts["education"]]
    if facts.get("languages"):
        lines += ["", "LANGUAGES", facts["languages"]]
    return "\n".join(lines) + "\n"
