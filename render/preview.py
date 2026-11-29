"""Iscrtava svih 17 fixture-a u out/<id>.png (1080x1350 ili 1080x1920).

Pokretanje iz korena repozitorijuma: python3 render/preview.py [id ...]
"""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "render"))
from catalog import TEMPLATES  # noqa: E402

TEMPLATES_DIR = ROOT / "render" / "templates"
FIXTURES_DIR = ROOT / "render" / "tests" / "fixtures"
OUT = ROOT / "out"
CHROME = "/usr/bin/google-chrome"


def main(ids):
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        kw = {"args": ["--no-sandbox"]}
        if pathlib.Path(CHROME).exists():
            kw["executable_path"] = CHROME
        browser = p.chromium.launch(**kw)
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        page.route("**/*", lambda r: r.abort() if r.request.url.startswith("http") else r.continue_())
        for tid in ids:
            data = json.loads((FIXTURES_DIR / f"{tid}.json").read_text(encoding="utf-8"))
            page.goto((TEMPLATES_DIR / f"{tid}.html").as_uri())
            res = page.evaluate("d => window.fill(d)", data)
            page.locator("#frame").screenshot(path=str(OUT / f"{tid}.png"))
            print(tid, "overflow:", res["overflow"])
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1:] or list(TEMPLATES))
