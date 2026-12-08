from pricewatch.alert_email import format_email


class SnsNotifier:
    def __init__(self, client, topic_arn, margin_pct):
        self.client = client
        self.topic_arn = topic_arn
        self.margin_pct = margin_pct

    def __call__(self, alerts):
        subject, body = format_email(alerts, self.margin_pct)
        self.client.publish(TopicArn=self.topic_arn, Subject=subject, Message=body)
