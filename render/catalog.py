"""Katalog Net&Tech Instagram šablona: veličine, polja i ograničenja dužine.

TemplateSpec = {
    "size": (1080, 1350) | (1080, 1920),
    "fields": {ime: {"max_chars": int, "required": bool, ...}},
    "photo": "required" | "optional" | "none",
}

Tekstualna polja su stringovi; `*reč*` je akcent u prelazu. `max_chars` broji
karaktere BEZ zvezdica akcenta (`*`): fill.js ih uklanja pri iscrtavanju, pa
validator mora da ih izuzme pri brojanju. Ograničenja su proverena i sa
najširim slovima (WMŠĐ) za uska polja. Obavezna polja koja nedostaju (ili su "")
vraćaju se u `missing`; prazan string "" sakriva neobavezan element. Polja tipa lista
imaju "kind": "list", "max_items" i ili "item_fields" (ime podpolja -> max_chars)
ili samo "max_chars" za stringove u listi:
  rows    (uporedi_s2):   [{"label": str, "a": str, "b": str}, ...]
  apps    (aplikacije):   [{"name": str, "icon": url (opciono)}, ...]  do 5 stavki
  options (story_anketa): [str, ...]  do 2 stavke, samo pomoć za ručni stiker ankete

Pored polja iz `fields`, svaki šablon sa površinom za sliku prima i opciona
`photo` (URL ili data URL; `photo2` za desnu sliku u uporedi_s1) i `illustration`
(laptop, phone, store, person, speedometer). Bez oba, okvir dobija klasu `no-photo`.
"""

FEED = (1080, 1350)
STORY = (1080, 1920)


def _t(max_chars, required=True):
    return {"max_chars": max_chars, "required": required}


def _list(max_items, max_chars=None, item_fields=None, required=True):
    spec = {"kind": "list", "max_items": max_items, "required": required}
    if item_fields:
        spec["item_fields"] = item_fields
        spec["max_chars"] = max(item_fields.values())
    else:
        spec["max_chars"] = max_chars
    return spec


TEMPLATES = {
    "udarna_s1": {"size": FEED, "photo": "required", "fields": {
        "pill": _t(20), "title": _t(64)}},
    "udarna_kraj": {"size": FEED, "photo": "required", "fields": {
        "title": _t(53), "cta": _t(24, False)}},
    "brojka": {"size": FEED, "photo": "none", "fields": {
        "pill": _t(20), "number": _t(5), "title": _t(88), "cta": _t(24, False)}},
    "uporedi_s1": {"size": FEED, "photo": "optional", "fields": {
        "pill": _t(20), "title": _t(40)}},
    "uporedi_s2": {"size": FEED, "photo": "none", "fields": {
        "pill": _t(20), "name_a": _t(14), "name_b": _t(14),
        "rows": _list(4, item_fields={"label": 18, "a": 12, "b": 12}), "cta": _t(24, False)}},
    "procurelo": {"size": FEED, "photo": "required", "fields": {
        "pill": _t(20, False), "title": _t(52), "sub": _t(30), "cta": _t(24, False)}},
    "domace": {"size": FEED, "photo": "required", "fields": {
        "pill": _t(20, False), "title": _t(35), "sub": _t(34), "cta": _t(24, False)}},
    "savet_naslov": {"size": FEED, "photo": "none", "fields": {
        "pill": _t(20, False), "title": _t(53), "save": _t(24, False)}},
    "savet_korak": {"size": FEED, "photo": "optional", "fields": {
        "pill": _t(20, False), "number": _t(3), "title": _t(41)}},
    "aplikacije": {"size": FEED, "photo": "none", "fields": {
        "pill": _t(20), "title": _t(27), "apps": _list(5, item_fields={"name": 14}), "cta": _t(24, False)}},
    "citat": {"size": FEED, "photo": "optional", "fields": {
        "quote": _t(74), "author": _t(18), "role": _t(26), "cta": _t(24, False)}},
    "marketing": {"size": FEED, "photo": "none", "fields": {
        "pill": _t(20), "title": _t(52), "sub": _t(20), "cta": _t(24, False)}},
    "najava_videa": {"size": FEED, "photo": "required", "fields": {
        "pill": _t(20, False), "title": _t(22), "sub": _t(44), "cta": _t(24, False)}},
    "story_vest": {"size": STORY, "photo": "required", "fields": {
        "pill": _t(20), "title": _t(42)}},
    "story_brojka": {"size": STORY, "photo": "none", "fields": {
        "pill": _t(20), "number": _t(3), "title": _t(54)}},
    "story_anketa": {"size": STORY, "photo": "optional", "fields": {
        "pill": _t(20, False), "question": _t(50), "options": _list(2, max_chars=14, required=False)}},
    "story_video": {"size": STORY, "photo": "required", "fields": {
        "pill": _t(20, False), "title": _t(22), "sub": _t(32)}},
}
