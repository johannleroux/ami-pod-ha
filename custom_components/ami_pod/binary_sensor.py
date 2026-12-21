"""Binary sensors for Ami Pod: one per true/false field in the status reply."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import AmiPodConfigEntry
from .entity import AmiPodEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AmiPodConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        AmiPodBinarySensor(coordinator, path)
        for path, value in coordinator.data.items()
        if isinstance(value, bool)
    )


class AmiPodBinarySensor(AmiPodEntity, BinarySensorEntity):
    """An on/off value from the Ami Pod status."""

    @property
    def is_on(self) -> bool | None:
        value = self._value
        return value if isinstance(value, bool) else None
