def in_zone(price_cents, store_low_cents, margin_pct=10):
    if price_cents is None or store_low_cents is None:
        return False
    return price_cents * 100 <= store_low_cents * (100 + margin_pct)


def should_alert(was_in_zone, now_in_zone):
    return now_in_zone and not was_in_zone
