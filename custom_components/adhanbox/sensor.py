"""Prayer times, the next prayer, the Hijri date and what the box plays."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import AdhanBoxConfigEntry
from .const import PRAYERS, SUNRISE
from .coordinator import AdhanBoxCoordinator, next_prayer, prayer_time
from .entity import AdhanBoxEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: AdhanBoxConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    c = entry.runtime_data
    entities: list[SensorEntity] = [PrayerTimeSensor(c, key) for key in (*PRAYERS, SUNRISE)]
    entities += [NextPrayerSensor(c), NextPrayerTimeSensor(c), HijriSensor(c), PlayingSensor(c)]
    async_add_entities(entities)


class PrayerTimeSensor(AdhanBoxEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: AdhanBoxCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._key = key

    @property
    def native_value(self) -> datetime | None:
        return prayer_time(self.coordinator.data, self._key, dt_util.now())


class NextPrayerSensor(AdhanBoxEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(PRAYERS)

    def __init__(self, coordinator: AdhanBoxCoordinator) -> None:
        super().__init__(coordinator, "next_prayer")

    @property
    def native_value(self) -> str | None:
        n = next_prayer(self.coordinator.data, dt_util.now())
        return n[0] if n else None


class NextPrayerTimeSensor(AdhanBoxEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, coordinator: AdhanBoxCoordinator) -> None:
        super().__init__(coordinator, "next_prayer_time")

    @property
    def native_value(self) -> datetime | None:
        n = next_prayer(self.coordinator.data, dt_util.now())
        return n[1] if n else None


class HijriSensor(AdhanBoxEntity, SensorEntity):
    def __init__(self, coordinator: AdhanBoxCoordinator) -> None:
        super().__init__(coordinator, "hijri_date")

    @property
    def native_value(self) -> str | None:
        h = (self.coordinator.data or {}).get("hijri")
        if isinstance(h, dict):
            h = h.get("text") or h.get("label") or " ".join(str(v) for v in h.values())
        return str(h)[:255] if h else None


class PlayingSensor(AdhanBoxEntity, SensorEntity):
    """What the box plays: none, adhan, quran, dua… with the title, the surah and the verse."""

    def __init__(self, coordinator: AdhanBoxCoordinator) -> None:
        super().__init__(coordinator, "playing")

    @property
    def _now(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get("now") or {}

    @property
    def native_value(self) -> str:
        return str(self._now.get("type") or "none")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        n = self._now
        attrs: dict[str, Any] = {k: n[k] for k in ("title", "subtitle", "surah", "verse", "verses") if k in n}
        if "is_paused" in n:
            attrs["paused"] = bool(n["is_paused"])
        text = n.get("verse_text")
        if isinstance(text, dict):
            attrs.update({f"verse_{lang}": t for lang, t in text.items() if isinstance(t, str)})
        elif isinstance(text, str):
            attrs["verse_text"] = text
        return attrs
