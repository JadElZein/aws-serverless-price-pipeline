from pricewatch.handler import run
from pricewatch.watchlist import load_watchlist

ENV = {
    "ITAD_KEY_PARAM": "param",
    "TABLE_NAME": "table",
    "TOPIC_ARN": "topic",
    "FAILED_RECORDS_URL": "queue",
    "RAW_BUCKET": "bucket",
    "WATCHLIST_PATH": "config/watchlist.json",
}


class FakeTable:
    def get_item(self, **kwargs):
        return {}

    def put_item(self, **kwargs):
        return {}


class FakeSession:
    def __init__(self):
        self.param_calls = []
        self.messages = []
        self.published = []
        self.fail_s3 = False

    def client(self, name):
        return self

    def resource(self, name):
        return self

    def Table(self, name):
        return FakeTable()

    def get_parameter(self, **kwargs):
        self.param_calls.append(kwargs)
        return {"Parameter": {"Value": "key"}}

    def send_message(self, **kwargs):
        self.messages.append(kwargs)

    def publish(self, **kwargs):
        self.published.append(kwargs)

    def put_object(self, **kwargs):
        if self.fail_s3:
            raise RuntimeError("boom")


def make_itad(resolved):
    class FakeItad:
        def resolve(self, ids):
            return resolved

        def fetch_prices(self, uuids):
            return []

    return lambda api_key, shop_ids: FakeItad()


def test_unresolved_entries_go_to_the_queue():
    entries = load_watchlist("config/watchlist.json")
    session = FakeSession()
    summary = run(ENV, session, make_itad({}))
    bodies = [m["MessageBody"] for m in session.messages]
    assert bodies == [f"unresolved: {e['id']}" for e in entries]
    assert summary == {"alerts": 0, "problems": len(entries)}
    assert session.param_calls == [{"Name": "param", "WithDecryption": True}]


def test_a_failed_archive_is_reported_and_the_run_continues():
    entries = load_watchlist("config/watchlist.json")
    session = FakeSession()
    session.fail_s3 = True
    summary = run(ENV, session, make_itad({entries[0]["id"]: "u1"}))
    bodies = [m["MessageBody"] for m in session.messages]
    assert any(b.startswith("raw archive failed") for b in bodies)
    assert summary["problems"] == len(entries)
