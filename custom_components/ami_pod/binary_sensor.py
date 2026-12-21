"""Binary sensors for Ami Pod: one per true/false field in the status reply."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import AmiPodConfigEntry
from .coordinator import AmiPodCoordinator
from .entity import DEVICE_FIELDS, AmiPodEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AmiPodConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        AmiPodBinarySensor(coordinator, path)
        for path, value in coordinator.data.items()
        if isinstance(value, bool) and path not in DEVICE_FIELDS
    )


class AmiPodBinarySensor(AmiPodEntity, BinarySensorEntity):
    """An on/off value from the Ami Pod status."""

    def __init__(self, coordinator: AmiPodCoordinator, path: str) -> None:
        super().__init__(coordinator, path)
        if path == "online":
            self._attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        elif path == "power":
            self._attr_device_class = BinarySensorDeviceClass.POWER
        elif path == "filter_only":
            self._attr_icon = "mdi:air-filter"

    @property
    def is_on(self) -> bool | None:
        value = self._value
        return value if isinstance(value, bool) else None
