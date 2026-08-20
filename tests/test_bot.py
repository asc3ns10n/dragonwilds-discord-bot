from types import SimpleNamespace
from unittest.mock import AsyncMock

from dragonwilds_bot.bot import DragonwildsCommands
from dragonwilds_bot.config import Config
from dragonwilds_bot.docker_client import DockerError


def config() -> Config:
    return Config(
        token="secret",
        guild_id=1,
        channel_id=2,
        allowed_user_ids=frozenset({42}),
        allowed_role_ids=frozenset({3}),
        container_name="runescape-dragonwilds",
        docker_socket="/var/run/docker.sock",
        restart_timeout_seconds=30,
        cooldown_seconds=60,
    )


def interaction() -> SimpleNamespace:
    return SimpleNamespace(
        response=SimpleNamespace(defer=AsyncMock()),
        followup=SimpleNamespace(send=AsyncMock()),
        user=SimpleNamespace(id=42),
    )


async def test_successful_restart_starts_cooldown_when_followup_inspect_fails() -> None:
    docker = SimpleNamespace(
        restart=AsyncMock(),
        inspect=AsyncMock(side_effect=DockerError("status unavailable")),
    )
    commands = DragonwildsCommands(config(), docker)  # type: ignore[arg-type]
    first_interaction = interaction()

    await commands.restart.callback(commands, first_interaction)  # type: ignore[arg-type]

    docker.restart.assert_awaited_once()
    assert commands._last_restart_at is not None
    first_interaction.followup.send.assert_awaited_once_with(
        "The restart succeeded, but its status could not be checked: status unavailable",
        ephemeral=True,
    )

    second_interaction = interaction()
    await commands.restart.callback(commands, second_interaction)  # type: ignore[arg-type]

    docker.restart.assert_awaited_once()
    assert "restarted recently" in second_interaction.followup.send.await_args.args[0]
