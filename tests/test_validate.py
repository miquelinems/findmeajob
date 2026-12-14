import pytest

from conftest import ALEX
from findmeajob import profile
from findmeajob.resume import validate


@pytest.fixture
def data():
    return profile.load(ALEX)


def errors(data, **spec):
    resume = validate.merge({"name": "t", "base": "growth", **spec}, data)
    return " | ".join(validate.check(resume, data))


def test_base_version_is_clean(data):
    assert errors(data) == ""


def test_unknown_job(data):
    assert "unknown job" in errors(data, jobs=[["nasa", ["acme_newsletter"]]])


def test_unknown_fact(data):
    assert "unknown fact" in errors(data, jobs=[["acme", ["acme_moon_landing"]]])


def test_fact_under_wrong_job(data):
    assert "belongs to job" in errors(data, jobs=[["pixel", ["acme_newsletter"]]])


def test_highlight_not_approved(data):
    assert "highlight not approved" in errors(data, highlights=["Grew revenue 10x"])


def test_skill_not_in_vocabulary(data):
    assert "skill not in vocabulary: Kubernetes" in errors(data, skills=[["Tech", "SQL, Kubernetes"]])


def test_skill_vocabulary_is_case_insensitive(data):
    assert errors(data, skills=[["Data", "sql, ga4"]]) == ""


def test_number_not_in_facts(data):
    assert "number not in facts: 500" in errors(data, summary="Grew revenue 500% in a year.")


def test_number_from_facts_is_fine(data):
    assert errors(data, summary="Took the newsletter to 40k and lifted activation 12%.") == ""


def test_banned_word(data):
    assert "banned word: passionate" in errors(data, summary="A passionate marketer.")


def test_em_dash(data):
    assert "em dash" in errors(data, headline="Growth \u2014 Lifecycle")


def test_headline_too_long(data):
    assert "headline too long" in errors(data, headline="x" * 71)


def test_contact_location_line_can_change(data):
    contact = list(data["profile"]["contact"])
    contact[2] = "Relocating to Berlin (June 2027)"
    assert errors(data, contact=contact) == ""


def test_contact_other_lines_cannot_change(data):
    contact = list(data["profile"]["contact"])
    contact[0] = "ceo@example.com"
    assert "contact may only change the location line" in errors(data, contact=contact)
