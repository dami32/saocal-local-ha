"""Async HTTP client for the SaoCal local JSON API (port 5333)."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)


class SaoCalApiError(Exception):
    """Base exception for SaoCal Local API errors."""


class SaoCalConnectionError(SaoCalApiError):
    """Raised when connecting to or reading from the device fails."""


class SaoCalInvalidResponseError(SaoCalApiError):
    """Raised when the device returns an unexpected or malformed payload."""


def normalize_base_path(base_path: str) -> str:
    """Normalize the base path so it starts with '/' and has no trailing '/'."""
    cleaned = base_path.strip()
    if not cleaned:
        return "/saocal"
    if not cleaned.startswith("/"):
        cleaned = f"/{cleaned}"
    return cleaned.rstrip("/") or "/"


def build_get_all_url(host: str, port: int, base_path: str) -> str:
    """Build the full /get/all endpoint URL for a local SaoCal controller."""
    normalized_host = host.strip()
    # IPv6 literals must be bracketed in URL authorities (RFC 3986).
    if ":" in normalized_host and not normalized_host.startswith("["):
        normalized_host = f"[{normalized_host}]"
    path = normalize_base_path(base_path)
    return f"http://{normalized_host}:{port}{path}/get/all"


class SaoCalLocalApiClient:
    """Client communicating with a SaoCal water softener over local HTTP.

    The SaoCal controller exposes an unauthenticated HTTP/1.0 JSON endpoint
    on port 5333 (e.g. ``http://10.5.25.61:5333/saocal/get/all``).
    Unlike cloud-based integrations, all values are read directly over LAN.
    """

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int = 5333,
        base_path: str = "/saocal",
        request_timeout: int = 5,
    ) -> None:
        """Initialize the local API client."""
        self._session = session
        self._host = host.strip()
        self._port = port
        self._base_path = normalize_base_path(base_path)
        self._request_timeout = request_timeout
        self._url = build_get_all_url(self._host, self._port, self._base_path)

    @property
    def url(self) -> str:
        """Return the /get/all endpoint URL."""
        return self._url

    async def async_get_all(self) -> dict[str, Any]:
        """Fetch and validate the full device status payload from /get/all."""
        timeout = aiohttp.ClientTimeout(total=self._request_timeout)
        # Force Connection: close because small embedded HTTP/1.0 servers on
        # water softeners can stall or drop reused keep-alive sockets.
        headers = {
            "Accept": "application/json",
            "Connection": "close",
            "User-Agent": "HomeAssistant-SaoCalLocal/0.1.0",
        }

        _LOGGER.debug("Requesting SaoCal local status from %s", self._url)

        try:
            async with self._session.get(
                self._url,
                headers=headers,
                timeout=timeout,
                allow_redirects=False,
            ) as response:
                _LOGGER.debug(
                    "SaoCal response from %s: HTTP %s", self._url, response.status
                )
                if response.status >= 400:
                    body = await response.text()
                    _LOGGER.debug(
                        "SaoCal error body from %s: %s", self._url, body[:200]
                    )
                    raise SaoCalConnectionError(
                        f"Device returned HTTP {response.status}: {body[:200]}"
                    )

                try:
                    data = await response.json(content_type=None)
                except ValueError as err:
                    raw_text = await response.text()
                    _LOGGER.debug(
                        "SaoCal invalid JSON from %s: %r",
                        self._url,
                        raw_text[:300],
                    )
                    raise SaoCalInvalidResponseError(
                        "Device did not return valid JSON"
                    ) from err

        except (SaoCalConnectionError, SaoCalInvalidResponseError):
            raise
        except asyncio.TimeoutError as err:
            _LOGGER.debug("Timeout (%ss) fetching %s", self._request_timeout, self._url)
            raise SaoCalConnectionError(
                f"Timeout connecting to {self._url}"
            ) from err
        except aiohttp.ClientError as err:
            _LOGGER.debug("aiohttp error fetching %s: %s", self._url, err)
            raise SaoCalConnectionError(
                f"Error communicating with {self._url}: {err}"
            ) from err

        validated = self._validate_payload(data)
        _LOGGER.debug(
            "Parsed SaoCal payload: model=%s serial=%s keys=%d FLO=%s RES=%s RG1=%s",
            validated.get("CNA"),
            validated.get("SRN") or validated.get("DID"),
            len(validated),
            validated.get("FLO"),
            validated.get("RES"),
            validated.get("RG1"),
        )
        return validated

    @staticmethod
    def _validate_payload(data: Any) -> dict[str, Any]:
        """Ensure the payload is a dict representing a SaoCal controller."""
        if not isinstance(data, dict):
            raise SaoCalInvalidResponseError("Response payload is not a JSON object")

        serial = data.get("SRN") or data.get("DID")
        if serial is None or str(serial).strip() == "":
            raise SaoCalInvalidResponseError(
                "Response payload is missing serial number (SRN/DID)"
            )

        return data
