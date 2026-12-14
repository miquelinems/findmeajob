# findmeajob 🦝

**A raccoon that digs through job boards while you sleep.**

You wake up to the jobs worth your time. When you apply, it writes like you and tailors your resume without inventing a single thing.

Free, open source, and your files never leave your computer.

[See the demo](https://itsmiq.com/findmeajob) · [Install](#install-in-3-steps) · [How it works](#how-it-works)

---

## What it does

- **Fresh jobs every morning.** Checks 8 sources overnight (company job boards on Ashby, Greenhouse and Lever, plus Himalayas, Workable, We Work Remotely, Remote OK and Remotive). Keeps only the ones you can actually do from where you live. "Remote" in the title isn't enough: it reads the job description, so "3 days a week in our Berlin office" gets thrown out.
- **A short list, with reasons.** Your AI scores each job on your real odds and writes down why it dropped the rest.
- **A tailored resume for each pick.** Built only from your fact bank. Try to add "grew revenue 500%" when that's not in your facts and the raccoon refuses to print it.
- **Answers in your voice.** It learns how you write from your blog, posts and videos, then answers application questions short and plain, like you would.
- **A tracker.** Every job you queued, applied to or got rejected from, with the answers you gave (handy when the recruiter quotes them back to you).

## Install in 3 steps

For macOS and Linux, with [Claude Code](https://claude.com/claude-code). Windows and ChatGPT are coming next.

**1. Install.** Open your terminal and paste:

```sh
curl -fsSL https://itsmiq.com/findmeajob/install.sh | sh
```

It asks a few quick questions (where you live, where you can work from, which roles you want).

**2. Say "set me up".** Open Claude Code and type `set me up`. The raccoon asks for:
- your resume (PDF or Word)
- your LinkedIn profile as a PDF: on your LinkedIn profile click **More**, then **Save to PDF**
- a few things you wrote: blog posts, LinkedIn or Instagram captions, YouTube transcripts, past application answers

It builds your fact bank with you (you confirm every line), learns your voice, and makes your base resumes.

**3. Wake up to jobs.** Run:

```sh
findmeajob schedule
```

Every morning you get a notification and a short list in `~/findmeajob-data/latest.md`, each pick with a tailored resume. When you apply, paste the job or the form questions into Claude Code and it helps in your voice.

## Your career folder (why it matters)

Every time you open a new chat, an AI forgets who you are. So it guesses, and guessing is where made-up numbers and generic answers come from.

findmeajob fixes that with one folder the AI reads every single time, `~/findmeajob-data`:

```
findmeajob-data/
├─ profile.yaml    where you live, where you can work, roles you want, deal-breakers
├─ facts.yaml      every true thing about your work, one claim per line, with real numbers
├─ voice.md        how you write, plus answers you rewrote in your own words
├─ samples/        your blog posts, captions, transcripts (raw material for your voice)
├─ tracker.csv     every job, its status and the answers you gave
└─ runs/           each morning's picks, specs and tailored resumes
```

A real example of the difference. Ask a chatbot with no folder "why do you want to work at Ledgerly?" and you get "I'm passionate about fintech and excited to leverage my experience." Ask with the folder and it finds that you use Ledgerly to split rent, copies the short way you write, and only uses numbers from `facts.yaml`. Same AI, very different answer.

Keep the folder up to date (new wins go in `facts.yaml`, answers you liked go in `voice.md`) and every answer after that gets better. It also works on its own: any AI you paste these files into gets the same context.

## Everyday commands

| Command | What it does |
|---|---|
| `findmeajob daily` | Run the morning scan now |
| `findmeajob scan` | Just find new matching jobs (no AI) |
| `findmeajob track` | Show your tracker |
| `findmeajob track applied "Acme" --role growth` | Mark a job as applied (follow-up date set for 7 days later) |
| `findmeajob track rejected "Acme"` | Mark a rejection |
| `findmeajob resume spec.json --out resumes/` | Build a resume from a spec |
| `findmeajob schedule --time 07:30` | Change the morning time |
| `findmeajob schedule --off` | Stop the morning run |

## How it works

```
every morning
  sources (8)  ->  filters (title, level, where you can work, age)  ->  new_jobs.json
  your AI      ->  reads each description, scores, writes specs  ->  findmeajob resume (validator)  ->  PDFs
  findmeajob   ->  tracker.csv (To apply)  ->  latest.md  ->  notification
```

- **Your data** lives in `~/findmeajob-data` (or wherever `FINDMEAJOB_HOME` points): `profile.yaml`, `facts.yaml`, `voice.md`, `tracker.csv`, `runs/`. It's never inside this repo and never sent anywhere except to the AI you already use.
- **The no-lies rule** lives in code, not in a prompt. The validator rejects unknown facts, unapproved highlights, skills you never listed, numbers that aren't in your facts, buzzwords, em dashes, and anything over 2 pages.
- **No AI configured?** The scan still runs and gives you an unranked list.

Want to see it without your own data? `examples/alex` is a made-up person. Copy it somewhere and point findmeajob at the copy:

```sh
cp -r examples/alex /tmp/alex
FINDMEAJOB_HOME=/tmp/alex findmeajob scan
```

## Privacy

- No server, no account, no tracking.
- LinkedIn is never scraped. You export your own profile as a PDF, and you can paste in jobs from LinkedIn alerts.
- Job sources are public APIs and feeds. Jobs from Remote OK are credited to [Remote OK](https://remoteok.com) in your digest, as their API terms ask.

## Contributing

Issues and pull requests are welcome. Run the tests with:

```sh
python3 -m venv .venv && .venv/bin/pip install -e . pytest && .venv/bin/pytest
```

## Why this exists

I built it during my own job search, after finding out my resume was an image that applicant tracking systems couldn't read at all. More on that at [itsmiq.com](https://itsmiq.com).

MIT License. Made by [Miqueline Silveira](https://itsmiq.com).
