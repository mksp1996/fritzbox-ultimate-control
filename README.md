# FRITZ!Box Ultimate Control

Custom Home Assistant integration for AVM FRITZ!Box routers using TR-064 and the read-only FRITZ!OS web interface.

## Version 0.4.0

- Config-flow setup and router/WAN information sensors.
- Reads the TR-064 Hosts service and creates device-tracker entities when MAC addresses are returned.
- Reads the FRITZ!OS WLAN device inventory from `data.lua` (known WLAN devices).
- Creates device trackers for known WLAN clients and repeaters, including name, MAC, IP, device type and available 2.4/5 GHz band details.
- Adds diagnostic sensors for host-service and WLAN inventory availability and device counts.
- Generic advanced `fritzbox_ultimate_control.call_action` service.

## Install

Install through HACS as a custom repository (category: Integration), download/update the integration and restart Home Assistant. Add it under Settings → Devices & services.

Enable TR-064 access for applications on the home network in the FRITZ!Box. Use a dedicated FRITZ!Box user with permission to access the web interface.

## Diagnostics

Check the **Known host count**, **Host service status**, **Known WLAN device count** and **WLAN service status** sensors. These indicate whether the router exposes the respective device lists.

The WLAN inventory uses the FRITZ!OS session login and a read-only `data.lua` request. The integration does not save the session ID or WLAN key and does not change router settings.

## Notes

Available fields and actions depend on FRITZ!Box model, FRITZ!OS and enabled services. WLAN inventory access may be unavailable on some firmware versions or user permission configurations. This release has not yet been live-tested against the target FRITZ!Box firmware.
