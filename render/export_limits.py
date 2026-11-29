"""Izvozi ograničenja iz catalog.TEMPLATES u skill/references/limits.json.

Skill ne sme da uvozi render/, pa validator čita ovu kopiju.
Pokretanje: python render/export_limits.py
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from catalog import TEMPLATES  # noqa: E402

OUT = HERE.parent / "skill" / "references" / "limits.json"


def build_limits():
    templates = {}
    for tid, spec in TEMPLATES.items():
        fields = {}
        for name, f in spec["fields"].items():
            entry = {"max_chars": f["max_chars"], "required": f["required"]}
            if f.get("kind") == "list":
                entry["kind"] = "list"
                entry["max_items"] = f["max_items"]
                if f.get("item_fields"):
                    entry["item_fields"] = dict(f["item_fields"])
            fields[name] = entry
        templates[tid] = {"size": list(spec["size"]), "photo": spec["photo"], "fields": fields}
    return {"templates": templates}


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build_limits(), ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(f"upisano {OUT}")


if __name__ == "__main__":
    main()
