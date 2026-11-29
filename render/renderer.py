"""Iscrtavanje Net&Tech sablona u PNG pomocu jednog Chromiuma po procesu.

Playwright sync API je vezan za nit u kojoj je pokrenut, a HTTP server radi sa vise niti.
Zato jedna radna nit poseduje browser i jednu stranicu, a svi zahtevi idu kroz red:
iscrtavanje je serijsko (jedna stranica = jedan #frame u datom trenutku), bez deljenja stanja.
"""
import base64
import os
import pathlib
import queue
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from io import BytesIO

from PIL import Image
from playwright.sync_api import sync_playwright

from catalog import TEMPLATES

TEMPLATES_DIR = pathlib.Path(__file__).resolve().parent / "templates"
_default_chrome = "/usr/bin/google-chrome" if pathlib.Path("/usr/bin/google-chrome").exists() else ""
CHROME_PATH = os.environ.get("CHROME_PATH", _default_chrome)  # prazno = Playwright ugradjeni Chromium
MAX_PHOTO_BYTES = 15 * 1024 * 1024
PHOTO_TIMEOUT = 10


FORMATS = {"png": "image/png", "jpeg": "image/jpeg"}
JPEG_QUALITY = 92


@dataclass
class RenderResult:
    png: bytes  # bajtovi slike u traženom formatu (ime polja zadržano zbog kompatibilnosti)
    overflow: list = field(default_factory=list)
    photo_ok: bool = True
    missing: list = field(default_factory=list)
    mime: str = "image/png"

    @property
    def image(self):
        return self.png


DOWNLOAD_DEADLINE = 20  # ukupno vreme preuzimanja (s), povrh timeouta po soketu
MAX_PHOTO_PIXELS = 40_000_000
JOB_TIMEOUT = 60  # tvrdi limit jednog iscrtavanja (s)
FILL_JS = "d => window.fill(d)"  # test hook: moze da se zameni skriptom koja nikad ne zavrsi


def download_photo(url):
    """Vraca data URL ili None ako preuzimanje/validacija ne uspe."""
    try:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return None
        deadline = time.monotonic() + DOWNLOAD_DEADLINE
        req = urllib.request.Request(url, headers={"User-Agent": "nettech-render/1.0"})
        with urllib.request.urlopen(req, timeout=PHOTO_TIMEOUT) as r:
            ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            chunks, total = [], 0
            while True:
                if time.monotonic() > deadline:
                    return None
                c = r.read1(65536)
                if not c:
                    break
                total += len(c)
                if total > MAX_PHOTO_BYTES:
                    return None
                chunks.append(c)
        data = b"".join(chunks)
        if not data:
            return None
        try:
            img = Image.open(BytesIO(data))
            if img.size[0] * img.size[1] > MAX_PHOTO_PIXELS:
                return None
            img.verify()
            fmt = Image.MIME.get(img.format, ctype)
        except Exception:
            return None
        if not fmt.startswith("image/"):
            return None
        return f"data:{fmt};base64,{base64.b64encode(data).decode()}"
    except Exception:
        return None


def _route(route):
    # dozvoljeni su samo file:// unutar templates/ (sablon, fontovi, logo) i data: URL-ovi
    u = route.request.url
    if u.startswith("data:"):
        return route.continue_()
    if u.startswith("file://"):
        try:
            p = pathlib.Path(urllib.parse.unquote(urllib.parse.urlparse(u).path)).resolve()
            if p.is_relative_to(TEMPLATES_DIR.resolve()):
                return route.continue_()
        except Exception:
            pass
    route.abort()


