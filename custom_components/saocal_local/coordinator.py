"""DataUpdateCoordinator for the SaoCal Local integration."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SaoCalApiError, SaoCalLocalApiClient
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

type SaoCalConfigEntry = ConfigEntry[SaoCalDataUpdateCoordinator]


class SaoCalDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Manage fetching SaoCal status updates from the local HTTP API."""

    config_entry: SaoCalConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: SaoCalConfigEntry,
        client: SaoCalLocalApiClient,
    ) -> None:
        """Initialize the coordinator."""
        self.client = client
        scan_interval = int(
            config_entry.options.get(
                CONF_SCAN_INTERVAL,
                config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            )
        )

        super().__init__(
            hass,
            _LOGGER,
            config_entry=config_entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
            always_update=True,
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch latest device state from the local JSON API."""
        try:
            data = await self.client.async_get_all()
        except SaoCalApiError as err:
            _LOGGER.debug("SaoCal update failed for %s: %s", self.client.url, err)
            raise UpdateFailed(str(err)) from err

        _LOGGER.debug(
            "SaoCal coordinator refreshed (%s): FLO=%s RES=%s PRS=%s RG1=%s",
            data.get("SRN") or data.get("DID"),
            data.get("FLO"),
            data.get("RES"),
            data.get("PRS"),
            data.get("RG1"),
        )
        return data
