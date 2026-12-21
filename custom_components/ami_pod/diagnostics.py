"""Diagnostics for Ami Pod. The Ami Pod Key is always redacted."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant

from .coordinator import AmiPodConfigEntry

TO_REDACT = {CONF_API_KEY, "api_key", "apiKey", "token", "key", "serial", "email"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: AmiPodConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data
    return {
        "entry": async_redact_data(entry.as_dict(), TO_REDACT),
        "last_update_success": coordinator.last_update_success,
        "status": async_redact_data(coordinator.raw, TO_REDACT),
    }
