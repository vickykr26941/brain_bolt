"""
HTTP transport layer - abstraction for HTTP calls.

Separation of concern: swap implementation (requests, httpx, aiohttp) without changing upper layers.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class Response:
    """Unified response wrapper."""
    status_code: int
    body: dict | list | None
    ok: bool


class Transport(ABC):
    """Abstract HTTP transport. Implement for requests, httpx, etc."""

    @abstractmethod
    def get(self, path: str, headers: dict[str, str] | None = None) -> Response:
        pass

    @abstractmethod
    def post(
        self,
        path: str,
        json: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> Response:
        pass


class RequestsTransport(Transport):
    """Transport implementation using requests."""

    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = None

    def _session_get(self):
        import requests
        if self._session is None:
            self._session = requests.Session()
        return self._session

    def _parse_response(self, r) -> Response:
        try:
            body = r.json()
        except Exception:
            body = None
        return Response(
            status_code=r.status_code,
            body=body,
            ok=200 <= r.status_code < 300,
        )

    def get(self, path: str, headers: dict[str, str] | None = None) -> Response:
        url = f"{self.base_url}{path}"
        r = self._session_get().get(url, headers=headers or {}, timeout=self.timeout)
        return self._parse_response(r)

    def post(
        self,
        path: str,
        json: dict | None = None,
        headers: dict[str, str] | None = None,
    ) -> Response:
        url = f"{self.base_url}{path}"
        r = self._session_get().post(
            url, json=json, headers=headers or {}, timeout=self.timeout
        )
        return self._parse_response(r)
