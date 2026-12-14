import json
import os

import boto3

from pricewatch.dynamo_store import DynamoStore
from pricewatch.itad import ItadClient
from pricewatch.raw_archive import RawArchive
from pricewatch.run import clean, run_once
from pricewatch.sns_notifier import SnsNotifier
from pricewatch.sqs_reporter import SqsReporter
from pricewatch.watchlist import load_watchlist

SHOP_IDS = (61, 16, 35, 6, 36)


def run(env, session, itad_factory=ItadClient):
    ssm = session.client("ssm")
    param = ssm.get_parameter(Name=env["ITAD_KEY_PARAM"], WithDecryption=True)
    itad = itad_factory(param["Parameter"]["Value"], shop_ids=SHOP_IDS)
    margin_pct = int(env.get("MARGIN_PCT", "30"))
    store = DynamoStore(session.resource("dynamodb").Table(env["TABLE_NAME"]))
    notify = SnsNotifier(session.client("sns"), env["TOPIC_ARN"], margin_pct)
    report = SqsReporter(session.client("sqs"), env["FAILED_RECORDS_URL"])
    archive = RawArchive(session.client("s3"), env["RAW_BUCKET"])
    entries = load_watchlist(env.get("WATCHLIST_PATH", "config/watchlist.json"))
    extra = []

    def fetch(uuids):
        games = itad.fetch_prices(uuids)
        try:
            archive(games)
        except Exception as error:
            extra.append(clean(f"raw archive failed: {error}"))
        return games

    result = run_once(entries, itad.resolve, fetch, store, notify, SHOP_IDS, margin_pct)
    problems = result["problems"] + extra
    report(problems)
    summary = {"alerts": result["alerts"], "problems": len(problems)}
    print(json.dumps(summary))
    return summary


def lambda_handler(event, context):
    return run(os.environ, boto3.Session())
