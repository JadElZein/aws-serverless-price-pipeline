from decimal import Decimal

import pytest
from botocore.exceptions import ClientError

from pricewatch.dynamo_store import DynamoStore


def client_error(code):
    return ClientError({"Error": {"Code": code, "Message": "x"}}, "PutItem")


class FakeTable:
    def __init__(self, item=None, error=None):
        self.item = item
        self.error = error
        self.gets = []
        self.puts = []

    def get_item(self, **kwargs):
        self.gets.append(kwargs)
        return {"Item": self.item} if self.item else {}

    def put_item(self, **kwargs):
        self.puts.append(kwargs)
        if self.error:
            raise self.error


RECORD = {
    "game_id": "g1",
    "shop_id": 61,
    "timestamp": "2026-12-08T10:00:00+01:00",
    "price_cents": 1000,
}
NEW = {"game_id": "g1", "shop_id": 61, "in_zone": True}


def test_get_latest_missing_returns_none():
    assert DynamoStore(FakeTable()).get_latest("g1", 61) is None


def test_get_latest_strips_keys_and_converts_numbers():
    table = FakeTable(
        {"pk": "g1#61", "sk": "LATEST", "price_cents": Decimal("1000"), "in_zone": True}
    )
    got = DynamoStore(table).get_latest("g1", 61)
    assert got == {"price_cents": 1000, "in_zone": True}
    assert type(got["price_cents"]) is int
    assert table.gets[0]["Key"] == {"pk": "g1#61", "sk": "LATEST"}
    assert table.gets[0]["ConsistentRead"] is True


def test_put_observation_uses_day_key_and_condition():
    table = FakeTable()
    DynamoStore(table).put_observation(RECORD)
    call = table.puts[0]
    assert call["Item"]["pk"] == "g1#61"
    assert call["Item"]["sk"] == "OBS#2026-12-08"
    assert call["ConditionExpression"] == "attribute_not_exists(pk)"


def test_put_observation_ignores_an_existing_day():
    table = FakeTable(error=client_error("ConditionalCheckFailedException"))
    DynamoStore(table).put_observation(RECORD)


def test_put_observation_raises_other_errors():
    table = FakeTable(error=client_error("ProvisionedThroughputExceededException"))
    with pytest.raises(ClientError):
        DynamoStore(table).put_observation(RECORD)


def test_update_latest_new_game_requires_no_existing_row():
    table = FakeTable()
    assert DynamoStore(table).update_latest(NEW, None) is True
    call = table.puts[0]
    assert call["Item"]["sk"] == "LATEST"
    assert call["ConditionExpression"] == "attribute_not_exists(pk)"
    assert "ExpressionAttributeValues" not in call


def test_update_latest_checks_the_flag_it_read():
    table = FakeTable()
    assert DynamoStore(table).update_latest(NEW, {"in_zone": False}) is True
    call = table.puts[0]
    assert call["ConditionExpression"] == "in_zone = :was"
    assert call["ExpressionAttributeValues"] == {":was": False}


def test_update_latest_conflict_returns_false():
    table = FakeTable(error=client_error("ConditionalCheckFailedException"))
    assert DynamoStore(table).update_latest(NEW, {"in_zone": False}) is False


def test_update_latest_raises_other_errors():
    table = FakeTable(error=client_error("InternalServerError"))
    with pytest.raises(ClientError):
        DynamoStore(table).update_latest(NEW, None)
