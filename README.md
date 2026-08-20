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

## 2. Publish the image

Unraid's **Add Container** screen pulls an existing image; it does not build a Dockerfile. This
repository includes a GitHub Actions workflow that publishes the image for you:

1. Create a GitHub repository and push this project to its `main` branch. The source repository
   may be public or private.
2. Open the repository's **Actions** tab and confirm **Publish container image** completes.
3. Open the package from the repository page, choose **Package settings**, and change its
   visibility to **Public**. Public GHCR images can be pulled by Unraid without registry login.
4. Your image address is
   `ghcr.io/YOUR_GITHUB_USERNAME/dragonwilds-discord-bot:latest`.

The workflow uses GitHub's built-in token; you do not need to create a registry password.

## 3. Add it through the Unraid WebUI

1. Open **Docker**, choose **Add Container**, and turn on **Advanced View**.
2. Set **Name** to `dragonwilds-discord-bot`.
3. Set **Repository** to
   `ghcr.io/YOUR_GITHUB_USERNAME/dragonwilds-discord-bot:latest`, replacing the username.
4. Set **Network Type** to `Bridge` and leave **Privileged** off.
5. Set **Extra Parameters** to:

   ```text
   --restart=unless-stopped --read-only --cap-drop=ALL --cap-add=SETUID --cap-add=SETGID --security-opt=no-new-privileges:true
   ```

6. Choose **Add another Path, Port, Variable, Label or Device** and add this path:

   | Field | Value |
   |---|---|
   | Config Type | Path |
   | Name | Docker socket |
   | Container Path | `/var/run/docker.sock` |
   | Host Path | `/var/run/docker.sock` |
   | Access Mode | Read/Write |

7. Add the following entries with **Config Type** set to **Variable**:

   | Name | Key | Value | Required |
   |---|---|---|---|
   | Discord bot token | `DISCORD_BOT_TOKEN` | Your private token | Yes |
   | Discord server ID | `DISCORD_GUILD_ID` | Your server ID | Yes |
   | Discord channel ID | `DISCORD_CHANNEL_ID` | Your channel ID | Yes |
   | Allowed user IDs | `DISCORD_ALLOWED_USER_IDS` | Comma-separated user IDs | No |
   | Dragonwilds container | `DRAGONWILDS_CONTAINER_NAME` | `runescape-dragonwilds` | Yes |
   | Restart timeout | `RESTART_TIMEOUT_SECONDS` | `30` | Yes |
   | Restart cooldown | `RESTART_COOLDOWN_SECONDS` | `60` | Yes |

8. Click **Apply**. Once it starts, toggle **Autostart** on for the bot in the Docker page.

The image starts with only the `SETUID` and `SETGID` capabilities, detects the mounted Docker
socket's group, and then drops permanently to its unprivileged user. This avoids hard-coding a
Docker group ID and works without checking it in the Unraid terminal.

The included [Unraid template](templates/dragonwilds-discord-bot.xml) contains the same settings
for future publication through Community Applications. Replace its `YOUR_GITHUB_USERNAME`
placeholders before publishing it.

The commands are registered directly to the configured Discord server, so they should appear
quickly. In the configured channel, try:

```text
/dragonwilds status
/dragonwilds restart
```

Replies are private to the person who invoked the command. Successful restarts are also written
to the bot container log with the Discord user and ID for auditing.

## Updating

Push changes to `main` and wait for the publishing workflow. In Unraid, open **Docker**, choose
**Check for Updates**, then apply the bot's update.

For local development or Compose-based deployment, `compose.yaml` remains available.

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
