# findmeajob v0.1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship findmeajob v0.1: an installable Python CLI + Claude Code skills that scan 9 job sources daily, rank and tailor with `claude -p`, build validated resumes, keep a tracker, plus a demo page for itsmiq.com.

**Architecture:** A Python package (`src/findmeajob`) with no AI inside: sources, filters, resume validator/renderer, tracker, scheduler. The AI step shells out to a configurable agent CLI (default `claude -p`) that follows Markdown rules shipped with the package. Claude Code skills (setup, apply) are installed into `~/.claude/skills`. User data lives in a folder outside the repo (default `~/findmeajob-data`). Generalizes `~/my-career/daily/{scan,tailor,daily}.py`, `PROMPT.md` and `~/my-career/tailored/build.py`; read them for working reference code.

**Tech Stack:** Python 3.9+ (stdlib `urllib`, `argparse`, `csv`, `concurrent.futures`), PyYAML, pypdf, pytest. Headless Chrome/Chromium for PDFs. Plain HTML/CSS/JS for the demo page.

**Spec:** `docs/superpowers/specs/2026-12-11-findmeajob-design.md` (v0.1 scope in section 12).

## Global Constraints

- Python 3.9 compatible (Miqueline's machine runs `/usr/bin/python3` 3.9): no `match`, no `X | Y` type unions at runtime.
- Runtime deps only: `PyYAML`, `pypdf`. Everything else stdlib.
- macOS and Linux only in v0.1. English only.
- Never use em dashes (U+2014) anywhere: code, comments, docs, prompts, UI, generated resumes.
- No personal data of Miqueline's in the repo. Examples use the fictional "Alex Rivera" only.
- User data dir: `$FINDMEAJOB_HOME` or `~/findmeajob-data`. The repo never contains user data.
- Copy style: plain, short, human. Banned in generated answers and resumes: passionate, leverage, spearheaded, results-driven, thrilled, synergy, visionary.
- Resume: single column, standard headings, real text, dates inline after the title, no letter-spaced headings, max 2 pages.
- Tracker columns, in order: `Company, Role, Job URL, Location, Salary, Resume used, Date applied, Status, Follow up on, Notes, Answers given`.
- Remote OK API terms: digest must credit and link Remote OK for jobs from it.
- License MIT.
- Anything outward-facing (creating the public GitHub repo, pushing itsmiq.com) happens only after Miqueline approves.

## Review Focus

1. A job source is down, slow or returns junk: the scan continues with the others and the digest notes which sources failed.
2. The agent CLI is missing or fails: the daily run still writes a digest of filtered jobs (unranked), leaves them unseen so tomorrow retries, and says why.
3. Tracker cells with commas, quotes, newlines and non-ASCII (e.g. "São Paulo", multi-line answers) survive every rewrite.
4. Any command run before `findmeajob setup`: a clear "run findmeajob setup first" message, exit code 2, no traceback.
5. Chrome/Chromium not installed: `findmeajob resume` fails with an install hint, exit code 2, no traceback.

(Tests for these are placed in Tasks 1, 4, 5, 6 and 3 respectively.)

---

## File Structure

```
pyproject.toml                      package metadata, entry point findmeajob = findmeajob.cli:main
LICENSE  README.md  install.sh
src/findmeajob/
  __init__.py                       __version__ = "0.1.0"
  paths.py                          data dir resolution
  profile.py                        load profile.yaml, facts.yaml, config.yaml
  cli.py                            argparse subcommands
  tracker.py                        tracker CSV read/write
  resume/validate.py                spec validation (pure)
  resume/render.py                  spec -> HTML and TXT (pure)
  resume/pdf.py                     HTML -> PDF via Chrome, page count via pypdf
  sources/base.py                   Job dict, get_json(), html_text()
  sources/ats.py                    ashby(), greenhouse(), lever()
  sources/boards.py                 himalayas(), workable(), weworkremotely(), remoteok(), remotive()
  filters.py                        title/location/seniority filters, dedupe
  scan.py                           run sources in parallel, filter, write new_jobs.json
  daily.py                          scan + agent step + tracker + seen + digest + notify
  schedule.py                       launchd plist / crontab line install and remove
  setup_cmd.py                      setup wizard, installs skills
  rules/daily-rank.md               agent prompt for the nightly run
  rules/voice-and-facts.md          shared voice + no-invention rules
  skills/findmeajob-setup/SKILL.md
  skills/findmeajob-apply/SKILL.md
examples/alex/{profile.yaml,facts.yaml,voice.md,config.yaml}
tests/...                           one test file per module, fixtures in tests/fixtures/
scripts/privacy_check.py
site/findmeajob/index.html          final demo page (from lite/demo-mockup), install.sh copy
```

### Data formats (all tasks use these)

`profile.yaml`
```yaml
name: Alex Rivera
contact: ["alex.rivera@example.com", "linkedin.com/in/alex-rivera-example", "Lisbon, Portugal (remote, UTC+0)"]
location_line: 2                 # index in contact that a resume spec may replace
target_roles: [growth, lifecycle, crm, marketing analytics]
seniority: [senior, lead, head, manager, director, principal]
bad_titles: [intern, junior, associate, sdr, bdr, recruiter, engineer]
location_ok: [portugal, europe, emea, eu, worldwide, anywhere, global, "^remote$"]
search_country: Portugal         # used by himalayas and workable
max_age_days: 45
companies: {ashby: [supabase, kit], greenhouse: [gitlab, wise], lever: [plaid]}
```

`facts.yaml`
```yaml
jobs:   {acme: {title: "Growth Marketing Manager", company: "Acme", dates: "2021 – Present"}}
facts:  {acme_newsletter: {job: acme, text: "Grew the newsletter from 0 to 40k subscribers in 18 months."}}
highlights: ["0 to 40k newsletter subscribers in 18 months"]
skills: ["SQL", "GA4", "Customer.io"]            # vocabulary; every skill term must be in here
education: "BA Communication, Universidade de Lisboa, 2014."
languages: "Portuguese (native), English (fluent)"
versions:
  growth: {headline: "...", summary: "...", highlights: [...], jobs: [[acme, [acme_newsletter]]], skills: [["Growth", "SQL, GA4"]]}
```

`config.yaml`: `{agent: ["claude", "-p"], agent_tools: ["Read", "Write", "Bash(findmeajob resume:*)"], time: "08:47", max_picks: 5, min_score: 6, max_jobs_to_agent: 200}`

Resume spec (JSON, written by the agent or a person): `{"name": "Ledgerly-Lifecycle", "base": "growth", "headline"?, "summary"?, "highlights"?, "jobs"?, "skills"?, "contact"?}`; missing fields fall back to `facts.versions[base]`.

Job (dict): `company, title, location, salary, posted (YYYY-MM-DD or ""), url, workplace, description, source`.

---

### Task 1: Package skeleton, data loading, example user

**Files:**
- Create: `pyproject.toml`, `src/findmeajob/__init__.py`, `paths.py`, `profile.py`, `cli.py`, `examples/alex/*`, `tests/test_profile.py`, `tests/test_cli.py`

**Interfaces:**
- Produces: `paths.data_dir() -> pathlib.Path`; `profile.load(data_dir) -> dict` with keys `profile, facts, config`; `profile.NotSetUp(Exception)`; `cli.main(argv: list[str] | None = None) -> int`; `cli` maps `NotSetUp` to message `Run "findmeajob setup" first.` and exit code 2.

- [ ] **Step 1: Write failing tests**
  - `test_data_dir_env_override`: with `FINDMEAJOB_HOME=/tmp/x`, `data_dir() == Path("/tmp/x")`; without it, `Path.home()/"findmeajob-data"`.
  - `test_load_example_alex`: `load(Path("examples/alex"))["facts"]["jobs"]` contains `acme`; config defaults filled (`max_picks == 5`) when `config.yaml` lacks them.
  - `test_cli_before_setup` (Review Focus 4): `main(["scan"])` with an empty temp `FINDMEAJOB_HOME` returns 2 and stderr contains `Run "findmeajob setup" first.` and no `Traceback`.
  - `test_version`: `main(["--version"])` prints `0.1.0`.
- [ ] **Step 2: Run `pytest tests/test_profile.py tests/test_cli.py -v`**: FAIL (module missing).
- [ ] **Step 3: Implement** the four interfaces. `cli.py` registers subcommands `setup, scan, daily, resume, track, schedule` (stubs that load data and return 0 until their tasks land). Write `examples/alex/` with 3 jobs, 10 to 12 facts (the numbers 40k, 18 months, 12%, €300k, 8% from the demo page), 2 versions (`growth`, `analytics`), voice.md with 3 approved example answers.
- [ ] **Step 4: Run tests**: PASS.
- [ ] **Step 5: Commit** `feat: package skeleton, data loading, Alex example`.

### Task 2: Resume validator

**Files:** Create `src/findmeajob/resume/__init__.py`, `resume/validate.py`, `tests/test_validate.py`

**Interfaces:**
- Consumes: `profile.load()` dict.
- Produces: `validate.merge(spec: dict, data: dict) -> dict` (spec over `facts.versions[spec["base"]]`, plus `contact` default from profile); `validate.check(resume: dict, data: dict) -> list[str]` (empty list means OK).

- [ ] **Step 1: Write failing tests**, one per rule, using Alex's data. Each asserts the error string fragment:
  - unknown job key → `unknown job`; unknown fact key → `unknown fact`; fact used under the wrong job → `belongs to job`
  - highlight not in `facts.highlights` → `highlight not approved`
  - skill term not in vocabulary (case-insensitive, comma split) → `skill not in vocabulary`
  - number in headline or summary not found in any fact text or highlight (compare digit runs, so `40k` matches `40`) → `number not in facts: 500`
  - banned word (Global Constraints list) anywhere → `banned word: passionate`
  - U+2014 anywhere → `em dash`
  - headline over 70 chars → `headline too long`
  - contact override differing from profile contact in any line other than `location_line` → `contact may only change the location line`
  - Alex's `growth` version unchanged → `[]`
- [ ] **Step 2: Run** `pytest tests/test_validate.py -v`: FAIL.
- [ ] **Step 3: Implement** `merge` and `check` (port of `my-career/daily/tailor.py:validate`, plus number, banned word and contact rules).
- [ ] **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `feat: resume validator`.

### Task 3: Resume renderer, PDF and `findmeajob resume`

**Files:** Create `resume/render.py`, `resume/pdf.py`, `tests/test_render.py`, `tests/test_pdf.py`; Modify `cli.py`

**Interfaces:**
- Consumes: `validate.merge`, `validate.check`.
- Produces: `render.to_html(resume, data) -> str`, `render.to_txt(resume, data) -> str`; `pdf.find_chrome() -> str | None` (macOS app paths, then `google-chrome`, `chromium`, `chromium-browser` on PATH); `pdf.build(name, resume, data, out_dir) -> Path` (writes .html, .txt, .pdf; raises `pdf.TooLong` if pages > 2, `pdf.NoChrome` if none found); CLI `findmeajob resume <spec.json> [--out DIR]` prints `OK <pdf> (N pages)` or `REJECTED:` + errors, exit 1 on rejection.

- [ ] **Step 1: Write failing tests**
  - `test_html_structure`: HTML contains `<h2>Summary</h2>`, `<h2>Experience</h2>`, the title line `Growth Marketing Manager, <span class='org'>Acme</span> <span class='date'>| 2021 – Present</span>` pattern, and no `letter-spacing` on h2.
  - `test_txt_reading_order`: in `to_txt`, each job title line comes before its date.
  - `test_pdf_golden` (skip if `find_chrome()` is None): Alex `growth` builds, ≤ 2 pages, `pypdf` extracted text starts with `Alex Rivera` and contains no U+2014.
  - `test_cli_rejects_lie`: spec with summary "Grew revenue 500%" → exit 1, stdout contains `number not in facts: 500`.
  - `test_no_chrome` (Review Focus 5): monkeypatch `find_chrome` to None → exit 2, message contains `Install Google Chrome or Chromium`, no traceback.
- [ ] **Step 2: Run** `pytest tests/test_render.py tests/test_pdf.py -v`: FAIL.
- [ ] **Step 3: Implement.** Port CSS and markup from `my-career/tailored/build.py` (English only, drop BANK_PT). Chrome flags: `--headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf=<path> <file uri>`. Use absolute paths (the relative-path URI bug already happened once).
- [ ] **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `feat: resume renderer, PDF build, resume command`.

### Task 4: Tracker

**Files:** Create `tracker.py`, `tests/test_tracker.py`; Modify `cli.py`

**Interfaces:**
- Produces: `tracker.COLUMNS` (Global Constraints order); `tracker.read(path) -> list[dict]`; `tracker.write(path, rows)`; `tracker.add(path, **fields) -> dict`; `tracker.update(path, match: dict, **fields) -> int` (rows changed; match is case-insensitive substring per given column); `tracker.urls(path) -> set[str]`. CLI: `findmeajob track` (table of non-rejected rows), `track applied <company> [--role X]` (Status Applied, today, follow up +7 days), `track rejected <company> [--role X]` (clears Follow up on).

- [ ] **Step 1: Write failing tests**
  - `test_round_trip_tricky_cells` (Review Focus 3): add a row with `Location="São Paulo, Brazil"`, `Answers given="WHY: line one,\n\"quoted\" line two"`; write, read, write again; values identical, file is UTF-8.
  - `test_applied_sets_dates`: after `track applied Acme`, Status `Applied`, `Date applied` today, `Follow up on` today + 7 days.
  - `test_missing_file_created_with_header`.
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement** with `csv.DictWriter`, `newline=""`, `encoding="utf-8"`. **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `feat: tracker`.

### Task 5: Job sources

**Files:** Create `sources/__init__.py`, `sources/base.py`, `sources/ats.py`, `sources/boards.py`, `tests/test_sources.py`, `tests/fixtures/{ashby,greenhouse,lever,himalayas,workable,wwr.rss,remoteok,remotive}.json`

**Interfaces:**
- Produces: `base.get_json(url, timeout=30) -> object | None`, `base.get_text(url) -> str | None`, `base.html_text(s) -> str`; adapters `ats.ashby(slug)`, `ats.greenhouse(slug)`, `ats.lever(slug)`, `boards.himalayas(query, country)`, `boards.workable(query, country)` (remote only), `boards.weworkremotely()`, `boards.remoteok()`, `boards.remotive()`, each `-> list[Job]` with `source` set (e.g. `"remoteok"`), never raising.
- `sources.ALL(profile) -> list[tuple[str, Callable[[], list[Job]]]]`: one entry per company slug and per query (queries = `profile.target_roles`).

- [ ] **Step 1: Write failing tests** with `get_json`/`get_text` monkeypatched to return fixtures (trim real responses to 1 to 2 jobs each; field mapping as in `my-career/daily/scan.py`):
  - one test per adapter asserting the mapped Job fields (title, location, url, posted, description non-empty).
  - `test_adapter_never_raises` (Review Focus 1): `get_json` returns None, malformed dict, or raises → adapter returns `[]`.
  - `test_remoteok_skips_notice_row`.
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement** (port from `my-career/daily/scan.py`; Himalayas uses `/jobs/api/search?q=&country=&page=`, Workable `jobs.workable.com/api/v1/jobs?query=&location=` with `pageToken`, up to 3 pages). **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `feat: job sources`.

### Task 6: Filters and `findmeajob scan`

**Files:** Create `filters.py`, `scan.py`, `tests/test_filters.py`, `tests/test_scan.py`; Modify `cli.py`

**Interfaces:**
- Consumes: `sources.ALL`, `tracker.urls`.
- Produces: `filters.keep(job, profile, today) -> bool`; `scan.run(data_dir, today) -> dict` returning `{"jobs": [Job], "scanned": int, "failed_sources": [str]}` and writing `runs/<today>/new_jobs.json`; `scan.mark_seen(data_dir, urls)`; seen store `data_dir/seen.json`.

- [ ] **Step 1: Write failing tests**
  - `test_keep_rules`: title needs a target role word AND a seniority word; bad titles drop; location must match a `location_ok` pattern; posted older than `max_age_days` drops; empty `posted` keeps.
  - `test_dedupe`: drops URLs in seen.json or tracker; keeps one per (company, title) lowercased.
  - `test_failed_source_reported` (Review Focus 1): one fake source raises inside its thread → `failed_sources == ["ashby:broken"]`, others still returned.
  - `test_cap`: more than `max_jobs_to_agent` matches → newest first, capped.
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement** (ThreadPoolExecutor(32); a source counts as failed if it raises or returns None-equivalent after all retries). **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `feat: filters and scan`.

### Task 7: Daily run with the agent

**Files:** Create `daily.py`, `rules/daily-rank.md`, `rules/voice-and-facts.md`, `tests/test_daily.py`, `tests/fake_agent.py`; Modify `cli.py`

**Interfaces:**
- Consumes: `scan.run`, `scan.mark_seen`, `tracker.add`, the `findmeajob resume` command.
- Produces: `daily.run(data_dir, today, agent: list[str] | None = None) -> dict` with keys `picks, digest_path, status` (`"ranked" | "unranked" | "no_jobs" | "agent_failed"`); writes `runs/<today>/{picks.json,digest.md}` and `latest.md`; notifies via `osascript` on macOS or `notify-send` on Linux if present (failures ignored).
- `rules/daily-rank.md`: generalized `my-career/daily/PROMPT.md` with placeholders `{RUN_DIR}`, `{DATA_DIR}`; it tells the agent to read profile, facts, voice, tracker, new_jobs.json, drop by real work location ("Work From Anywhere" in benefits is not a remote policy), score 1 to 10, keep top `max_picks` with score ≥ `min_score`, write specs and run `findmeajob resume <spec> --out {RUN_DIR}/resumes` (fix and rerun on REJECTED), then write picks.json (`company, role, url, location, salary, score, resume, why, gaps, work_location`) and digest.md; credit Remote OK for its jobs.

- [ ] **Step 1: Write failing tests** with `tests/fake_agent.py` (a script that writes a canned picks.json and digest.md into the run dir passed in the prompt):
  - `test_ranked_run`: picks added to tracker as `To apply` with Notes `Daily scan <date>, score N/10. <why>`; all new job URLs marked seen; latest.md equals digest.
  - `test_agent_missing` (Review Focus 2): agent command not found → status `unranked`, digest lists each job `company · title · url`, jobs NOT marked seen, digest says the agent was not found.
  - `test_agent_failed`: fake agent exits 1 without picks.json → status `agent_failed`, nothing marked seen.
  - `test_no_jobs`: digest `No new matching postings today.`, agent not called.
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement** (port of `my-career/daily/daily.py`; agent call `agent + [prompt, "--allowedTools", *config.agent_tools, "--permission-mode", "acceptEdits"]` with `cwd=data_dir`, timeout 3600). **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `feat: daily run`.

### Task 8: Scheduler

**Files:** Create `schedule.py`, `tests/test_schedule.py`; Modify `cli.py`

**Interfaces:**
- Produces: `schedule.plist_text(time: str, python: str, data_dir: Path) -> str`; `schedule.cron_line(time, python, data_dir) -> str`; `schedule.install(time) -> str` and `schedule.remove() -> str` (macOS: write `~/Library/LaunchAgents/com.findmeajob.daily.plist`, `launchctl load`; Linux: add/remove one crontab line tagged `# findmeajob`). CLI `findmeajob schedule [--time HH:MM] [--off]`.

- [ ] **Step 1: Write failing tests**: plist has `StartCalendarInterval` Hour 8 Minute 47 for `"08:47"`, `PATH` includes `/opt/homebrew/bin:/usr/local/bin`, env `FINDMEAJOB_HOME`; cron line is `47 8 * * * FINDMEAJOB_HOME=... <python> -m findmeajob daily # findmeajob`; invalid time `"25:00"` raises `ValueError`. (No real launchctl/crontab calls in tests.)
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement**. **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `feat: scheduler`.

### Task 9: Setup wizard and skills

**Files:** Create `setup_cmd.py`, `skills/findmeajob-setup/SKILL.md`, `skills/findmeajob-apply/SKILL.md`, `tests/test_setup.py`; Modify `cli.py`, `pyproject.toml` (package data for `rules/`, `skills/`)

**Interfaces:**
- Produces: `setup_cmd.run(answers: dict | None = None) -> Path` (non-interactive when `answers` given, for tests); creates data dir with `profile.yaml` (from answers), empty `facts.yaml` skeleton, `config.yaml`, `samples/`, `tracker.csv` header; copies the two skills to `~/.claude/skills/`; offers `findmeajob schedule`. Prints the next step: `Open Claude Code and say: set me up`.
- Setup skill: conversational steps from spec 5.7 (resume upload with image-only PDF warning, LinkedIn "More > Save to PDF", confirm every fact before it enters `facts.yaml`, voice samples → `voice.md` + 3 drafted answers the user rewrites, 2 to 4 base versions, then builds them with `findmeajob resume`).
- Apply skill: generalized `~/.claude/skills/apply/SKILL.md` (Miqueline's) using `$FINDMEAJOB_HOME` files and `findmeajob track` commands; contains none of her personal facts.

- [ ] **Step 1: Write failing tests** (temp HOME): files created; YAML loads via `profile.load`; skills copied; rerunning setup does not overwrite existing `facts.yaml` or `tracker.csv`; both SKILL.md files contain no U+2014 and no "Miqueline".
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement**. **Step 4: Run**: PASS.
- [ ] **Step 5: Commit** `feat: setup wizard and skills`.

### Task 10: Install script, README, privacy check

**Files:** Create `install.sh`, `README.md`, `LICENSE`, `scripts/privacy_check.py`, `tests/test_privacy.py`

**Interfaces:**
- `install.sh`: checks `python3` ≥ 3.9 and git; clones to `~/.findmeajob/app` (or pulls), creates venv `~/.findmeajob/venv`, `pip install` the app, symlinks `~/.local/bin/findmeajob`, warns if `~/.local/bin` not on PATH, runs `findmeajob setup`.
- `privacy_check.py`: exits 1 if any tracked file contains a blocklisted string from env `FINDMEAJOB_PRIVATE` (comma list, kept out of the repo), any email not ending in `example.com`, or U+2014.

- [ ] **Step 1: Write failing test** `test_repo_is_clean`: runs `privacy_check.py` on the repo with the owner's private words (city, email name, company names; built by string joining in the test so they never appear literally) → exit 0; on a temp file containing a non-example.com email → exit 1.
- [ ] **Step 2: Run**: FAIL. **Step 3: Implement**; README for non-developers: raccoon header, what it does, 3-step install, privacy promise, how to stop it, link to demo page, credit Remote OK, MIT. **Step 4: Run full suite** `pytest -q`: all PASS. `bash -n install.sh`: no output.
- [ ] **Step 5: End-to-end check** in a temp `FINDMEAJOB_HOME` with Alex copied in: `findmeajob scan` prints `scanned N jobs, M new matches`; `findmeajob resume` on a spec prints `OK`. Record output in the commit message.
- [ ] **Step 6: Commit** `docs: install script, README, privacy check`.

### Task 11: Demo page for itsmiq.com (preview only)

**Files:** Create `site/findmeajob/index.html` (from `lite/demo-mockup/index.html`), `site/findmeajob/install.sh` (copy of `install.sh`); then copy both into `~/dev/itsmiq/findmeajob/` and add a `/findmeajob` page entry in `~/dev/itsmiq/build-pages.js` following its existing page objects. Do NOT commit or push in `~/dev/itsmiq`.

- [ ] **Step 1:** Remove the MOCKUP badge; point GitHub links to `https://github.com/<owner>/findmeajob` with `<owner>` left as `REPLACE_OWNER` until Miqueline creates the repo; install command `curl -fsSL https://itsmiq.com/findmeajob/install.sh | sh`; add a "Remote OK" credit only if Remote OK jobs appear (they don't in the sample, so none).
- [ ] **Step 2:** Verify: `grep -c $(printf "\\342\\200\\224")` is 0; page renders at 375px width with no horizontal scroll (check in a browser preview); the lie box rejects `Grew revenue 500%` and approves `Lifted activation by 12% with an onboarding test.`
- [ ] **Step 3:** Serve `~/dev/itsmiq` on a free local port, give Miqueline the URL, wait for approval. Publishing (her `git push` deploys) and creating the public GitHub repo are hers to approve.
- [ ] **Step 4: Commit** (findmeajob repo only) `feat: demo page`.