class _Worker(threading.Thread):
    """Radna nit poseduje browser; greske i prekoracenja vremena obnavljaju stranicu/browser."""

    def __init__(self):
        super().__init__(daemon=True)
        self.q = queue.Queue()
        self.start()

    def _launch(self, p):
        kw = {"args": ["--no-sandbox"]}
        if CHROME_PATH:
            kw["executable_path"] = CHROME_PATH
        browser = p.chromium.launch(**kw)
        ctx = browser.new_context(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        ctx.route("**/*", _route)
        return browser, ctx

    def run(self):
        browser = ctx = page = None
        with sync_playwright() as p:
            while True:
                fn, box, ev = self.q.get()
                try:
                    if browser is None or not browser.is_connected():
                        browser, ctx = self._launch(p)
                        page = None
                    if page is None or page.is_closed():
                        page = ctx.new_page()
                        page.set_default_timeout(JOB_TIMEOUT * 1000)
                    box["v"] = fn(page)
                except BaseException as e:  # noqa: BLE001
                    box["e"] = e
                    # oporavak: odbaci stranicu; browser samo ako vise nije povezan
                    try:
                        page and page.close()
                    except Exception:
                        pass
                    page = None
                    try:
                        if browser is not None and not browser.is_connected():
                            browser = ctx = None
                    except Exception:
                        browser = ctx = None
                ev.set()

    def call(self, fn):
        box, ev = {}, threading.Event()
        self.q.put((fn, box, ev))
        if not ev.wait(JOB_TIMEOUT + 30):
            _drop_worker(self)
            raise TimeoutError("iscrtavanje nije zavrseno u predvidjenom roku")
        if "e" in box:
            raise box["e"]
        return box["v"]


_worker = None
_worker_lock = threading.Lock()


def _get_worker():
    global _worker
    with _worker_lock:
        if _worker is None:
            _worker = _Worker()
        return _worker


def _drop_worker(w):
    global _worker
    with _worker_lock:
        if _worker is w:
            _worker = None


def _is_url(v):
    return isinstance(v, str) and urllib.parse.urlparse(v).scheme in ("http", "https")


def render(template_id, fields, photo_url=None, photo2_url=None, fmt="png", photo_fit=None, photo2_fit=None):
    if not isinstance(template_id, str) or template_id not in TEMPLATES:
        raise ValueError(f"nepoznat sablon: {template_id!r}")
    if fmt not in FORMATS:
        raise ValueError(f"nepoznat format: {fmt!r}")
    fields = fields if isinstance(fields, dict) else {}
    data = {k: v for k, v in fields.items() if not k.startswith("photo")}
    # contain: ceo uređaj u okviru, bez sečenja (podrazumevano); cover: scena koja popunjava okvir
    for key, fit in (("photo_fit", photo_fit), ("photo2_fit", photo2_fit)):
        if fit in ("contain", "cover"):
            data[key] = fit
    photo_ok = True
    urls = {}
    for k, v in fields.items():
        if not k.startswith("photo") or v in (None, ""):
            continue
        if isinstance(v, str) and v.startswith("data:image/"):
            data[k] = v
        else:
            urls[k] = v  # http(s) se preuzima; sve ostalo se odbacuje uz photo_ok=false
    if photo_url:
        urls["photo"] = photo_url
    if photo2_url:
        urls["photo2"] = photo2_url
    for k, u in urls.items():
        durl = download_photo(u) if _is_url(u) else None
        if durl:
            data[k] = durl
        else:
            data.pop(k, None)
            photo_ok = False

    def job(page):
        page.goto((TEMPLATES_DIR / f"{template_id}.html").as_uri())
        res = page.evaluate(
            "([f, d, ms]) => Promise.race([(0, eval(f))(d), new Promise((_, rej) =>"
            " setTimeout(() => rej(new Error('fill timeout')), ms))])",
            [FILL_JS, data, JOB_TIMEOUT * 1000])
        if fmt == "jpeg":
            png = page.locator("#frame").screenshot(type="jpeg", quality=JPEG_QUALITY)
        else:
            png = page.locator("#frame").screenshot(type="png")
        return png, res

    png, res = _get_worker().call(job)
    if res.get("photo_failed"):
        photo_ok = False
    return RenderResult(png=png, overflow=list(res.get("overflow", [])),
                        photo_ok=photo_ok, missing=list(res.get("missing", [])), mime=FORMATS[fmt])


def validate(template_id, fields):
    """Lista gresaka (prazna = u redu): nepoznat sablon, polja nisu objekat, nedostajuca obavezna polja."""
    if not isinstance(template_id, str) or template_id not in TEMPLATES:
        return [f"nepoznat sablon: {template_id!r}"]
    if not isinstance(fields, dict):
        return ["'fields' mora biti objekat"]
    errs = []
    for name, spec in TEMPLATES[template_id]["fields"].items():
        if spec.get("required"):
            v = fields.get(name)
            if v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, list) and not v):
                errs.append(f"nedostaje obavezno polje: {name}")
    return errs
