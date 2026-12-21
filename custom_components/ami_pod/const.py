"""Constants for the Ami Pod integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "ami_pod"
NAME: Final = "Ami Pod"
MANUFACTURER: Final = "Ami Pod"

API_BASE_URL: Final = "https://amipodbe.simpleapps.co.za/webhook/amipod/api/v1"
STATUS_PATH: Final = "/status"

CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_POD_NAME: Final = "pod_name"  # last pod name used as the entry title
DEFAULT_SCAN_INTERVAL: Final = 60  # seconds
MIN_SCAN_INTERVAL: Final = 15
MAX_SCAN_INTERVAL: Final = 3600

REQUEST_TIMEOUT: Final = 20  # seconds

DEFAULT_UPDATE_INTERVAL: Final = timedelta(seconds=DEFAULT_SCAN_INTERVAL)
