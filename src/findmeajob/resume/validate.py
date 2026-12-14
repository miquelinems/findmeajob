"""Checks a resume against the user's fact bank. Anything not backed by facts is rejected."""
import json
import re

SKILL_LABELS = ["Growth", "Data", "Analytics", "Tools", "Marketing", "Experimentation", "Measurement", "Product",
                "Product marketing", "Paid media", "Leadership", "AI", "Languages", "Tech", "Design", "Sales"]
NUMBER_WORDS = ["two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
                "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty",
                "hundred", "thousand", "million", "billion", "dozen", "twofold", "threefold", "fourfold", "fivefold", "tenfold",
                "doubled", "tripled", "quadrupled"]
# A number plus its unit, so "40k subscribers" can't back up "$40M ARR".
NUMBER = re.compile(r"[$€£]?\d+(?:[.,]\d+)*(?:\s?(?:%|x\b|k\b|m\b|bn\b|b\b|million|billion|months?|years?|weeks?|days?))?", re.I)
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
    return {t.lower().replace(" ", "") for t in NUMBER.findall(text)}


def _digits(token: str) -> str:
    return re.sub(r"\D", "", token)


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

    labels = {l.lower() for l in facts.get("skill_labels") or SKILL_LABELS}
    vocab = {s.lower() for s in facts.get("skills", [])}
    for label, terms in resume["skills"]:
        if label.lower() not in labels:
            errors.append(f"skill label not approved: {label} (add it to skill_labels in facts.yaml)")
        errors += [f"skill not in vocabulary: {t.strip()}" for t in terms.split(",") if t.strip().lower() not in vocab]

    corpus = " ".join([f["text"] for f in facts["facts"].values()] + list(approved)
                      + [j.get("dates", "") for j in facts["jobs"].values()] + [str(facts.get("education", ""))])
    known = _numbers(corpus)
    known_digits = {_digits(t) for t in known}
    for field in ("headline", "summary"):
        for token in sorted(_numbers(resume[field]) - known):
            bare = token == _digits(token)  # a plain number may match any fact with the same digits
            if not (bare and token in known_digits):
                errors.append(f"number not in facts: {token}")
        words = re.findall(r"[a-z]+", resume[field].lower())
        corpus_words = set(re.findall(r"[a-z]+", corpus.lower()))
        errors += [f"write numbers as digits so they can be checked: {w}" for w in NUMBER_WORDS
                   if w in words and w not in corpus_words]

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
