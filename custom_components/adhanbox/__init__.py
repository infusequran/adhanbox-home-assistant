"""The Adhan Box (Infuse Quran) integration: prayer times, the adhan and what the box plays, live over Wi-Fi."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import AdhanBoxClient, AdhanBoxError
from .const import DEFAULT_PORT
from .coordinator import AdhanBoxCoordinator

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]

type AdhanBoxConfigEntry = ConfigEntry[AdhanBoxCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: AdhanBoxConfigEntry) -> bool:
    client = AdhanBoxClient(async_get_clientsession(hass), entry.data[CONF_HOST], entry.data.get(CONF_PORT, DEFAULT_PORT))
    try:
        hello = await client.hello()
    except AdhanBoxError as err:
        raise ConfigEntryNotReady(f"Adhan Box at {client.host} unreachable: {err}") from err
    coordinator = AdhanBoxCoordinator(hass, entry, client, hello)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.start()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AdhanBoxConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
