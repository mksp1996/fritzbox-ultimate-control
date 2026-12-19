from __future__ import annotations

import hashlib
import logging
import time
import xml.etree.ElementTree as ET
from datetime import timedelta

import aiohttp
from fritzconnection import FritzConnection
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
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


def _calculate_response(challenge: str, password: str) -> str:
    """Calculate the AVM challenge response (PBKDF2, with legacy MD5 fallback)."""
    if challenge.startswith("2$"):
        _, iter1, salt1, iter2, salt2 = challenge.split("$", 4)
        hash1 = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt1), int(iter1)
        )
        hash2 = hashlib.pbkdf2_hmac(
            "sha256", hash1, bytes.fromhex(salt2), int(iter2)
        )
        return f"{salt2}${hash2.hex()}"
    md5_input = f"{challenge}-{password}".encode("utf-16le")
    return f"{challenge}-{hashlib.md5(md5_input).hexdigest()}"


async def _read_wlan_devices(hass: HomeAssistant, entry: ConfigEntry) -> list[dict]:
    """Read the FRITZ!OS web UI WLAN device list (read-only data.lua request)."""
    base_url = f"http://{entry.data[CONF_HOST]}".rstrip("/")
    session = async_get_clientsession(hass)
    timeout = aiohttp.ClientTimeout(total=20)

    async with session.get(f"{base_url}/login_sid.lua?version=2", timeout=timeout) as response:
        response.raise_for_status()
        login_xml = await response.text()
    root = ET.fromstring(login_xml)
    challenge = root.findtext("Challenge")
    if not challenge:
        raise ValueError("FRITZ!Box hat keine Login-Challenge geliefert")
    sid = root.findtext("SID") or "0000000000000000"

    if sid == "0000000000000000":
        login_data = {
            "username": entry.data[CONF_USERNAME],
            "response": _calculate_response(challenge, entry.data[CONF_PASSWORD]),
        }
        async with session.post(f"{base_url}/login_sid.lua?version=2", data=login_data, timeout=timeout) as response:
            response.raise_for_status()
            login_xml = await response.text()
        sid = ET.fromstring(login_xml).findtext("SID") or "0000000000000000"

    if sid == "0000000000000000":
        raise ValueError("Anmeldung an der FRITZ!Box-Weboberfläche fehlgeschlagen")

    form = {"sid": sid, "page": "wSet", "xhrId": "wlanDevices", "initial": "", "xhr": "1", "useajax": "1"}
    async with session.post(f"{base_url}/data.lua", data=form, timeout=timeout) as response:
        response.raise_for_status()
        payload = await response.json(content_type=None)

    devices = payload.get("data", {}).get("wlanSettings", {}).get("knownWlanDevices", [])
    if not isinstance(devices, list):
        raise ValueError("Unerwartetes Format der WLAN-Geräteliste")
    return [{
        "mac": device.get("mac"), "uid": device.get("uid"),
        "name": device.get("name"), "type": device.get("type"),
        "ip": device.get("ip"), "bands": device.get("bands", {}),
    } for device in devices if isinstance(device, dict)]


def _read_router_data(connection: FritzConnection) -> dict:
    """Read router information and known network hosts (blocking I/O)."""
    result = {
        "available_actions": [], "device_info": {}, "wan_common": {},
        "wan_stats": {}, "hosts": [], "host_count": 0,
        "host_service_status": "Nicht getestet", "host_service_error": None,
        "host_entry_errors": [],
    }
    for key, (service, action) in TR064_READS.items():
        try:
            value = connection.call_action(service, action)
            result[key] = value if isinstance(value, dict) else {"value": value}
            result["available_actions"].append(f"{service}.{action}")
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("TR-064 call %s.%s unavailable: %s", service, action, err)

    try:
        received = connection.call_action("WANCommonIFC1", "GetTotalBytesReceived")
        result["wan_received"] = received if isinstance(received, dict) else {"value": received}
        result["available_actions"].append("WANCommonIFC1.GetTotalBytesReceived")
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("TR-064 receive counter unavailable: %s", err)
    try:
        count_result = connection.call_action("Hosts1", "GetHostNumberOfEntries")
        count = int(count_result.get("NewHostNumberOfEntries", 0))
        result["host_count"] = count
        result["host_service_status"] = "Verfügbar"
        result["available_actions"].append("Hosts1.GetHostNumberOfEntries")
        for index in range(count):
            try:
                host = connection.call_action("Hosts1", "GetGenericHostEntry", arguments={"NewIndex": index})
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
        raise UpdateFailed("Keine unterstützten TR-064-Daten abrufbar. Zugang und TR-064 prüfen.")
    return result


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    connection = await hass.async_add_executor_job(_new_connection, entry)

    previous_counters = {"sent": None, "received": None, "time": None}

    async def async_update_data():
        data = await hass.async_add_executor_job(_read_router_data, connection)
        now = time.monotonic()
        sent_raw = data.get("wan_stats", {}).get("NewTotalBytesSent")
        received_raw = data.get("wan_received", {}).get("NewTotalBytesReceived")
        try:
            sent = int(sent_raw) if sent_raw is not None else None
        except (TypeError, ValueError):
            sent = None
        try:
            received = int(received_raw) if received_raw is not None else None
        except (TypeError, ValueError):
            received = None
        elapsed = now - previous_counters["time"] if previous_counters["time"] else None
        data["wan_traffic"] = {
            "bytes_sent": sent,
            "bytes_received": received,
            "upload_rate": max(0, sent - previous_counters["sent"]) / elapsed
                if sent is not None and previous_counters["sent"] is not None and elapsed and sent >= previous_counters["sent"] else None,
            "download_rate": max(0, received - previous_counters["received"]) / elapsed
                if received is not None and previous_counters["received"] is not None and elapsed and received >= previous_counters["received"] else None,
        }
        if sent is not None or received is not None:
            previous_counters.update({"sent": sent, "received": received, "time": now})
        try:
            data["wlan_devices"] = await _read_wlan_devices(hass, entry)
            data["wlan_service_status"] = "Verfügbar"
            data["wlan_service_error"] = None
        except Exception as err:  # noqa: BLE001 - optional source
            data["wlan_devices"] = []
            data["wlan_service_status"] = "Fehler"
            data["wlan_service_error"] = str(err)
            _LOGGER.warning("FRITZ!Box WLAN-Geräteliste nicht lesbar: %s", err)
        return data

    coordinator = DataUpdateCoordinator(
        hass, _LOGGER, name="FRITZ!Box Ultimate Control",
        update_method=async_update_data, update_interval=timedelta(seconds=entry.options.get("scan_interval", 60)),
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {"coordinator": coordinator, "connection": connection}
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))

    async def handle_call_action(call: ServiceCall) -> None:
        service = call.data["service"]
        action = call.data["action"]
        arguments = call.data.get("arguments", {})
        try:
            await hass.async_add_executor_job(connection.call_action, service, action, arguments=arguments)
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


async def _async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
