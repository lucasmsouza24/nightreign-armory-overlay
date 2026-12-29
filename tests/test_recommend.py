import json
from pathlib import Path

import pytest

from nightreign_armory.catalog import match_weapon
from nightreign_armory.gamedata import find_game_dir
from nightreign_armory.recommend import recommendation, scaling_letters

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> list[dict]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_fixture_greatsword_scaling_letters():
    weapon = next(item for item in load_fixture("armaments.json") if item["name"] == "Lamina de Teste")
    assert scaling_letters(weapon) == {
        "STR": "B",
        "DEX": "C",
        "INT": "-",
        "FAI": "-",
        "ARC": "-",
    }


def test_fixture_greatsword_matches_wylder():
    weapon = next(item for item in load_fixture("armaments.json") if item["name"] == "Lamina de Teste")
    wylder = next(item for item in load_fixture("characters.json") if item["name"] == "Selvagem")
    rec = recommendation(wylder, weapon)
    assert rec["preferred_type"] is True
    assert rec["grade"] in {"great", "decent"}


def test_ocr_text_finds_fixture_name():
    match = match_weapon("Lamina de Teste\nAtaque 58", load_fixture("armaments.json"))
    assert match is not None
    assert match["name"] == "Lamina de Teste"


def _game_installed() -> bool:
    try:
        find_game_dir()
    except Exception:
        return False
    return True


@pytest.mark.skipif(not _game_installed(), reason="Nightreign não está instalado")
def test_local_extract_wylder_greatsword():
    from nightreign_armory.catalog import load_armaments, load_characters

    weapon = next(item for item in load_armaments() if item["name"] == "Espada Grande do Selvagem")
    wylder = next(item for item in load_characters() if item["name"] == "Selvagem")
    assert scaling_letters(weapon) == {
        "STR": "B",
        "DEX": "C",
        "INT": "-",
        "FAI": "-",
        "ARC": "-",
    }
    rec = recommendation(wylder, weapon)
    assert rec["preferred_type"] is True
    assert rec["grade"] in {"great", "decent"}
