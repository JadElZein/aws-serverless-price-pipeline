from decimal import Decimal

from botocore.exceptions import ClientError


def _plain(item):
    out = {}
    for key, value in item.items():
        if key in ("pk", "sk"):
            continue
        out[key] = int(value) if isinstance(value, Decimal) else value
    return out


def _conflict(error):
    return error.response["Error"]["Code"] == "ConditionalCheckFailedException"


class DynamoStore:
    def __init__(self, table):
        self.table = table

    def get_latest(self, game_id, shop_id):
        key = {"pk": f"{game_id}#{shop_id}", "sk": "LATEST"}
        item = self.table.get_item(Key=key, ConsistentRead=True).get("Item")
        return _plain(item) if item else None

    def put_observation(self, record):
        item = {
            **record,
            "pk": f"{record['game_id']}#{record['shop_id']}",
            "sk": "OBS#" + record["timestamp"][:10],
        }
        try:
            self.table.put_item(Item=item, ConditionExpression="attribute_not_exists(pk)")
        except ClientError as error:
            if not _conflict(error):
                raise

    def update_latest(self, new, previous):
        item = {**new, "pk": f"{new['game_id']}#{new['shop_id']}", "sk": "LATEST"}
        args = {"Item": item}
        if previous is None:
            args["ConditionExpression"] = "attribute_not_exists(pk)"
        else:
            args["ConditionExpression"] = "in_zone = :was"
            args["ExpressionAttributeValues"] = {":was": previous["in_zone"]}
        try:
            self.table.put_item(**args)
        except ClientError as error:
            if _conflict(error):
                return False
            raise
        return True
