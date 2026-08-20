import pytest

from dragonwilds_bot.config import Config, ConfigError


def valid_environment() -> dict[str, str]:
    return {
        "DISCORD_BOT_TOKEN": "secret",
        "DISCORD_GUILD_ID": "123",
        "DISCORD_CHANNEL_ID": "456",
        "DISCORD_ALLOWED_USER_IDS": "1213, 1415",
        "DISCORD_ALLOWED_ROLE_IDS": "789, 1011",
    }


def test_loads_config_and_defaults() -> None:
    config = Config.from_environ(valid_environment())

    assert config.guild_id == 123
    assert config.channel_id == 456
    assert config.allowed_user_ids == frozenset({1213, 1415})
    assert config.allowed_role_ids == frozenset({789, 1011})
    assert config.container_name == "runescape-dragonwilds"
    assert config.restart_timeout_seconds == 30
    assert config.cooldown_seconds == 60


def test_role_list_can_be_empty_for_admin_only_mode() -> None:
    environment = valid_environment() | {
        "DISCORD_ALLOWED_USER_IDS": "",
        "DISCORD_ALLOWED_ROLE_IDS": "",
    }

    assert Config.from_environ(environment).allowed_user_ids == frozenset()
    assert Config.from_environ(environment).allowed_role_ids == frozenset()


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("DISCORD_GUILD_ID", "not-a-number"),
        ("DISCORD_CHANNEL_ID", "0"),
        ("RESTART_TIMEOUT_SECONDS", "-1"),
        ("RESTART_COOLDOWN_SECONDS", "-1"),
    ],
)
def test_rejects_invalid_numeric_values(key: str, value: str) -> None:
    environment = valid_environment() | {key: value}

    with pytest.raises(ConfigError, match=key):
        Config.from_environ(environment)


def test_requires_token() -> None:
    environment = valid_environment()
    del environment["DISCORD_BOT_TOKEN"]

    with pytest.raises(ConfigError, match="DISCORD_BOT_TOKEN"):
        Config.from_environ(environment)


@pytest.mark.parametrize("key", ["DISCORD_ALLOWED_USER_IDS", "DISCORD_ALLOWED_ROLE_IDS"])
def test_rejects_invalid_allowlist_ids(key: str) -> None:
    environment = valid_environment() | {key: "123,not-a-number"}

    with pytest.raises(ConfigError, match=key):
        Config.from_environ(environment)
