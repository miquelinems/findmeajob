from datetime import date

import pytest

from conftest import ALEX
from findmeajob import filters, profile

TODAY = date(2026, 12, 14)


@pytest.fixture
def prof():
    return profile.load(ALEX)["profile"]


def job(title="Senior Growth Manager", location="Remote: Portugal", posted="2026-12-10"):
    return {"title": title, "location": location, "posted": posted, "company": "Acme", "url": "https://x/1"}


def test_keeps_a_good_job(prof):
    assert filters.keep(job(), prof, TODAY)


@pytest.mark.parametrize("title", ["Growth Analyst", "Senior Software Engineer", "Junior Growth Manager", "Head of Sales"])
def test_title_rules(prof, title):
    assert not filters.keep(job(title=title), prof, TODAY)


@pytest.mark.parametrize("location,ok", [("Remote: Portugal", True), ("Remote", True), ("Anywhere in the World", True),
                                         ("New York, NY", False), ("Remote: United States", False), ("", False)])
def test_location_rules(prof, location, ok):
    assert filters.keep(job(location=location), prof, TODAY) is ok


def test_old_posting_dropped_but_undated_kept(prof):
    assert not filters.keep(job(posted="2026-09-01"), prof, TODAY)
    assert filters.keep(job(posted=""), prof, TODAY)
