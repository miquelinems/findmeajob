import json

import pytest
from pypdf import PdfReader

from conftest import ALEX
from findmeajob import cli, profile
from findmeajob.resume import pdf, validate

needs_chrome = pytest.mark.skipif(pdf.find_chrome() is None, reason="Chrome not installed")


@needs_chrome
def test_pdf_golden(tmp_path):
    data = profile.load(ALEX)
    out = pdf.build("Golden", validate.merge({"name": "Golden", "base": "growth"}, data), data, tmp_path)
    reader = PdfReader(str(out))
    assert len(reader.pages) <= 2
    text = " ".join(" ".join(p.extract_text() for p in reader.pages).split())
    assert text.startswith("Alex Rivera")
    assert "\u2014" not in text


def test_cli_rejects_lie(alex_home, tmp_path, capsys):
    spec = tmp_path / "lie.json"
    spec.write_text(json.dumps({"name": "Lie", "base": "growth", "summary": "Grew revenue 500% in a year."}))
    assert cli.main(["resume", str(spec), "--out", str(tmp_path)]) == 1
    assert "number not in facts: 500" in capsys.readouterr().out


def test_no_chrome(alex_home, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(pdf, "find_chrome", lambda: None)
    spec = tmp_path / "ok.json"
    spec.write_text(json.dumps({"name": "Ok", "base": "growth"}))
    assert cli.main(["resume", str(spec), "--out", str(tmp_path)]) == 2
    out = capsys.readouterr()
    assert "Install Google Chrome or Chromium" in out.err
    assert "Traceback" not in out.err + out.out
