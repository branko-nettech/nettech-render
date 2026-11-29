# render

Šabloni Net&Tech Instagram vizuala (`templates/`), katalog polja (`catalog.py`) i testovi.

Fontovi (Asap, Ubuntu) nisu u gitu. Na mašini sa internetom, a naročito na serveru:

    bash render/fetch_fonts.sh
    REQUIRE_BRAND_FONTS=1 pytest render/tests

Bez fontova testovi `max_chars`, "svi na maksimumu" i dijakritika se preskaču sa
porukom "brand fonts not installed — limits unverified"; `REQUIRE_BRAND_FONTS=1`
ih pretvara u greške. Test `..._fallback_font_sanity` uvek radi, ali ne dokazuje
limite za brend fontove.

Pregled svih 17 šablona: `python3 render/preview.py` (PNG u `out/`).

API: `POST /render` sa `{"template", "fields", "photo_url"?, "photo2_url"?, "format"?}`. `format` je
`"png"` (podrazumevano) ili `"jpeg"` (kvalitet 92, `Content-Type: image/jpeg`, za Instagram).
Zaglavlja odgovora: `X-Overflow`, `X-Photo-Ok`, `X-Missing`. Greške: 400, 413, 422, 500 kao JSON.

Provera pokrenutog servisa (svih 17 fixture-a, opciono prava fotografija):
`python3 render/proveri_servis.py http://nt-render:8088 [--photo URL]`. Postavljanje na server: `docs/setup-server.md`.
