"""Follows the box live: one long request to /display at a time, answered as soon as something changes."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
import logging
import re
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import AdhanBoxClient, AdhanBoxError
from .const import (
    DOMAIN,
    EVENT_ADHAN_ENDED,
    EVENT_ADHAN_STARTED,
    PRAYER_NAMES,
    PRAYERS,
    RETRY_DELAY,
)

_LOGGER = logging.getLogger(__name__)
_HM = re.compile(r"^(\d{1,2}):(\d{2})")


def prayer_time(data: dict[str, Any] | None, key: str, now: datetime) -> datetime | None:
    """Today's time of one prayer, in Home Assistant's time zone (the box and HA share the home)."""
    times = ((data or {}).get("prayer") or {}).get("times") or {}
    m = _HM.match(str(times.get(key) or ""))
    if not m:
        return None
    return now.replace(hour=int(m[1]), minute=int(m[2]), second=0, microsecond=0)


def next_prayer(data: dict[str, Any] | None, now: datetime) -> tuple[str, datetime] | None:
    """The next prayer from now; after Isha, tomorrow's Fajr (from today's time: a minute or two off at most)."""
    for key in PRAYERS:
        at = prayer_time(data, key, now)
        if at and at > now:
            return key, at
    fajr = prayer_time(data, "fajr", now)
    return ("fajr", fajr + timedelta(days=1)) if fajr else None


def current_prayer(data: dict[str, Any] | None, now: datetime) -> str | None:
    """The last prayer whose time has come (what an adhan that starts now is for)."""
    found = None
    for key in PRAYERS:
        at = prayer_time(data, key, now + timedelta(minutes=1))
        if at and at <= now + timedelta(minutes=1):
            found = key
    return found or ("isha" if prayer_time(data, "isha", now) else None)


class AdhanBoxCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Holds the box's last display state and fires the adhan events."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: AdhanBoxClient, hello: dict[str, Any]) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry, update_interval=None)
        self.client = client
        self.hello = hello
        self.device_id: str = hello["device_id"]
        self._version: str | None = None
        self._adhan = False
        self._unsub_minute = None

    async def _async_update_data(self) -> dict[str, Any]:
        """First fetch (and manual refresh): answers at once, without waiting for a change."""
        try:
            data = await self.client.display(None)
        except AdhanBoxError as err:
            raise UpdateFailed(f"Adhan Box unreachable: {err}") from err
        self._version = data.get("v")
        self._adhan = bool((data.get("adhan") or {}).get("playing"))
        return data

    @callback
    def start(self) -> None:
        """Starts the live follow and a once-a-minute refresh (the next prayer moves with the clock)."""
        assert self.config_entry
        self.config_entry.async_create_background_task(self.hass, self._follow(), f"{DOMAIN}_{self.device_id}_follow")
        self._unsub_minute = async_track_time_change(self.hass, self._minute, second=0)
        self.config_entry.async_on_unload(self._stop_minute)

    @callback
    def _stop_minute(self) -> None:
        if self._unsub_minute:
            self._unsub_minute()
            self._unsub_minute = None

    @callback
    def _minute(self, _now: datetime) -> None:
        if self.data is not None:
            self.async_update_listeners()

    async def _follow(self) -> None:
        failures = 0
        while True:
            asked = time.monotonic()
            try:
                data = await self.client.display(self._version)
            except AdhanBoxError as err:
                failures += 1
                if failures == 2:   # one failure is a blip; two, the box is gone
                    _LOGGER.warning("Adhan Box %s unreachable: %s", self.device_id, err)
                    self.async_set_update_error(err)
                await asyncio.sleep(RETRY_DELAY)
                continue
            if failures >= 2:
                _LOGGER.info("Adhan Box %s is back", self.device_id)
            failures = 0
            if data.get("v") == self._version and self.last_update_success:
                if time.monotonic() - asked < 1:   # a box that answers at once without waiting: don't spin
                    await asyncio.sleep(RETRY_DELAY)
                continue   # nothing new in 20 s: ask again
            self._version = data.get("v")
            self._events(data)
            self.async_set_updated_data(data)

    @callback
    def _events(self, data: dict[str, Any]) -> None:
        adhan = data.get("adhan") or {}
        playing = bool(adhan.get("playing"))
        if playing == self._adhan:
            return
        self._adhan = playing
        prayer = current_prayer(data, dt_util.now())
        event = {
            "box_id": self.device_id,
            "title": adhan.get("title") or "",
            "prayer": prayer,
            "prayer_name": PRAYER_NAMES.get(prayer or "", ""),
        }
        self.hass.bus.async_fire(EVENT_ADHAN_STARTED if playing else EVENT_ADHAN_ENDED, event)
