"""Sensor platform for the SaoCal Local integration."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
import logging
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfMass,
    UnitOfPressure,
    UnitOfTime,
    UnitOfVolume,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import WHU_UNITS
from .coordinator import SaoCalConfigEntry, SaoCalDataUpdateCoordinator
from .entity import SaoCalEntity

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class SaoCalSensorEntityDescription(SensorEntityDescription):
    """Describe a SaoCal Local sensor entity.

    To expose an additional field from ``/saocal/get/all``:
    1. Add a ``SaoCalSensorEntityDescription`` entry to ``SENSORS`` below.
    2. Add the matching ``translation_key`` under ``entity.sensor`` in
       ``strings.json``, ``translations/pl.json``, and ``translations/en.json``.
    """

    api_key: str
    value_fn: Callable[[Any], Any] | None = None
    unit_fn: Callable[[dict[str, Any]], str | None] | None = None
    extra_attrs_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None


def _parse_int(value: Any) -> int | None:
    """Safely convert a raw API value to int."""
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _parse_pressure_bar(value: Any) -> float | None:
    """Convert raw tenths-of-bar value (e.g. 40) to bar (4.0)."""
    raw = _parse_int(value)
    if raw is None:
        return None
    return round(raw / 10.0, 1)


def _parse_unix_timestamp(value: Any) -> datetime | None:
    """Convert Unix timestamp (seconds) to UTC datetime."""
    raw = _parse_int(value)
    if raw is None or raw <= 0:
        return None
    return datetime.fromtimestamp(raw, tz=UTC)


def _hardness_unit(data: dict[str, Any]) -> str | None:
    """Resolve water hardness unit from WHU code."""
    code = _parse_int(data.get("WHU"))
    if code is None:
        return None
    return WHU_UNITS.get(code)


def _today_attrs(data: dict[str, Any]) -> dict[str, Any]:
    """Expose hourly breakdown for today's consumption when present."""
    tcg = data.get("TCG")
    if isinstance(tcg, list) and len(tcg) >= 24:
        return {"hourly_liters": tcg[:24]}
    return {}


