"""`findmeajob setup`: creates the data folder, asks the plain questions, installs the skills.

Reading resumes, LinkedIn PDFs and voice samples happens later, inside the person's AI,
through the findmeajob-setup skill.
"""
import shutil
from pathlib import Path

import yaml

from findmeajob import paths, tracker

SKILLS = Path(__file__).parent / "skills"
STARTER_COMPANIES = {
    "ashby": ["supabase", "kit", "buffer", "ramp", "vercel", "linear", "posthog", "deel", "remote"],
    "greenhouse": ["gitlab", "wise", "duolingo", "canonical", "automattic", "doist", "toptal", "grafanalabs"],
    "lever": ["toptal"],
}
QUESTIONS = [
    ("name", "Your full name"),
    ("email", "Email for your resume"),
    ("linkedin", "LinkedIn URL (like linkedin.com/in/you)"),
    ("city", "City you live in"),
    ("country", "Country you live in"),
    ("work_from", "Where can you work from? Countries or regions, comma separated (like: Brazil, Latin America, worldwide)"),
    ("roles", "Roles you want, comma separated (like: growth, product marketing, marketing analytics)"),
    ("time", "What time should the raccoon bring you jobs each morning? (HH:MM, default 08:47)"),
]


def ask() -> dict:
    print("Hi! A few quick questions. You can change any answer later in your profile.yaml.\n")
    return {key: input(f"{label}: ").strip() for key, label in QUESTIONS}


def _split(text: str) -> list:
    return [t.strip().lower() for t in (text or "").split(",") if t.strip()]


def _write_once(path: Path, content: str) -> None:
    if not path.exists():
        path.write_text(content, encoding="utf-8")


def install_skills() -> None:
    for skill in SKILLS.iterdir():
        dest = Path.home() / ".claude" / "skills" / skill.name
        dest.mkdir(parents=True, exist_ok=True)
        shutil.copy(skill / "SKILL.md", dest / "SKILL.md")


def is_set_up() -> bool:
    return (paths.data_dir() / "profile.yaml").exists()


def run(answers=None) -> Path:
    a = answers if answers is not None else ask()
    data_dir = paths.data_dir()
    (data_dir / "samples").mkdir(parents=True, exist_ok=True)
    (data_dir / "runs").mkdir(exist_ok=True)

    location_ok = list(dict.fromkeys([a["country"].lower()] + _split(a["work_from"]) + ["anywhere", "worldwide", "global", "^remote$"]))
    prof = {
        "name": a["name"],
        "contact": [a["email"], a["linkedin"], f"{a['city']}, {a['country']} (remote)"],
        "location_line": 2,
        "lives_in": f"{a['city']}, {a['country']}",
        "target_roles": _split(a["roles"]),
        "seniority": ["senior", "lead", "head", "manager", "director", "principal", "staff"],
        "bad_titles": ["intern", "junior", "associate", "sdr", "bdr", "recruiter"],
        "location_ok": location_ok,
        "search_country": a["country"],
        "max_age_days": 45,
        "companies": STARTER_COMPANIES,
    }
    _write_once(data_dir / "profile.yaml", "# Your profile. Edit anything.\n" + yaml.safe_dump(prof, allow_unicode=True, sort_keys=False))
    _write_once(data_dir / "config.yaml", f"agent: [claude, -p]\ntime: \"{a.get('time') or '08:47'}\"\n")
    _write_once(data_dir / "facts.yaml", "# Filled in by the findmeajob-setup skill. Every resume line comes from here.\n"
                                         "jobs: {}\nfacts: {}\nhighlights: []\nskills: []\nversions: {}\n")
    _write_once(data_dir / "voice.md", "# Your voice\n\nFilled in by the findmeajob-setup skill from things you wrote.\n")
    if not (data_dir / "tracker.csv").exists():
        tracker.write(data_dir / "tracker.csv", [])

    install_skills()
    return data_dir
