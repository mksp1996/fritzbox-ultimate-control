from __future__ import annotations

from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


def _host_value(host: dict, *keys: str):
    for key in keys:
        value = host.get(key)
        if value not in (None, ""):
            return value
    return None


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        FritzHostTracker(coordinator, entry, host)
        for host in (coordinator.data or {}).get("hosts", [])
        if _host_value(host, "NewAddress", "NewMACAddress")
    )


class FritzHostTracker(CoordinatorEntity, TrackerEntity):
    _attr_source_type = SourceType.ROUTER
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, host: dict):
        super().__init__(coordinator)
        self._entry = entry
        self._host = host
        mac = str(_host_value(host, "NewAddress", "NewMACAddress")).lower()
        self._mac = mac
        self._attr_unique_id = f"{entry.entry_id}_{mac.replace(':', '').replace('-', '')}"
        self._attr_name = _host_value(host, "NewHostName") or f"Netzwerkgerät {mac}"

    @property
    def mac_address(self):
        return self._mac

    @property
    def ip_address(self):
        return _host_value(self._host, "NewIPAddress")

    @property
    def is_connected(self):
        value = _host_value(self._host, "NewActive")
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes")
        return bool(value)

    @property
    def extra_state_attributes(self):
        return {
            "interface_type": _host_value(self._host, "NewInterfaceType"),
            "address_source": _host_value(self._host, "NewAddressSource"),
            "dhcp_client": _host_value(self._host, "NewDHCPClient"),
            "lease_time_remaining": _host_value(self._host, "NewLeaseTimeRemaining"),
            "host_index": self._host.get("_index"),
        }

    def _handle_coordinator_update(self) -> None:
        mac = self._mac.lower()
        for host in (self.coordinator.data or {}).get("hosts", []):
            host_mac = str(_host_value(host, "NewAddress", "NewMACAddress") or "").lower()
            if host_mac == mac:
                self._host = host
                self._attr_name = _host_value(host, "NewHostName") or f"Netzwerkgerät {mac}"
                break
        super()._handle_coordinator_update()
