"""Daha önce gönderilen ilanları ve Telegram update_id durumunu saklar."""

from __future__ import annotations

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
SEEN_FILE = DATA_DIR / "seen_jobs.json"
BOT_STATE_FILE = DATA_DIR / "bot_state.json"

MAX_SEEN_IDS = 1500


def _ensure_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_seen_jobs() -> list[str]:
    _ensure_dir()
    if not SEEN_FILE.exists():
        return []
    try:
        data = json.loads(SEEN_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [str(x) for x in data]
    except Exception:
        pass
    return []


def save_seen_jobs(seen_ids: list[str]) -> None:
    _ensure_dir()
    # Son MAX_SEEN_IDS kaydı tutarak dosyanın büyümesini engelle
    trimmed = list(dict.fromkeys(seen_ids))[-MAX_SEEN_IDS:]
    SEEN_FILE.write_text(json.dumps(trimmed, ensure_ascii=False, indent=2), encoding="utf-8")


def load_bot_state() -> dict:
    _ensure_dir()
    if not BOT_STATE_FILE.exists():
        return {"last_update_id": 0}
    try:
        data = json.loads(BOT_STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return {"last_update_id": 0}


def save_bot_state(state: dict) -> None:
    _ensure_dir()
    BOT_STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
