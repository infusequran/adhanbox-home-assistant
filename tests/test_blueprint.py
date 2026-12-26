"""The "pause the TV during the adhan" blueprint: only what plays is paused, only that is resumed."""

import asyncio
from pathlib import Path
import shutil

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import async_mock_service

BP = Path(__file__).parent.parent / "blueprints/automation/adhanbox/pause_media_during_adhan.yaml"
ADHAN = "binary_sensor.adhan_box_adhan"


async def setup(hass, players):
    dest = Path(hass.config.path("blueprints/automation/adhanbox"))
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy(BP, dest / BP.name)
    hass.states.async_set(ADHAN, "off")
    pause = async_mock_service(hass, "media_player", "media_pause")
    play = async_mock_service(hass, "media_player", "media_play")
    assert await async_setup_component(hass, "automation", {"automation": {
        "use_blueprint": {"path": f"adhanbox/{BP.name}", "input": {"adhan": ADHAN, "players": players}}}})
    await hass.async_block_till_done()
    return pause, play


async def step(hass):
    """Lets the automation run up to its wait (block_till_done would wait for the adhan to end)."""
    for _ in range(20):
        await asyncio.sleep(0)


def targets(calls):
    out = []
    for c in calls:
        e = c.data["entity_id"]
        out += e if isinstance(e, list) else [e]
    return sorted(out)


async def test_playing_is_paused_then_resumed(hass: HomeAssistant):
    hass.states.async_set("media_player.salon", "playing")
    hass.states.async_set("media_player.chambre", "paused")   # paused before the adhan: nobody watching
    pause, play = await setup(hass, ["media_player.salon", "media_player.chambre"])

    hass.states.async_set(ADHAN, "on")
    await step(hass)
    assert targets(pause) == ["media_player.salon"]
    hass.states.async_set("media_player.salon", "paused")

    hass.states.async_set(ADHAN, "off")
    await hass.async_block_till_done()
    assert targets(play) == ["media_player.salon"]   # chambre stays paused


async def test_already_paused_never_restarts(hass: HomeAssistant):
    hass.states.async_set("media_player.salon", "paused")
    pause, play = await setup(hass, ["media_player.salon"])
    hass.states.async_set(ADHAN, "on")
    await step(hass)
    hass.states.async_set(ADHAN, "off")
    await hass.async_block_till_done()
    assert pause == [] and play == []


async def test_turned_off_during_adhan_not_resumed(hass: HomeAssistant):
    hass.states.async_set("media_player.salon", "playing")
    pause, play = await setup(hass, ["media_player.salon"])
    hass.states.async_set(ADHAN, "on")
    await step(hass)
    hass.states.async_set("media_player.salon", "off")
    hass.states.async_set(ADHAN, "off")
    await hass.async_block_till_done()
    assert len(pause) == 1 and play == []
