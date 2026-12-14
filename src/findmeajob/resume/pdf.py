"""HTML to PDF with headless Chrome or Chromium."""
import shutil
import subprocess
from pathlib import Path

from pypdf import PdfReader

from findmeajob.resume import render

MAC_APPS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium"]
MAX_PAGES = 2


class NoChrome(Exception):
    pass


class TooLong(Exception):
    pass


class ChromeFailed(Exception):
    pass


def find_chrome():
    for app in MAC_APPS:
        if Path(app).exists():
            return app
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def build(name: str, resume: dict, data: dict, out_dir) -> Path:
    chrome = find_chrome()
    if chrome is None:
        raise NoChrome()
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    base = out_dir / f"{data['profile']['name'].replace(' ', '-')}-Resume-{name}"
    html_path = base.with_suffix(".html")
    html_path.write_text(render.to_html(resume, data), encoding="utf-8")
    base.with_suffix(".txt").write_text(render.to_txt(resume, data), encoding="utf-8")
    pdf_path = base.with_suffix(".pdf")
    try:
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={pdf_path}", html_path.as_uri()], check=True, capture_output=True, timeout=120)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as e:
        raise ChromeFailed(type(e).__name__) from e
    pages = len(PdfReader(str(pdf_path)).pages)
    if pages > MAX_PAGES:
        pdf_path.unlink()  # don't leave a too-long resume where someone might send it
        raise TooLong(pages)
    return pdf_path


def page_count(path) -> int:
    return len(PdfReader(str(path)).pages)
