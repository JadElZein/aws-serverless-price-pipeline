from pricewatch.alert_email import format_email
from pricewatch.sns_notifier import SnsNotifier


class FakeSns:
    def __init__(self):
        self.calls = []

    def publish(self, **kwargs):
        self.calls.append(kwargs)


ALERT = {
    "name": "Firewatch",
    "game_id": "g1",
    "shop_id": 61,
    "shop": "Steam",
    "currency": "CAD",
    "price_cents": 599,
    "regular_cents": 1999,
    "cut": 70,
    "store_low_cents": 499,
    "history_low_cents": 499,
    "timestamp": "2026-12-08T10:00:00+01:00",
    "url": "https://example.com/deal?a=1&b=2",
}


def test_publishes_the_formatted_email_to_the_topic():
    sns = FakeSns()
    SnsNotifier(sns, "topic-arn", 30)([ALERT])
    subject, body = format_email([ALERT], 30)
    assert sns.calls == [{"TopicArn": "topic-arn", "Subject": subject, "Message": body}]


def test_message_keeps_the_deal_url_unchanged():
    sns = FakeSns()
    SnsNotifier(sns, "topic-arn", 30)([ALERT])
    assert ALERT["url"] in sns.calls[0]["Message"]
