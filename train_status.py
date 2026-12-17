"""Get a train's running status: live from TrainTrack, or saved replay data."""
import json
from pathlib import Path

import requests

TRAINTRACK_URL = "http://localhost:8000"
DATA_DIR = Path(__file__).parent / "data"


def get_status(train_no: str) -> dict:
    """Return the train's status. Tries live data first, then replay data."""
    try:
        response = requests.get(f"{TRAINTRACK_URL}/train/{train_no}", timeout=20)
        response.raise_for_status()
        data = response.json()
        data["source"] = "live"
    except Exception as error:
        print(f"[info] Live data unavailable ({type(error).__name__}). Using replay data.")
        with open(DATA_DIR / f"sample_{train_no}.json", encoding="utf-8") as f:
            data = json.load(f)
        data["source"] = "replay"
    return data


def delay_to_minutes(delay: str | None) -> int:
    """Convert a delay like '01:10' into minutes (70)."""
    if not delay:
        return 0
    hours, minutes = delay.split(":")[:2]
    return int(hours) * 60 + int(minutes)


def latest_delay(data: dict) -> int:
    """Delay of the most recent event, in minutes."""
    events = data.get("events", [])
    return delay_to_minutes(events[-1].get("delay")) if events else 0


if __name__ == "__main__":
    status = get_status("16535")
    print(f"Train {status['train_number']} | source: {status['source']}")
    for e in status.get("events", []):
        print(f"  {e.get('type'):8} {e.get('station'):16} delay {e.get('delay')}")
    print(f"Latest delay: {latest_delay(status)} min")