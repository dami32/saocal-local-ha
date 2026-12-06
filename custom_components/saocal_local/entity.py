"""Base entity for the SaoCal Local integration."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_BASE_PATH, DEFAULT_BASE_PATH, DEFAULT_PORT, DOMAIN
from .coordinator import SaoCalDataUpdateCoordinator


class SaoCalEntity(CoordinatorEntity[SaoCalDataUpdateCoordinator]):
    """Base entity attached to the SaoCal controller device."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SaoCalDataUpdateCoordinator,
        entity_key: str,
    ) -> None:
        """Initialize the base entity."""
        super().__init__(coordinator)

        data = coordinator.data or {}
        serial = str(
            data.get("SRN")
            or data.get("DID")
            or coordinator.config_entry.unique_id
            or coordinator.config_entry.entry_id
        ).strip()

        self._attr_unique_id = f"{serial}_{entity_key}"

        manufacturer = str(data.get("MAN") or "Husty").strip()
        model = str(data.get("CNA") or "SaoCal 250").strip()
        ver = str(data.get("VER") or "").strip()
        fir = str(data.get("FIR") or "").strip()
        sw_version = (
            f"{ver} ({fir})" if ver and fir else (ver or fir or None)
        )

        host = coordinator.config_entry.data[CONF_HOST]
        port = coordinator.config_entry.data.get(CONF_PORT, DEFAULT_PORT)
        base_path = coordinator.config_entry.data.get(
            CONF_BASE_PATH, DEFAULT_BASE_PATH
        )

        connections: set[tuple[str, str]] = set()
        mac = data.get("MAC")
        if isinstance(mac, str) and mac.strip():
            connections.add((dr.CONNECTION_NETWORK_MAC, dr.format_mac(mac.strip())))

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            connections=connections,
            manufacturer=manufacturer,
            model=model,
            name=f"{model} ({serial})",
            serial_number=serial,
            sw_version=sw_version,
            configuration_url=f"http://{host}:{port}{base_path}/get/all",
        )
