from pricewatch.rules import in_zone, should_alert


def decide(record, latest, margin_pct=10):
    now_in_zone = in_zone(record["price_cents"], record["store_low_cents"], margin_pct)
    was_in_zone = latest["in_zone"] if latest else None
    new_latest = {
        "game_id": record["game_id"],
        "shop_id": record["shop_id"],
        "price_cents": record["price_cents"],
        "store_low_cents": record["store_low_cents"],
        "in_zone": now_in_zone,
        "timestamp": record["timestamp"],
    }
    return new_latest, should_alert(was_in_zone, now_in_zone)
