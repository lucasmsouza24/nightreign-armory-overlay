from __future__ import annotations

import argparse
import json
from pathlib import Path

from nightreign_armory.capture import save_proof
from nightreign_armory.catalog import load_armaments, match_weapon
from nightreign_armory.gamedata import ensure_catalog
from nightreign_armory.i18n import default_character_name, set_language
from nightreign_armory.ocr import ensure_tessdata, read_weapon_text
from nightreign_armory.overlay import run
from nightreign_armory.recommend import recommendation, scaling_letters
from nightreign_armory.settings import load_lang, save_lang
from PIL import Image


def resolve_runtime_lang(flag: str | None) -> str:
    lang = set_language(flag or load_lang() or "en")
    if flag:
        save_lang(lang)
    return lang


def main() -> int:
    parser = argparse.ArgumentParser(description="Native Nightreign armament overlay")
    parser.add_argument("--capture-proof", type=Path, help="Save a screenshot of the game window")
    parser.add_argument("--ocr-image", type=Path, help="Run OCR on an inventory image")
    parser.add_argument("--character", default=None, help="Nightfarer name in the active language")
    parser.add_argument("--lang", choices=["en", "pt"], default=None, help="UI, OCR, and game language")
    parser.add_argument("--rebuild-catalog", action="store_true", help="Rebuild the local catalog from the installed game")
    args = parser.parse_args()
    lang = resolve_runtime_lang(args.lang)

    if args.rebuild_catalog:
        ensure_catalog(rebuild=True, lang=lang)
        print("Catalog written to the local cache.")
        if not args.ocr_image and not args.capture_proof:
            return 0

    if args.capture_proof:
        print(json.dumps(save_proof(args.capture_proof), ensure_ascii=False, indent=2))
        return 0

    if args.ocr_image:
        ensure_tessdata(lang)
        image = Image.open(args.ocr_image).convert("RGB")
        text = read_weapon_text(image, lang=lang)
        weapon = match_weapon(text, load_armaments(lang))
        payload = {"ocr": text, "weapon": weapon["name"] if weapon else None}
        if weapon:
            from nightreign_armory.catalog import load_characters

            characters = {item["name"]: item for item in load_characters(lang)}
            character = characters.get(args.character or default_character_name(lang))
            payload["scaling"] = scaling_letters(weapon)
            if character:
                payload["recommendation"] = recommendation(character, weapon, lang=lang)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    ensure_tessdata(lang)
    ensure_catalog(lang=lang)
    return run(args.character, lang=lang)


if __name__ == "__main__":
    raise SystemExit(main())
