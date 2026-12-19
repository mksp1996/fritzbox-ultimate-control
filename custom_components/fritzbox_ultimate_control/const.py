from datetime import timedelta

DOMAIN = "fritzbox_ultimate_control"
PLATFORMS = ["sensor"]
CONF_HOST = "host"
CONF_USERNAME = "username"
CONF_PASSWORD = "password"
DEFAULT_HOST = "fritz.box"
SCAN_INTERVAL = timedelta(seconds=60)

# Optional TR-064 calls vary by FRITZ!OS and enabled router features.
TR064_READS = {
    "device_info": ("DeviceInfo:1", "GetInfo"),
    "wan_common": ("WANCommonInterfaceConfig:1", "GetCommonLinkProperties"),
    "wan_stats": ("WANCommonInterfaceConfig:1", "GetTotalBytesSent"),
}
