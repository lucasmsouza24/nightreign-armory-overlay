from __future__ import annotations

import argparse
import json
from pathlib import Path

from nightreign_armory.capture import save_proof
from nightreign_armory.catalog import load_armaments, match_weapon
from nightreign_armory.gamedata import ensure_catalog
from nightreign_armory.ocr import ensure_tessdata, read_weapon_text
from nightreign_armory.overlay import run
from nightreign_armory.recommend import recommendation, scaling_letters
from PIL import Image


def main() -> int:
    parser = argparse.ArgumentParser(description="Overlay nativo de armas do Nightreign")
    parser.add_argument("--capture-proof", type=Path, help="Salva um print da janela do jogo")
    parser.add_argument("--ocr-image", type=Path, help="Roda OCR numa imagem de inventário")
    parser.add_argument("--character", default=None)
    parser.add_argument("--rebuild-catalog", action="store_true", help="Gera de novo o catálogo a partir do jogo")
    args = parser.parse_args()

    if args.rebuild_catalog:
        ensure_catalog(rebuild=True)
        print("Catálogo gerado em cache local.")
        if not args.ocr_image and not args.capture_proof:
            return 0

    if args.capture_proof:
        print(json.dumps(save_proof(args.capture_proof), ensure_ascii=False, indent=2))
        return 0

    if args.ocr_image:
        ensure_tessdata()
        image = Image.open(args.ocr_image).convert("RGB")
        text = read_weapon_text(image)
        weapon = match_weapon(text, load_armaments())
        payload = {"ocr": text, "weapon": weapon["name"] if weapon else None}
        if weapon:
            from nightreign_armory.catalog import load_characters

            characters = {item["name"]: item for item in load_characters()}
            character = characters.get(args.character or "Selvagem")
            payload["scaling"] = scaling_letters(weapon)
            if character:
                payload["recommendation"] = recommendation(character, weapon)
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    ensure_tessdata()
    ensure_catalog()
    return run(args.character)


if __name__ == "__main__":
    raise SystemExit(main())
