"""Config flow for the SaoCal Local integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    SaoCalConnectionError,
    SaoCalInvalidResponseError,
    SaoCalLocalApiClient,
    normalize_base_path,
)
from .const import (
    CONF_BASE_PATH,
    CONF_SCAN_INTERVAL,
    DEFAULT_BASE_PATH,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    REQUEST_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)


def _build_user_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    """Build the UI form schema for setup and reconfigure steps.

    Uses Home Assistant selectors so numeric inputs render with bounds/units
    and text fields render cleanly in the frontend.
    """
    defaults = defaults or {}
    return vol.Schema(
        {
            vol.Required(
                CONF_HOST,
                default=defaults.get(CONF_HOST, ""),
            ): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
            ),
            vol.Required(
                CONF_PORT,
                default=defaults.get(CONF_PORT, DEFAULT_PORT),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=65535,
                    step=1,
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
            vol.Required(
                CONF_BASE_PATH,
                default=defaults.get(CONF_BASE_PATH, DEFAULT_BASE_PATH),
            ): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.TEXT)
            ),
            vol.Required(
                CONF_SCAN_INTERVAL,
                default=defaults.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=MIN_SCAN_INTERVAL,
                    max=MAX_SCAN_INTERVAL,
                    step=1,
                    unit_of_measurement="s",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
        }
    )


def _clean_entry_data(user_input: dict[str, Any]) -> dict[str, Any]:
    """Normalize form values before storing them in the config entry."""
    return {
        CONF_HOST: str(user_input[CONF_HOST]).strip(),
        CONF_PORT: int(user_input[CONF_PORT]),
        CONF_BASE_PATH: normalize_base_path(str(user_input[CONF_BASE_PATH])),
        CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
    }


class SaoCalConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SaoCal Local."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Create the options flow for runtime settings (e.g. scan interval)."""
        return SaoCalOptionsFlow(config_entry)

    async def _async_validate_connection(
        self, user_input: dict[str, Any]
    ) -> tuple[dict[str, Any], dict[str, str]]:
        """Validate user input by calling the device /get/all endpoint."""
        errors: dict[str, str] = {}
        host = str(user_input[CONF_HOST]).strip()
        port = int(user_input[CONF_PORT])
        base_path = normalize_base_path(str(user_input[CONF_BASE_PATH]))

        if not host:
            errors["base"] = "cannot_connect"
            return {}, errors

        client = SaoCalLocalApiClient(
            session=async_get_clientsession(self.hass),
            host=host,
            port=port,
            base_path=base_path,
            request_timeout=REQUEST_TIMEOUT,
        )

        _LOGGER.debug("Validating connection to SaoCal device at %s", client.url)

        try:
            data = await client.async_get_all()
        except SaoCalConnectionError as err:
            _LOGGER.debug("Config flow connection failed: %s", err)
            errors["base"] = "cannot_connect"
            return {}, errors
        except SaoCalInvalidResponseError as err:
            _LOGGER.debug("Config flow received invalid payload: %s", err)
            errors["base"] = "invalid_response"
            return {}, errors
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unexpected exception during SaoCal Local setup")
            errors["base"] = "unknown"
            return {}, errors

        return data, errors

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial UI step when adding the integration."""
        errors: dict[str, str] = {}

        if user_input is not None:
            data, errors = await self._async_validate_connection(user_input)
            if not errors:
                # Use hardware serial number as unique_id so the same softener
                # cannot be added twice even if its IP address changes later.
                serial = str(data.get("SRN") or data.get("DID")).strip()
                await self.async_set_unique_id(serial)
                self._abort_if_unique_id_configured()

                cleaned_data = _clean_entry_data(user_input)
                model = str(data.get("CNA") or "SaoCal").strip()
                return self.async_create_entry(
                    title=f"{model} ({cleaned_data[CONF_HOST]})",
                    data=cleaned_data,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=_build_user_schema(user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Allow updating IP, port, path, or scan interval without removing entities."""
        reconfigure_entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            data, errors = await self._async_validate_connection(user_input)
            if not errors:
                serial = str(data.get("SRN") or data.get("DID")).strip()
                await self.async_set_unique_id(serial)
                self._abort_if_unique_id_mismatch()

                cleaned_data = _clean_entry_data(user_input)
                model = str(data.get("CNA") or "SaoCal").strip()
                return self.async_update_reload_and_abort(
                    reconfigure_entry,
                    title=f"{model} ({cleaned_data[CONF_HOST]})",
                    data_updates=cleaned_data,
                )

        defaults = user_input or dict(reconfigure_entry.data)
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_build_user_schema(defaults),
            errors=errors,
        )


class SaoCalOptionsFlow(OptionsFlow):
    """Handle options flow for SaoCal Local."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Allow changing the polling interval from the integration Configure menu."""
        if user_input is not None:
            return self.async_create_entry(
                title="",
                data={
                    CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                },
            )

        current_interval = int(
            self._config_entry.options.get(
                CONF_SCAN_INTERVAL,
                self._config_entry.data.get(
                    CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                ),
            )
        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=current_interval,
                    ): selector.NumberSelector(
                        selector.NumberSelectorConfig(
                            min=MIN_SCAN_INTERVAL,
                            max=MAX_SCAN_INTERVAL,
                            step=1,
                            unit_of_measurement="s",
                            mode=selector.NumberSelectorMode.BOX,
                        )
                    ),
                }
            ),
        )
