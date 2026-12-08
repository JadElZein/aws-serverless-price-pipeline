from pricewatch.sqs_reporter import SqsReporter


class FakeSqs:
    def __init__(self):
        self.calls = []

    def send_message(self, **kwargs):
        self.calls.append(kwargs)


def test_sends_one_message_per_problem():
    sqs = FakeSqs()
    SqsReporter(sqs, "queue-url")(["unresolved: app/1", "g1/61: boom"])
    assert sqs.calls == [
        {"QueueUrl": "queue-url", "MessageBody": "unresolved: app/1"},
        {"QueueUrl": "queue-url", "MessageBody": "g1/61: boom"},
    ]


def test_sends_nothing_when_there_are_no_problems():
    sqs = FakeSqs()
    SqsReporter(sqs, "queue-url")([])
    assert sqs.calls == []
