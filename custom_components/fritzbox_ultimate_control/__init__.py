from __future__ import annotations

import logging

from fritzconnection import FritzConnection
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_HOST, CONF_PASSWORD, CONF_USERNAME, DOMAIN, PLATFORMS,
    SCAN_INTERVAL, TR064_READS,
)

_LOGGER = logging.getLogger(__name__)


def _new_connection(entry: ConfigEntry) -> FritzConnection:
    return FritzConnection(
        address=entry.data[CONF_HOST],
        user=entry.data[CONF_USERNAME],
        password=entry.data[CONF_PASSWORD],
        port=49000,
    )


def _read_router_data(connection: FritzConnection) -> dict:
    """Read router information and known network hosts (blocking I/O)."""
    result = {
        "available_actions": [],
        "device_info": {},
        "wan_common": {},
        "wan_stats": {},
        "hosts": [],
        "host_count": 0,
        "host_service_status": "Nicht getestet",
        "host_service_error": None,
        "host_entry_errors": [],
    }

    for key, (service, action) in TR064_READS.items():
        try:
            value = connection.call_action(service, action)
            result[key] = value if isinstance(value, dict) else {"value": value}
            result["available_actions"].append(f"{service}.{action}")
        except Exception as err:  # noqa: BLE001 - optional services vary
            _LOGGER.debug("TR-064 call %s.%s unavailable: %s", service, action, err)

    try:
        count_result = connection.call_action("Hosts1", "GetHostNumberOfEntries")
        count = int(count_result.get("NewHostNumberOfEntries", 0))
        result["host_count"] = count
        result["host_service_status"] = "Verfügbar"
        result["available_actions"].append("Hosts1.GetHostNumberOfEntries")
        for index in range(count):
            try:
                host = connection.call_action(
                    "Hosts1", "GetGenericHostEntry",
                    arguments={"NewIndex": index},
                )
                if not isinstance(host, dict):
                    host = {"raw_result": str(host)}
                host["_index"] = index
                result["hosts"].append(host)
                if "Hosts1.GetGenericHostEntry" not in result["available_actions"]:
                    result["available_actions"].append("Hosts1.GetGenericHostEntry")
            except Exception as err:  # noqa: BLE001
                message = f"Eintrag {index}: {err}"
                result["host_entry_errors"].append(message)
                _LOGGER.warning("FRITZ!Box host entry read failed: %s", message)
    except Exception as err:  # noqa: BLE001
        result["host_service_status"] = "Fehler"
        result["host_service_error"] = str(err)
        _LOGGER.warning("FRITZ!Box Hosts1 service unavailable: %s", err)

    if not result["device_info"] and not result["wan_common"] and not result["hosts"]:
        raise UpdateFailed(
            "Keine unterstützten TR-064-Daten abrufbar. Zugang und TR-064 prüfen."
        )
    return result


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    connection = await hass.async_add_executor_job(_new_connection, entry)

    async def async_update_data():
        return await hass.async_add_executor_job(_read_router_data, connection)

    coordinator = DataUpdateCoordinator(
        hass, _LOGGER, name="FRITZ!Box Ultimate Control",
        update_method=async_update_data, update_interval=SCAN_INTERVAL,
    )
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "coordinator": coordinator, "connection": connection,
    }

    async def handle_call_action(call: ServiceCall) -> None:
        service = call.data["service"]
        action = call.data["action"]
        arguments = call.data.get("arguments", {})
        try:
            await hass.async_add_executor_job(
                connection.call_action, service, action, arguments=arguments
            )
            await coordinator.async_request_refresh()
        except Exception as err:  # noqa: BLE001
            raise HomeAssistantError(f"TR-064-Aktion fehlgeschlagen: {err}") from err

    hass.services.async_register(DOMAIN, "call_action", handle_call_action)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            hass.services.async_remove(DOMAIN, "call_action")
    return unload_ok
