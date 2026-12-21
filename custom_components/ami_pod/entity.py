"""Shared base entity for Ami Pod."""

from __future__ import annotations

import re
from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, NAME
from .coordinator import AmiPodCoordinator


def pretty_name(path: str) -> str:
    """'water.tempCelsius' -> 'Water Temp Celsius'."""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", path)
    text = re.sub(r"[._\-]+", " ", text)
    return " ".join(word.capitalize() for word in text.split())


def slug(path: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", path.lower()).strip("_")


class AmiPodEntity(CoordinatorEntity[AmiPodCoordinator]):
    """An entity bound to one field of the Ami Pod status reply."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: AmiPodCoordinator, path: str) -> None:
        super().__init__(coordinator)
        self._path = path
        entry = coordinator.config_entry
        self._attr_name = pretty_name(path)
        # entry_id stays the same if the Ami Pod Key is replaced later
        self._attr_unique_id = f"{entry.entry_id}_{slug(path)}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=NAME,
            manufacturer=MANUFACTURER,
            model="Ami Pod",
        )

    @property
    def available(self) -> bool:
        return super().available and self._path in (self.coordinator.data or {})

    @property
    def _value(self) -> Any:
        return (self.coordinator.data or {}).get(self._path)
