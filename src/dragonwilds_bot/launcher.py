from __future__ import annotations

import os

BOT_UID = 1000
BOT_GID = 1000
DEFAULT_DOCKER_SOCKET = "/var/run/docker.sock"


def drop_privileges_for_socket(socket_path: str) -> None:
    """Give the bot socket-group access, then permanently leave root."""
    if os.getuid() != 0:
        return

    socket_gid = os.stat(socket_path).st_gid
    os.setgroups(sorted({BOT_GID, socket_gid}))
    os.setgid(BOT_GID)
    os.setuid(BOT_UID)


def main() -> None:
    socket_path = os.environ.get("DOCKER_SOCKET", DEFAULT_DOCKER_SOCKET)
    drop_privileges_for_socket(socket_path)

    from .bot import main as run_bot

    run_bot()


if __name__ == "__main__":
    main()
