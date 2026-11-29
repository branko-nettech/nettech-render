import json

import export_limits


def test_limits_json_is_up_to_date():
    on_disk = json.loads(export_limits.OUT.read_text(encoding="utf-8"))
    assert on_disk == export_limits.build_limits(), "pokrenuti: python render/export_limits.py"


def test_limits_shape():
    t = export_limits.build_limits()["templates"]
    assert len(t) == 17
    assert t["brojka"]["fields"]["number"] == {"max_chars": 5, "required": True}
    assert t["uporedi_s2"]["fields"]["rows"]["item_fields"]["label"] == 18
    assert t["story_anketa"]["fields"]["options"]["max_items"] == 2
    assert t["udarna_s1"]["photo"] == "required" and t["story_vest"]["size"] == [1080, 1920]
