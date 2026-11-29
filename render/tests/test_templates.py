import os
import pathlib
import re

import pytest

from catalog import TEMPLATES
from conftest import TEMPLATES_DIR, fill_template, load_fixture

IDS = ["udarna_s1", "udarna_kraj", "brojka", "uporedi_s1", "uporedi_s2", "procurelo", "domace",
       "savet_naslov", "savet_korak", "aplikacije", "citat", "marketing", "najava_videa",
       "story_vest", "story_brojka", "story_anketa", "story_video"]
FONT_DIR = TEMPLATES_DIR / "fonts"
# 1x1 PNG (crvena tačka) kao data URL, bez mreže
PNG = ("data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8Dwn4EIAAAAJgAB"
       "Zc7LxwAAAABJRU5ErkJggg==")
WORDS = ["Šaka", "Đurđa", "čaj", "ćup", "žbun", "Šljiva", "đak", "Čačak", "ŠŽĐ", "ščepa"]
# polja koja su uska ili jednoredna: proveravaju se i najširim slovima
NARROW = {"number", "pill", "name_a", "name_b", "cta", "options", "save", "label", "a", "b", "name"}
NO_FONTS_REASON = "brand fonts not installed — limits unverified"


def _cycle(words, n):
    out, i = "", 0
    while len(out) < n:
        out += (" " if out else "") + words[i % len(words)]
        i += 1
    out = out[:n].rstrip()
    return out or words[0][:n]


def _accent(text):
    """Ubacuje akcent *...* oko prve reči; max_chars ne broji zvezdice."""
    head, sep, tail = text.partition(" ")
    return f"*{head}*{sep}{tail}" if sep else f"*{text}*"


def worst_text(n, wide=False):
    base = _cycle(["WMŠĐ", "ŠWĐM", "ĐŠMW"], n) if wide else _cycle(WORDS, n)
    return _accent(base)


@pytest.fixture(scope="session")
def brand_fonts(page):
    page.goto((TEMPLATES_DIR / "udarna_s1.html").as_uri())
    ok = page.evaluate("""() => Promise.all([
        document.fonts.load('700 92px Asap', 'Š'), document.fonts.load('400 40px Ubuntu', 'Š')
      ]).then(r => r.every(a => a.length > 0 && a.every(f => f.status === 'loaded'))).catch(() => false)""")
    if not ok:
        if os.environ.get("REQUIRE_BRAND_FONTS") == "1":
            pytest.fail(NO_FONTS_REASON + " (REQUIRE_BRAND_FONTS=1)")
        pytest.skip(NO_FONTS_REASON)
    return True


def test_catalog_has_all_17_ids():
    assert list(TEMPLATES) == IDS


@pytest.mark.parametrize("tid", list(TEMPLATES))
def test_fixture_fills_without_overflow(page, tid):
    result = fill_template(page, tid, load_fixture(tid))
    assert result["overflow"] == []
    assert page.locator("#frame").bounding_box()["width"] == TEMPLATES[tid]["size"][0]
    assert page.locator("#frame").bounding_box()["height"] == TEMPLATES[tid]["size"][1]


def test_long_title_reports_overflow(page):
    data = load_fixture("udarna_s1") | {"title": "reč " * 40}
    assert "title" in fill_template(page, "udarna_s1", data)["overflow"]


def test_diacritics_use_brand_font(page, brand_fonts):
    fill_template(page, "udarna_s1", load_fixture("udarna_s1") | {"title": "ČĆŠŽĐ čćšžđ"})
    assert page.evaluate("document.fonts.check('700 92px Asap', 'ČĆŠŽĐčćšžđ')")


@pytest.mark.parametrize("tid", list(TEMPLATES))
def test_fixtures_cover_catalog_fields(tid):
    fx = load_fixture(tid)
    fields = TEMPLATES[tid]["fields"]
    for name, spec in fields.items():
        if spec["required"]:
            assert name in fx, f"{tid}: fixture nema obavezno polje {name}"
    assert set(fx) - set(fields) <= {"illustration", "photo", "photo2"}
    assert "photo" not in fx


def _with_field(data, field, spec, wide):
    if spec.get("kind") == "list":
        sub = spec.get("item_fields")
        if sub:
            data[field] = [{k: worst_text(v, wide and k in NARROW) for k, v in sub.items()}
                           for _ in range(spec["max_items"])]
        else:
            data[field] = [worst_text(spec["max_chars"], wide and field in NARROW)] * spec["max_items"]
    else:
        data[field] = worst_text(spec["max_chars"], wide and field in NARROW)


def _max_data(tid, wide):
    data = load_fixture(tid)
    for name, spec in TEMPLATES[tid]["fields"].items():
        _with_field(data, name, spec, wide)
    return data


FIELDS = [(t, f) for t in TEMPLATES for f in TEMPLATES[t]["fields"]]


