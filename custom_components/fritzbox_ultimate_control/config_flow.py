from __future__ import annotations

import voluptuous as vol
from fritzconnection import FritzConnection
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD
from homeassistant.core import HomeAssistant

from .const import CONF_HOST, CONF_USERNAME, DEFAULT_HOST, DOMAIN


async def _validate(hass: HomeAssistant, data: dict) -> None:
    def test():
        connection = FritzConnection(
            address=data[CONF_HOST],
            user=data[CONF_USERNAME],
            password=data[CONF_PASSWORD],
            port=49000,
        )
        return connection.call_action("DeviceInfo1", "GetInfo")

    await hass.async_add_executor_job(test)


class FritzUltimateConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                await _validate(self.hass, user_input)
            except Exception:  # noqa: BLE001
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(user_input[CONF_HOST].lower())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"FRITZ!Box ({user_input[CONF_HOST]})",
                    data=user_input,
                )

        schema = vol.Schema({
            vol.Required(CONF_HOST, default=DEFAULT_HOST): str,
            vol.Required(CONF_USERNAME): str,
            vol.Required(CONF_PASSWORD): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry):
        return FritzUltimateOptionsFlow()


class FritzUltimateOptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = self.config_entry.options.get("scan_interval", 60)
        schema = vol.Schema({
            vol.Required("scan_interval", default=current): vol.In({
                30: "30 Sekunden",
                60: "1 Minute",
                120: "2 Minuten",
                300: "5 Minuten",
                600: "10 Minuten",
            })
        })
        return self.async_show_form(step_id="init", data_schema=schema)
