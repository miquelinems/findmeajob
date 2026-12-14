"""Job boards and aggregators with search or feeds."""
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import date

from findmeajob.sources import base


@base.safe
def himalayas(query, country):
    """Remote jobs open to `country` (or with no country limit)."""
    for page in (1, 2):
        d = base.get_json(f"https://himalayas.app/jobs/api/search?q={urllib.parse.quote(query)}"
                          f"&country={urllib.parse.quote(country)}&page={page}")
        jobs = d["jobs"]
        for j in jobs:
            countries = j.get("locationRestrictions") or []
            if not countries:
                location = "Remote: worldwide"
            elif country in countries and len(countries) > 1:
                location = f"Remote: {country} (+{len(countries) - 1} more)"
            else:
                location = "Remote: " + ", ".join(countries)
            yield base.job(company=j.get("companyName"), title=j["title"], location=location,
                           salary=f"{j['minSalary']}-{j['maxSalary']} {j.get('currency')} {j.get('salaryPeriod')}" if j.get("minSalary") else "",
                           posted=date.fromtimestamp(int(j["pubDate"])).isoformat() if j.get("pubDate") else "",
                           url=j.get("applicationLink") or j.get("guid"), workplace="remote",
                           description=f"[{j.get('employmentType') or ''}] " + base.html_text(j.get("description")), source="himalayas")
        if len(jobs) < 20:
            break


@base.safe
def workable(query, country):
    """Workable's job search, remote roles only. Many agencies post here."""
    token = ""
    for _ in range(3):
        d = base.get_json(f"https://jobs.workable.com/api/v1/jobs?query={urllib.parse.quote(query)}"
                          f"&location={urllib.parse.quote(country)}" + (f"&pageToken={token}" if token else ""))
        for j in d["jobs"]:
            if j.get("workplace") != "remote":
                continue
            yield base.job(company=(j.get("company") or {}).get("title"), title=j["title"],
                           location="Remote: " + ", ".join(l for l in j.get("locations") or [] if l != "TELECOMMUTE"),
                           posted=(j.get("created") or "")[:10], url=j.get("url"), workplace="remote",
                           description=base.html_text(j.get("description")) + " Requirements: " + base.html_text(j.get("requirementsSection")),
                           source="workable")
        token = d.get("nextPageToken")
        if not token:
            break


@base.safe
def weworkremotely():
    for cat in ("remote-sales-and-marketing-jobs", "remote-product-jobs", "remote-management-and-finance-jobs"):
        text = base.get_text(f"https://weworkremotely.com/categories/{cat}.rss")
        if not text:
            continue
        for it in ET.fromstring(text).iter("item"):
            company, _, title = (it.findtext("title") or "").partition(": ")
            yield base.job(company=company, title=title or company, location=it.findtext("region"), url=it.findtext("link"),
                           workplace="remote", description=base.html_text(it.findtext("description")), source="weworkremotely")


@base.safe
def remoteok():
    seen = set()
    for tag in ("marketing", "growth", "analytics"):
        for j in (base.get_json(f"https://remoteok.com/api?tag={tag}") or [])[1:]:  # first item is the API notice
            if not isinstance(j, dict) or j.get("id") in seen:
                continue
            seen.add(j.get("id"))
            yield base.job(company=j.get("company"), title=j.get("position"), location=j.get("location"),
                           salary=f"{j['salary_min']}-{j['salary_max']} USD" if j.get("salary_min") else "",
                           posted=(j.get("date") or "")[:10], url=j.get("url"), workplace="remote",
                           description=base.html_text(j.get("description")), source="remoteok")


@base.safe
def remotive():
    seen = set()
    for cat in ("marketing", "data", "product"):
        for j in base.get_json(f"https://remotive.com/api/remote-jobs?category={cat}")["jobs"]:
            if j.get("id") in seen:
                continue
            seen.add(j.get("id"))
            yield base.job(company=j.get("company_name"), title=j["title"], location=j.get("candidate_required_location"),
                           salary=j.get("salary"), posted=(j.get("publication_date") or "")[:10], url=j.get("url"),
                           workplace="remote", description=base.html_text(j.get("description")), source="remotive")
