#!/bin/bash
set -euo pipefail
if pgrep -f '/root/telegram_bot.py' >/dev/null 2>&1; then
  exit 0
fi
exec nohup /root/.venv/bin/python /root/telegram_bot.py >> /root/telegram_bot.log 2>&1 &
