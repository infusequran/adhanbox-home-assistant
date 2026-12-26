"""Talks to the Adhan Box's local API (read-only, no pairing needed)."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import API, LONG_POLL_TIMEOUT


class AdhanBoxError(Exception):
    """The box did not answer, or answered something else than an Adhan Box."""


class AdhanBoxClient:
    """The two public endpoints: /hello (who are you) and /display (what to show, live)."""

    def __init__(self, session: aiohttp.ClientSession, host: str, port: int) -> None:
        self._session = session
        self.host = host
        self.port = port

    @property
    def base(self) -> str:
        return f"http://{self.host}:{self.port}{API}"

    async def hello(self) -> dict[str, Any]:
        data = await self._get("/hello", None, 10)
        if data.get("model") != "AdhanBox" or not data.get("device_id"):
            raise AdhanBoxError("not an Adhan Box")
        return data

    async def display(self, since: str | None) -> dict[str, Any]:
        """The display state; with `since`, waits (up to 20 s on the box) until it changes."""
        params = {"since": since} if since else None
        data = await self._get("/display", params, LONG_POLL_TIMEOUT)
        if not data.get("ok"):
            raise AdhanBoxError("bad answer")
        return data

    async def _get(self, path: str, params: dict[str, str] | None, timeout: float) -> dict[str, Any]:
        try:
            async with self._session.get(
                self.base + path,
                params=params,
                timeout=aiohttp.ClientTimeout(total=timeout),
            ) as resp:
                if resp.status != 200:
                    raise AdhanBoxError(f"HTTP {resp.status}")
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise AdhanBoxError(str(err) or type(err).__name__) from err
