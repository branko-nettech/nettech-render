import http.server
import threading
import time
from io import BytesIO

import pytest
from PIL import Image

from conftest import load_fixture
import renderer
from renderer import render


HITS = []


@pytest.fixture(scope="module")
def photo_server():
    buf = BytesIO()
    Image.new("RGB", (64, 48), (200, 30, 30)).save(buf, "JPEG")
    jpeg = buf.getvalue()

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            HITS.append(self.path)
            if self.path == "/slow.jpg":
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.end_headers()
                try:
                    for _ in range(100):
                        self.wfile.write(b"\xff")
                        self.wfile.flush()
                        time.sleep(0.2)
                except OSError:
                    pass
            elif self.path == "/ok.jpg":
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.end_headers()
                self.wfile.write(jpeg)
            elif self.path == "/text":
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<html>nije slika</html>")
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def test_render_returns_png_of_template_size():
    r = render("brojka", load_fixture("brojka"), None)
    assert Image.open(BytesIO(r.png)).size == (1080, 1350)
    assert r.photo_ok is True and r.missing == []


def test_jpeg_output_quality_and_size():
    r = render("story_vest", load_fixture("story_vest"), None, fmt="jpeg")
    img = Image.open(BytesIO(r.image))
    assert img.format == "JPEG" and img.size == (1080, 1920)
    assert r.mime == "image/jpeg"


def test_default_is_png():
    r = render("brojka", load_fixture("brojka"), None)
    assert r.mime == "image/png" and Image.open(BytesIO(r.image)).format == "PNG"


def test_unknown_format_raises():
    with pytest.raises(ValueError):
        render("brojka", load_fixture("brojka"), None, fmt="gif")


def test_story_size():
    r = render("story_vest", load_fixture("story_vest"), None)
    assert Image.open(BytesIO(r.png)).size == (1080, 1920)


def test_dead_photo_falls_back(photo_server):
    r = render("udarna_s1", load_fixture("udarna_s1"), photo_server + "/x.jpg")
    assert r.photo_ok is False and len(r.png) > 10_000


def test_good_photo_is_used(photo_server):
    base = render("udarna_s1", load_fixture("udarna_s1"), None)
    r = render("udarna_s1", load_fixture("udarna_s1"), photo_server + "/ok.jpg")
    assert r.photo_ok is True and r.png != base.png


def test_non_image_photo_rejected(photo_server):
    r = render("udarna_s1", load_fixture("udarna_s1"), photo_server + "/text")
    assert r.photo_ok is False


def test_non_http_scheme_rejected():
    r = render("udarna_s1", load_fixture("udarna_s1"), "file:///etc/passwd")
    assert r.photo_ok is False


def test_download_size_cap(photo_server, monkeypatch):
    monkeypatch.setattr(renderer, "MAX_PHOTO_BYTES", 10)
    r = render("udarna_s1", load_fixture("udarna_s1"), photo_server + "/ok.jpg")
    assert r.photo_ok is False


def test_overflow_reported():
    f = dict(load_fixture("brojka"), title="x" * 400)
    assert "title" in render("brojka", f, None).overflow


def test_missing_reported():
    f = load_fixture("brojka")
    f.pop("title")
    assert "title" in render("brojka", f, None).missing


def test_other_network_blocked(photo_server):
    # ikona sa spoljnim URL-om ne sme da izazove nijedan zahtev ka serveru
    HITS.clear()
    f = {"pill": "x", "title": "t", "apps": [{"name": "A", "icon": photo_server + "/ok.jpg"}]}
    r = render("aplikacije", f, None)
    assert len(r.png) > 10_000
    assert HITS == []


def test_slow_drip_hits_total_deadline(photo_server, monkeypatch):
    monkeypatch.setattr(renderer, "DOWNLOAD_DEADLINE", 1)
    t = time.monotonic()
    r = render("udarna_s1", load_fixture("udarna_s1"), photo_server + "/slow.jpg")
    assert r.photo_ok is False and time.monotonic() - t < 8


def test_pixel_limit(photo_server, monkeypatch):
    monkeypatch.setattr(renderer, "MAX_PHOTO_PIXELS", 10)
    assert render("udarna_s1", load_fixture("udarna_s1"), photo_server + "/ok.jpg").photo_ok is False


def test_two_photos_one_dead(photo_server):
    f = load_fixture("uporedi_s1")
    base = render("uporedi_s1", f, None)
    r = render("uporedi_s1", f, photo_server + "/ok.jpg", photo_server + "/nema.jpg")
    assert r.photo_ok is False and r.png != base.png
    both = render("uporedi_s1", f, photo_server + "/ok.jpg", photo_server + "/ok.jpg")
    assert both.photo_ok is True and both.png != r.png


def test_photo2_field_url(photo_server):
    f = dict(load_fixture("uporedi_s1"), photo=photo_server + "/ok.jpg", photo2=photo_server + "/ok.jpg")
    assert render("uporedi_s1", f, None).photo_ok is True
    f["photo2"] = "file:///etc/passwd"
    assert render("uporedi_s1", f, None).photo_ok is False


def test_unknown_template_raises():
    with pytest.raises(ValueError):
        render(["x"], {}, None)


def test_launch_failure_fails_fast(monkeypatch):
    monkeypatch.setattr(renderer, "CHROME_PATH", "/nema/chrome")
    monkeypatch.setattr(renderer, "_worker", None)
    t = time.monotonic()
    with pytest.raises(Exception):
        render("brojka", load_fixture("brojka"), None)
    assert time.monotonic() - t < 20
    monkeypatch.setattr(renderer, "CHROME_PATH", renderer.CHROME_PATH)  # worker se odbacuje pri izlasku


def test_hung_job_times_out_and_recovers(monkeypatch):
    render("brojka", load_fixture("brojka"), None)  # zagreje browser
    monkeypatch.setattr(renderer, "JOB_TIMEOUT", 2)
    monkeypatch.setattr(renderer, "FILL_JS", "d => new Promise(() => {})")
    t = time.monotonic()
    with pytest.raises(Exception):
        render("brojka", load_fixture("brojka"), None)
    assert time.monotonic() - t < 15
    monkeypatch.setattr(renderer, "FILL_JS", "d => window.fill(d)")
    assert len(render("brojka", load_fixture("brojka"), None).png) > 10_000
