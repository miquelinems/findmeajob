# findmeajob 🦝 Design

Date: 2026-12-11. Author: Miqueline Silveira (with Claude).

## 1. Intent and why

findmeajob is a free, open-source job search assistant. A raccoon digs through job boards every night and brings back the jobs worth your time. When you apply, it writes your answers in your own voice and tailors your resume without inventing anything.

It generalizes a private setup Miqueline built for her own search, which already works. Its heart is one folder (here called `~/my-career`) holding everything the AI needs to know about her: facts, voice samples, resumes, the tracker and the answers she approved. Because the AI reads that folder every time, it never starts from zero and never has to guess. On top of it: a daily scan of 9 sources, Claude ranking and filtering by real work location, a resume builder that refuses invented claims, a tracker, and an `apply` skill that drafts answers in her voice.

Why it exists, two goals with equal weight:
1. **Portfolio.** Proof that Miqueline builds and ships marketing engineering work (APIs, scraping, LLM pipelines, validation, automation). It must be demo-ready soon, because she is job hunting now.
2. **Users.** A tool job seekers actually use, mainly people who only use ChatGPT or Claude in the browser, plus a fuller version for people comfortable with a terminal.

## 2. Goals, non-goals, anti-goals

Goals:
- G1. Fresh, relevant job posts every day, filtered by where the person can really work from (country, remote vs hybrid read from the description, not the title).
- G2. Application answers in the person's own voice, learned from their writing (blog, YouTube transcripts, Instagram/LinkedIn posts, past answers).
- G3. A tailored, ATS-safe resume per job, built only from the person's real facts.
- G4. A tracker of applications, including the answers they gave.
- G5. Works with the AI the person already uses.

Non-goals (v1):
- Auto-applying or submitting forms for the user.
- Scraping LinkedIn or any site whose terms forbid it. LinkedIn is used only via the user's own "Save to PDF" profile export and LinkedIn's own job alerts.
- Hosting a backend, accounts, or storing anyone's data on Miqueline's side.
- Cover letters (may come later; the same engine could do it).
- Mobile app.

Anti-goals (would make it a failure even if it works):
- It invents experience, numbers, tools, titles or languages. The no-invention rule is the product's core promise.
- Answers sound like generic AI ("passionate", "leverage", "spearheaded", long polished paragraphs).
- Any of Miqueline's personal data (tracker, answers, resumes, fact bank, emails) ends up in the public repo.
- Users need to pay for anything beyond what they already have.

## 3. Constraints

- No server. itsmiq.com is a static site on S3 + CloudFront, built by `build-pages.js` and deployed by `git push`. Lite must run fully in the visitor's browser.
- Most target users have a ChatGPT Plus or Claude Pro subscription, not an API key. Web pages cannot call those subscriptions. Lite therefore needs no API key.
- Privacy: user files stay on the user's machine (Full) or in their browser and their own AI account (Lite). Brazil's LGPD and the EU's GDPR are the reason we never hold data.
- Cross-platform for Full: macOS, Windows, Linux.
- Copy style everywhere (code comments, docs, prompts, UI): plain, short, human. Never use em dashes.
- License: MIT.

## 4. Approaches considered

| | Approach | Trade-off | Decision |
|---|---|---|---|
| A | Everything runs on the user's side: static web app + user's own AI + optional local or GitHub Actions scan | Free for everyone, private; users do some copy and paste (Lite) or a 10-minute setup (Full) | **Chosen** |
| B | Hosted service on itsmiq.com with accounts and daily emails | Smoothest UX, but Miqueline pays servers and AI usage per user and holds personal data (LGPD/GDPR) | Rejected for v1; possible later if people love it |
| C | Claude Code plugin only | Fastest, but locks users into one AI and the terminal | Folded into Full as one of several AI connectors |

