class BadRecord(ValueError):
    pass


def parse_game(game, shop_id=61):
    try:
        deal = next((d for d in game["deals"] if d["shop"]["id"] == shop_id), None)
        if deal is None:
            return None
        return {
            "game_id": game["id"],
            "currency": deal["price"]["currency"],
            "price_cents": deal["price"]["amountInt"],
            "regular_cents": deal["regular"]["amountInt"],
            "cut": deal["cut"],
            "store_low_cents": deal["storeLow"]["amountInt"],
            "history_low_cents": game["historyLow"]["all"]["amountInt"],
            "timestamp": deal["timestamp"],
            "url": deal["url"],
        }
    except (KeyError, TypeError) as e:
        raise BadRecord(f"missing or wrong field: {e}") from e
