# Discord and Telegram Bot Backup

This repository contains the local bot code and automation scripts for:

- Discord message bot
- Telegram polling bot
- Vent forum scheduler
- Positivity scheduler
- Startup scripts for `ollama`, Discord, and Telegram workers

## Files

- `send_discord.py`: Discord bot runtime
- `telegram_bot.py`: Telegram polling bot runtime
- `vent_forum_scheduler.py`: scheduled forum thread poster
- `daily_positivity_scheduler.py`: scheduled Discord positivity poster
- `start_ollama.sh`: starts Ollama if not already running
- `start_discord_bot.sh`: starts the Discord bot if not already running
- `start_telegram_bot.sh`: starts the Telegram bot if not already running

## Secrets

Secrets are intentionally excluded from this backup.

Create your own local files outside the repo for:

- Discord bot token
- Telegram bot token
- chat allowlist
- any model provider API keys

Recommended local files:

- `/root/.daily_positivity_env`
- `/root/.codex/telegram-bridge.json`

## Notes

- The local environment used `cron` for scheduling and process watchdog restarts.
- The local environment was not running under `systemd`, so the included startup approach used shell scripts plus cron instead of service units.
