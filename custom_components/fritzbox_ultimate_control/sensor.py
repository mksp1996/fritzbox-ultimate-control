from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(
        [
            FritzDataSensor(coordinator, entry, "model", "device_info", "NewModelName"),
            FritzDataSensor(coordinator, entry, "firmware", "device_info", "NewSoftwareVersion"),
            FritzDataSensor(
                coordinator, entry, "hardware_version", "device_info", "NewHardwareVersion"
            ),
            FritzDataSensor(coordinator, entry, "uptime", "device_info", "NewUpTime"),
            FritzDataSensor(
                coordinator, entry, "wan_link", "wan_common", "NewPhysicalLinkStatus"
            ),
            FritzDataSensor(
                coordinator, entry, "wan_type", "wan_common", "NewWANAccessType"
            ),
            FritzDataSensor(coordinator, entry, "supported_actions", None, None),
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
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": f"FRITZ!Box {entry.data['host']}",
            "manufacturer": "AVM",
        }

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        if self._section is None:
            return len(data.get("available_actions", []))
        return data.get(self._section, {}).get(self._field)

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        if self._section is None:
            return {"available_actions": data.get("available_actions", [])}
        return data.get(self._section, {})
