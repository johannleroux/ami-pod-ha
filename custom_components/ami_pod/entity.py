"""Shared base entities for Ami Pod."""

from __future__ import annotations

import re
from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, NAME
from .coordinator import AmiPodCoordinator

# Friendlier names for the fields Ami Pod is known to send.
KNOWN_NAMES = {
    "temperature": "Water temperature",
    "target": "Target temperature",
    "mode": "Direction",
    "power": "Power",
    "filter_only": "Filter only",
    "online": "Online",
    "last_seen_at": "Last seen",
    "firmware": "Firmware",
}

# Fields shown on the device page instead of as entities.
DEVICE_FIELDS = {"name", "ok"}


def pretty_name(path: str) -> str:
    """'water.tempCelsius' -> 'Water Temp Celsius'."""
    if path in KNOWN_NAMES:
        return KNOWN_NAMES[path]
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", path)
    text = re.sub(r"[._\-]+", " ", text)
    return " ".join(word.capitalize() for word in text.split())


def slug(path: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", path.lower()).strip("_")


class AmiPodBaseEntity(CoordinatorEntity[AmiPodCoordinator]):
    """Any Ami Pod entity: shares one device per configured pod."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: AmiPodCoordinator) -> None:
        super().__init__(coordinator)
        entry = coordinator.config_entry
        data = coordinator.data or {}
        pod_name = data.get("name")
        firmware = data.get("firmware")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=pod_name if isinstance(pod_name, str) and pod_name else NAME,
            manufacturer=MANUFACTURER,
            model="Ami Pod",
            sw_version=str(firmware) if firmware is not None else None,
        )

    def _get(self, path: str) -> Any:
        return (self.coordinator.data or {}).get(path)


class AmiPodEntity(AmiPodBaseEntity):
    """An entity bound to one field of the Ami Pod status reply."""

    def __init__(self, coordinator: AmiPodCoordinator, path: str) -> None:
        super().__init__(coordinator)
        self._path = path
        self._attr_name = pretty_name(path)
        # entry_id stays the same if the Ami Pod Key is replaced later
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{slug(path)}"

    @property
    def available(self) -> bool:
        return super().available and self._path in (self.coordinator.data or {})

    @property
    def _value(self) -> Any:
        return self._get(self._path)