def _is_narrow(spec, field):
    return field in NARROW or bool(spec.get("item_fields") and set(spec["item_fields"]) & NARROW)


FIELD_CASES = [(t, f, w) for t, f in FIELDS for w in ([False, True] if _is_narrow(TEMPLATES[t]["fields"][f], f) else [False])]
ALL_CASES = [(t, w) for t in TEMPLATES for w in (False, True)
             if not w or any(_is_narrow(s, f) for f, s in TEMPLATES[t]["fields"].items())]
IDS_F = [f"{t}-{f}-{'wide' if w else 'words'}" for t, f, w in FIELD_CASES]
IDS_A = [f"{t}-{'wide' if w else 'words'}" for t, w in ALL_CASES]


@pytest.mark.parametrize("tid,field,wide", FIELD_CASES, ids=IDS_F)
def test_max_chars_fits(page, brand_fonts, tid, field, wide):
    data = load_fixture(tid)
    _with_field(data, field, TEMPLATES[tid]["fields"][field], wide)
    assert fill_template(page, tid, data)["overflow"] == []


@pytest.mark.parametrize("tid,wide", ALL_CASES, ids=IDS_A)
def test_all_fields_at_max_fit(page, brand_fonts, tid, wide):
    assert fill_template(page, tid, _max_data(tid, wide))["overflow"] == []


@pytest.mark.parametrize("tid,wide", ALL_CASES, ids=IDS_A)
def test_all_fields_at_max_fallback_font_sanity(page, tid, wide):
    """FALLBACK-FONT SANITY: vežba logiku na bilo kojim fontovima; NE dokazuje limite za Asap/Ubuntu."""
    assert fill_template(page, tid, _max_data(tid, wide))["overflow"] == []


