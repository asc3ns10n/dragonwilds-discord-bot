from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import aiohttp


class DockerError(RuntimeError):
    """A safe-to-display Docker operation error."""


@dataclass(frozen=True, slots=True)
class ContainerState:
    name: str
    status: str
    health: str | None


class DockerClient:
    """Minimal Docker API client exposing only inspect and restart operations."""

    def __init__(self, socket_path: str) -> None:
        self._socket_path = socket_path
        self._session: aiohttp.ClientSession | None = None

    async def __aenter__(self) -> DockerClient:
        connector = aiohttp.UnixConnector(path=self._socket_path)
        self._session = aiohttp.ClientSession(
            connector=connector,
            timeout=aiohttp.ClientTimeout(total=15),
        )
        return self

    async def __aexit__(self, *_: object) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None

    async def _request(self, method: str, path: str, **kwargs: Any) -> aiohttp.ClientResponse:
        if self._session is None:
            raise RuntimeError("DockerClient must be used as an async context manager")
        try:
            return await self._session.request(method, f"http://localhost{path}", **kwargs)
        except (aiohttp.ClientError, TimeoutError, OSError) as error:
            raise DockerError("Could not connect to the Docker daemon") from error

    async def inspect(self, container_name: str) -> ContainerState:
        name = quote(container_name, safe="")
        response = await self._request("GET", f"/containers/{name}/json")
        try:
            if response.status != 200:
                raise DockerError(f"Docker inspect failed (HTTP {response.status})")
            try:
                payload = await response.json(content_type=None)
            except (TypeError, ValueError) as error:
                raise DockerError("Docker inspect returned invalid data") from error
        finally:
            response.release()

        if not isinstance(payload, Mapping):
            raise DockerError("Docker inspect returned invalid data")
        state = payload.get("State", {})
        if not isinstance(state, Mapping):
            raise DockerError("Docker inspect returned invalid data")
        health_data = state.get("Health")
        health = health_data.get("Status") if isinstance(health_data, Mapping) else None
        return ContainerState(
            name=str(payload.get("Name", container_name)).removeprefix("/"),
            status=str(state.get("Status", "unknown")),
            health=str(health) if health is not None else None,
        )

    async def restart(self, container_name: str, timeout_seconds: int) -> None:
        name = quote(container_name, safe="")
        response = await self._request(
            "POST",
            f"/containers/{name}/restart",
            params={"t": str(timeout_seconds)},
            timeout=aiohttp.ClientTimeout(total=timeout_seconds + 15),
        )
        try:
            if response.status != 204:
                raise DockerError(f"Docker restart failed (HTTP {response.status})")
        finally:
            response.release()
