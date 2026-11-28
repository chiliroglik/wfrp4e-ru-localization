"""Check partial Actor prose drafts without reading or changing Foundry databases."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re


def validate_actor_details(actors, draft):
    source = {a["_id"]: a for a in actors}
    errors = []
    fields = 0
    def check(ok, message):
        if not ok:
            errors.append(message)
    for aid, entry in draft["entries"].items():
        if aid not in source:
            errors.append(f"{aid}: unknown Actor ID")
            continue
        actor = source[aid]
        check(set(entry) == {"sourceName", "fields"}, f"{aid}: forbidden Actor fields")
        check(entry["sourceName"] == actor["name"], f"{aid}: source name mismatch")
        for key, value in entry["fields"].items():
            if key not in {"biography", "gmnotes"}:
                errors.append(f"{aid}/{key}: forbidden details field")
                continue
            check(set(value) == {"sourceSha256", "value"}, f"{aid}/{key}: forbidden translation fields")
            original = actor.get("system", {}).get("details", {}).get(key, {}).get("value", "")
            text = value["value"]
            check(value["sourceSha256"] == hashlib.sha256(original.encode()).hexdigest(), f"{aid}/{key}: source hash mismatch")
            commands = lambda x: Counter(re.findall(r"@\w+\[[^\]]*\]", x))
            check(commands(original) == commands(text), f"{aid}/{key}: changed Foundry commands")
            check(re.findall(r"\[\[.*?\]\]", original) == re.findall(r"\[\[.*?\]\]", text), f"{aid}/{key}: changed rolls")
            check(re.findall(r'<img\b[^>]*>', original) == re.findall(r'<img\b[^>]*>', text), f"{aid}/{key}: changed images")
            check(re.findall(r'<section\b[^>]*>', original) == re.findall(r'<section\b[^>]*>', text), f"{aid}/{key}: changed secret sections")
            check(re.findall(r'<(p|h[1-6])\b', original) == re.findall(r'<(p|h[1-6])\b', text), f"{aid}/{key}: changed paragraph or heading structure")
            visible = re.sub(r'@\w+\[[^\]]*\]', '', re.sub(r'<[^>]*>', ' ', text))
            check(not re.search(r'(?:\b[A-Za-z]{2,}[ ,;:]+){5}[A-Za-z]{2,}', visible), f"{aid}/{key}: untranslated English prose")
            check(bool(re.search('[А-Яа-яЁё]', visible)), f"{aid}/{key}: missing Russian prose")
            fields += 1
    total = sum(bool(a.get("system", {}).get("details", {}).get(k, {}).get("value", "")) for a in actors for k in ("biography", "gmnotes"))
    return {"translatedActors": len(draft["entries"]), "translatedFields": fields, "totalSourceFields": total, "pendingSourceFields": total - fields, "errors": errors, "integrated": False, "runtimeTested": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True)
    args = parser.parse_args()
    raw = Path(args.source).read_bytes()
    draft = json.loads(Path("translations/expansions/eis-actor-details.json").read_text(encoding="utf8"))
    report = validate_actor_details(json.loads(raw)["packs"]["actors"], draft)
    if draft["sourceSha256"] != hashlib.sha256(raw).hexdigest():
        report["errors"].append("Source snapshot hash mismatch")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(bool(report["errors"]))
