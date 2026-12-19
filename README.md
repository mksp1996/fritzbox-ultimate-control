# FRITZ!Box Ultimate Control

Custom Home Assistant integration for AVM FRITZ!Box routers using TR-064.

## Version 0.2.0

- Config-flow setup.
- Router and WAN information sensors.
- Reads the TR-064 Hosts service when available.
- Creates Home Assistant device-tracker entities for known hosts, including IP, MAC, name and connection state when supplied by the router.
- Generic advanced `fritzbox_ultimate_control.call_action` service.

## Install

Install through HACS as a custom repository (category: Integration), download the integration and restart Home Assistant. Add it under Settings → Devices & services.

Enable TR-064 access for applications on the home network in the FRITZ!Box. Use a dedicated FRITZ!Box user.

## Notes

The available fields and actions depend on FRITZ!Box model, FRITZ!OS and enabled services. Host discovery is read-only in this version. Renaming, blocking and allowing clients are not yet implemented. The integration has not been tested against every firmware variant.
