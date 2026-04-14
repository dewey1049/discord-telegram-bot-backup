#!/bin/bash
set -euo pipefail
if pgrep -f '/root/send_discord.py' >/dev/null 2>&1; then
  exit 0
fi
. /root/.daily_positivity_env
exec nohup /root/.venv/bin/python /root/send_discord.py >> /root/discord_bot.log 2>&1 &
