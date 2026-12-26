"""Fixtures: a fake Adhan Box answering /hello and /display."""

import asyncio
from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    yield


HELLO = {"model": "AdhanBox", "device_id": "AB-12AB34", "fw": "0.8.0", "name": "Adhan Box"}


def state(v, adhan=False, now=None):
    return {
        "ok": True,
        "v": v,
        "alive": True,
        "hijri": "5 Rajab 1448",
        "prayer": {"times": {"fajr": "06:10", "sunrise": "07:50", "dhuhr": "12:20", "asr": "14:30", "maghrib": "16:50", "isha": "18:30"}, "next": ""},
        "adhan": {"playing": adhan, **({"title": "Adhan Asr"} if adhan else {})},
        "now": now or {"type": "adhan" if adhan else "none"},
    }


class FakeBox:
    """/display answers at once without `since`, else waits for push()."""

    def __init__(self):
        self.current = state("v1")
        self.changed = asyncio.Event()
        self.up = True

    def push(self, s):
        self.current = s
        self.changed.set()

    async def hello(self):
        return HELLO

    async def display(self, since):
        from custom_components.adhanbox.api import AdhanBoxError

        if not self.up:
            raise AdhanBoxError("down")
        if since and since == self.current["v"]:
            self.changed.clear()
            try:
                await asyncio.wait_for(self.changed.wait(), 20)
            except asyncio.TimeoutError:
                pass
        if not self.up:
            raise AdhanBoxError("down")
        return dict(self.current)


@pytest.fixture
def box():
    fake = FakeBox()
    with patch("custom_components.adhanbox.api.AdhanBoxClient.hello", side_effect=fake.hello), patch(
        "custom_components.adhanbox.api.AdhanBoxClient.display", side_effect=fake.display
    ):
        yield fake
