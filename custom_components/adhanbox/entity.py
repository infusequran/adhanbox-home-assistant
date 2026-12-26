"""Base entity: one device per box."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import AdhanBoxCoordinator


class AdhanBoxEntity(CoordinatorEntity[AdhanBoxCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: AdhanBoxCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.device_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.device_id)},
            name="Adhan Box",
            manufacturer="Infuse Quran",
            model="Adhan Box",
            serial_number=coordinator.device_id,
            sw_version=coordinator.hello.get("fw"),
        )
