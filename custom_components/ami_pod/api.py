"""Small async client for the Ami Pod Integration API.

Calls (from the Ami Pod Integration API details):
    GET  /status
    POST /power      {"on": true}
    POST /target     {"value": 38}     0 to 45, 0 = Filter Only
    POST /direction  {"mode": "hot"}   "hot" or "cold"

Limits: 30 status reads and 10 commands per minute.
Commands reach the pod within about 15 seconds.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

import aiohttp

from .const import API_BASE_URL, REQUEST_TIMEOUT, STATUS_PATH


class AmiPodError(Exception):
    """Base error for the Ami Pod API."""


class AmiPodAuthError(AmiPodError):
    """The Ami Pod Key was rejected."""


class AmiPodConnectionError(AmiPodError):
    """The Ami Pod API could not be reached or returned an unexpected reply."""


class AmiPodCommandRejected(AmiPodError):
    """A command was refused, usually because the key is read-only."""


class AmiPodRateLimited(AmiPodError):
    """Too many requests in a short time."""


class AmiPodApi:
    """Talks to the Ami Pod API using a per-user Ami Pod Key."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        api_key: str,
        base_url: str = API_BASE_URL,
    ) -> None:
        self._session = session
        self._api_key = api_key.strip()
        self._base_url = base_url.rstrip("/")

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
        }

    async def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> Any:
        url = f"{self._base_url}{path}"
        is_command = method != "GET"
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self._session.request(
                    method, url, headers=self._headers, json=body
                ) as resp:
                    if resp.status in (401, 403):
                        if is_command:
                            raise AmiPodCommandRejected(
                                "Ami Pod refused the command. Your Ami Pod Key may "
                                "be read-only: ask Ami Pod for a 'Read and control' key."
                            )
                        raise AmiPodAuthError("Ami Pod Key was rejected")
                    if resp.status == 429:
                        raise AmiPodRateLimited(
                            "Too many requests to Ami Pod. Wait a minute and try again."
                        )
                    if resp.status >= 400:
                        raise AmiPodConnectionError(
                            f"Ami Pod API returned HTTP {resp.status}"
                        )
                    text = await resp.text()
        except TimeoutError as err:
            raise AmiPodConnectionError("Timed out talking to Ami Pod") from err
        except aiohttp.ClientError as err:
            raise AmiPodConnectionError(f"Error talking to Ami Pod: {err}") from err

        if not text:
            return {}
        try:
            payload = json.loads(text)
        except ValueError as err:
            if is_command:
                return {}
            raise AmiPodConnectionError("Ami Pod API did not return valid JSON") from err

        if isinstance(payload, dict) and payload.get("ok") is False:
            message = payload.get("error") or "request refused"
            if is_command:
                raise AmiPodCommandRejected(f"Ami Pod refused the command: {message}")
            if message in ("unauthorized", "invalid_key", "invalid_session", "forbidden"):
                raise AmiPodAuthError(f"Ami Pod Key was rejected: {message}")
        return payload

    async def async_get_status(self) -> dict[str, Any]:
        """Return the current status of the Ami Pod as a dictionary."""
        return normalise_payload(await self._request("GET", STATUS_PATH))

    async def async_set_power(self, on: bool) -> None:
        """Switch the pod on or off."""
        await self._request("POST", "/power", {"on": on})

    async def async_set_target(self, value: int) -> None:
        """Set the target temperature (0 to 45; 0 means Filter Only)."""
        await self._request("POST", "/target", {"value": int(value)})

    async def async_set_direction(self, mode: str) -> None:
        """Set the heat pump direction: 'hot' or 'cold'."""
        await self._request("POST", "/direction", {"mode": mode})


def normalise_payload(payload: Any) -> dict[str, Any]:
    """Turn whatever the API returns into a dictionary.

    Webhook-style APIs often wrap a single object in a list, so a
    one-item list is unwrapped. Longer lists are keyed by position.
    """
    if isinstance(payload, list):
        if len(payload) == 1 and isinstance(payload[0], dict):
            return payload[0]
        return {str(i): item for i, item in enumerate(payload)}
    if isinstance(payload, dict):
        return payload
    return {"status": payload}
