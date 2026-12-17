"""Lambda: check every saved trip and alert when its risk level changes."""
import os

import boto3

from risk import connection_risk
from telegram_alert import send_alert
from train_status import get_status, latest_delay

TABLE_NAME = os.getenv("TRIPS_TABLE") or "FogModeTrips"
ICONS = {"SAFE": "✅", "TIGHT": "⚠️", "MISSED": "❌"}


def get_table():
    """Connect to DynamoDB: LocalStack when an endpoint is set, real AWS otherwise."""
    endpoint = os.getenv("DYNAMODB_ENDPOINT")
    region = os.getenv("DYNAMODB_REGION") or "ap-south-1"
    if endpoint:
        dynamodb = boto3.resource("dynamodb", endpoint_url=endpoint, region_name=region,
                                  aws_access_key_id="test", aws_secret_access_key="test")
    else:
        dynamodb = boto3.resource("dynamodb", region_name=region)
    return dynamodb.Table(TABLE_NAME)


def check_trip(table, trip):
    status = get_status(trip["train_no"])
    delay = latest_delay(status)
    level, spare = connection_risk(trip["arrival"], trip["departure"],
                                   delay, int(trip.get("platform_change_min", 15)))

    changed = level != trip.get("last_level")
    sent = False
    if changed:
        sent = send_alert(f"{ICONS[level]} Connection now {level}\n"
                          f"Train {trip['train_no']} is {delay} min late. Spare time: {spare} min.")
    if sent:
        table.update_item(
            Key={"trip_id": trip["trip_id"]},
            UpdateExpression="SET last_level = :lvl, last_delay = :d",
            ExpressionAttributeValues={":lvl": level, ":d": delay},
        )

    return {"trip_id": trip["trip_id"], "source": status["source"], "delay": delay,
            "level": level, "spare": spare, "alert_sent": changed}


def lambda_handler(event, context):
    table = get_table()
    trips = table.scan().get("Items", [])
    results = [check_trip(table, trip) for trip in trips]
    print(results)
    return {"checked": len(results), "results": results}