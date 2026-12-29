from __future__ import annotations

import json

from nightreign_armory.i18n import normalize_lang
from nightreign_armory.paths import CONFIG_PATH


def _read() -> dict:
    if not CONFIG_PATH.exists():
        return {}
    try:
        payload = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _write(payload: dict) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_character_id() -> int | None:
    value = _read().get("character_id")
    return int(value) if value is not None else None


def load_lang() -> str | None:
    return normalize_lang(_read().get("lang"))


def save_character_id(character_id: int | None) -> None:
    payload = _read()
    payload["character_id"] = character_id
    _write(payload)


def save_lang(lang: str) -> None:
    resolved = normalize_lang(lang)
    if resolved is None:
        return
    payload = _read()
    payload["lang"] = resolved
    _write(payload)
