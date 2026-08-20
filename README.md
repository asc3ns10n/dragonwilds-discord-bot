# Dragonwilds Discord Bot

A small Discord bot that lets trusted friends run `/dragonwilds status` and
`/dragonwilds restart` for one fixed Docker container. Commands are restricted to one Discord
server, one channel, and configured user IDs, optional role IDs, or Discord server administrators.

The default container name and 30-second restart timeout match the
[indifferentbroccoli Dragonwilds image](https://github.com/indifferentbroccoli/runescape-dragonwilds-server-docker).

## 1. Create the Discord app

1. Open the [Discord Developer Portal](https://discord.com/developers/applications), choose
   **New Application**, and give it a name.
2. Open **Bot**, create/reset the token, and save it somewhere private. You do not need to enable
   privileged gateway intents.
3. Open **Installation**, enable **Guild Install**, and add the `bot` and `applications.commands`
   scopes. The bot does not need any Discord permissions.
4. Use the generated install link to add it to your Discord server.
5. In Discord, enable **User Settings > Advanced > Developer Mode**. Right-click your server and
   command channel to copy their IDs. Right-click each trusted friend and choose **Copy User ID**.

## 2. Configure it on Unraid

From an Unraid terminal, place this project somewhere persistent, then run:

```sh
cd /mnt/user/appdata/dragonwilds-discord-bot
cp .env.example .env
stat -c '%g' /var/run/docker.sock
```

Edit `.env` and set the token, Discord IDs, and the reported socket group ID. Confirm the target
name with `docker ps -a --format '{{.Names}}'`; change `DRAGONWILDS_CONTAINER_NAME` if yours is
different.

## 3. Build and start from the Unraid terminal

```sh
docker build -t dragonwilds-discord-bot:local .
docker run -d \
  --name dragonwilds-discord-bot \
  --restart unless-stopped \
  --env-file .env \
  --group-add "$(stat -c '%g' /var/run/docker.sock)" \
  --mount type=bind,src=/var/run/docker.sock,dst=/var/run/docker.sock \
  --read-only \
  --cap-drop ALL \
  --security-opt no-new-privileges:true \
  dragonwilds-discord-bot:local
docker logs -f dragonwilds-discord-bot
```

This path uses Docker commands already available in Unraid and does not require a Compose plugin.
If you use the Compose Manager plugin, `compose.yaml` provides the equivalent deployment; set
`DOCKER_GID` as a project environment variable if that plugin does not use `.env` for interpolation.

The commands are registered directly to the configured Discord server, so they should appear
quickly. In the configured channel, try:

```text
/dragonwilds status
/dragonwilds restart
```

Replies are private to the person who invoked the command. Successful restarts are also written
to the bot container log with the Discord user and ID for auditing.

## Updating

```sh
docker build -t dragonwilds-discord-bot:local .
docker stop dragonwilds-discord-bot
docker rm dragonwilds-discord-bot
# Re-run the docker run command from step 3.
```

## Security notes

- Treat `.env` like a password file. If the bot token leaks, reset it in the Developer Portal.
- Access to `/var/run/docker.sock` is effectively administrator access to Unraid. This bot's code
  only exposes inspect/restart calls for the configured container, but a compromised bot process
  could still access the socket. Keep the image and dependencies updated and do not expose ports
  from this container.
- Put trusted friends' numeric IDs in `DISCORD_ALLOWED_USER_IDS`, separated by commas. Usernames
  and display names will not work. `DISCORD_ALLOWED_ROLE_IDS` is optional and can remain blank.
- If both allowlists are blank, only Discord server administrators can use the commands.
- Discord's **Server Settings > Integrations** can further hide or restrict the commands by role
  and channel; the bot still enforces its own checks even if those UI settings are changed.

## Local development

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
pytest
ruff check .
```
