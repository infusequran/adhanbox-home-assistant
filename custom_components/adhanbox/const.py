"""Constants for the Adhan Box integration."""

DOMAIN = "adhanbox"
DEFAULT_PORT = 8080
API = "/api/v1"

# The five daily prayers, in order, as the box names them.
PRAYERS = ("fajr", "dhuhr", "asr", "maghrib", "isha")
PRAYER_NAMES = {
    "fajr": "Fajr",
    "dhuhr": "Dhuhr",
    "asr": "Asr",
    "maghrib": "Maghrib",
    "isha": "Isha",
}

# Not a prayer: a time sensor of its own, never the "next prayer".
SUNRISE = "sunrise"

# Fired on the Home Assistant bus, for automations.
EVENT_ADHAN_STARTED = "adhanbox_adhan_started"
EVENT_ADHAN_ENDED = "adhanbox_adhan_ended"

# The box holds a /display request up to 20 s while nothing changes.
LONG_POLL_TIMEOUT = 30
RETRY_DELAY = 10
