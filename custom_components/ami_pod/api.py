"""Small async client for the Ami Pod cloud API."""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .const import API_BASE_URL, REQUEST_TIMEOUT, STATUS_PATH


class AmiPodError(Exception):
    """Base error for the Ami Pod API."""


class AmiPodAuthError(AmiPodError):
    """The Ami Pod Key was rejected."""


class AmiPodConnectionError(AmiPodError):
    """The Ami Pod API could not be reached or returned an unexpected reply."""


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

    async def async_get_status(self) -> dict[str, Any]:
        """Return the current status of the Ami Pod as a dictionary."""
        url = f"{self._base_url}{STATUS_PATH}"
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self._session.get(url, headers=self._headers) as resp:
                    if resp.status in (401, 403):
                        raise AmiPodAuthError("Ami Pod Key was rejected")
                    if resp.status >= 400:
                        raise AmiPodConnectionError(
                            f"Ami Pod API returned HTTP {resp.status}"
                        )
                    try:
                        payload = await resp.json(content_type=None)
                    except (aiohttp.ContentTypeError, ValueError) as err:
                        raise AmiPodConnectionError(
                            "Ami Pod API did not return valid JSON"
                        ) from err
        except TimeoutError as err:
            raise AmiPodConnectionError("Timed out talking to Ami Pod") from err
        except aiohttp.ClientError as err:
            raise AmiPodConnectionError(f"Error talking to Ami Pod: {err}") from err

        return normalise_payload(payload)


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
