"""Adding an Adhan Box: found by itself on the Wi-Fi (zeroconf), or by its address."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import AdhanBoxClient, AdhanBoxError
from .const import DEFAULT_PORT, DOMAIN


class AdhanBoxConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        self._port: int = DEFAULT_PORT
        self._device_id: str | None = None

    async def _hello(self, host: str, port: int) -> dict[str, Any]:
        return await AdhanBoxClient(async_get_clientsession(self.hass), host, port).hello()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input.get(CONF_PORT, DEFAULT_PORT)
            try:
                hello = await self._hello(host, port)
            except AdhanBoxError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(hello["device_id"])
                self._abort_if_unique_id_configured(updates={CONF_HOST: host, CONF_PORT: port})
                return self.async_create_entry(
                    title=f"Adhan Box {hello['device_id']}",
                    data={CONF_HOST: host, CONF_PORT: port},
                )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOST): str,
                    vol.Optional(CONF_PORT, default=DEFAULT_PORT): int,
                }
            ),
            errors=errors,
        )

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        host = str(discovery_info.ip_address)
        port = discovery_info.port or DEFAULT_PORT
        if discovery_info.ip_address.version != 4:
            return self.async_abort(reason="not_ipv4")
        try:
            hello = await self._hello(host, port)
        except AdhanBoxError:
            return self.async_abort(reason="cannot_connect")
        await self.async_set_unique_id(hello["device_id"])
        # A box already added that changed address (DHCP): follow it.
        self._abort_if_unique_id_configured(updates={CONF_HOST: host, CONF_PORT: port})
        self._host, self._port, self._device_id = host, port, hello["device_id"]
        self.context["title_placeholders"] = {"name": f"Adhan Box {self._device_id}"}
        return await self.async_step_zeroconf_confirm()

    async def async_step_zeroconf_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title=f"Adhan Box {self._device_id}",
                data={CONF_HOST: self._host, CONF_PORT: self._port},
            )
        self._set_confirm_only()
        return self.async_show_form(
            step_id="zeroconf_confirm",
            description_placeholders={"name": f"Adhan Box {self._device_id}", "host": self._host or ""},
        )
