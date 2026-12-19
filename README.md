# FRITZ!Box Ultimate Control

Custom Home Assistant integration for AVM FRITZ!Box routers using TR-064 and the read-only FRITZ!OS web interface.

## Version 0.5.0

- Router/WAN information and TR-064 host sensors.
- Reads the FRITZ!OS WLAN inventory and creates device trackers for known WLAN clients and repeaters.
- Creates per-client, per-band RSSI sensors when the router provides signal values.
- Adds WAN upload/download rates calculated from the router's cumulative byte counters, plus total sent/received byte sensors.
- Device-count, WLAN signal and traffic sensors are numeric measurement entities suitable for Home Assistant history and graphs.
- Configurable polling interval: 30 seconds, 1, 2, 5 or 10 minutes.
- Generic advanced `fritzbox_ultimate_control.call_action` service.

## Install

Update the custom repository through HACS, download the update and restart Home Assistant. Add it under Settings → Devices & services.

Use a dedicated FRITZ!Box user and enable TR-064 access for applications on the home network.

## Settings

Open Settings → Devices & services → FRITZ!Box Ultimate Control → Configure to select the polling interval. The integration reloads automatically after saving.

## Graphs

Add the WAN Upload Rate, WAN Download Rate and WLAN signal entities to a History Graph card or view their history in the entity detail. Traffic rates require two successful counter readings; allow at least two polling cycles after startup. Total byte counters are cumulative.

## Notes

WAN traffic counters and WLAN signal fields depend on FRITZ!Box model, FRITZ!OS and enabled services. A router may not provide RSSI for every known WLAN device or band. This release has not yet been live-tested against the target firmware.
