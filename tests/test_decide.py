from pricewatch.decide import decide


def record(price=1249, store_low=1249):
    return {
        "game_id": "game-1",
        "shop_id": 61,
        "price_cents": price,
        "store_low_cents": store_low,
        "timestamp": "2026-12-07T10:00:00+01:00",
    }


def test_first_observation_in_zone_alerts():
    latest, alert = decide(record(), None)
    assert alert is True
    assert latest["in_zone"] is True


def test_first_observation_outside_zone_does_not_alert():
    latest, alert = decide(record(price=2499), None)
    assert alert is False
    assert latest["in_zone"] is False


def test_staying_in_zone_does_not_alert():
    _, alert = decide(record(), {"in_zone": True})
    assert alert is False


def test_entering_the_zone_alerts():
    latest, alert = decide(record(), {"in_zone": False})
    assert alert is True
    assert latest["in_zone"] is True


def test_leaving_the_zone_does_not_alert_and_clears_the_flag():
    latest, alert = decide(record(price=2499), {"in_zone": True})
    assert alert is False
    assert latest["in_zone"] is False


def test_reentering_after_leaving_alerts_again():
    outside, _ = decide(record(price=2499), {"in_zone": True})
    _, alert = decide(record(), outside)
    assert alert is True


def test_the_same_record_twice_alerts_once():
    first_latest, first_alert = decide(record(), None)
    _, second_alert = decide(record(), first_latest)
    assert first_alert is True
    assert second_alert is False


def test_margin_is_configurable():
    _, strict = decide(record(price=1300, store_low=1000), None, margin_pct=10)
    _, loose = decide(record(price=1300, store_low=1000), None, margin_pct=30)
    assert strict is False
    assert loose is True
