"""The adhan, on while it plays: the trigger for pausing the TV, dimming the lights…"""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from . import AdhanBoxConfigEntry
from .coordinator import AdhanBoxCoordinator, current_prayer
from .entity import AdhanBoxEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: AdhanBoxConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([AdhanSensor(entry.runtime_data)])


class AdhanSensor(AdhanBoxEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.SOUND

    def __init__(self, coordinator: AdhanBoxCoordinator) -> None:
        super().__init__(coordinator, "adhan")

    @property
    def _adhan(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get("adhan") or {}

    @property
    def is_on(self) -> bool:
        return bool(self._adhan.get("playing"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        if not self.is_on:
            return {}
        return {"title": self._adhan.get("title") or "", "prayer": current_prayer(self.coordinator.data, dt_util.now())}
