"""Data update coordinator for Ami Pod."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import AmiPodApi, AmiPodAuthError, AmiPodError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)

# Commands reach the pod within about 15 to 30 seconds, and the status only
# changes once the pod has confirmed. Until then a status reply can still show
# the old setting, so a changed setting is held for up to PENDING_HOLD seconds
# (the Ami Pod web app holds its own changes for 45 seconds).
REFRESH_AFTER_COMMAND = 30
PENDING_HOLD = 45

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
        # field -> (value we asked for, hold it until this time)
        self._pending: dict[str, tuple[Any, datetime]] = {}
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
        return self._apply_pending(flatten(raw))

    def _apply_pending(self, data: dict[str, Any]) -> dict[str, Any]:
        """Keep showing a just-sent setting until the pod confirms it."""
        now = dt_util.utcnow()
        for key, (value, until) in list(self._pending.items()):
            if data.get(key) == value or now >= until:
                # Confirmed, or the hold expired: trust the pod from now on.
                del self._pending[key]
            else:
                data[key] = value
        if self._pending:
            # Check again just after the hold expires, so a change the pod
            # never accepted doesn't stay on screen.
            wait = (min(u for _, u in self._pending.values()) - now).total_seconds()
            self._schedule_refresh_after_command(max(wait, 0) + 2)
        return data

    async def async_send(
        self, command: Awaitable[None], optimistic: dict[str, Any]
    ) -> None:
        """Send a command, show the expected result now, and re-check later."""
        try:
            await command
        except AmiPodError as err:
            raise HomeAssistantError(str(err)) from err

        until = dt_util.utcnow() + timedelta(seconds=PENDING_HOLD)
        for key, value in optimistic.items():
            self._pending[key] = (value, until)
        self.raw = {**self.raw, **optimistic}
        self.async_set_updated_data({**(self.data or {}), **optimistic})
        self._schedule_refresh_after_command(REFRESH_AFTER_COMMAND)

    @callback
    def _schedule_refresh_after_command(self, delay: float) -> None:
        self._cancel_pending_refresh()

        async def _refresh(_now: Any) -> None:
            self._cancel_refresh = None
            await self.async_request_refresh()

        self._cancel_refresh = async_call_later(self.hass, delay, _refresh)

    @callback
    def _cancel_pending_refresh(self) -> None:
        if self._cancel_refresh is not None:
            self._cancel_refresh()
            self._cancel_refresh = None
