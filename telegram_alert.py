"""Send alerts to your phone through a Telegram bot."""
import os

import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")


def send_alert(text: str) -> bool:
    """Send a Telegram message. Returns True if it was delivered."""
    if not TOKEN or not CHAT_ID:
        print("[warn] Telegram token or chat ID missing in .env")
        return False
    response = requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": text},
        timeout=15,
    )
    ok = response.json().get("ok", False)
    if not ok:
        print("[debug]", response.json())
    print(f"[alert] sent={ok}")
    return ok


if __name__ == "__main__":
    send_alert("🌫️ Fog Mode (hackathon build): alerts working!")