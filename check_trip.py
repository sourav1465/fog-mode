"""Check one trip end to end and alert only when the risk level changes."""
import json
from pathlib import Path

from train_status import get_status, latest_delay
from risk import connection_risk
from telegram_alert import send_alert

STATE_FILE = Path(__file__).parent / "last_risk.json"
ICONS = {"SAFE": "✅", "TIGHT": "⚠️", "MISSED": "❌"}

# Example trip (made up for the demo)
TRIP = {
    "train_no": "16535",
    "arrival": "2026-12-17 21:40",
    "departure": "2026-12-17 23:40",
    "platform_change_min": 15,
}


def load_last_level():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text()).get("level")
    return None


def save_level(level):
    STATE_FILE.write_text(json.dumps({"level": level}))


def check_trip(trip):
    status = get_status(trip["train_no"])
    delay = latest_delay(status)
    level, spare = connection_risk(trip["arrival"], trip["departure"],
                                   delay, trip["platform_change_min"])
    print(f"[{status['source']}] delay {delay} min -> {level} ({spare} min spare)")

    if level != load_last_level():
        send_alert(f"{ICONS[level]} Connection now {level}\n"
                   f"Train {trip['train_no']} is {delay} min late. "
                   f"Spare time: {spare} min.")
        save_level(level)
    else:
        print("No change, no alert.")


if __name__ == "__main__":
    check_trip(TRIP)