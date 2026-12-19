# FRITZ!Box Ultimate Control

Custom Home Assistant integration for AVM FRITZ!Box routers using TR-064 and the read-only FRITZ!OS web interface.

## Version 0.4.1

- Router/WAN information and TR-064 host sensors.
- Reads the FRITZ!OS WLAN inventory and creates device trackers for known WLAN clients and repeaters.
- Numeric device-count sensors expose measurement statistics for Home Assistant history and graphs.
- Status and supported-action entities are diagnostic information rather than misleading numeric measurements.
- Configurable polling interval: 30 seconds, 1, 2, 5 or 10 minutes.
- Generic advanced `fritzbox_ultimate_control.call_action` service.

## Install

Update the custom repository through HACS, download the update and restart Home Assistant. Add it under Settings → Devices & services.

Use a dedicated FRITZ!Box user and enable TR-064 access for applications on the home network.

## Settings

Open Settings → Devices & services → FRITZ!Box Ultimate Control → Configure to select the polling interval. The integration reloads automatically after saving.

## Graphs

Home Assistant records numeric measurement entities such as the known host and WLAN device counts. Their history can be viewed in the entity detail or added to a History Graph card. Text/status entities are not meaningful as numeric charts.

## Notes

Available fields depend on FRITZ!Box model, FRITZ!OS and enabled services. WLAN inventory access may be unavailable on some firmware versions or user permission configurations. This release has not yet been live-tested against the target FRITZ!Box firmware.
