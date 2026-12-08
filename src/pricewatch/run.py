import re

from pricewatch.decide import decide
from pricewatch.parse import parse_game


def clean(text):
    return re.sub(r"(?<![0-9])[0-9]{12}(?![0-9])", "ACCOUNT", text)


def process(record, store, margin_pct):
    latest = store.get_latest(record["game_id"], record["shop_id"])
    new_latest, alert = decide(record, latest, margin_pct)
    store.put_observation(record)
    updated = store.update_latest(new_latest, latest)
    return alert and updated


def undo(alert, store):
    kept = {k: alert[k] for k in ("game_id", "shop_id", "price_cents", "store_low_cents", "timestamp")}
    store.update_latest({**kept, "in_zone": False}, {**kept, "in_zone": True})


def run_once(entries, resolve, fetch_prices, store, notify, shop_ids, margin_pct=30):
    problems = []
    alerts = []
    uuids = resolve([e["id"] for e in entries])
    for entry in entries:
        if not uuids.get(entry["id"]):
            problems.append(f"unresolved: {entry['id']}")
    wanted = [u for u in uuids.values() if u]
    names = {uuids[e["id"]]: e["name"] for e in entries if uuids.get(e["id"])}
    games = fetch_prices(wanted) if wanted else []
    for game in games:
        records, errors = parse_game(game, shop_ids)
        problems.extend(str(e) for e in errors)
        for record in records:
            try:
                alert = process(record, store, margin_pct)
            except Exception as e:
                problems.append(f"{record['game_id']}/{record['shop_id']}: {e}")
                continue
            if alert:
                alerts.append({"name": names.get(record["game_id"], record["game_id"]), **record})
    if alerts:
        try:
            notify(alerts)
        except Exception:
            for alert in alerts:
                try:
                    undo(alert, store)
                except Exception:
                    print(f"could not undo {alert['game_id']}/{alert['shop_id']}")
            raise
    return {"alerts": len(alerts), "problems": [clean(p) for p in problems]}
