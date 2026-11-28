"""Validate display-only EIS table and scene drafts against the private source snapshot."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from collections import Counter


def validate(source_path, root=Path(".")):
    raw = Path(source_path).read_bytes()
    source = json.loads(raw)["packs"]
    digest = hashlib.sha256(raw).hexdigest()
    errors = []
    counts = {}
    def check(ok, message):
        if not ok:
            errors.append(message)
    for kind in ("table", "scene"):
        draft = json.loads((root / f"translations/expansions/eis-{kind}-bindings.json").read_text(encoding="utf8"))
        check(draft["sourceSha256"] == digest, f"{kind}: snapshot hash mismatch")
        docs = {d["_id"]: d for d in source[kind + "s"]}
        count = 0
        for did, entry in draft["entries"].items():
            if did not in docs:
                errors.append(f"Unknown {kind} ID: {did}")
                continue
            doc = docs[did]
            check(entry["sourceName"] == doc["name"], f"{did}: source name changed")
            check(bool(re.search("[А-Яа-яЁё]", entry["name"])), f"{did}: missing Russian name")
            allowed = {"sourceName", "name", "results"} if kind == "table" else {"sourceName", "name", "levels", "drawings", "notes"}
            check(set(entry) <= allowed, f"{did}: forbidden document fields")
            if kind == "table":
                results = {r["_id"]: r for r in doc["results"]}
                check(set(entry["results"]) == set(results), f"{did}: result IDs mismatch")
                for rid, result in entry["results"].items():
                    check(set(result) == {"sourceDescriptionSha256", "description"}, f"{did}/{rid}: forbidden result fields")
                    original = results[rid].get("description", "")
                    text = result["description"]
                    check(result["sourceDescriptionSha256"] == hashlib.sha256(original.encode()).hexdigest(), f"{did}/{rid}: source changed")
                    commands = lambda t: Counter(re.findall(r"@\w+\[[^\]]*\]", t))
                    check(commands(original) == commands(text), f"{did}/{rid}: commands changed")
                    check(re.findall(r"[+-]?\d+", re.sub(r"@\w+\[[^\]]*\]", "", original)) == re.findall(r"[+-]?\d+", re.sub(r"@\w+\[[^\]]*\]", "", text)), f"{did}/{rid}: numbers changed")
                    check(bool(re.search("[А-Яа-яЁё]", text)), f"{did}/{rid}: missing Russian result")
                    count += 1
            else:
                for field in ("levels", "drawings", "notes"):
                    children = {c["_id"]: c for c in doc.get(field, [])}
                    key = "name" if field == "levels" else "text"
                    source_key = "sourceName" if key == "name" else "sourceText"
                    for cid, child in entry[field].items():
                        check(set(child) == {source_key, key}, f"{did}/{cid}: forbidden scene child fields")
                        check(cid in children and child[source_key] == children[cid].get(key), f"{did}/{cid}: source changed")
                        count += 1
        counts[kind + "Documents"] = len(draft["entries"])
        counts[kind + "Labels"] = count
    actor_path = root / "translations/expansions/eis-actor-names.json"
    if actor_path.exists():
        draft = json.loads(actor_path.read_text(encoding="utf8"))
        actors = {a["_id"]: a for a in source["actors"]}
        check(draft["sourceSha256"] == digest, "actor names: snapshot hash mismatch")
        check(set(draft["entries"]) == set(actors), "actor names: IDs mismatch")
        for aid, entry in draft["entries"].items():
            check(set(entry) == {"sourceName", "name"}, f"{aid}: forbidden actor fields")
            check(aid in actors and entry["sourceName"] == actors[aid]["name"], f"{aid}: actor source changed")
            check(bool(re.search("[А-Яа-яЁё]", entry["name"])), f"{aid}: missing Russian name")
        counts["actorNames"] = len(draft["entries"])
    return {**counts, "errors": errors}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    args = parser.parse_args()
    report = validate(args.source)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(bool(report["errors"]))
