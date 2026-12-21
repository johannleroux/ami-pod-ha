"""Sensors for Ami Pod: one per numeric or text field in the status reply."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.util import dt as dt_util
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import AmiPodConfigEntry, AmiPodCoordinator
from .entity import DEVICE_FIELDS, AmiPodEntity

MAX_STATE_LENGTH = 255


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_sensor_value(value: Any) -> bool:
    if value is None or isinstance(value, bool):
        return False
    if is_number(value):
        return True
    return isinstance(value, str) and len(value) <= MAX_STATE_LENGTH


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AmiPodConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        AmiPodSensor(coordinator, path, value)
        for path, value in coordinator.data.items()
        if is_sensor_value(value) and path not in DEVICE_FIELDS
    )


class AmiPodSensor(AmiPodEntity, SensorEntity):
    """A single value from the Ami Pod status."""

    def __init__(
        self, coordinator: AmiPodCoordinator, path: str, first_value: Any
    ) -> None:
        super().__init__(coordinator, path)
        if path == "last_seen_at":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            return
        if path == "firmware":
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
            self._attr_icon = "mdi:chip"
            return
        if path == "mode":
            self._attr_icon = "mdi:sun-snowflake-variant"
            return
        if path == "target":
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
            return
        if not is_number(first_value):
            return

        self._attr_state_class = SensorStateClass.MEASUREMENT
        leaf = path.rsplit(".", 1)[-1].lower()
        if "temp" in leaf:
            self._attr_device_class = SensorDeviceClass.TEMPERATURE
            self._attr_native_unit_of_measurement = (
                UnitOfTemperature.FAHRENHEIT
                if leaf.endswith(("_f", "fahrenheit"))
                else UnitOfTemperature.CELSIUS
            )
        elif leaf == "ph" or leaf.endswith(("_ph", ".ph")):
            self._attr_device_class = SensorDeviceClass.PH
        elif "humidity" in leaf:
            self._attr_device_class = SensorDeviceClass.HUMIDITY
            self._attr_native_unit_of_measurement = PERCENTAGE
        elif "battery" in leaf:
            self._attr_device_class = SensorDeviceClass.BATTERY
            self._attr_native_unit_of_measurement = PERCENTAGE

    @property
    def native_value(self) -> Any:
        value = self._value
        if not is_sensor_value(value):
            return None
        if self.device_class == SensorDeviceClass.TIMESTAMP:
            return dt_util.parse_datetime(str(value))
        return value
