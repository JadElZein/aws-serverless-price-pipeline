import pytest
from pricewatch.run import run_once

SHOPS = {61}
ENTRIES = [{"id": "app/1", "name": "Game One"}, {"id": "app/2", "name": "Game Two"}]


class FakeStore:
    def __init__(self):
        self.latest = {}
        self.observations = {}

    def get_latest(self, game_id, shop_id):
        return self.latest.get((game_id, shop_id))

    def put_observation(self, record):
        key = (record["game_id"], record["shop_id"], record["timestamp"][:10])
        self.observations.setdefault(key, record)

    def update_latest(self, new, previous):
        key = (new["game_id"], new["shop_id"])
        if self.latest.get(key) != previous:
            return False
        self.latest[key] = new
        return True


class RacingStore(FakeStore):
    def update_latest(self, new, previous):
        self.latest[(new["game_id"], new["shop_id"])] = new
        return super().update_latest(new, previous)


class BrokenStore(FakeStore):
    def get_latest(self, game_id, shop_id):
        if game_id == "g1":
            raise RuntimeError("db down")
        return super().get_latest(game_id, shop_id)


def money(cents):
    return {"amount": cents / 100, "amountInt": cents, "currency": "CAD"}


def game(game_id="g1", price=1000, store_low=1000):
    return {
        "id": game_id,
        "historyLow": {"all": money(store_low)},
        "deals": [
            {
                "shop": {"id": 61, "name": "Steam"},
                "price": money(price),
                "regular": money(5000),
                "cut": 80,
                "storeLow": money(store_low),
                "timestamp": "2026-12-07T10:00:00+01:00",
                "expiry": None,
                "url": "https://example.com/deal",
            }
        ],
    }


def go(games, store, sent, resolved=None):
    mapping = resolved if resolved is not None else {"app/1": "g1", "app/2": "g2"}
    return run_once(
        ENTRIES,
        resolve=lambda ids: mapping,
        fetch_prices=lambda uuids: games,
        store=store,
        notify=sent.append,
        shop_ids=SHOPS,
    )


def test_good_price_sends_one_alert():
    store, sent = FakeStore(), []
    result = go([game()], store, sent)
    assert result["alerts"] == 1
    assert len(sent) == 1
    assert sent[0][0]["name"] == "Game One"


def test_running_twice_sends_one_email_and_no_duplicate_rows():
    store, sent = FakeStore(), []
    go([game()], store, sent)
    go([game()], store, sent)
    assert len(sent) == 1
    assert len(store.observations) == 1


def test_price_outside_the_zone_sends_nothing():
    store, sent = FakeStore(), []
    go([game(price=5000)], store, sent)
    assert sent == []
    assert store.latest[("g1", 61)]["in_zone"] is False


def test_unresolved_entry_is_reported_not_skipped():
    sent = []
    result = go([game("g2")], FakeStore(), sent, resolved={"app/1": None, "app/2": "g2"})
    assert "unresolved: app/1" in result["problems"]
    assert result["alerts"] == 1


def test_race_between_two_runs_sends_one_alert():
    sent = []
    result = go([game()], RacingStore(), sent)
    assert sent == []
    assert result["alerts"] == 0


def test_one_failing_record_does_not_stop_the_rest():
    sent = []
    result = go([game("g1"), game("g2")], BrokenStore(), sent)
    assert result["alerts"] == 1
    assert len(result["problems"]) == 1
    assert sent[0][0]["name"] == "Game Two"


def test_bad_record_is_reported_and_the_rest_continue():
    broken = game("g1")
    del broken["deals"][0]["storeLow"]
    sent = []
    result = go([broken, game("g2")], FakeStore(), sent)
    assert result["alerts"] == 1
    assert len(result["problems"]) == 1


def failing_notify(alerts):
    raise RuntimeError("sns down")


def test_failed_email_undoes_the_flag_so_the_retry_alerts_again():
    store, sent = FakeStore(), []
    with pytest.raises(RuntimeError):
        run_once(
            ENTRIES,
            resolve=lambda ids: {"app/1": "g1", "app/2": "g2"},
            fetch_prices=lambda uuids: [game()],
            store=store,
            notify=failing_notify,
            shop_ids=SHOPS,
        )
    assert store.latest[("g1", 61)]["in_zone"] is False
    result = go([game()], store, sent)
    assert result["alerts"] == 1
    assert len(sent) == 1


class UndoFailsForG1(FakeStore):
    def update_latest(self, new, previous):
        if new["game_id"] == "g1" and new["in_zone"] is False:
            raise RuntimeError("dynamo down")
        return super().update_latest(new, previous)


def test_one_failed_undo_does_not_stop_the_others(capsys):
    store = UndoFailsForG1()
    with pytest.raises(RuntimeError, match="sns down"):
        run_once(
            ENTRIES,
            resolve=lambda ids: {"app/1": "g1", "app/2": "g2"},
            fetch_prices=lambda uuids: [game("g1"), game("g2")],
            store=store,
            notify=failing_notify,
            shop_ids=SHOPS,
        )
    assert store.latest[("g1", 61)]["in_zone"] is True
    assert store.latest[("g2", 61)]["in_zone"] is False
    assert "could not undo g1/61" in capsys.readouterr().out
