import json
import pathlib
import sys

import pytest
from playwright.sync_api import sync_playwright

RENDER = pathlib.Path(__file__).resolve().parents[1]
TEMPLATES_DIR = RENDER / "templates"
FIXTURES_DIR = pathlib.Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(RENDER))

CHROME = "/usr/bin/google-chrome"


@pytest.fixture(scope="session")
def page():
    with sync_playwright() as p:
        kwargs = {"args": ["--no-sandbox"]}
        if pathlib.Path(CHROME).exists():
            kwargs["executable_path"] = CHROME
        browser = p.chromium.launch(**kwargs)
        pg = browser.new_page(viewport={"width": 1080, "height": 1920})
        # testovi su offline: svaki http(s) zahtev se odbija
        pg.route("**/*", lambda r: r.abort() if r.request.url.startswith("http") else r.continue_())
        yield pg
        browser.close()


def load_fixture(tid):
    return json.loads((FIXTURES_DIR / f"{tid}.json").read_text(encoding="utf-8"))


def fill_template(page, tid, data):
    """Otvara šablon, čeka fontove i poziva window.fill(data); vraća {'overflow': [...]}."""
    page.goto((TEMPLATES_DIR / f"{tid}.html").as_uri())
    page.evaluate("document.fonts.ready.then(() => true)")
    return page.evaluate("data => window.fill(data)", data)
