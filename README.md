# FRITZ!Box Ultimate Control

Initial development build (0.1.1) for FRITZ!Box 5590 Fiber and Home Assistant on Raspberry Pi 5.

## Current scope

- Config-flow setup (host, FRITZ!Box user, password).
- TR-064 connection check.
- Polling sensors for device information and WAN link properties where exposed by the router.
- Best-effort detection of optional TR-064 actions.
- Generic `fritzbox_ultimate_control.call_action` service for advanced TR-064 actions.

> **Development status:** This is an initial foundation, not a complete interface for every FRITZ!OS setting. AVM exposes different actions by model, FRITZ!OS version, enabled feature and provider configuration. Some values (especially passwords) are not readable. The integration does not scrape undocumented web-interface endpoints. It has not yet been tested against the owner's physical FRITZ!Box.

## Install

1. Copy `custom_components/fritzbox_ultimate_control` into `/config/custom_components/`.
2. Restart Home Assistant.
3. Add **FRITZ!Box Ultimate Control** under Settings → Devices & services.
4. Enter the FRITZ!Box LAN address (often `fritz.box` or `192.168.178.1`), a dedicated FRITZ!Box user and its password.
5. Enable TR-064 access for applications in the home network in the FRITZ!Box settings.

## Security

- Use a dedicated FRITZ!Box account with only the permissions needed.
- Keep the repository free of credentials and personal configuration.
- The generic action service can change router settings. Use it carefully.
- Availability and write support depend on the TR-064 service/action implemented by the installed FRITZ!OS.

## Development

Python dependency: `fritzconnection>=1.14.2`.

This project is not affiliated with AVM.
