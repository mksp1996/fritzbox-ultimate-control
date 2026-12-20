from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import EntityCategory, UnitOfDataRate, UnitOfInformation
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    entities = [
        WlanRssiSensor(coordinator, entry, device, band)
        for device in (coordinator.data or {}).get("wlan_devices", [])
        for band in (device.get("bands") or {})
        if isinstance((device.get("bands") or {}).get(band), dict)
        
    ]
    known = {entity.unique_id for entity in entities}

    def add_wlan_rssi_entities():
        new_entities = []
        for device in (coordinator.data or {}).get("wlan_devices", []):
            for band, details in (device.get("bands") or {}).items():
                if not isinstance(details, dict):
                    continue
                candidate = WlanRssiSensor(coordinator, entry, device, band)
                if candidate.unique_id not in known:
                    known.add(candidate.unique_id)
                    new_entities.append(candidate)
        if new_entities:
            async_add_entities(new_entities)

    add_wlan_rssi_entities()
    entry.async_on_unload(coordinator.async_add_listener(add_wlan_rssi_entities))

    def add_device_info_sensors():
        new_entities = []
        for device in (coordinator.data or {}).get("wlan_devices", []):
            mac = str(device.get("mac", "")).lower()
            if not mac:
                continue
            candidate = WlanDeviceInfoSensor(coordinator, entry, device)
            if candidate.unique_id not in known:
                known.add(candidate.unique_id)
                new_entities.append(candidate)
        if new_entities:
            async_add_entities(new_entities)

    add_device_info_sensors()
    entry.async_on_unload(coordinator.async_add_listener(add_device_info_sensors))

    async_add_entities(
        [
            FritzDataSensor(coordinator, entry, "model", "device_info", "NewModelName"),
            FritzDataSensor(coordinator, entry, "firmware", "device_info", "NewSoftwareVersion"),
            FritzDataSensor(coordinator, entry, "hardware_version", "device_info", "NewHardwareVersion"),
            FritzDataSensor(coordinator, entry, "uptime", "device_info", "NewUpTime"),
            FritzDataSensor(coordinator, entry, "wan_link", "wan_common", "NewPhysicalLinkStatus"),
            FritzDataSensor(coordinator, entry, "wan_type", "wan_common", "NewWANAccessType"),
            FritzDataSensor(coordinator, entry, "supported_actions", None, None),
            FritzDataSensor(coordinator, entry, "known_host_count", None, "host_count"),
            FritzDataSensor(coordinator, entry, "host_service_status", None, "host_service_status"),
            FritzDataSensor(coordinator, entry, "known_wlan_device_count", None, "wlan_device_count"),
            FritzDataSensor(coordinator, entry, "wan_upload_rate", "wan_traffic", "upload_rate"),
            FritzDataSensor(coordinator, entry, "wan_download_rate", "wan_traffic", "download_rate"),
            FritzDataSensor(coordinator, entry, "wan_bytes_sent", "wan_traffic", "bytes_sent"),
            FritzDataSensor(coordinator, entry, "wan_bytes_received", "wan_traffic", "bytes_received"),
            FritzDataSensor(coordinator, entry, "wlan_service_status", None, "wlan_service_status"),
        ]
    )


class FritzDataSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, key, section, field):
        super().__init__(coordinator)
        self._key = key
        self._section = section
        self._field = field
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_name = key.replace("_", " ").title()
        if key in {"wan_upload_rate", "wan_download_rate"}:
            self._attr_native_unit_of_measurement = UnitOfDataRate.BYTES_PER_SECOND
            self._attr_device_class = SensorDeviceClass.DATA_RATE
            self._attr_state_class = SensorStateClass.MEASUREMENT
        if key in {"wan_bytes_sent", "wan_bytes_received"}:
            self._attr_native_unit_of_measurement = UnitOfInformation.BYTES
            self._attr_device_class = SensorDeviceClass.DATA_SIZE
            self._attr_state_class = SensorStateClass.TOTAL_INCREASING
        if key in {"known_host_count", "known_wlan_device_count"}:
            self._attr_state_class = SensorStateClass.MEASUREMENT
            self._attr_native_unit_of_measurement = "Geräte"
        if key in {"supported_actions", "host_service_status", "wlan_service_status"}:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": f"FRITZ!Box {entry.data['host']}",
            "manufacturer": "AVM",
        }

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        if self._section is None and self._field is None:
            return f"{len(data.get('available_actions', []))} Aktionen"
        if self._section is None:
            if self._field == "wlan_device_count":
                return len(data.get("wlan_devices", []))
            return data.get(self._field)
        return data.get(self._section, {}).get(self._field)

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        if self._key in {"wan_upload_rate", "wan_download_rate"}:
            return {"note": "Werte werden nach zwei erfolgreichen Messungen berechnet."}
        if self._key == "known_wlan_device_count":
            return {"devices": data.get("wlan_devices", [])}
        if self._key == "wlan_service_status":
            return {"error": data.get("wlan_service_error")}
        if self._key == "known_host_count":
            return {
                "successfully_read": len(data.get("hosts", [])),
                "entry_errors": data.get("host_entry_errors", []),
            }
        if self._key == "host_service_status":
            return {
                "error": data.get("host_service_error"),
                "host_count": data.get("host_count", 0),
                "available_actions": data.get("available_actions", []),
            }
        if self._section is None:
            return {"available_actions": data.get("available_actions", [])}
        return data.get(self._section, {})



class WlanRssiSensor(CoordinatorEntity, SensorEntity):
    """Signal strength sensor for one known WLAN client and radio band."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = "dBm"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry, device: dict, band: str):
        super().__init__(coordinator)
        self._mac = str(device.get("mac", "")).lower()
        self._band = band
        self._device_name = device.get("name") or self._mac or "WLAN-Gerät"
        normalized = "".join(char for char in self._mac if char.isalnum())
        self._attr_unique_id = f"{entry.entry_id}_{normalized}_{band}_rssi"
        band_labels = {"24ghz": "2,4 GHz", "2.4ghz": "2,4 GHz", "5ghz": "5 GHz", "6ghz": "6 GHz"}
        self._attr_name = f"{self._device_name} {band_labels.get(band.lower(), band)} Signal"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id, normalized)},
            "name": self._device_name,
            "manufacturer": "AVM",
        }

    @property
    def native_value(self):
        for device in (self.coordinator.data or {}).get("wlan_devices", []):
            if str(device.get("mac", "")).lower() == self._mac:
                details = (device.get("bands") or {}).get(self._band, {})
                try:
                    return float(details.get("rssi"))
                except (TypeError, ValueError, AttributeError):
                    return None
        return None

class WlanDeviceInfoSensor(CoordinatorEntity, SensorEntity):
    """Expose the current IP address as an entity linked to a WLAN device."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry, device):
        super().__init__(coordinator)
        self._mac = str(device.get("mac", "")).lower()
        self._attr_unique_id = f"{entry.entry_id}_{''.join(ch for ch in self._mac if ch.isalnum())}_ip"
        self._attr_name = "IP-Adresse"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id, "".join(ch for ch in self._mac if ch.isalnum()))},
            "name": device.get("name") or self._mac,
            "manufacturer": "AVM",
        }

    @property
    def native_value(self):
        for device in (self.coordinator.data or {}).get("wlan_devices", []):
            if str(device.get("mac", "")).lower() == self._mac:
                return device.get("ip") or None
        return None
