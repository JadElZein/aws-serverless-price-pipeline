from pricewatch.parse import BadRecord, parse_game

SHOPS = {61, 16, 35}


def money(cents):
    return {"amount": cents / 100, "amountInt": cents, "currency": "CAD"}


def make_deal(shop_id=61, name="Steam", price=1249, regular=2499, store_low=1249):
    return {
        "shop": {"id": shop_id, "name": name},
        "price": money(price),
        "regular": money(regular),
        "cut": 50,
        "storeLow": money(store_low),
        "timestamp": "2026-12-07T10:00:00+01:00",
        "expiry": None,
        "url": "https://example.com/deal?tag=keep",
    }


def make_game(*deals, history_low=975):
    return {
        "id": "game-1",
        "historyLow": {"all": money(history_low), "y1": money(history_low), "m3": money(history_low)},
        "deals": list(deals) or [make_deal()],
    }


def test_parses_a_deal():
    records, errors = parse_game(make_game(), SHOPS)
    assert errors == []
    assert records == [
        {
            "game_id": "game-1",
            "shop_id": 61,
            "shop": "Steam",
            "currency": "CAD",
            "price_cents": 1249,
            "regular_cents": 2499,
            "cut": 50,
            "store_low_cents": 1249,
            "history_low_cents": 975,
            "timestamp": "2026-12-07T10:00:00+01:00",
            "url": "https://example.com/deal?tag=keep",
        }
    ]


def test_url_is_kept_exactly():
    records, _ = parse_game(make_game(), SHOPS)
    assert records[0]["url"] == "https://example.com/deal?tag=keep"


def test_one_record_per_allowed_store():
    game = make_game(make_deal(61, "Steam"), make_deal(16, "Epic Game Store"))
    records, errors = parse_game(game, SHOPS)
    assert errors == []
    assert [r["shop_id"] for r in records] == [61, 16]


def test_stores_outside_the_allowlist_are_ignored():
    game = make_game(make_deal(1, "Other"))
    assert parse_game(game, SHOPS) == ([], [])


def test_a_bad_deal_does_not_block_the_good_ones():
    bad = make_deal(16, "Epic Game Store")
    del bad["storeLow"]
    records, errors = parse_game(make_game(make_deal(61, "Steam"), bad), SHOPS)
    assert [r["shop_id"] for r in records] == [61]
    assert len(errors) == 1
    assert isinstance(errors[0], BadRecord)


def test_null_store_low_is_an_error():
    deal = make_deal()
    deal["storeLow"] = None
    records, errors = parse_game(make_game(deal), SHOPS)
    assert records == []
    assert len(errors) == 1


def test_missing_history_low_is_an_error():
    game = make_game()
    del game["historyLow"]
    records, errors = parse_game(game, SHOPS)
    assert records == []
    assert len(errors) == 1


def test_missing_deals_field_is_an_error():
    game = make_game()
    del game["deals"]
    records, errors = parse_game(game, SHOPS)
    assert records == []
    assert len(errors) == 1
