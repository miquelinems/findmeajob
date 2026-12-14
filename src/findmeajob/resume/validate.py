"""Checks a resume against the user's fact bank. Anything not backed by facts is rejected."""
import json
import re

BANNED = ["passionate", "leverage", "spearheaded", "results-driven", "thrilled", "synergy", "visionary"]
FIELDS = ("headline", "summary", "highlights", "jobs", "skills", "contact")


def merge(spec: dict, data: dict) -> dict:
    """The base version with the spec's fields on top."""
    base = data["facts"]["versions"][spec["base"]]
    resume = {"contact": list(data["profile"]["contact"]), **base}
    resume.update({k: spec[k] for k in FIELDS if k in spec})
    resume["name"] = spec.get("name", spec["base"])
    return resume


def _numbers(text: str) -> set:
    return set(re.findall(r"\d+", text))


def check(resume: dict, data: dict) -> list:
    facts, prof = data["facts"], data["profile"]
    errors = []

    for job, keys in resume["jobs"]:
        if job not in facts["jobs"]:
            errors.append(f"unknown job: {job}")
        for key in keys:
            fact = facts["facts"].get(key)
            if fact is None:
                errors.append(f"unknown fact: {key}")
            elif fact["job"] != job:
                errors.append(f"fact {key} belongs to job {fact['job']}, not {job}")

    approved = set(facts.get("highlights", []))
    errors += [f"highlight not approved: {h}" for h in resume["highlights"] if h not in approved]

    vocab = {s.lower() for s in facts.get("skills", [])}
    for _, terms in resume["skills"]:
        errors += [f"skill not in vocabulary: {t.strip()}" for t in terms.split(",") if t.strip().lower() not in vocab]

    known = _numbers(" ".join([f["text"] for f in facts["facts"].values()] + list(approved)))
    for field in ("headline", "summary"):
        errors += [f"number not in facts: {n}" for n in sorted(_numbers(resume[field]) - known)]

    dump = json.dumps(resume, ensure_ascii=False).lower()
    errors += [f"banned word: {w}" for w in BANNED if w in dump]
    if "\u2014" in dump:
        errors.append("em dash found")
    if len(resume["headline"]) > 70:
        errors.append("headline too long (max 70 characters)")

    allowed = prof.get("location_line")
    original = list(prof["contact"])
    contact = resume["contact"]
    if len(contact) != len(original) or any(a != b for i, (a, b) in enumerate(zip(contact, original)) if i != allowed):
        errors.append("contact may only change the location line")
    return errors
