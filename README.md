# FRITZ!Box Ultimate Control

Custom Home Assistant integration for AVM FRITZ!Box routers using TR-064 and the read-only FRITZ!OS web interface.

## Version 0.5.1

- Router/WAN information and TR-064 host sensors.
- Reads the FRITZ!OS WLAN inventory and creates router-scanner device trackers for known clients and repeaters.
- Client trackers expose MAC address, hostname, IP address and connection status where the router provides it.
- Adds a visible IP-address diagnostic sensor to each WLAN client device.
- Creates per-client, per-band RSSI sensors when the router provides signal values.
- Adds WAN upload/download rates calculated from cumulative byte counters, plus total sent/received byte sensors.
- Configurable polling interval: 30 seconds, 1, 2, 5 or 10 minutes.

## Install

Update the custom repository through HACS, download the update and restart Home Assistant. Use a dedicated FRITZ!Box user and enable TR-064 access for applications on the home network.

## Settings and graphs

Open Settings → Devices & services → FRITZ!Box Ultimate Control → Configure to select the polling interval. WAN rate, device count and WLAN signal entities can be added to History Graph cards. Traffic rates need two successful counter readings after startup.

## Notes

Available fields depend on FRITZ!Box model, FRITZ!OS and enabled services. A router may not provide signal strength or active-state data for every device. This release has not yet been live-tested against the target firmware.
