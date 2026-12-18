"""Fog Mode assistant: a Strands agent that answers questions about your trip."""
import sys

import boto3
from strands import Agent, tool
from strands.models.ollama import OllamaModel

sys.path.insert(0, "src")  # so we can reuse the code in src/
from risk import connection_risk
from train_status import get_status, latest_delay

dynamodb = boto3.resource("dynamodb", endpoint_url="http://localhost:4566",
                          region_name="ap-south-1",
                          aws_access_key_id="test", aws_secret_access_key="test")
table = dynamodb.Table("FogModeTrips")


@tool
def get_trip(trip_id: str) -> dict:
    """Get a saved trip: train number, planned arrival at the change station,
    departure of the connecting train, and platform change time.

    Args:
        trip_id: The trip ID, for example "demo-1".
    """
    item = table.get_item(Key={"trip_id": trip_id}).get("Item")
    if not item:
        return {"error": f"No trip found with id {trip_id}"}
    return {k: (int(v) if hasattr(v, "is_integer") else v) for k, v in item.items()}


@tool
def check_connection(trip_id: str) -> dict:
    """Check the trip right now using the latest train delay.
    Returns the risk level (SAFE, TIGHT or MISSED), the delay and spare minutes.

    Args:
        trip_id: The trip ID, for example "demo-1".
    """
    trip = get_trip(trip_id)
    if "error" in trip:
        return trip
    status = get_status(trip["train_no"])
    delay = latest_delay(status)
    level, spare = connection_risk(trip["arrival"], trip["departure"], delay,
                                   int(trip.get("platform_change_min", 15)))
    return {"level": level, "delay_min": delay, "spare_min": spare,
            "data_source": status["source"]}


@tool
def what_if_delay(trip_id: str, delay_min: int) -> dict:
    """Work out the risk if the first train were delayed by a given number of minutes.
    Use this for "what if" questions.

    Args:
        trip_id: The trip ID, for example "demo-1".
        delay_min: The delay to test, in minutes.
    """
    trip = get_trip(trip_id)
    if "error" in trip:
        return trip
    level, spare = connection_risk(trip["arrival"], trip["departure"], delay_min,
                                   int(trip.get("platform_change_min", 15)))
    return {"level": level, "delay_min": delay_min, "spare_min": spare}


SYSTEM_PROMPT = """You are Fog Mode, a helpful assistant for Indian train travellers in winter fog.
The user's trip ID is demo-1.
Always use your tools to get numbers. Never guess delays or times.
Explain results in 2-3 short, friendly sentences.
SAFE means more than 30 minutes spare, TIGHT means 0-30, MISSED means below zero.
If the connection is TIGHT or MISSED, suggest a practical next step,
like checking the next train or asking station staff about platform changes."""

model = OllamaModel(host="http://localhost:11434", model_id="qwen2.5:7b")
agent = Agent(model=model, tools=[get_trip, check_connection, what_if_delay],
              system_prompt=SYSTEM_PROMPT)

if __name__ == "__main__":
    print("Fog Mode assistant. Type 'exit' to quit.\n")
    while True:
        question = input("You: ").strip()
        if question.lower() in ("exit", "quit"):
            break
        if question:
            agent(question)
            print("\n")