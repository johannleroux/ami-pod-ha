"""The Ami Pod integration."""

from __future__ import annotations

from homeassistant.const import CONF_API_KEY, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import AmiPodApi
from .coordinator import AmiPodConfigEntry, AmiPodCoordinator

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.CLIMATE, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: AmiPodConfigEntry) -> bool:
    """Set up Ami Pod from a config entry."""
    api = AmiPodApi(async_get_clientsession(hass), entry.data[CONF_API_KEY])
    coordinator = AmiPodCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: AmiPodConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_reload_entry(hass: HomeAssistant, entry: AmiPodConfigEntry) -> None:
    """Reload when options (such as the polling interval) change."""
    await hass.config_entries.async_reload(entry.entry_id)
