from __future__ import annotations

import json
import re
import unicodedata
from difflib import SequenceMatcher

from nightreign_armory.gamedata import ensure_catalog
from nightreign_armory.i18n import get_language
from nightreign_armory.paths import armaments_path, characters_path


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load_armaments(lang: str | None = None) -> list[dict]:
    lang = lang or get_language()
    ensure_catalog(lang=lang)
    return json.loads(armaments_path(lang).read_text(encoding="utf-8"))


def load_characters(lang: str | None = None) -> list[dict]:
    lang = lang or get_language()
    ensure_catalog(lang=lang)
    return json.loads(characters_path(lang).read_text(encoding="utf-8"))


def best_match(text: str, entries: list[dict], key: str = "name", threshold: float = 0.78) -> dict | None:
    needle = normalize(text)
    if len(needle) < 4:
        return None
    best: dict | None = None
    best_score = 0.0
    needle_tokens = set(needle.split())
    for entry in entries:
        candidate = normalize(str(entry[key]))
        if not candidate:
            continue
        if candidate == needle:
            score = 1.0
        elif candidate in needle:
            score = 0.96
        elif needle in candidate and len(needle) >= 8:
            score = 0.9
        else:
            score = SequenceMatcher(None, needle, candidate).ratio()
            shared = needle_tokens & set(candidate.split())
            if len(shared) == 0:
                score *= 0.5
        if score > best_score:
            best_score = score
            best = entry
    if best is None or best_score < threshold:
        return None
    return best


def match_weapon(ocr_text: str, armaments: list[dict] | None = None) -> dict | None:
    armaments = armaments if armaments is not None else load_armaments()
    lines = [line.strip() for line in ocr_text.splitlines() if line.strip()]
    candidates = lines + [ocr_text]
    best: dict | None = None
    best_len = -1
    for candidate in candidates:
        match = best_match(candidate, armaments)
        if match and len(match["name"]) > best_len:
            best = match
            best_len = len(match["name"])
    return best


def match_character(ocr_text: str, characters: list[dict] | None = None) -> dict | None:
    characters = characters if characters is not None else load_characters()
    return best_match(ocr_text, characters, threshold=0.7)
