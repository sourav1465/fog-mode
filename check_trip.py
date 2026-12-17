"""Check one trip end to end: train status -> delay -> risk."""
from train_status import get_status, latest_delay
from risk import connection_risk

# Example trip (made up for the demo)
TRIP = {
    "train_no": "16535",
    "arrival": "2026-12-17 21:40",    # train 1 due at the change station
    "departure": "2026-12-17 23:40",  # train 2 leaves
    "platform_change_min": 15,
}

if __name__ == "__main__":
    status = get_status(TRIP["train_no"])
    delay = latest_delay(status)
    level, spare = connection_risk(TRIP["arrival"], TRIP["departure"],
                                   delay, TRIP["platform_change_min"])
    print(f"[{status['source']}] Train {TRIP['train_no']} is {delay} min late")
    print(f"Connection: {level} ({spare} min spare)")