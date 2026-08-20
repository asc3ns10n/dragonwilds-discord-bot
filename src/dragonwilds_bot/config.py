from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from os import environ


class ConfigError(ValueError):
    """Raised when configuration is missing or unsafe."""


def _required(environment: Mapping[str, str], key: str) -> str:
    value = environment.get(key, "").strip()
    if not value:
        raise ConfigError(f"{key} is required")
    return value


def _non_negative_int(environment: Mapping[str, str], key: str, default: int) -> int:
    raw_value = environment.get(key, str(default)).strip()
    try:
        value = int(raw_value)
    except ValueError as error:
        raise ConfigError(f"{key} must be an integer") from error
    if value < 0:
        raise ConfigError(f"{key} must be zero or greater")
    return value


def _positive_snowflake(environment: Mapping[str, str], key: str) -> int:
    raw_value = _required(environment, key)
    try:
        value = int(raw_value)
    except ValueError as error:
        raise ConfigError(f"{key} must be a Discord ID") from error
    if value <= 0:
        raise ConfigError(f"{key} must be a positive Discord ID")
    return value


def _snowflake_list(environment: Mapping[str, str], key: str) -> frozenset[int]:
    ids: set[int] = set()
    for raw_id in environment.get(key, "").split(","):
        if not raw_id.strip():
            continue
        try:
            discord_id = int(raw_id.strip())
        except ValueError as error:
            raise ConfigError(f"{key} must contain Discord IDs") from error
        if discord_id <= 0:
            raise ConfigError(f"{key} must contain positive Discord IDs")
        ids.add(discord_id)
    return frozenset(ids)


@dataclass(frozen=True, slots=True)
class Config:
    token: str
    guild_id: int
    channel_id: int
    allowed_user_ids: frozenset[int]
    allowed_role_ids: frozenset[int]
    container_name: str
    docker_socket: str
    restart_timeout_seconds: int
    cooldown_seconds: int

    @classmethod
    def from_environ(cls, environment: Mapping[str, str] = environ) -> Config:
        container_name = environment.get(
            "DRAGONWILDS_CONTAINER_NAME", "runescape-dragonwilds"
        ).strip()
        if not container_name:
            raise ConfigError("DRAGONWILDS_CONTAINER_NAME cannot be empty")
        docker_socket = environment.get("DOCKER_SOCKET", "/var/run/docker.sock").strip()
        if not docker_socket:
            raise ConfigError("DOCKER_SOCKET cannot be empty")

        return cls(
            token=_required(environment, "DISCORD_BOT_TOKEN"),
            guild_id=_positive_snowflake(environment, "DISCORD_GUILD_ID"),
            channel_id=_positive_snowflake(environment, "DISCORD_CHANNEL_ID"),
            allowed_user_ids=_snowflake_list(environment, "DISCORD_ALLOWED_USER_IDS"),
            allowed_role_ids=_snowflake_list(environment, "DISCORD_ALLOWED_ROLE_IDS"),
            container_name=container_name,
            docker_socket=docker_socket,
            restart_timeout_seconds=_non_negative_int(environment, "RESTART_TIMEOUT_SECONDS", 30),
            cooldown_seconds=_non_negative_int(environment, "RESTART_COOLDOWN_SECONDS", 60),
        )
