"""All job sources, built from the user's profile."""
from findmeajob.sources import ats, boards


def all_sources(profile: dict) -> list:
    """(name, zero-arg function) pairs, one per company board and per search query."""
    companies = profile.get("companies") or {}
    country = profile.get("search_country") or ""
    out = []
    for kind, fn in (("ashby", ats.ashby), ("greenhouse", ats.greenhouse), ("lever", ats.lever)):
        out += [(f"{kind}:{slug}", lambda fn=fn, slug=slug: fn(slug)) for slug in companies.get(kind) or []]
    for q in profile.get("target_roles") or []:
        if country:
            out.append((f"himalayas:{q}", lambda q=q: boards.himalayas(q, country)))
            out.append((f"workable:{q}", lambda q=q: boards.workable(q, country)))
    out += [("weworkremotely", boards.weworkremotely), ("remoteok", boards.remoteok), ("remotive", boards.remotive)]
    return out
