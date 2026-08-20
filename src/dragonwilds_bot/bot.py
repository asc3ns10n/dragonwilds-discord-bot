from __future__ import annotations

import asyncio
import logging
import time

import discord
from discord import app_commands

from .authorization import AuthorizationContext, is_authorized
from .config import Config, ConfigError
from .docker_client import DockerClient, DockerError

LOGGER = logging.getLogger("dragonwilds_bot")


class DragonwildsCommands(app_commands.Group):
    def __init__(self, config: Config, docker: DockerClient) -> None:
        super().__init__(name="dragonwilds", description="Manage the Dragonwilds server")
        self._config = config
        self._docker = docker
        self._restart_lock = asyncio.Lock()
        self._last_restart_at: float | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        member = interaction.user
        member_role_ids: frozenset[int] = frozenset()
        is_administrator = False
        if isinstance(member, discord.Member):
            member_role_ids = frozenset(role.id for role in member.roles)
            is_administrator = member.guild_permissions.administrator

        allowed = is_authorized(
            AuthorizationContext(
                expected_guild_id=self._config.guild_id,
                expected_channel_id=self._config.channel_id,
                allowed_user_ids=self._config.allowed_user_ids,
                allowed_role_ids=self._config.allowed_role_ids,
                actual_guild_id=interaction.guild_id,
                actual_channel_id=interaction.channel_id,
                actual_user_id=interaction.user.id,
                member_role_ids=member_role_ids,
                is_administrator=is_administrator,
            )
        )
        if not allowed:
            await interaction.response.send_message(
                "You cannot use this command here.", ephemeral=True
            )
        return allowed

    @app_commands.command(name="status", description="Show the Dragonwilds container status")
    async def status(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            state = await self._docker.inspect(self._config.container_name)
        except DockerError as error:
            LOGGER.exception("Container status check failed")
            await interaction.followup.send(f"Status check failed: {error}", ephemeral=True)
            return

        health = f", health: **{state.health}**" if state.health else ""
        await interaction.followup.send(
            f"`{state.name}` is **{state.status}**{health}.", ephemeral=True
        )

    @app_commands.command(name="restart", description="Restart the Dragonwilds server container")
    async def restart(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True, thinking=True)
        async with self._restart_lock:
            now = time.monotonic()
            if (
                self._last_restart_at is not None
                and now - self._last_restart_at < self._config.cooldown_seconds
            ):
                remaining = int(self._config.cooldown_seconds - (now - self._last_restart_at)) + 1
                await interaction.followup.send(
                    f"The server was restarted recently. Try again in {remaining} seconds.",
                    ephemeral=True,
                )
                return

            try:
                await self._docker.restart(
                    self._config.container_name,
                    timeout_seconds=self._config.restart_timeout_seconds,
                )
            except DockerError as error:
                LOGGER.exception("Container restart failed")
                await interaction.followup.send(f"Restart failed: {error}", ephemeral=True)
                return

            self._last_restart_at = time.monotonic()
            LOGGER.info(
                "Container %s restarted by Discord user %s (%s)",
                self._config.container_name,
                interaction.user,
                interaction.user.id,
            )
            try:
                state = await self._docker.inspect(self._config.container_name)
            except DockerError as error:
                LOGGER.exception("Post-restart status check failed")
                await interaction.followup.send(
                    f"The restart succeeded, but its status could not be checked: {error}",
                    ephemeral=True,
                )
                return

            health = f", health: **{state.health}**" if state.health else ""
            await interaction.followup.send(
                f"Restarted `{state.name}`. Current state: **{state.status}**{health}.",
                ephemeral=True,
            )


class DragonwildsBot(discord.Client):
    def __init__(self, config: Config, docker: DockerClient) -> None:
        super().__init__(intents=discord.Intents.none())
        self.tree = app_commands.CommandTree(self)
        self._config = config
        self._docker = docker

    async def setup_hook(self) -> None:
        guild = discord.Object(id=self._config.guild_id)
        self.tree.add_command(DragonwildsCommands(self._config, self._docker), guild=guild)
        commands = await self.tree.sync(guild=guild)
        LOGGER.info("Synced %d command group(s) to guild %s", len(commands), guild.id)

    async def on_ready(self) -> None:
        LOGGER.info("Connected to Discord as %s", self.user)


async def run(config: Config) -> None:
    async with (
        DockerClient(config.docker_socket) as docker,
        DragonwildsBot(config, docker) as bot,
    ):
        await bot.start(config.token)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        config = Config.from_environ()
    except ConfigError as error:
        raise SystemExit(f"Configuration error: {error}") from error
    asyncio.run(run(config))


if __name__ == "__main__":
    main()
