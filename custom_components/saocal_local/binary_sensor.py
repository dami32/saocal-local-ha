"""Binary sensor platform for the SaoCal Local integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SaoCalConfigEntry, SaoCalDataUpdateCoordinator
from .entity import SaoCalEntity

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class SaoCalBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describe a SaoCal Local binary sensor entity.

    To add another flag from ``/saocal/get/all``, append a description to
    ``BINARY_SENSORS`` and add its ``translation_key`` to ``strings.json``
    and ``translations/*.json``.
    """

    api_key: str
    value_fn: Callable[[Any], bool]


def _is_truthy(value: Any) -> bool:
    """Convert raw numeric/string/bool API flags to bool."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return int(value) > 0
    if isinstance(value, str):
        cleaned = value.strip().lower()
        if cleaned in ("true", "1", "yes", "on"):
            return True
        if cleaned in ("false", "0", "no", "off", ""):
            return False
        try:
            return int(float(cleaned)) > 0
        except ValueError:
            return False
    return False


BINARY_SENSORS: tuple[SaoCalBinarySensorEntityDescription, ...] = (
    SaoCalBinarySensorEntityDescription(
        key="regeneration",
        translation_key="regeneration",
        api_key="RG1",
        icon="mdi:autorenew",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=_is_truthy,
    ),
    SaoCalBinarySensorEntityDescription(
        key="firmware_update",
        translation_key="firmware_update",
        api_key="SFV",
        device_class=BinarySensorDeviceClass.UPDATE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_is_truthy,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SaoCalConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up SaoCal Local binary sensor entities from a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data or {}

    entities = [
        SaoCalBinarySensor(coordinator, description)
        for description in BINARY_SENSORS
        if description.api_key in data
    ]
    _LOGGER.debug("Creating %d SaoCal binary sensor entities", len(entities))
    async_add_entities(entities)


class SaoCalBinarySensor(SaoCalEntity, BinarySensorEntity):
    """Binary sensor entity for SaoCal Local."""

    entity_description: SaoCalBinarySensorEntityDescription

    def __init__(
        self,
        coordinator: SaoCalDataUpdateCoordinator,
        description: SaoCalBinarySensorEntityDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        """Return True if the binary sensor is active."""
        raw = (self.coordinator.data or {}).get(self.entity_description.api_key)
        return self.entity_description.value_fn(raw)
