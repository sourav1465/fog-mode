"""Decide whether a connection is SAFE, TIGHT or MISSED."""
from datetime import datetime

SAFE_MARGIN_MIN = 30  # more spare time than this counts as SAFE
TIME_FORMAT = "%Y-%m-%d %H:%M"


def connection_risk(arrival: str, departure: str, delay_min: int,
                    platform_change_min: int = 15) -> tuple[str, int]:
    """Return (risk level, spare minutes) for a two-train trip.

    arrival:    when train 1 is due at the change station (no delay)
    departure:  when train 2 leaves the change station
    delay_min:  how late train 1 is running
    """
    gap = (datetime.strptime(departure, TIME_FORMAT)
           - datetime.strptime(arrival, TIME_FORMAT)).total_seconds() / 60
    spare = int(gap - platform_change_min - delay_min)

    if spare > SAFE_MARGIN_MIN:
        return "SAFE", spare
    if spare >= 0:
        return "TIGHT", spare
    return "MISSED", spare


if __name__ == "__main__":
    # Quick checks: a 120-minute gap with different delays
    for delay in (20, 70, 130):
        level, spare = connection_risk("2026-12-17 21:40", "2026-12-17 23:40", delay)
        print(f"Delay {delay:3} min -> {level:6} ({spare} min spare)")