import pytest

from pricewatch.parse import BadRecord, parse_game


def money(cents):
    return {"amount": cents / 100, "amountInt": cents, "currency": "CAD"}


def make_game(price=1249, regular=2499, store_low=1249, history_low=975, shop_id=61):
    return {
        "id": "game-1",
        "historyLow": {"all": money(history_low), "y1": money(history_low), "m3": money(history_low)},
        "deals": [
            {
                "shop": {"id": shop_id, "name": "Steam"},
                "price": money(price),
                "regular": money(regular),
                "cut": 50,
                "storeLow": money(store_low),
                "timestamp": "2026-12-07T10:00:00+01:00",
                "expiry": None,
                "url": "https://example.com/deal?tag=keep",
            }
        ],
    }


def test_parses_the_steam_deal():
    assert parse_game(make_game()) == {
        "game_id": "game-1",
        "currency": "CAD",
        "price_cents": 1249,
        "regular_cents": 2499,
        "cut": 50,
        "store_low_cents": 1249,
        "history_low_cents": 975,
        "timestamp": "2026-12-07T10:00:00+01:00",
        "url": "https://example.com/deal?tag=keep",
    }


def test_url_is_kept_exactly():
    assert parse_game(make_game())["url"] == "https://example.com/deal?tag=keep"


def test_game_without_a_steam_deal_returns_none():
    assert parse_game(make_game(shop_id=1)) is None


def test_picks_steam_when_other_shops_come_first():
    game = make_game()
    game["deals"].insert(0, {"shop": {"id": 1, "name": "Other"}})
    assert parse_game(game)["price_cents"] == 1249


def test_missing_store_low_raises():
    game = make_game()
    del game["deals"][0]["storeLow"]
    with pytest.raises(BadRecord):
        parse_game(game)


def test_null_store_low_raises():
    game = make_game()
    game["deals"][0]["storeLow"] = None
    with pytest.raises(BadRecord):
        parse_game(game)


def test_missing_history_low_raises():
    game = make_game()
    del game["historyLow"]
    with pytest.raises(BadRecord):
        parse_game(game)
