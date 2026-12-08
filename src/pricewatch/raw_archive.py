import json
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc)


class RawArchive:
    def __init__(self, client, bucket, now=utc_now):
        self.client = client
        self.bucket = bucket
        self.now = now

    def __call__(self, games):
        moment = self.now()
        key = f"raw/{moment:%Y-%m-%d}/prices-{moment:%H%M%S}.json"
        self.client.put_object(
            Bucket=self.bucket,
            Key=key,
            Body=json.dumps(games).encode("utf-8"),
            ContentType="application/json",
        )
        return key
