import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib import error, request


CHANNEL_ID = "1430232212418072648"
STATE_PATH = Path("/root/.daily_positivity_state.json")
SCHEDULE_SLOTS = [
    "14:00",
    "15:30",
    "17:00",
    "18:30",
    "20:00",
    "21:30",
    "23:00",
    "00:30",
    "02:00",
    "03:30",
]
POSTS = [
    "You do not need a perfect day to create a meaningful one. A single honest step still changes the shape of your life.",
    "Rest is not failure. Sometimes the most disciplined thing you can do is recover with intention and begin again with a clear mind.",
    "Growth rarely feels glamorous while it is happening. It often feels like repetition, discomfort, and quiet persistence.",
    "Be gentle with your pace and serious about your direction. Speed matters less than staying aligned with what actually matters.",
    "You have survived versions of yourself that once thought they could not continue. That is evidence of strength, not accident.",
    "Confidence is often built after action, not before it. Start while uncertain and let movement teach you what fear cannot.",
    "A good life is not made only of breakthroughs. It is also made of small repairs, kind words, and choices repeated with care.",
    "There is dignity in trying again without bitterness. The ability to re enter life with an open heart is a quiet form of power.",
    "Your current chapter does not need to look impressive to be important. Some seasons are for roots, not applause.",
    "Today is still usable. Even if the morning felt heavy, you can still create one clear, steady moment that belongs to you.",
    "A setback can still contain direction. Sometimes life narrows your options so you can finally see what matters.",
    "You are allowed to outgrow what once protected you. Survival strategies are not always lifelong identities.",
    "Small improvements become a different life when repeated long enough. Do not underestimate quiet consistency.",
    "Peace is not always the absence of struggle. Often it is the presence of inner steadiness while struggle is still happening.",
    "Not every season is for proving yourself. Some are for healing, learning, and building strength without an audience.",
    "You can be both a work in progress and a person worthy of love right now. Those truths do not conflict.",
    "Discipline becomes lighter when it is tied to self respect rather than self punishment.",
    "Hope is not naivete when it is paired with effort. It becomes a practical force.",
    "Your mind believes what your habits rehearse. Practice thoughts and actions that make your future larger, not smaller.",
    "The fact that you care deeply is not a weakness. It is raw material that needs direction, not suppression.",
    "Meaning is often built before it is felt. Keep showing up and let significance catch up with your effort.",
    "Even a hard day can contain one clean choice. Protect that choice and let it become momentum.",
    "Resilience is rarely loud. Often it looks like answering life again after disappointment.",
    "Do not confuse slow progress with failure. Some foundations take time because they are meant to hold weight.",
    "A kinder inner voice does not make you soft. It makes you more effective over the long run.",
    "The version of you that keeps going with honesty is stronger than the version that performs certainty.",
    "You are shaped by what you repeat. Choose one repeatable act today that your future self will respect.",
    "Healing is not linear because life is not linear. Progress still counts when it arrives unevenly.",
    "There is wisdom in pausing long enough to hear what your life is actually asking of you.",
    "One sincere conversation, one grounded breath, one brave decision. That is enough to begin changing a day.",
]


def load_state(today_key: str) -> dict:
    if not STATE_PATH.exists():
        return {"date": today_key, "sent_slots": []}

    try:
        state = json.loads(STATE_PATH.read_text())
    except json.JSONDecodeError:
        return {"date": today_key, "sent_slots": []}

    if state.get("date") != today_key:
        return {"date": today_key, "sent_slots": []}

    return {
        "date": today_key,
        "sent_slots": list(state.get("sent_slots", [])),
    }


def save_state(state: dict) -> None:
    STATE_PATH.write_text(json.dumps(state, indent=2, sort_keys=True))


def scheduled_minute(slot: str) -> int:
    hour, minute = slot.split(":")
    return int(hour) * 60 + int(minute)


def choose_post(today_key: str, slot_index: int) -> str:
    day_offset = datetime.fromisoformat(today_key).toordinal()
    return POSTS[(day_offset + slot_index) % len(POSTS)]


def send_message(token: str, content: str) -> None:
    payload = json.dumps({"content": content}).encode("utf-8")
    req = request.Request(
        f"https://discord.com/api/v10/channels/{CHANNEL_ID}/messages",
        data=payload,
        headers={
            "Authorization": f"Bot {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with request.urlopen(req, timeout=30) as response:
        if response.status not in (200, 201):
            raise RuntimeError(f"Unexpected Discord response: {response.status}")


def main() -> None:
    token = os.environ["DISCORD_BOT_TOKEN"]
    now = datetime.now(timezone.utc)
    today_key = now.date().isoformat()
    current_minute = now.hour * 60 + now.minute
    state = load_state(today_key)
    sent_slots = set(state["sent_slots"])

    for index, slot in enumerate(SCHEDULE_SLOTS):
        if slot in sent_slots:
            continue
        if current_minute < scheduled_minute(slot):
            continue

        post = choose_post(today_key, index)
        send_message(token, post)
        state["sent_slots"].append(slot)
        save_state(state)
        print(f"sent {slot}: {post}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"http_error {exc.code}: {body}", flush=True)
        raise
    except Exception as exc:
        print(f"error: {type(exc).__name__}: {exc}", flush=True)
        raise
