from types import SimpleNamespace
from unittest.mock import call, patch

from dragonwilds_bot.launcher import drop_privileges_for_socket


def test_root_process_gets_socket_group_then_drops_privileges() -> None:
    with (
        patch("dragonwilds_bot.launcher.os.getuid", return_value=0),
        patch("dragonwilds_bot.launcher.os.stat", return_value=SimpleNamespace(st_gid=281)),
        patch("dragonwilds_bot.launcher.os.setgroups") as setgroups,
        patch("dragonwilds_bot.launcher.os.setgid") as setgid,
        patch("dragonwilds_bot.launcher.os.setuid") as setuid,
    ):
        drop_privileges_for_socket("/var/run/docker.sock")

    assert [setgroups.call_args, setgid.call_args, setuid.call_args] == [
        call([281, 1000]),
        call(1000),
        call(1000),
    ]


def test_non_root_process_is_unchanged() -> None:
    with (
        patch("dragonwilds_bot.launcher.os.getuid", return_value=1000),
        patch("dragonwilds_bot.launcher.os.stat") as stat,
        patch("dragonwilds_bot.launcher.os.setuid") as setuid,
    ):
        drop_privileges_for_socket("/var/run/docker.sock")

    stat.assert_not_called()
    setuid.assert_not_called()
