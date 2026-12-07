class BadRecord(ValueError):
    pass


def parse_deal(game, deal):
    try:
        return {
            "game_id": game["id"],
            "shop_id": deal["shop"]["id"],
            "shop": deal["shop"]["name"],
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


def parse_game(game, shop_ids):
    try:
        deals = [d for d in game["deals"] if d["shop"]["id"] in shop_ids]
    except (KeyError, TypeError) as e:
        return [], [BadRecord(f"missing or wrong field: {e}")]
    records, errors = [], []
    for deal in deals:
        try:
            records.append(parse_deal(game, deal))
        except BadRecord as e:
            errors.append(e)
    return records, errors
