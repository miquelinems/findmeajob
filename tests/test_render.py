import pytest

from conftest import ALEX
from findmeajob import profile
from findmeajob.resume import render, validate


@pytest.fixture
def resume_and_data():
    data = profile.load(ALEX)
    return validate.merge({"name": "t", "base": "growth"}, data), data


def test_html_structure(resume_and_data):
    resume, data = resume_and_data
    html = render.to_html(resume, data)
    assert "<h2>Summary</h2>" in html and "<h2>Experience</h2>" in html
    assert "Growth Marketing Manager, <span class='org'>Acme Budget</span></span> <span class='date'>| 2021 – Present</span>" in html
    assert "letter-spacing" not in html.split("h2 {")[1].split("}")[0]


def test_txt_reading_order(resume_and_data):
    resume, data = resume_and_data
    lines = render.to_txt(resume, data).splitlines()
    assert lines[0] == "Alex Rivera"
    assert "Growth Marketing Manager, Acme Budget (2021 – Present)" in lines