SENSORS: tuple[SaoCalSensorEntityDescription, ...] = (
    SaoCalSensorEntityDescription(
        key="water_flow",
        translation_key="water_flow",
        api_key="FLO",
        icon="mdi:water-pump",
        native_unit_of_measurement=UnitOfVolumeFlowRate.LITERS_PER_MINUTE,
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="water_remaining",
        translation_key="water_remaining",
        api_key="RES",
        icon="mdi:water",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="resin_capacity",
        translation_key="resin_capacity",
        api_key="CS1",
        icon="mdi:water-percent",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="salt_amount",
        translation_key="salt_amount",
        api_key="SV1",
        icon="mdi:shaker",
        native_unit_of_measurement=UnitOfMass.KILOGRAMS,
        device_class=SensorDeviceClass.WEIGHT,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="salt_weeks",
        translation_key="salt_weeks",
        api_key="SS1",
        icon="mdi:calendar-clock",
        native_unit_of_measurement=UnitOfTime.WEEKS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="salt_days",
        translation_key="salt_days",
        api_key="SD1",
        icon="mdi:calendar-range",
        native_unit_of_measurement=UnitOfTime.DAYS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="days_to_regeneration",
        translation_key="days_to_regeneration",
        api_key="NRD",
        icon="mdi:calendar-refresh",
        native_unit_of_measurement=UnitOfTime.DAYS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="water_pressure",
        translation_key="water_pressure",
        api_key="PRS",
        native_unit_of_measurement=UnitOfPressure.BAR,
        device_class=SensorDeviceClass.PRESSURE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_parse_pressure_bar,
    ),
    SaoCalSensorEntityDescription(
        key="water_today",
        translation_key="water_today",
        api_key="TOF",
        icon="mdi:water-check",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.WATER,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=_parse_int,
        extra_attrs_fn=_today_attrs,
    ),
    SaoCalSensorEntityDescription(
        key="water_yesterday",
        translation_key="water_yesterday",
        api_key="YEF",
        icon="mdi:water-minus",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.WATER,
        state_class=SensorStateClass.TOTAL,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="water_week",
        translation_key="water_week",
        api_key="CWF",
        icon="mdi:calendar-week",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.WATER,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="water_last_week",
        translation_key="water_last_week",
        api_key="LWF",
        icon="mdi:calendar-week-outline",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.WATER,
        state_class=SensorStateClass.TOTAL,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="water_month",
        translation_key="water_month",
        api_key="CMF",
        icon="mdi:calendar-month",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.WATER,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="water_last_month",
        translation_key="water_last_month",
        api_key="LMF",
        icon="mdi:calendar-month-outline",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.WATER,
        state_class=SensorStateClass.TOTAL,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="water_total",
        translation_key="water_total",
        api_key="COF",
        icon="mdi:counter",
        native_unit_of_measurement=UnitOfVolume.LITERS,
        device_class=SensorDeviceClass.WATER,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="incoming_hardness",
        translation_key="incoming_hardness",
        api_key="IWH",
        icon="mdi:water-opacity",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_parse_int,
        unit_fn=_hardness_unit,
    ),
    SaoCalSensorEntityDescription(
        key="outgoing_hardness",
        translation_key="outgoing_hardness",
        api_key="OWH",
        icon="mdi:water-check-outline",
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_parse_int,
        unit_fn=_hardness_unit,
    ),
    SaoCalSensorEntityDescription(
        key="regenerations_total",
        translation_key="regenerations_total",
        api_key="TOR",
        icon="mdi:autorenew",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="regenerations_normal",
        translation_key="regenerations_normal",
        api_key="NOR",
        icon="mdi:check-circle-outline",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="regenerations_incomplete",
        translation_key="regenerations_incomplete",
        api_key="INR",
        icon="mdi:alert-circle-outline",
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        value_fn=_parse_int,
    ),
    SaoCalSensorEntityDescription(
        key="last_regeneration",
        translation_key="last_regeneration",
        api_key="LAR",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_parse_unix_timestamp,
    ),
    SaoCalSensorEntityDescription(
        key="wifi_ssid",
        translation_key="wifi_ssid",
        api_key="WFC",
        icon="mdi:wifi",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
    SaoCalSensorEntityDescription(
        key="ip_address",
        translation_key="ip_address",
        api_key="IPA",
        icon="mdi:ip-network",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SaoCalConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up SaoCal Local sensor entities from a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data or {}

    entities = [
        SaoCalSensor(coordinator, description)
        for description in SENSORS
        if description.api_key in data
    ]
    _LOGGER.debug(
        "Creating %d SaoCal sensor entities (available payload keys: %d)",
        len(entities),
        len(data),
    )
    async_add_entities(entities)


class SaoCalSensor(SaoCalEntity, SensorEntity):
    """Sensor entity representing one SaoCal local telemetry value."""

    entity_description: SaoCalSensorEntityDescription

    def __init__(
        self,
        coordinator: SaoCalDataUpdateCoordinator,
        description: SaoCalSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the current sensor value."""
        raw = (self.coordinator.data or {}).get(self.entity_description.api_key)
        if self.entity_description.value_fn is not None:
            return self.entity_description.value_fn(raw)
        return raw

    @property
    def native_unit_of_measurement(self) -> str | None:
        """Return dynamic unit when unit_fn is provided."""
        if self.entity_description.unit_fn is not None:
            return self.entity_description.unit_fn(self.coordinator.data or {})
        return self.entity_description.native_unit_of_measurement

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra attributes when defined on the description."""
        if self.entity_description.extra_attrs_fn is None:
            return None
        attrs = self.entity_description.extra_attrs_fn(self.coordinator.data or {})
        return attrs or None
