"""The SaoCal Local integration."""

from __future__ import annotations

import logging

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SaoCalLocalApiClient
from .const import (
    CONF_BASE_PATH,
    DEFAULT_BASE_PATH,
    DEFAULT_PORT,
    PLATFORMS,
    REQUEST_TIMEOUT,
)
from .coordinator import SaoCalConfigEntry, SaoCalDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: SaoCalConfigEntry) -> bool:
    """Set up SaoCal Local from a config entry."""
    host = entry.data[CONF_HOST]
    port = int(entry.data.get(CONF_PORT, DEFAULT_PORT))
    base_path = entry.data.get(CONF_BASE_PATH, DEFAULT_BASE_PATH)

    _LOGGER.debug(
        "Setting up SaoCal Local entry %s (%s:%s%s)",
        entry.entry_id,
        host,
        port,
        base_path,
    )

    client = SaoCalLocalApiClient(
        session=async_get_clientsession(hass),
        host=host,
        port=port,
        base_path=base_path,
        request_timeout=REQUEST_TIMEOUT,
    )

    coordinator = SaoCalDataUpdateCoordinator(hass, entry, client)
    # Perform initial fetch so setup fails cleanly with ConfigEntryNotReady
    # if the softener is offline when Home Assistant boots.
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SaoCalConfigEntry) -> bool:
    """Unload a config entry."""
    _LOGGER.debug("Unloading SaoCal Local entry %s", entry.entry_id)
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(
    hass: HomeAssistant, entry: SaoCalConfigEntry
) -> None:
    """Reload the config entry when options (e.g. scan_interval) change."""
    _LOGGER.debug("Reloading SaoCal Local entry %s after options update", entry.entry_id)
    await hass.config_entries.async_reload(entry.entry_id)
