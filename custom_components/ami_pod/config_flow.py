"""Config flow for Ami Pod: asks each user for their own Ami Pod Key."""

from __future__ import annotations

from collections.abc import Mapping
import hashlib
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import AmiPodApi, AmiPodAuthError, AmiPodConnectionError
from .const import (
    CONF_POD_NAME,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
    NAME,
)

_LOGGER = logging.getLogger(__name__)

KEY_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_KEY): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
    }
)


def _key_id(api_key: str) -> str:
    """Stable, non-reversible id for a key, so the key itself is never used as an id."""
    return hashlib.sha256(api_key.strip().encode()).hexdigest()[:16]


def pod_name(status: Mapping[str, Any]) -> str | None:
    """The pod's name as set in the Ami Pod app, if the status has one."""
    name = status.get("name")
    return name.strip() if isinstance(name, str) and name.strip() else None


async def _validate_key(
    hass: HomeAssistant, api_key: str
) -> tuple[dict[str, str], dict[str, Any]]:
    """Try the key against the API; return (form errors, status)."""
    api = AmiPodApi(async_get_clientsession(hass), api_key)
    try:
        status = await api.async_get_status()
    except AmiPodAuthError:
        return {"base": "invalid_auth"}, {}
    except AmiPodConnectionError:
        return {"base": "cannot_connect"}, {}
    except Exception:  # noqa: BLE001
        _LOGGER.exception("Unexpected error validating Ami Pod Key")
        return {"base": "unknown"}, {}
    return {}, status


class AmiPodConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the Ami Pod setup dialog."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            api_key = user_input[CONF_API_KEY].strip()
            await self.async_set_unique_id(_key_id(api_key))
            self._abort_if_unique_id_configured()

            errors, status = await _validate_key(self.hass, api_key)
            if not errors:
                name = pod_name(status) or NAME
                return self.async_create_entry(
                    title=name, data={CONF_API_KEY: api_key, CONF_POD_NAME: name}
                )

        return self.async_show_form(
            step_id="user", data_schema=KEY_SCHEMA, errors=errors
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start re-authentication when the stored key stops working."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            api_key = user_input[CONF_API_KEY].strip()
            errors, _status = await _validate_key(self.hass, api_key)
            if not errors:
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(),
                    unique_id=_key_id(api_key),
                    data_updates={CONF_API_KEY: api_key},
                )

        return self.async_show_form(
            step_id="reauth_confirm", data_schema=KEY_SCHEMA, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> AmiPodOptionsFlow:
        return AmiPodOptionsFlow()


class AmiPodOptionsFlow(OptionsFlowWithReload):
    """Let the user change how often Ami Pod is polled.

    OptionsFlowWithReload reloads the entry when the options change, so no
    update listener is needed (one would also reload again after re-auth).
    """

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        current = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_INTERVAL, default=current): vol.All(
                    vol.Coerce(int),
                    vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL),
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
