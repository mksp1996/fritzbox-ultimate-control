# FRITZ!Box Ultimate Control

Custom Home Assistant integration for AVM FRITZ!Box routers using TR-064.

## Version 0.3.0

- Config-flow setup and router/WAN information sensors.
- Reads the TR-064 Hosts service and creates device-tracker entities when MAC addresses are returned.
- Adds diagnostic sensors for host-service availability and the number of discovered hosts.
- Exposes host-service errors and per-entry read errors as sensor attributes to make troubleshooting possible.
- Generic advanced `fritzbox_ultimate_control.call_action` service.

## Install

Install through HACS as a custom repository (category: Integration), download the integration and restart Home Assistant. Add it under Settings → Devices & services.

Enable TR-064 access for applications on the home network in the FRITZ!Box. Use a dedicated FRITZ!Box user.

## Diagnostics

After updating, check the **Known host count** and **Host service status** sensors. These show whether the router exposes Hosts:1 and how many entries were read. The integration uses read-only TR-064 calls; it does not change router settings.

## Notes

Available fields and actions depend on FRITZ!Box model, FRITZ!OS and enabled services. The integration has not been tested against every firmware variant.
