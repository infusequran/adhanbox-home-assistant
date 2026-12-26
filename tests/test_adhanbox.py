"""The integration against a fake box: setup, sensors, live adhan, events, config flow."""

import asyncio
from datetime import datetime
from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.util import dt as dt_util
from ipaddress import ip_address
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_capture_events

from custom_components.adhanbox.api import AdhanBoxError
from custom_components.adhanbox.const import DOMAIN, EVENT_ADHAN_ENDED, EVENT_ADHAN_STARTED
from custom_components.adhanbox.coordinator import next_prayer

from .conftest import state


async def setup(hass):
    entry = MockConfigEntry(domain=DOMAIN, unique_id="AB-12AB34", data={CONF_HOST: "10.0.0.5", CONF_PORT: 8080})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def settle(hass):
    for _ in range(5):
        await asyncio.sleep(0)
    await hass.async_block_till_done()


async def test_sensors_and_live_adhan(hass: HomeAssistant, box):
    await hass.config.async_set_time_zone("Europe/Zurich")
    started = async_capture_events(hass, EVENT_ADHAN_STARTED)
    ended = async_capture_events(hass, EVENT_ADHAN_ENDED)
    entry = await setup(hass)

    assert hass.states.get("sensor.adhan_box_fajr").state.endswith(":10:00+00:00")
    assert hass.states.get("sensor.adhan_box_sunrise").state.endswith(":50:00+00:00")
    assert hass.states.get("sensor.adhan_box_hijri_date").state == "5 Rajab 1448"
    assert hass.states.get("sensor.adhan_box_playing").state == "none"
    assert hass.states.get("binary_sensor.adhan_box_adhan").state == "off"
    assert hass.states.get("sensor.adhan_box_next_prayer").state in ("fajr", "dhuhr", "asr", "maghrib", "isha")

    box.push(state("v2", adhan=True))
    await settle(hass)
    s = hass.states.get("binary_sensor.adhan_box_adhan")
    assert s.state == "on" and s.attributes["title"] == "Adhan Asr"
    assert len(started) == 1 and started[0].data["box_id"] == "AB-12AB34"

    box.push(state("v3", now={"type": "quran", "title": "Al-Kahf", "surah": 18, "verse": 3, "verse_text": {"ar": "x", "fr": "y"}}))
    await settle(hass)
    assert hass.states.get("binary_sensor.adhan_box_adhan").state == "off"
    assert len(ended) == 1
    p = hass.states.get("sensor.adhan_box_playing")
    assert p.state == "quran" and p.attributes["surah"] == 18 and p.attributes["verse_fr"] == "y"

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_unreachable_then_back(hass: HomeAssistant, box):
    await setup(hass)
    with patch("custom_components.adhanbox.coordinator.RETRY_DELAY", 0):
        box.up = False
        box.push(state("v2"))
        for _ in range(10):
            await settle(hass)
        assert hass.states.get("sensor.adhan_box_playing").state == "unavailable"
        box.up = True
        box.push(state("v3"))
        for _ in range(10):
            await settle(hass)
        assert hass.states.get("sensor.adhan_box_playing").state == "none"


def test_next_prayer_after_isha():
    tz = dt_util.get_time_zone("Europe/Zurich")
    now = datetime(2026, 12, 26, 22, 0, tzinfo=tz)
    key, at = next_prayer(state("v"), now)
    assert key == "fajr" and at.day == 27 and at.hour == 6


async def test_user_flow(hass: HomeAssistant, box):
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["type"] is FlowResultType.FORM
    with patch("custom_components.adhanbox.async_setup_entry", return_value=True):
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_HOST: "10.0.0.5", CONF_PORT: 8080})
    assert r["type"] is FlowResultType.CREATE_ENTRY and r["result"].unique_id == "AB-12AB34"


async def test_user_flow_cannot_connect(hass: HomeAssistant):
    with patch("custom_components.adhanbox.api.AdhanBoxClient.hello", side_effect=AdhanBoxError("x")):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_HOST: "10.0.0.9"})
    assert r["errors"] == {"base": "cannot_connect"}


def zc(host):
    return ZeroconfServiceInfo(
        ip_address=ip_address(host), ip_addresses=[ip_address(host)], hostname="adhanbox.local.", name="Adhan Box AB-12AB34._adhanbox._tcp.local.",
        port=8080, type="_adhanbox._tcp.local.", properties={"id": "AB-12AB34"},
    )


async def test_zeroconf_flow_and_new_address(hass: HomeAssistant, box):
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=zc("10.0.0.5"))
    assert r["type"] is FlowResultType.FORM and r["step_id"] == "zeroconf_confirm"
    with patch("custom_components.adhanbox.async_setup_entry", return_value=True):
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
        assert r["type"] is FlowResultType.CREATE_ENTRY
        # Same box, new DHCP address: the entry follows it.
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=zc("10.0.0.77"))
    assert r["type"] is FlowResultType.ABORT and r["reason"] == "already_configured"
    assert hass.config_entries.async_entries(DOMAIN)[0].data[CONF_HOST] == "10.0.0.77"
