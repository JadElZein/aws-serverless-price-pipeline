import json
import re

ID_PATTERN = re.compile(r"^(app|sub)/[0-9]+$")


def load_watchlist(path):
    with open(path) as f:
        entries = json.load(f)
    seen = set()
    for entry in entries:
        if not ID_PATTERN.match(str(entry.get("id", ""))):
            raise ValueError(f"bad id: {entry.get('id')!r}")
        if not entry.get("name"):
            raise ValueError(f"missing name for {entry['id']}")
        if entry["id"] in seen:
            raise ValueError(f"duplicate id: {entry['id']}")
        seen.add(entry["id"])
    return entries
