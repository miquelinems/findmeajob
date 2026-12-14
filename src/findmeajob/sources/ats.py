"""Company job boards with public APIs: Ashby, Greenhouse, Lever."""
from findmeajob.sources import base


@base.safe
def ashby(slug):
    d = base.get_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
    for j in d["jobs"]:
        locs = [j.get("location") or ""] + [s.get("location", "") for s in j.get("secondaryLocations") or []]
        yield base.job(company=slug, title=j["title"], location=" / ".join(l for l in locs if l),
                       salary=(j.get("compensation") or {}).get("scrapeableCompensationSalarySummary"),
                       posted=(j.get("publishedAt") or "")[:10], url=j.get("jobUrl"), workplace=j.get("workplaceType"),
                       description=j.get("descriptionPlain") or base.html_text(j.get("descriptionHtml")), source=f"ashby:{slug}")


@base.safe
def greenhouse(slug):
    d = base.get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
    for j in d["jobs"]:
        yield base.job(company=slug, title=j["title"], location=(j.get("location") or {}).get("name"),
                       posted=(j.get("first_published") or j.get("updated_at") or "")[:10], url=j.get("absolute_url"),
                       description=base.html_text(j.get("content")), source=f"greenhouse:{slug}")


@base.safe
def lever(slug):
    for j in base.get_json(f"https://api.lever.co/v0/postings/{slug}?mode=json"):
        c, sr = j.get("categories") or {}, j.get("salaryRange") or {}
        locs = [c.get("location") or ""] + (c.get("allLocations") or [])
        yield base.job(company=slug, title=j["text"], location=" / ".join(dict.fromkeys(l for l in locs if l)),
                       salary=f"{sr.get('min')}-{sr.get('max')} {sr.get('currency')}" if sr else "",
                       url=j.get("hostedUrl"), workplace=j.get("workplaceType"),
                       description=j.get("descriptionPlain") or base.html_text(j.get("description")), source=f"lever:{slug}")
