import json
from unittest.mock import AsyncMock

import pytest

from dragonwilds_bot.docker_client import ContainerState, DockerClient, DockerError


class FakeResponse:
    def __init__(self, status: int, body: str = "") -> None:
        self.status = status
        self._body = body

    async def json(self, *, content_type: object = None) -> object:
        del content_type
        return json.loads(self._body)

    def release(self) -> None:
        pass


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (
            {"State": {"Status": "running", "Health": {"Status": "healthy"}}, "Name": "/game"},
            ContainerState(name="game", status="running", health="healthy"),
        ),
        (
            {"State": {"Status": "exited"}, "Name": "/game"},
            ContainerState(name="game", status="exited", health=None),
        ),
    ],
)
async def test_inspect_parses_container_state(
    payload: dict[str, object], expected: ContainerState
) -> None:
    client = DockerClient("/var/run/docker.sock")
    client._request = AsyncMock(return_value=FakeResponse(200, json.dumps(payload)))  # type: ignore[method-assign]

    assert await client.inspect("game") == expected


async def test_restart_calls_only_the_named_restart_endpoint() -> None:
    client = DockerClient("/var/run/docker.sock")
    client._request = AsyncMock(return_value=FakeResponse(204))  # type: ignore[method-assign]

    await client.restart("my game/container", timeout_seconds=30)

    client._request.assert_awaited_once_with(
        "POST",
        "/containers/my%20game%2Fcontainer/restart",
        params={"t": "30"},
        timeout=client._request.await_args.kwargs["timeout"],
    )
    assert client._request.await_args.kwargs["timeout"].total == 45


async def test_docker_error_does_not_expose_response_body() -> None:
    client = DockerClient("/var/run/docker.sock")
    client._request = AsyncMock(return_value=FakeResponse(500, "sensitive daemon details"))  # type: ignore[method-assign]

    with pytest.raises(DockerError, match="HTTP 500") as error:
        await client.restart("game", timeout_seconds=30)

    assert "sensitive" not in str(error.value)


@pytest.mark.parametrize("body", ["not-json", "[]", '{"State": "running"}'])
async def test_inspect_wraps_invalid_responses(body: str) -> None:
    client = DockerClient("/var/run/docker.sock")
    client._request = AsyncMock(return_value=FakeResponse(200, body))  # type: ignore[method-assign]

    with pytest.raises(DockerError, match="invalid data"):
        await client.inspect("game")
