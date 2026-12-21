"""Data update coordinator for Ami Pod."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import AmiPodApi, AmiPodAuthError, AmiPodError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

# Commands reach the pod within about 15 seconds; check again after that.
REFRESH_AFTER_COMMAND = 20

type AmiPodConfigEntry = ConfigEntry[AmiPodCoordinator]


def flatten(data: Any, prefix: str = "") -> dict[str, Any]:
    """Flatten nested dicts/lists into {"a.b.0.c": value} for simple values."""
    flat: dict[str, Any] = {}
    if isinstance(data, dict):
        for key, value in data.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            flat.update(flatten(value, path))
    elif isinstance(data, list):
        for index, value in enumerate(data):
            path = f"{prefix}.{index}" if prefix else str(index)
            flat.update(flatten(value, path))
    elif prefix:
        flat[prefix] = data
    return flat


class AmiPodCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls the Ami Pod status endpoint and sends commands.

    ``data`` holds the flattened status: {"path.to.field": value}.
    ``raw`` holds the last reply exactly as the API returned it.
    """

    config_entry: AmiPodConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: AmiPodConfigEntry, api: AmiPodApi
    ) -> None:
        seconds = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=seconds),
        )
        self.api = api
        self.raw: dict[str, Any] = {}
        self._cancel_refresh: Callable[[], None] | None = None
        entry.async_on_unload(self._cancel_pending_refresh)

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            raw = await self.api.async_get_status()
        except AmiPodAuthError as err:
            raise ConfigEntryAuthFailed("Your Ami Pod Key is no longer valid") from err
        except AmiPodError as err:
            raise UpdateFailed(str(err)) from err
        self.raw = raw
        return flatten(raw)

    async def async_send(
        self, command: Awaitable[None], optimistic: dict[str, Any]
    ) -> None:
        """Send a command, show the expected result now, and re-check later."""
        try:
            await command
        except AmiPodError as err:
            raise HomeAssistantError(str(err)) from err

        self.raw = {**self.raw, **optimistic}
        self.async_set_updated_data({**(self.data or {}), **optimistic})
        self._schedule_refresh_after_command()

    @callback
    def _schedule_refresh_after_command(self) -> None:
        self._cancel_pending_refresh()

        async def _refresh(_now: Any) -> None:
            self._cancel_refresh = None
            await self.async_request_refresh()

        self._cancel_refresh = async_call_later(
            self.hass, REFRESH_AFTER_COMMAND, _refresh
        )

    @callback
    def _cancel_pending_refresh(self) -> None:
        if self._cancel_refresh is not None:
            self._cancel_refresh()
            self._cancel_refresh = None
