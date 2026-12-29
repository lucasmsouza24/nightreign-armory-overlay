from __future__ import annotations

import json

from nightreign_armory.paths import CONFIG_PATH


def load_character_id() -> int | None:
    if not CONFIG_PATH.exists():
        return None
    try:
        payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    value = payload.get("character_id")
    return int(value) if value is not None else None


def save_character_id(character_id: int | None) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        json.dumps({"character_id": character_id}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
