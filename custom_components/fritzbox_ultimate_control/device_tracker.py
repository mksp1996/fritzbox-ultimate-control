from __future__ import annotations

from homeassistant.components.device_tracker import SourceType, TrackerEntity
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


def _mac(host: dict) -> str | None:
    for field in ("NewMACAddress", "NewPhysAddress", "MACAddress", "mac_address", "mac"):
        value = host.get(field)
        if value and str(value).strip().lower() not in ("unknown", "none", "00:00:00:00:00:00"):
            return str(value).strip().lower()
    return None


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    known_macs: set[str] = set()

    @callback
    def add_new_hosts():
        new_entities = []
        for host in (coordinator.data or {}).get("hosts", []):
            mac = _mac(host)
            if not mac or mac in known_macs:
                continue
            known_macs.add(mac)
            new_entities.append(FritzHostTracker(coordinator, entry, host))
        if new_entities:
            async_add_entities(new_entities)

    add_new_hosts()
    entry.async_on_unload(coordinator.async_add_listener(add_new_hosts))


class FritzHostTracker(CoordinatorEntity, TrackerEntity):
    _attr_source_type = SourceType.ROUTER
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, host: dict):
        super().__init__(coordinator)
        self._host = host
        self._mac = _mac(host)
        normalized = "".join(char for char in self._mac if char.isalnum())
        self._attr_unique_id = f"{entry.entry_id}_{normalized}"
        self._attr_name = (
            host.get("NewHostName") or host.get("NewHostName") or f"Netzwerkgerät {self._mac}"
        )
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id, normalized)},
            "name": self._attr_name,
            "manufacturer": "AVM",
        }

    @property
    def mac_address(self):
        return self._mac

    @property
    def ip_address(self):
        return self._host.get("NewIPAddress") or self._host.get("IPAddress")

    @property
    def is_connected(self):
        value = self._host.get("NewActive", self._host.get("Active", False))
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "yes", "connected")
        return bool(value)

    @property
    def extra_state_attributes(self):
        return {
            "interface_type": self._host.get("NewInterfaceType"),
            "address_source": self._host.get("NewAddressSource"),
            "lease_time_remaining": self._host.get("NewLeaseTimeRemaining"),
            "host_index": self._host.get("_index"),
            "router_fields": sorted(self._host.keys()),
        }

    @callback
    def _handle_coordinator_update(self) -> None:
        for host in (self.coordinator.data or {}).get("hosts", []):
            if _mac(host) == self._mac:
                self._host = host
                self._attr_name = host.get("NewHostName") or f"Netzwerkgerät {self._mac}"
                break
        super()._handle_coordinator_update()
