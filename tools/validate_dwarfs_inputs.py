"""Validate unintegrated Dwarf authoring against a private native-record cache."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()
def read(path):
    return json.loads(path.read_text(encoding="utf-8"))
def structure(source, target, label):
    assert re.findall(r"<[^>]+>", source) == re.findall(r"<[^>]+>", target), (label, "HTML")
    assert Counter(re.findall(r"@\w+\[[^]]*\]", source)) == Counter(re.findall(r"@\w+\[[^]]*\]", target)), (label, "commands")
    # Digits in link targets and HTML are identity, not prose statistics.
    def numbers(text):
        text = re.sub(r"<[^>]+>|@\w+\[[^]]*\]", "", text)
        return Counter(re.findall(r"\d+", text))
    assert numbers(source) == numbers(target), (label, "numbers")
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-cache", type=Path, required=True)
    args = parser.parse_args()
    packs = read(args.native_cache)["packs"]
    folder = ROOT / "translations" / "expansions"
    counts = {}
    for suffix in ["runes", "talent-text", "careers", "journal-manual"]:
        data = read(folder / ("dwarfs-" + suffix + ".json"))
        assert data["status"] in ["authoring-in-progress-not-integrated", "assembled-runtime-unverified"]
        for identity, row in data["entries"].items():
            if suffix == "journal-manual":
                source = packs["journals"]["!journal.pages!" + row["journalId"] + "." + identity]
                body = source["text"]["content"]
                assert digest(body) == row["sourceBodySha256"], identity
                target = row["text"]
            else:
                source = packs["items"]["!items!" + identity]
                body = source["system"]["description"]["value"]
                assert digest(body) == row["sourceDescriptionSha256"], identity
                target = row["description"]
                if suffix == "careers":
                    for field, binding in row["fields"].items():
                        value = source["system"]
                        for part in field.split("."):
                            value = value[part]
                        assert value == binding["source"], (identity, field)
                        if isinstance(value, list):
                            assert len(value) == len(binding["translation"]), (identity, field)
            assert source["name"] == row["sourceName"], identity
            structure(body, target, identity)
        counts[suffix] = len(data["entries"])
    system_fields=read(folder / "dwarfs-system-fields.json")["entries"]
    assert len(system_fields)==4067
    for row in system_fields:
        kind=row["collection"].split(".")[-1]
        key=("!actors.items!"+row["parent"]+"."+row["document"] if row["parent"] else ("!actors!" if kind=="actors" else "!items!")+row["document"])
        value=packs[kind][key]["system"]
        for part in row["path"].split("."):
            value=value[int(part)] if isinstance(value,list) else value[part]
        assert digest(value)==row["sourceSha256"],key
        structure(value,row["translation"],key+":"+row["path"])
        if not re.sub(r"<[^>]*>|&nbsp;","",value).strip():
            assert value==row["translation"],(key,"empty source")
    counts["systemTextFields"]=len(system_fields)
    effect_data = read(folder / "dwarfs-effects.json")["effects"]
    labels = 0
    for identity, row in effect_data.items():
        pack = row["collection"].split(".")[-1]
        key = ("!items.effects!" if pack == "items" else "!actors.items.effects!") + identity
        source = packs[pack][key]
        assert source["name"] == row["sourceName"], identity
        scripts = source.get("system", {}).get("scriptData", [])
        assert len(scripts) == len(row["scripts"]), identity
        for item in row["scripts"]:
            script = scripts[item["index"]]
            assert digest(script.get("script", "")) == item["scriptSha256"], identity
            assert script.get("trigger") == item["trigger"], identity
            assert script.get("label", "") == item["sourceLabel"], identity
            labels += 1
        if "description" in row:
            assert digest(source["description"]) == row["description"]["sourceSha256"]
            structure(source["description"], row["description"]["translation"], identity)
    table_data = read(folder / "dwarfs-table-text.json")
    table_fields = 0
    for identity, row in table_data["entries"].items():
        prefix = "!tables.results!" if row["kind"] == "result" else "!tables!"
        source = packs["tables"][prefix + identity]
        for field, binding in row["fields"].items():
            assert field in {"name", "description"}, (identity, field)
            body = source[field]
            assert digest(body) == binding["sourceSha256"], (identity, field)
            structure(body, binding["translation"], identity + "." + field)
            table_fields += 1
    counts["tableTextFields"] = table_fields
    counts.update(effects=len(effect_data), scriptLabels=labels)
    counts["remainingJournalTextPages"] = sum(key.startswith("!journal.pages!") and value.get("type") == "text" for key, value in packs["journals"].items()) - counts["journal-manual"]
    print(json.dumps({"status": "assembled-runtime-unverified", "counts": counts}, ensure_ascii=False, indent=2))
if __name__ == "__main__":
    main()
