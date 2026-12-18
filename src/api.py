"""Lambda behind API Gateway: list trips, add a trip, check a trip's risk."""
import json
import uuid

from app import get_table
from risk import connection_risk
from train_status import get_status, latest_delay

HEADERS = {"Access-Control-Allow-Origin": "*", "Content-Type": "application/json"}
REQUIRED = ["train_no", "arrival", "departure"]


def respond(code, body):
    return {"statusCode": code, "headers": HEADERS, "body": json.dumps(body, default=str)}


def lambda_handler(event, context):
    table = get_table()
    method = event.get("httpMethod")
    path = event.get("resource")

    # GET /trips: list all trips
    if method == "GET" and path == "/trips":
        return respond(200, table.scan().get("Items", []))

    # POST /trips: add a trip
    if method == "POST" and path == "/trips":
        body = json.loads(event.get("body") or "{}")
        missing = [f for f in REQUIRED if not body.get(f)]
        if missing:
            return respond(400, {"error": f"Missing: {', '.join(missing)}"})
        trip = {
            "trip_id": uuid.uuid4().hex[:8],
            "train_no": str(body["train_no"]),
            "arrival": body["arrival"],        # "YYYY-MM-DD HH:MM"
            "departure": body["departure"],
            "platform_change_min": int(body.get("platform_change_min") or 15),
        }
        table.put_item(Item=trip)
        return respond(201, trip)

    # GET /trips/{trip_id}/check: work out the risk right now
    if method == "GET" and path == "/trips/{trip_id}/check":
        trip_id = event["pathParameters"]["trip_id"]
        trip = table.get_item(Key={"trip_id": trip_id}).get("Item")
        if not trip:
            return respond(404, {"error": "Trip not found"})
        status = get_status(trip["train_no"])
        delay = latest_delay(status)
        level, spare = connection_risk(trip["arrival"], trip["departure"], delay,
                                       int(trip.get("platform_change_min", 15)))
        return respond(200, {"trip_id": trip_id, "level": level, "delay_min": delay,
                             "spare_min": spare, "data_source": status["source"]})

    return respond(404, {"error": "Not found"})