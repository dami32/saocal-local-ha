"""Constants for the SaoCal Local integration."""

from __future__ import annotations

from homeassistant.const import Platform

DOMAIN = "saocal_local"

CONF_BASE_PATH = "base_path"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_PORT = 5333
DEFAULT_BASE_PATH = "/saocal"
DEFAULT_SCAN_INTERVAL = 5
MIN_SCAN_INTERVAL = 2
MAX_SCAN_INTERVAL = 300
REQUEST_TIMEOUT = 5

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]

# Water hardness unit codes (WHU) matching the SYR/SaoCal LEX family.
WHU_UNITS: dict[int, str] = {
    0: "°dH",
    1: "°fH",
    2: "°e",
    3: "mg/l CaCO₃",
    4: "ppm",
    5: "mmol/l",
    6: "mval/l",
}
