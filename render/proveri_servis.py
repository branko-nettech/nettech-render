"""Provera pokrenutog servisa za iscrtavanje: /health i POST /render za svih 17 fixture-a.

Pokretanje (samo stdlib):
    python3 proveri_servis.py http://nt-render:8088
    python3 proveri_servis.py http://nt-render:8088 --photo https://.../prava-fotografija.jpg

Ispis: jedan red po šablonu sa HTTP statusom, X-Overflow, X-Photo-Ok i X-Missing.
Izlazni kod je 0 samo ako je /health u redu, svi odgovori 200 i svi X-Overflow i X-Missing prazni
(a uz --photo i X-Photo-Ok true za udarna_s1 sa tom fotografijom).
"""
import argparse
import json
import pathlib
import sys
import urllib.error
import urllib.request

FIXTURES = pathlib.Path(__file__).resolve().parent / "tests" / "fixtures"


def check_health(base):
    with urllib.request.urlopen(base.rstrip("/") + "/health", timeout=10) as r:
        return json.loads(r.read()) == {"ok": True}


def render(base, template, fields, photo_url=None, fmt="jpeg"):
    body = {"template": template, "fields": fields, "format": fmt}
    if photo_url:
        body["photo_url"] = photo_url
    req = urllib.request.Request(base.rstrip("/") + "/render", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req, timeout=120)
        status, h, data = r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        status, h, data = e.code, e.headers, e.read()
    return {"template": template, "status": status, "content_type": h.get("Content-Type", ""),
            "overflow": h.get("X-Overflow", ""), "photo_ok": h.get("X-Photo-Ok", ""),
            "missing": h.get("X-Missing", ""), "bytes": len(data)}


def check_all(base, fmt="jpeg"):
    rows = []
    for f in sorted(FIXTURES.glob("*.json")):
        rows.append(render(base, f.stem, json.loads(f.read_text(encoding="utf-8")), fmt=fmt))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("base", help="npr. http://nt-render:8088")
    ap.add_argument("--photo", help="URL prave fotografije za proveru X-Photo-Ok")
    a = ap.parse_args(argv)
    ok = check_health(a.base)
    print("health:", "u redu" if ok else "NIJE U REDU")
    rows = check_all(a.base)
    if a.photo:
        fields = json.loads((FIXTURES / "udarna_s1.json").read_text(encoding="utf-8"))
        r = render(a.base, "udarna_s1", fields, photo_url=a.photo)
        r["template"] = "udarna_s1 + fotografija"
        rows.append(r)
        ok = ok and r["photo_ok"] == "true"
    for r in rows:
        print(f'{r["template"]:<26} {r["status"]} {r["content_type"]:<11} overflow=[{r["overflow"]}] '
              f'photo_ok={r["photo_ok"]} missing=[{r["missing"]}] {r["bytes"]} B')
        ok = ok and r["status"] == 200 and not r["overflow"] and not r["missing"]
    print("REZULTAT:", "SVE U REDU" if ok else "IMA PROBLEMA")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
