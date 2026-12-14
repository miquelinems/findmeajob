"""The application tracker: one CSV the user can also open in Excel or Google Sheets."""
import csv
import io
import platform
from datetime import date, timedelta
from pathlib import Path

COLUMNS = ["Company", "Role", "Job URL", "Location", "Salary", "Resume used", "Date applied",
           "Status", "Follow up on", "Notes", "Answers given"]
# Excel for Mac saves plain "CSV" as Mac Roman, Excel for Windows as cp1252.
FALLBACK = "mac_roman" if platform.system() == "Darwin" else "cp1252"


def _text(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode(FALLBACK)


def _columns(rows) -> list:
    extra = [k for r in rows for k in r if k not in COLUMNS]
    return COLUMNS + list(dict.fromkeys(extra))


def read(path) -> list:
    path = Path(path)
    if not path.exists():
        return []
    rows = list(csv.DictReader(io.StringIO(_text(path), newline="")))
    return [{c: row.get(c) or "" for c in _columns(rows)} for row in rows]


def write(path, rows) -> None:
    # utf-8-sig adds the byte-order mark Excel needs to show accents correctly.
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=_columns(rows), restval="")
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
    """`findmeajob track applied|rejected`. Exact company names win over partial ones, and
    marking as applied never revives a rejected row."""
    rows = read(path)
    name = company.casefold()
    exact = [r for r in rows if r["Company"].casefold() == name]
    hits = exact or [r for r in rows if name in r["Company"].casefold()]
    hits = [r for r in hits if role.casefold() in r["Role"].casefold() and r["Status"] != "Rejected"]
    today = date.today()
    for r in hits:
        if status == "applied":
            r.update({"Status": "Applied", "Date applied": today.isoformat(),
                      "Follow up on": (today + timedelta(days=7)).isoformat()})
        else:
            r.update({"Status": "Rejected", "Follow up on": ""})
    write(path, rows)
    return len(hits)
