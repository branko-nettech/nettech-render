import http.client
import json
import urllib.error
import urllib.request
from io import BytesIO

import pytest
from PIL import Image

from conftest import load_fixture
import app as appmod


@pytest.fixture(scope="module")
def base():
    srv, thread = appmod.start_server("127.0.0.1", 0)
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def post(base, body, raw=False):
    data = body if raw else json.dumps(body).encode()
    req = urllib.request.Request(base + "/render", data=data, headers={"Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=60)
        return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def test_health(base):
    r = urllib.request.urlopen(base + "/health")
    assert json.loads(r.read()) == {"ok": True}


def test_api_headers(base):
    s, h, b = post(base, {"template": "brojka", "fields": load_fixture("brojka")})
    assert s == 200 and h["Content-Type"] == "image/png"
    assert h["X-Photo-Ok"] == "true" and h["X-Overflow"] == "" and h["X-Missing"] == ""
    assert Image.open(BytesIO(b)).size == (1080, 1350)


def test_api_jpeg_format(base):
    s, h, b = post(base, {"template": "brojka", "fields": load_fixture("brojka"), "format": "jpeg"})
    assert s == 200 and h["Content-Type"] == "image/jpeg"
    img = Image.open(BytesIO(b))
    assert img.format == "JPEG" and img.size == (1080, 1350)
    assert h["X-Overflow"] == "" and h["X-Photo-Ok"] == "true"


def test_api_png_format_explicit(base):
    s, h, b = post(base, {"template": "brojka", "fields": load_fixture("brojka"), "format": "png"})
    assert s == 200 and h["Content-Type"] == "image/png"
    assert Image.open(BytesIO(b)).format == "PNG"


def test_api_bad_format_422(base):
    for f in ("gif", 5):
        s, _, b = post(base, {"template": "brojka", "fields": load_fixture("brojka"), "format": f})
        assert s == 422 and any("format" in e for e in json.loads(b)["errors"])


def test_api_overflow_header(base):
    f = dict(load_fixture("brojka"), title="x" * 400)
    s, h, _ = post(base, {"template": "brojka", "fields": f})
    assert s == 200 and "title" in h["X-Overflow"].split(",")


def test_api_dead_photo(base):
    s, h, _ = post(base, {"template": "udarna_s1", "fields": load_fixture("udarna_s1"),
                          "photo_url": "http://127.0.0.1:1/x.jpg"})
    assert s == 200 and h["X-Photo-Ok"] == "false"


def test_api_unknown_template_422(base):
    s, _, b = post(base, {"template": "nema", "fields": {}})
    assert s == 422 and json.loads(b)["errors"]


def test_api_missing_required_422(base):
    s, _, b = post(base, {"template": "brojka", "fields": {"pill": "x"}})
    err = json.loads(b)["errors"]
    assert s == 422 and any("title" in e for e in err)


def test_api_bad_json_400(base):
    s, _, _ = post(base, b"{nije json", raw=True)
    assert s == 400


def test_api_fields_not_object_422(base):
    s, _, _ = post(base, {"template": "brojka", "fields": "x"})
    assert s == 422


def test_api_two_photo_urls(base):
    s, h, _ = post(base, {"template": "uporedi_s1", "fields": load_fixture("uporedi_s1"),
                          "photo_url": "http://127.0.0.1:1/a.jpg", "photo2_url": "http://127.0.0.1:1/b.jpg"})
    assert s == 200 and h["X-Photo-Ok"] == "false"


def _raw(base, headers):
    c = http.client.HTTPConnection(base.split("//")[1], timeout=20)
    c.putrequest("POST", "/render")
    for k, v in headers.items():
        c.putheader(k, v)
    c.endheaders()
    r = c.getresponse()
    return r.status


def test_body_too_large_413(base):
    assert _raw(base, {"Content-Length": str(26 * 1024 * 1024)}) == 413


def test_bad_content_length_400(base):
    assert _raw(base, {"Content-Length": "abc"}) == 400
    assert _raw(base, {"Content-Length": "-5"}) == 400


def test_unhashable_template_422(base):
    s, _, _ = post(base, {"template": ["x"], "fields": {}})
    assert s == 422


def test_render_exception_500(base, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("puklo")
    monkeypatch.setattr(appmod.renderer, "render", boom)
    s, _, b = post(base, {"template": "brojka", "fields": load_fixture("brojka")})
    assert s == 500 and "error" in json.loads(b)


def test_proveri_servis_script(base):
    import proveri_servis
    rows = proveri_servis.check_all(base, fmt="jpeg")
    assert len(rows) == 17
    assert all(r["status"] == 200 and r["content_type"] == "image/jpeg" for r in rows)
    assert all(r["photo_ok"] == "true" for r in rows)
    assert proveri_servis.check_health(base) is True
