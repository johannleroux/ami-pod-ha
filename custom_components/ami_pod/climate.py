"""Thermostat control for Ami Pod: Off / Heat / Cool / Filter only and target."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .coordinator import AmiPodConfigEntry, AmiPodCoordinator
from .entity import AmiPodBaseEntity

MIN_TARGET = 1  # 0 is reserved by Ami Pod for Filter Only
MAX_TARGET = 45
DEFAULT_TARGET = {"hot": 38, "cold": 15}

MODE_TO_DIRECTION = {HVACMode.HEAT: "hot", HVACMode.COOL: "cold"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AmiPodConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    if "mode" in coordinator.data or "target" in coordinator.data:
        async_add_entities([AmiPodClimate(coordinator)])


def _as_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return None


class AmiPodClimate(AmiPodBaseEntity, ClimateEntity, RestoreEntity):
    """The Ami Pod as a thermostat.

    Ami Pod has three settings behind this control:
      power      on/off
      direction  hot or cold (the linked heat pump)
      target     0 to 45 degrees, where 0 means Filter Only
    """

    _attr_name = None  # use the device name, e.g. "Siege Hot Tub"
    # Shows HVAC mode "fan_only" as "Filter only" (see strings.json)
    _attr_translation_key = "ami_pod"
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 1
    _attr_precision = 1.0
    _attr_min_temp = MIN_TARGET
    _attr_max_temp = MAX_TARGET
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT, HVACMode.COOL, HVACMode.FAN_ONLY]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    def __init__(self, coordinator: AmiPodCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_climate"
        # Last non-zero target per direction, so leaving Filter Only can
        # return to a sensible temperature.
        self._last_target: dict[str, int] = dict(DEFAULT_TARGET)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            for direction in ("hot", "cold"):
                value = _as_int(last.attributes.get(f"last_{direction}_target"))
                if value and MIN_TARGET <= value <= MAX_TARGET:
                    self._last_target[direction] = value
        self._remember_target()

    def _handle_coordinator_update(self) -> None:
        self._remember_target()
        super()._handle_coordinator_update()

    # ---- state -----------------------------------------------------------

    @property
    def _direction(self) -> str:
        mode = str(self._get("mode") or "hot").lower()
        return "cold" if mode.startswith("c") else "hot"

    @property
    def _target(self) -> int | None:
        return _as_int(self._get("target"))

    @property
    def _filter_only(self) -> bool:
        return bool(self._get("filter_only")) or self._target == 0

    def _remember_target(self) -> None:
        target = self._target
        if target and MIN_TARGET <= target <= MAX_TARGET:
            self._last_target[self._direction] = target

    @property
    def current_temperature(self) -> float | None:
        value = self._get("temperature")
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None

    @property
    def target_temperature(self) -> float | None:
        if self.hvac_mode in (HVACMode.OFF, HVACMode.FAN_ONLY):
            return None
        return self._target

    @property
    def hvac_mode(self) -> HVACMode:
        if not self._get("power"):
            return HVACMode.OFF
        if self._filter_only:
            return HVACMode.FAN_ONLY
        return HVACMode.COOL if self._direction == "cold" else HVACMode.HEAT

    @property
    def hvac_action(self) -> HVACAction | None:
        mode = self.hvac_mode
        if mode == HVACMode.OFF:
            return HVACAction.OFF
        if mode == HVACMode.FAN_ONLY:
            return HVACAction.FAN
        current, target = self.current_temperature, self._target
        if current is None or target is None:
            return None
        if mode == HVACMode.HEAT:
            return HVACAction.HEATING if current < target else HVACAction.IDLE
        return HVACAction.COOLING if current > target else HVACAction.IDLE

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "direction": self._direction,
            "last_hot_target": self._last_target["hot"],
            "last_cold_target": self._last_target["cold"],
        }

    # ---- commands --------------------------------------------------------

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        api = self.coordinator.api
        send = self.coordinator.async_send

        if hvac_mode == HVACMode.OFF:
            await send(api.async_set_power(False), {"power": False})
            return

        if hvac_mode == HVACMode.FAN_ONLY:
            await send(api.async_set_target(0), {"target": 0, "filter_only": True})
        elif hvac_mode in MODE_TO_DIRECTION:
            direction = MODE_TO_DIRECTION[hvac_mode]
            if direction != self._direction:
                await send(api.async_set_direction(direction), {"mode": direction})
            if self._filter_only:
                target = self._last_target[direction]
                await send(
                    api.async_set_target(target),
                    {"target": target, "filter_only": False},
                )
        else:
            raise ServiceValidationError(f"Ami Pod does not support mode {hvac_mode}")

        if not self._get("power"):
            await send(api.async_set_power(True), {"power": True})

    async def async_set_temperature(self, **kwargs: Any) -> None:
        if (hvac_mode := kwargs.get(ATTR_HVAC_MODE)) is not None:
            await self.async_set_hvac_mode(hvac_mode)
        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is None:
            return
        target = _as_int(temperature)
        if target is None or not MIN_TARGET <= target <= MAX_TARGET:
            raise ServiceValidationError(
                f"Target must be between {MIN_TARGET} and {MAX_TARGET} °C"
            )
        await self.coordinator.async_send(
            self.coordinator.api.async_set_target(target),
            {"target": target, "filter_only": False},
        )
        self._last_target[self._direction] = target

    async def async_turn_on(self) -> None:
        await self.coordinator.async_send(
            self.coordinator.api.async_set_power(True), {"power": True}
        )

    async def async_turn_off(self) -> None:
        await self.coordinator.async_send(
            self.coordinator.api.async_set_power(False), {"power": False}
        )
