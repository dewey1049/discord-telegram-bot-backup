import asyncio
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import discord


TOKEN = os.environ["DISCORD_BOT_TOKEN"]
VENT_CHANNEL_NAME = os.getenv("DISCORD_VENT_CHANNEL_NAME", "vent-emotional-dump")
SCHEDULE_HOURS = [
    int(part.strip())
    for part in os.getenv("DISCORD_DAILY_POST_UTC_HOURS", "14,18,22").split(",")
    if part.strip()
]
STATE_PATH = Path("/root/discord_daily_posts.json")
POSTS = [
    """# Notice The Pattern Before You Fight The Pattern

Most people try to change their behavior at the level of willpower. That is usually too late. By the time willpower is needed, the pattern has already started. A more reliable move is to study the sequence. What happened before the spiral. What story did your mind tell. What feeling showed up in your body. What action came next. Growth becomes more realistic when you stop asking, “Why am I like this?” and start asking, “What is the sequence my mind and body keep repeating?”

This is one of the strongest lessons from cognitive and behavioral therapies. Patterns are easier to interrupt when they are made visible. If you can name the trigger, the interpretation, the feeling, and the action, you are no longer trapped inside a blur. You are looking at a structure. Once you can see structure, you can change structure.

Try this in real time today. When something hits hard, write four lines. Trigger. Thought. Feeling. Response. Do not judge it. Just map it. Repeated maps become self-knowledge. Self-knowledge becomes leverage. Leverage becomes change.""",
    """# Emotional Relief Is Not The Same As Emotional Recovery

Many coping habits work because they reduce distress quickly. That does not mean they heal anything. Avoidance, doom scrolling, emotional shutdown, overexplaining, and self-criticism can all create short term relief while making the deeper pattern stronger. Recovery usually begins when you learn to tolerate emotion long enough to respond wisely instead of reflexively.

This is where acceptance-based therapies are useful. They do not ask you to love pain. They ask you to stop spending your entire life negotiating with it. A feeling can be present without becoming your commander. Anxiety can be present while you still act in line with your values. Sadness can be present while you still care for your body. Shame can be present while you still tell the truth.

Ask yourself one hard but clarifying question. Is this action helping me recover, or only helping me escape the moment? That question alone can change a day. Small honest choices compound. Recovery is often less dramatic than people expect. It is built from repeated acts of non-abandonment toward yourself.""",
    """# Progress Gets Stronger When It Becomes Specific

People often say they want to feel better, be more disciplined, or become more confident. Those are real desires, but they are not yet operational. The nervous system changes through repeated specific experiences, not abstract intentions. If you want growth, define it in behavioral terms. What would a more grounded version of you do tonight, this week, and when under stress.

Behavioral activation and habit research both point to the same principle. Motion matters more than mood prediction. You do not need to wait to feel ready before doing the next stabilizing thing. You need a next step that is small enough to begin and meaningful enough to matter. That could mean a ten minute walk, a shower, one difficult message sent, ten lines of journaling, or putting your phone in another room for half an hour.

Try this frame. Not, “How do I fix my life?” Instead ask, “What is the next concrete behavior that would make the next hour more coherent?” Sustainable growth is often built one coherent hour at a time.""",
]
FORUM_EVERYONE_PREFIX = "@everyone\n\n"


def load_state() -> dict:
    if not STATE_PATH.exists():
        return {}
    try:
        return json.loads(STATE_PATH.read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2, sort_keys=True))


def log(message: str) -> None:
    print(message, flush=True)


async def run_once() -> None:
    intents = discord.Intents.default()
    client = discord.Client(intents=intents)
    state = load_state()

    @client.event
    async def on_ready():
        try:
            now = datetime.now(timezone.utc)
            today_key = now.date().isoformat()
            posted = list(state.get(today_key, []))
            forum = None
            for guild in client.guilds:
                for candidate in guild.forums:
                    if candidate.name == VENT_CHANNEL_NAME:
                        forum = candidate
                        break
                if forum is not None:
                    break

            if forum is None:
                log(f"Vent forum channel not found: {VENT_CHANNEL_NAME}")
                await client.close()
                return

            created = 0
            for index, hour in enumerate(SCHEDULE_HOURS[: len(POSTS)]):
                slot_key = f"{today_key}:{hour}"
                if slot_key in posted or now.hour < hour:
                    continue
                title = POSTS[index].splitlines()[0].replace("# ", "", 1).strip()
                await forum.create_thread(
                    name=title[:100],
                    content=FORUM_EVERYONE_PREFIX + POSTS[index],
                )
                posted.append(slot_key)
                created += 1
                log(f"Created vent forum thread for slot {slot_key}")

            state[today_key] = posted
            save_state(state)
            log(f"Vent scheduler complete. Created {created} thread(s).")
        finally:
            await client.close()

    await client.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(run_once())
