"""The application tracker: one CSV the user can also open in Excel or Google Sheets."""
import csv
from datetime import date, timedelta
from pathlib import Path

COLUMNS = ["Company", "Role", "Job URL", "Location", "Salary", "Resume used", "Date applied",
           "Status", "Follow up on", "Notes", "Answers given"]


def read(path) -> list:
    path = Path(path)
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [{c: row.get(c) or "" for c in COLUMNS} for row in csv.DictReader(f)]


def write(path, rows) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def add(path, **fields) -> dict:
    row = {c: "" for c in COLUMNS}
    row.update(fields)
    write(path, read(path) + [row])
    return row


def update(path, match: dict, **fields) -> int:
    rows, changed = read(path), 0
    for row in rows:
        if all(v.lower() in row[k].lower() for k, v in match.items()):
            row.update(fields)
            changed += 1
    write(path, rows)
    return changed


def urls(path) -> set:
    return {r["Job URL"].strip() for r in read(path) if r["Job URL"].strip()}


def mark(path, status: str, company: str, role: str = "") -> int:
    """Shortcut for `findmeajob track applied|rejected`."""
    match = {"Company": company, **({"Role": role} if role else {})}
    today = date.today()
    if status == "applied":
        return update(path, match, Status="Applied", **{"Date applied": today.isoformat(),
                                                        "Follow up on": (today + timedelta(days=7)).isoformat()})
    return update(path, match, Status="Rejected", **{"Follow up on": ""})
