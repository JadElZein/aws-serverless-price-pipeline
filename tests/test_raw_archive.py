import json
from datetime import datetime, timezone

from pricewatch.raw_archive import RawArchive


class FakeS3:
    def __init__(self):
        self.calls = []

    def put_object(self, **kwargs):
        self.calls.append(kwargs)


MOMENT = datetime(2026, 12, 8, 9, 30, 5, tzinfo=timezone.utc)
GAMES = [{"id": "g1", "deals": []}]


def test_saves_under_the_raw_prefix_with_a_dated_key():
    s3 = FakeS3()
    key = RawArchive(s3, "bucket", now=lambda: MOMENT)(GAMES)
    assert key == "raw/2026-12-08/prices-093005.json"
    assert s3.calls[0]["Bucket"] == "bucket"
    assert s3.calls[0]["Key"] == key


def test_body_is_the_response_unchanged():
    s3 = FakeS3()
    RawArchive(s3, "bucket", now=lambda: MOMENT)(GAMES)
    assert json.loads(s3.calls[0]["Body"]) == GAMES
