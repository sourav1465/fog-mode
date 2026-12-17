"""Send alerts to your phone through a Telegram bot."""
import json
import os
import urllib.parse
import urllib.request

try:  # on your laptop, read .env; inside Lambda, env vars are set for us
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def send_alert(text: str) -> bool:
    """Send a Telegram message. Returns True if it was delivered."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("[warn] Telegram token or chat ID missing")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode()
    try:
        with urllib.request.urlopen(url, data=body, timeout=10) as response:
            ok = json.loads(response.read()).get("ok", False)
    except Exception as error:
        print(f"[debug] Telegram error: {error}")
        ok = False
    print(f"[alert] sent={ok}")
    return ok


if __name__ == "__main__":
    send_alert("🌫️ Fog Mode: alerts working!")