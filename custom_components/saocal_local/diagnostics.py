"""Diagnostics support for the SaoCal Local integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .coordinator import SaoCalConfigEntry

TO_REDACT = {
    CONF_HOST,
    "MAC",
    "WFC",
    "IPA",
    "DGW",
    "DNS",
    "SRN",
    "DID",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: SaoCalConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    return {
        "entry_data": async_redact_data(dict(entry.data), TO_REDACT),
        "entry_options": dict(entry.options),
        "device_data": async_redact_data(entry.runtime_data.data or {}, TO_REDACT),
    }
