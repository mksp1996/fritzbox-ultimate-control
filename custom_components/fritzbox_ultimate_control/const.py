from datetime import timedelta

DOMAIN = "fritzbox_ultimate_control"
PLATFORMS = ["sensor", "device_tracker"]
CONF_HOST = "host"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
DEFAULT_HOST = "fritz.box"
SCAN_INTERVAL = timedelta(seconds=60)

# Optional TR-064 calls vary by FRITZ!OS and enabled router features.
TR064_READS = {
    "device_info": ("DeviceInfo1", "GetInfo"),
    "wan_common": ("WANCommonIFC1", "GetCommonLinkProperties"),
    "wan_stats": ("WANCommonIFC1", "GetTotalBytesSent"),
}
