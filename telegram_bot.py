import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path


CONFIG_PATH = Path("/root/.codex/telegram-bridge.json")
STATE_PATH = Path("/root/telegram_bot_state.json")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b")
OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "1536"))
OLLAMA_NUM_PREDICT = int(os.getenv("OLLAMA_NUM_PREDICT", "180"))
OLLAMA_TEMPERATURE = float(os.getenv("OLLAMA_TEMPERATURE", "0.8"))
SYSTEM_PROMPT = (
    "You are a calm, grounded, intellectually rigorous conversational assistant. "
    "Be specific, useful, and concise. Avoid filler and generic assistant phrasing. "
    "If the message is casual, stay brief. If the message is serious, respond with more depth."
)


def log(message: str) -> None:
    print(message, flush=True)


def load_config() -> tuple[str, set[int]]:
    data = json.loads(CONFIG_PATH.read_text())
    return data["botToken"], set(data.get("chatIds", []))


def load_offset() -> int | None:
    if not STATE_PATH.exists():
        return None
    try:
        return int(json.loads(STATE_PATH.read_text()).get("offset"))
    except (OSError, ValueError, json.JSONDecodeError, TypeError):
        return None


def save_offset(offset: int) -> None:
    STATE_PATH.write_text(json.dumps({"offset": offset}, indent=2))


def telegram_api(token: str, method: str, payload: dict | None = None, timeout: int = 70) -> dict:
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=data,
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_ollama_reply(text: str, chat_title: str | None = None) -> str:
    prompt = text[:1500]
    payload = {
        "model": OLLAMA_MODEL,
        "stream": False,
        "options": {
            "num_ctx": OLLAMA_NUM_CTX,
            "num_predict": OLLAMA_NUM_PREDICT,
            "temperature": OLLAMA_TEMPERATURE,
        },
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Chat: {chat_title or 'direct'}\n"
                    f"Message: {prompt}\n\n"
                    "Reply directly to the user."
                ),
            },
        ],
    }
    request = urllib.request.Request(
        f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        body = json.loads(response.read().decode("utf-8"))
    text = body.get("message", {}).get("content", "").strip()
    if not text:
        raise ValueError("Ollama response did not contain text output")
    return text


def build_fallback_reply(text: str, first_name: str | None) -> str:
    stripped = text.strip()
    lowered = stripped.lower()
    name = first_name or "there"
    if not stripped:
        return "Send a message with a bit more detail and I will respond."
    if lowered in {"hi", "hello", "hey"}:
        return f"Hi {name}."
    if stripped.endswith("?"):
        return "Ask it with a bit more context and I will answer directly."
    return "I saw your message. Send a more specific question or claim and I will engage it."


def handle_message(token: str, allowed_chat_ids: set[int], message: dict) -> None:
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    if chat_id not in allowed_chat_ids:
        return

    text = message.get("text", "").strip()
    if not text:
        return

    first_name = (message.get("from") or {}).get("first_name")
    chat_title = chat.get("title") or first_name
    try:
        reply = fetch_ollama_reply(text, chat_title=chat_title)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError) as exc:
        log(f"Telegram reply generation failed for chat {chat_id}: {exc}")
        reply = build_fallback_reply(text, first_name)

    telegram_api(
        token,
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": reply[:4096],
            "reply_to_message_id": message.get("message_id"),
        },
        timeout=30,
    )
    log(f"Telegram replied in chat {chat_id} to message {message.get('message_id')}")


def main() -> None:
    token, allowed_chat_ids = load_config()
    offset = load_offset()
    me = telegram_api(token, "getMe", {})
    log(f"Telegram bot ready as {me['result']['username']}")

    while True:
        try:
            payload = {"timeout": 60, "allowed_updates": ["message"]}
            if offset is not None:
                payload["offset"] = offset
            response = telegram_api(token, "getUpdates", payload, timeout=70)
            for update in response.get("result", []):
                offset = update["update_id"] + 1
                save_offset(offset)
                message = update.get("message")
                if message:
                    handle_message(token, allowed_chat_ids, message)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if exc.code == 409:
                log(f"Telegram polling is blocked by another consumer: {body}")
                time.sleep(60)
            else:
                log(f"Telegram polling HTTP error: {exc.code}: {body}")
                time.sleep(5)
        except Exception as exc:
            log(f"Telegram polling error: {type(exc).__name__}: {exc}")
            time.sleep(5)


if __name__ == "__main__":
    main()
