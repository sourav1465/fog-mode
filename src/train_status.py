"""Get a train's running status: live from TrainTrack, or saved replay data."""
import json
import os
import urllib.request
from pathlib import Path

TRAINTRACK_URL = os.getenv("TRAINTRACK_URL") or "http://localhost:8000"
DATA_DIR = Path(__file__).parent / "data"


def get_status(train_no: str) -> dict:
    """Return the train's status. Tries live data first, then replay data."""
    try:
        url = f"{TRAINTRACK_URL}/train/{train_no}"
        with urllib.request.urlopen(url, timeout=10) as response:
            data = json.loads(response.read())
        data["source"] = "live"
    except Exception as error:
        print(f"[info] Live data unavailable ({type(error).__name__}). Using replay data.")
        with open(DATA_DIR / f"sample_{train_no}.json", encoding="utf-8") as f:
            data = json.load(f)
        data["source"] = "replay"
    return data


def delay_to_minutes(delay):
    """Convert a delay like '01:10' into minutes (70)."""
    if not delay:
        return 0
    hours, minutes = delay.split(":")[:2]
    return int(hours) * 60 + int(minutes)


def latest_delay(data: dict) -> int:
    """Delay of the most recent event, in minutes."""
    events = data.get("events", [])
    return delay_to_minutes(events[-1].get("delay")) if events else 0