Within A, two products sharing one core (Miqueline's request): **Lite** (browser, quick fix) and **Full** (GitHub package, the whole thing). **Full ships first**: about 80% exists already and it is the stronger portfolio piece. Lite reuses Full's prompts, rules and resume template.

## 5. Architecture

```
findmeajob/
├─ core/                 shared, no AI inside
│  ├─ rules/             voice rules, no-invention rules, apply workflow (Markdown, used by every connector)
│  ├─ schema/            JSON Schemas: profile, fact bank, voice profile, job, resume spec, tracker row
│  ├─ resume/            HTML template + validator + renderer (Python) and a JS port for Lite
│  └─ sources/           job source adapters
├─ full/                 the Python package and CLI `findmeajob`
│  ├─ cli               setup, scan, rank, resume, apply, track, schedule
│  ├─ connectors/        skills (Agent Skills SKILL.md), MCP server, LLM API client
│  └─ scheduler/         launchd / Task Scheduler / cron installers + GitHub Actions template
├─ lite/                 static web app (HTML/JS), deployed into itsmiq.com/findmeajob
├─ examples/             a fictional person ("Alex Rivera") with full profile, facts, voice, resumes
└─ docs/
```

### 5.1 The user's data (Full: a folder on their machine, default `~/findmeajob-data/`; never inside the repo)

- `profile.yaml`: name, contact lines, citizenship(s), current location, planned moves (e.g. "Toronto, June 2027"), languages with honest levels, target roles, seniority floor, countries/time zones they can work from, salary floor, deal-breakers (onsite, travel %, etc.).
- `facts.yaml`: the fact bank. Jobs (title, company, dates) and fact entries with stable keys, one claim each, in the user's words. Optional translations per language (Miqueline already needs English and Portuguese). Also: summaries and highlights the user approved, and a skill vocabulary (only these terms may appear in Skills).
- `voice.md`: voice profile generated from samples, plus 3 to 5 verbatim example answers the user approved. Rules like "1 to 3 sentences", banned words, signature phrases ("tu", "curti muito" for Miqueline).
- `samples/`: raw voice sources the user dropped in (text files, exported posts, transcripts).
- `tracker.csv`: same columns as Miqueline's: Company, Role, Job URL, Location, Salary, Resume used, Date applied, Status, Follow up on, Notes, Answers given.
- `seen.json`, `runs/YYYY-MM-DD/` (new_jobs.json, picks.json, digest.md, specs/, resumes/), `latest.md`.

### 5.2 Job sources (from `my-career/daily/scan.py`, generalized)

Adapters, each returning the same Job shape (company, title, location, salary, posted, url, workplace, description):
- ATS public APIs per company: Ashby, Greenhouse, Lever. Company lists are configurable; ship a starter list grouped by industry (fintech, crypto, SaaS, LATAM, etc.) so users pick groups instead of slugs.
- Aggregators with search: Himalayas (country filter), Workable job search (location + remote), We Work Remotely RSS, Remote OK (API terms: credit and link back to Remote OK in the digest), Remotive.
- Filters before any AI: title keywords from the profile's target roles, seniority words, bad-title list, location regex built from the profile, posting age, seen/tracked dedupe, one posting per company+title.
- LinkedIn: no scraping. Docs explain LinkedIn job alerts, and `findmeajob add <url or pasted text>` brings a job in manually.

### 5.3 Ranking and tailoring (AI step)

Input: today's new jobs (with descriptions), profile, facts, tracker. Output: `picks.json` (top N, default 5, score ≥ 6/10, each with `work_location` quote proving eligibility, why, gaps), `digest.md` (picks + one line per dropped job with the reason), and one resume spec per pick. The prompt is `core/rules/daily-rank.md`, generalized from `my-career/daily/PROMPT.md`. Hard rule kept: "Work From Anywhere" in a benefits list is not a remote policy; read the work-location section.

### 5.4 Resume builder and validator (the core promise)

Generalized from `my-career/tailored/build.py` and `daily/tailor.py`:
- A spec picks a base version, fact keys per job, headline, summary, highlights, skills, language, optional contact override.
- The validator rejects: unknown fact keys, highlights not in the approved list, skill terms outside the vocabulary, contact changes other than location/relocation lines, em dashes, headline over 70 chars, more than 2 pages.
- Free text (headline, summary) can't be fully machine-checked. Mitigation: the summary prompt only gets facts as input, and the validator flags any number in the summary that does not appear in the fact bank. (New check, cheap and catches the most damaging inventions.)
- Output: PDF (headless Chrome/Chromium in Full; the browser's print-to-PDF in Lite), plus .txt and .html. Single column, standard headings, real text, dates inline after the title, no letter-spaced headings (both broke ATS parsing in testing).
- Languages: English and Portuguese templates in v1 (headings and labels translated; facts come from the fact bank's translations).

### 5.5 AI connectors (Full)

The rules and prompts are plain Markdown in `core/rules/`, so every connector uses the same text.
- **Agent Skills** (`SKILL.md` folders): `findmeajob-setup`, `findmeajob-apply`, `findmeajob-resume`, `findmeajob-voice`. Work in Claude Code and other agents that read the Agent Skills format. Generalized from Miqueline's `~/.claude/skills/apply/SKILL.md`.
- **MCP server** (`findmeajob mcp`, stdio): tools `get_profile`, `get_voice`, `get_facts`, `todays_jobs`, `get_job`, `build_resume` (runs the validator), `log_application`, `update_status`. For ChatGPT (developer mode), Claude Desktop, Cursor, VS Code. The AI writes; the server enforces.
- **API mode** for the unattended daily ranking: any OpenAI-compatible endpoint (OpenAI, Anthropic via its OpenAI-compatible endpoint, OpenRouter, local Ollama), or the `claude -p` CLI if installed (what Miqueline uses today). Configured in `config.yaml`. Without any AI configured, the daily scan still runs and the digest lists filtered jobs unranked.

### 5.6 Daily schedule (Full)

`findmeajob schedule` installs a local daily job at a user-chosen time: launchd (macOS, runs on wake if asleep), Task Scheduler (Windows), cron/systemd timer (Linux). Notification: OS notification + opens `latest.md`. Alternative for people whose computer is often off: a GitHub Actions workflow template in their private copy of the repo, with results committed to the private repo and optionally emailed (SMTP secret). Failed AI step leaves jobs unseen so the next run retries (existing behavior).

### 5.7 Onboarding (`findmeajob setup`, or the setup skill inside their AI)

A conversation, one step at a time:
1. Basics and constraints: where they live, citizenships, planned moves, languages (honest levels), target roles, seniority, deal-breakers, salary floor.
2. Resume: upload PDF or DOCX. If the PDF is image-only (Miqueline's original was), say so, explain it is invisible to ATS, and fall back to OCR or screenshots.
3. LinkedIn: instructions to use "More > Save to PDF" on their profile (or screenshots), then upload.
4. The AI drafts the fact bank from 2 and 3, shows it back, and the user confirms or edits each fact. Nothing enters the bank without confirmation.
5. Voice: links or files (blog posts, YouTube transcripts, Instagram/LinkedIn post text, past application answers). The AI writes `voice.md` and drafts 3 sample answers; the user rewrites them; their versions become the approved examples.
6. Job preferences: industries/company groups, sources, time of day.
7. Generates base resume versions (2 to 4) and shows them.

### 5.8 Apply flow

User pastes a job link, description or form questions into their AI. The skill/MCP flow: read job, quote work location and flag hybrid/onsite/country limits first; check the tracker for the same company; pick or build a resume; draft answers 1 to 3 sentences in their voice using only facts; knockout questions they don't meet get an honest answer plus a workaround, never a false Yes; when the user says "submitted", log status, date, follow-up (+7 days), resume and their final answers verbatim. Their edits always win.

## 6. Lite (itsmiq.com/findmeajob)

A static page added to Miqueline's site (fits `build-pages.js`; ships as plain HTML/CSS/JS, no framework required). Everything stays in the visitor's browser (files read locally; optional localStorage for the draft profile).

Steps:
1. **Your voice**: paste links/text; the page assembles a prompt to run in their ChatGPT/Claude, which returns `voice.md`. Paste it back.
2. **Your facts**: upload resume and LinkedIn PDF to their chat with the provided prompt; it returns the fact bank (YAML/JSON in the shared schema). Paste it back; the page shows each fact for confirmation.
3. **Your kit**: download a zip: instructions file (rules + apply workflow), `voice.md`, `facts.yaml`, `profile.yaml`. Step-by-step for adding it to a ChatGPT Project or Claude Project.
4. **Resume builder**: pick a base, paste the resume spec their chat produced for a job (or choose facts by hand). The JS validator (port of 5.4) checks it; the browser prints the PDF.
5. **Finding jobs**: no daily scan in Lite. Guidance for LinkedIn alerts, plus a prompt for their AI to search the web on demand. Clear path to upgrade to Full; a Lite kit imports into Full unchanged.

## 7. Portfolio and launch

- README with the raccoon, a 60-second demo GIF/Loom, a "why this exists" story (her job search, the image-only resume she discovered was invisible to ATS), install in 3 commands, and an architecture diagram.
- The fictional example user powers screenshots, tests and the demo so no real data is shown.
- Launch post on itsmiq.com (fits her existing post "Getting a job in the AI resume era") and LinkedIn.
- Miqueline's own setup migrates onto findmeajob (her data folder outside the repo) so she dogfoods it daily.

## 8. Testing

- Unit tests for the validator (each rejection rule, including the new number check), source adapters against recorded API responses, location filter, dedupe, tracker writes (multi-line quoted cells survive).
- A golden test: the example user's spec renders a 2-page PDF whose text extracts cleanly in reading order (pdftotext), with no em dashes.
- A privacy check in CI that fails if real-looking personal data or known private strings appear in the repo.

## 9. Decided calls (made by Claude; Miqueline can override)

- Name findmeajob, raccoon mascot (chosen by Miqueline).
- Option A, two products, Full first (chosen by Miqueline).
- Python for Full (the existing code is Python; strong ecosystem for MCP and PDF work). Plain JS for Lite.
- Data folder outside the repo by default.
- YAML for user-edited files (friendlier than JSON for non-developers), JSON for machine output.
- English and Portuguese in v1.
- MIT license.

## 10. Left to the builder

- Package layout details, CLI library, test framework, MCP SDK choice.
- Exact starter company lists per industry group.
- How the JS validator shares rules with Python (shared JSON config vs a port).
- Lite visual design (should match itsmiq.com's existing look).
- Whether to support DOCX output (nice to have).

## 11. Reviewer pass: calls settled (Claude's calls, overridable)

- **ChatGPT users go to Lite, not Full's MCP.** ChatGPT connects only to remote MCP servers over HTTPS, which would need a server or tunnel and breaks "no server". Full's MCP server is stdio for Claude Desktop, Cursor and VS Code. Full also supports subscription CLIs the way it uses `claude -p`: `codex exec` (ChatGPT plan) is added, so a ChatGPT Plus user who installs Full still gets a ranked digest.
- **`findmeajob setup` scaffolds, the AI does the reading.** The CLI creates the data folder, asks the plain questions (location, roles, deal-breakers), and copies files in. Reading PDFs, OCR of image-only resumes, fetching voice links, drafting facts and `voice.md` happen in the setup skill/MCP flow inside the user's AI. No OCR or vision dependency in the CLI. Without any AI configured, setup still produces a valid, partly filled profile.
- **Nightly tailoring only with agent CLIs.** With `claude -p` or `codex exec`, the nightly run ranks and tailors resumes (write spec, validate, retry), as today. With a plain API endpoint it only ranks; resumes are built during the apply flow. In both cases picks are added to the tracker as "To apply" (current behavior, also used for dedupe).
- **GitHub Actions uses a separate private data repo.** A public fork can't be private, so the scheduled option is a template repo ("findmeajob-data-template") the user creates as private; its workflow installs findmeajob from PyPI and runs the scan against the data files in that private repo. findmeajob is published to PyPI.
- **Migrating Miqueline's own setup happens after v0.1.** Her current `my-career` scan, resumes and tracker keep running untouched. Schemas are designed with the fictional example user, but must be able to represent her real data (two languages, base versions, contact override), verified by a converter written after v0.1.

## 12. Open questions for Miqueline

1. **Date and scope of the first demo (answered 2026-12-12): v0.1 by 2026-12-13.**
   - In v0.1: `findmeajob setup` + setup skill (Claude Code), daily scan (all 9 sources) with `claude -p` ranking and nightly tailoring, resume builder + validator (incl. number check), apply skill, tracker, macOS (launchd) and Linux (cron) scheduling, English only, fictional example user "Alex Rivera", README with raccoon, MIT license, privacy check, tests.
   - Also in v0.1 (added 2026-12-12): a **demo page at itsmiq.com/findmeajob** for a taste, static, no AI calls, example data pre-generated: (1) Alex's daily digest with picks and drop reasons, (2) "try to sneak in a lie" box running the JS validator live, (3) same question, generic AI answer vs Alex's voice, (4) "run it yourself in 3 steps" linking to GitHub. Must match itsmiq.com's look and fit `build-pages.js`. Preview locally; Miqueline approves before any push (push = deploy).
   - Easiest local path: one-line install for macOS/Linux, then "open Claude Code and say: set me up"; the setup skill asks for everything conversationally. README for non-developers with screenshots.
   - Next releases, in order: Windows scheduler, MCP server, `codex exec` and API mode, Portuguese, GitHub Actions data template + PyPI, Lite on itsmiq.com, migrate Miqueline's setup.