@pytest.mark.parametrize("tid", list(TEMPLATES))
def test_no_http_in_template(tid):
    src = (TEMPLATES_DIR / f"{tid}.html").read_text(encoding="utf-8")
    assert not re.search(r"https?://", src)
    for name in ("brand.css", "fill.js"):
        assert not re.search(r"https?://", (TEMPLATES_DIR / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("tid", list(TEMPLATES))
def test_logo_position(page, tid):
    fill_template(page, tid, load_fixture(tid))
    box = page.locator("img.logo").bounding_box()
    assert (box["x"], box["y"], box["width"]) == (60, 60, 110)


@pytest.mark.parametrize("tid", [t for t in TEMPLATES if TEMPLATES[t]["photo"] != "none"])
def test_no_photo_state(page, tid):
    fill_template(page, tid, {k: v for k, v in load_fixture(tid).items() if k != "illustration"})
    assert "no-photo" in page.get_attribute("#frame", "class")


@pytest.mark.parametrize("tid", [t for t in TEMPLATES if TEMPLATES[t]["photo"] != "none"])
def test_photo_overrides_illustration(page, tid):
    fill_template(page, tid, load_fixture(tid) | {"photo": PNG, "photo2": PNG})
    assert page.locator(".photo[data-photo] img").count() >= 1
    assert "no-photo" not in page.get_attribute("#frame", "class")


@pytest.mark.parametrize("ill", ["laptop", "phone", "store", "person", "speedometer"])
def test_illustrations_render(page, ill):
    fill_template(page, "udarna_s1", load_fixture("udarna_s1") | {"illustration": ill})
    assert page.locator(".photo[data-photo] svg").count() == 1


MOVE_TITLE = """([top, left]) => { const e = document.querySelector('[data-f=title]');
  Object.assign(e.style, {top: top + 'px', left: left + 'px', right: 'auto', width: '300px', fontSize: '40px'}); }"""


def test_logo_intersection_is_reported(page):
    """Naslov ostaje ceo u okviru, ali preklapa logo: mora da bude prijavljen."""
    data = load_fixture("udarna_s1")
    fill_template(page, "udarna_s1", data)
    page.evaluate(MOVE_TITLE, [70, 100])
    res = page.evaluate("d => window.fill(d)", data)
    t, f, logo = (page.locator("[data-f=title]").bounding_box(), page.locator("#frame").bounding_box(),
                  page.locator("img.logo").bounding_box())
    assert t["x"] >= f["x"] and t["y"] >= f["y"] and t["x"] + t["width"] <= f["x"] + f["width"]
    assert t["x"] < logo["x"] + logo["width"] and t["y"] < logo["y"] + logo["height"]  # preklapa logo
    assert res["overflow"] == ["title"]
    # isti element dalje od loga nije prijavljen
    page.evaluate(MOVE_TITLE, [200, 300])
    assert page.evaluate("d => window.fill(d)", data)["overflow"] == []


def test_missing_required_fields(page):
    res = fill_template(page, "udarna_s1", {"pill": "AI"})
    assert res["missing"] == ["title"]
    assert fill_template(page, "udarna_s1", load_fixture("udarna_s1"))["missing"] == []
    assert fill_template(page, "aplikacije", load_fixture("aplikacije") | {"apps": []})["missing"] == ["apps"]


def test_required_attrs_match_catalog():
    for tid, spec in TEMPLATES.items():
        html = (TEMPLATES_DIR / f"{tid}.html").read_text(encoding="utf-8")
        in_html = set(re.findall(r'data-f="([a-z_0-9]+)"[^>]*?\sdata-req', html))
        in_html |= set(re.findall(r'data-req[^>]*?data-f="([a-z_0-9]+)"', html))
        required = {f for f, s in spec["fields"].items() if s["required"]}
        assert in_html == required, tid
        assert {f for f in re.findall(r'data-f="([a-z_0-9]+)"', html)} == set(spec["fields"]), tid


def test_whitespace_only_is_missing(page):
    res = fill_template(page, "udarna_s1", load_fixture("udarna_s1") | {"title": "   \t"})
    assert res["missing"] == ["title"]


@pytest.mark.parametrize("blank", ["", "  "])
def test_empty_string_hides_element(page, blank):
    fill_template(page, "brojka", load_fixture("brojka"))
    original = page.evaluate("getComputedStyle(document.querySelector('[data-f=cta]')).display")
    assert original != "none"
    fill_template(page, "brojka", load_fixture("brojka") | {"cta": blank})
    assert page.evaluate("getComputedStyle(document.querySelector('[data-f=cta]')).display") == "none"
    fill_template(page, "brojka", load_fixture("brojka"))
    assert page.evaluate("getComputedStyle(document.querySelector('[data-f=cta]')).display") == original


def test_empty_string_hides_list(page):
    fill_template(page, "story_anketa", load_fixture("story_anketa") | {"options": ""})
    assert page.evaluate("getComputedStyle(document.querySelector('[data-f=options]')).display") == "none"
    assert "mesto za anketu" not in page.inner_text("#frame")
    fill_template(page, "uporedi_s2", load_fixture("uporedi_s2") | {"rows": ""})
    assert page.evaluate("getComputedStyle(document.querySelector('[data-f=rows]')).display") == "none"
    assert fill_template(page, "uporedi_s2", load_fixture("uporedi_s2") | {"rows": ""})["missing"] == ["rows"]


def test_failed_photo_falls_back_to_no_photo(page):
    res = fill_template(page, "udarna_s1", load_fixture("udarna_s1") | {"photo": "file:///nema/slike.png"})
    assert res["photo_failed"] is True
    assert "no-photo" in page.get_attribute("#frame", "class")
    assert page.locator(".photo[data-photo] img").count() == 0
    assert fill_template(page, "udarna_s1", load_fixture("udarna_s1") | {"photo": PNG})["photo_failed"] is False


@pytest.mark.parametrize("ill", ["toString", "__proto__", "constructor"])
def test_illustration_must_be_own_dev_key(page, ill):
    fill_template(page, "udarna_s1", load_fixture("udarna_s1") | {"illustration": ill})
    assert "no-photo" in page.get_attribute("#frame", "class")


def test_text_is_escaped_and_accent_works(page):
    fill_template(page, "udarna_s1", load_fixture("udarna_s1") | {"title": "<b>x</b> & *akcent*"})
    assert page.locator("[data-f=title] b").count() == 0
    assert page.locator("[data-f=title] .a").inner_text() == "akcent"
    assert "<b>x</b> & akcent" in page.inner_text("[data-f=title]")


def test_aplikacije_icon_shown(page):
    data = load_fixture("aplikacije")
    data["apps"] = [dict(a, icon=PNG) for a in data["apps"]]
    fill_template(page, "aplikacije", data)
    assert page.locator("[data-f=apps] .ico img").count() == 5


def test_refill_resets_state(page):
    fill_template(page, "udarna_s1", load_fixture("udarna_s1") | {"photo": PNG})
    page.evaluate("data => window.fill(data)", load_fixture("udarna_s1"))
    assert page.locator(".photo[data-photo] img").count() == 0


def test_button_text_centred(page):
    fill_template(page, "brojka", load_fixture("brojka"))
    assert page.evaluate("getComputedStyle(document.querySelector('.btn')).justifyContent") == "center"
    assert page.evaluate("getComputedStyle(document.querySelector('.btn')).alignItems") == "center"


def test_savet_naslov_save_pill_right_auto(page):
    fill_template(page, "savet_naslov", load_fixture("savet_naslov"))
    assert page.evaluate("document.querySelector('[data-f=save]').style.right") == "auto"
    assert page.evaluate("document.querySelector('[data-f=save]').getBoundingClientRect().left") == 60


def test_citat_positions(page):
    fill_template(page, "citat", load_fixture("citat"))
    assert page.evaluate("getComputedStyle(document.querySelector('[data-quotemark]')).top") == "330px"
    assert page.evaluate("getComputedStyle(document.querySelector('[data-f=quote]')).top") == "470px"
