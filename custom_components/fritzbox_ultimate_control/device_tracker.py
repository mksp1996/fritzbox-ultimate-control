from __future__ import annotations

from homeassistant.components.device_tracker import ScannerEntity
from homeassistant.core import callback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


def _mac(device: dict) -> str | None:
    for field in ("NewMACAddress", "NewPhysAddress", "MACAddress", "mac_address", "mac"):
        value = device.get(field)
        if value and str(value).strip().lower() not in ("unknown", "none", "00:00:00:00:00:00"):
            return str(value).strip().lower()
    return None


def _all_devices(data: dict) -> list[dict]:
    """Combine TR-064 hosts and the richer WLAN device inventory by MAC."""
    devices = {}
    for host in data.get("hosts", []):
        mac = _mac(host)
        if mac:
            devices[mac] = dict(host)
    for wlan in data.get("wlan_devices", []):
        mac = _mac(wlan)
        if mac:
            devices.setdefault(mac, {}).update(wlan)
    return list(devices.values())


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    known_macs: set[str] = set()

    @callback
    def add_new_hosts():
        new_entities = []
        for device in _all_devices(coordinator.data or {}):
            mac = _mac(device)
            if not mac or mac in known_macs:
                continue
            known_macs.add(mac)
            new_entities.append(FritzHostTracker(coordinator, entry, device))
        if new_entities:
            async_add_entities(new_entities)

    add_new_hosts()
    entry.async_on_unload(coordinator.async_add_listener(add_new_hosts))


class FritzHostTracker(CoordinatorEntity, ScannerEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, device: dict):
        super().__init__(coordinator)
        self._device = device
        self._mac = _mac(device)
        normalized = "".join(char for char in self._mac if char.isalnum())
        self._attr_unique_id = f"{entry.entry_id}_{normalized}"
        self._attr_mac_address = self._mac
        self._attr_hostname = device.get("NewHostName") or device.get("name") or f"Netzwerkgerät {self._mac}"
        self._attr_name = (
            device.get("NewHostName") or device.get("name") or f"Netzwerkgerät {self._mac}"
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
        return (
            self._device.get("NewIPAddress")
            or self._device.get("IPAddress")
            or self._device.get("ip")
        )

    @property
    def is_connected(self):
        # Prefer the live TR-064 host flag; WLAN inventory "passive" can
        # describe a remembered client and must not override a live host.
        value = self._device.get("NewActive", self._device.get("Active"))
        if value is not None:
            if isinstance(value, str):
                normalized = value.strip().lower()
                if normalized in ("1", "true", "yes", "connected", "active"):
                    return True
                if normalized in ("0", "false", "no", "disconnected", "inactive"):
                    return False
                return None
            return bool(value)
        device_type = str(self._device.get("type", "")).lower()
        if device_type == "active" or device_type == "repeater":
            return True
        if device_type == "passive":
            return False
        return None

    @property
    def extra_state_attributes(self):
        attrs = {
            "interface_type": self._device.get("NewInterfaceType"),
            "address_source": self._device.get("NewAddressSource"),
            "lease_time_remaining": self._device.get("NewLeaseTimeRemaining"),
            "host_index": self._device.get("_index"),
        }
        if self._device.get("type"):
            attrs["device_type"] = self._device["type"]
        bands = self._device.get("bands")
        if isinstance(bands, dict):
            attrs["wlan_bands"] = bands
        return attrs

    @callback
    def _handle_coordinator_update(self) -> None:
        for device in _all_devices(self.coordinator.data or {}):
            if _mac(device) == self._mac:
                self._device = device
                self._attr_name = (
                    device.get("NewHostName") or device.get("name")
                    or f"Netzwerkgerät {self._mac}"
                )
                break
        super()._handle_coordinator_update()
