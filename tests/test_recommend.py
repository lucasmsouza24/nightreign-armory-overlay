import json
from pathlib import Path

import pytest

from nightreign_armory.catalog import match_weapon
from nightreign_armory.gamedata import find_game_dir
from nightreign_armory.i18n import set_language, starter_greatsword
from nightreign_armory.paths import armaments_path, characters_path
from nightreign_armory.recommend import (
    recommendation,
    scaling_letter,
    scaling_letters,
    scaling_stats,
    stat_display,
    stat_match_tone,
)

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> list[dict]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_fixture_greatsword_scaling_letters():
    weapon = next(item for item in load_fixture("armaments.json") if item["name"] == "Test Greatsword")
    assert scaling_letters(weapon) == {
        "STR": "B",
        "DEX": "C",
        "INT": "-",
        "FAI": "-",
        "ARC": "-",
    }


def test_fixture_greatsword_matches_wylder():
    weapon = next(item for item in load_fixture("armaments.json") if item["name"] == "Test Greatsword")
    wylder = next(item for item in load_fixture("characters.json") if item["name"] == "Wylder")
    rec = recommendation(wylder, weapon, lang="en")
    assert rec["preferred_type"] is True
    assert rec["grade"] in {"great", "decent"}
    assert rec["grade_label"] == "Match"
    assert rec["type_label"] == "Greatsword"
    assert rec["scaling_text"].startswith("STR ")
    str_stat = next(item for item in rec["scaling_stats"] if item["stat"] == "STR")
    dex_stat = next(item for item in rec["scaling_stats"] if item["stat"] == "DEX")
    int_stat = next(item for item in rec["scaling_stats"] if item["stat"] == "INT")
    assert str_stat["label"] == "STR"
    assert str_stat["tone"] == "good"
    assert str_stat["display"] == "B+"
    assert str_stat["color"] == "#7dce82"
    assert dex_stat["tone"] == "neutral"
    assert dex_stat["display"] == "C"
    assert int_stat["letter"] == "-"
    assert int_stat["display"] == "·"
    assert int_stat["tone"] == "neutral"
    assert int_stat["color"] == "#ffffff"
    assert rec["scaling_text"] == "STR B+  DEX C  INT ·  FAI ·  ARC ·"


def test_portuguese_recommendation_labels():
    weapon = next(item for item in load_fixture("armaments.json") if item["name"] == "Test Greatsword")
    wylder = next(item for item in load_fixture("characters.json") if item["name"] == "Wylder")
    rec = recommendation(wylder, weapon, lang="pt")
    assert rec["grade_label"] == "Combina"
    assert rec["type_label"] == "Espada Grande"
    assert rec["scaling_text"].startswith("For ")
    labels = [item["label"] for item in rec["scaling_stats"]]
    assert labels == ["For", "Des", "Int", "Fé", "Arc"]
    assert rec["scaling_text"] == "For B+  Des C  Int ·  Fé ·  Arc ·"


def test_scaling_letter_cuts_and_empty_values():
    assert scaling_letter("STR", 0) == "-"
    assert scaling_letter("STR", 14) == "E"
    assert scaling_letter("STR", 30) == "C"
    assert scaling_letter("DEX", 75) == "S"
    assert scaling_letter("INT", 19) == "E"
    assert scaling_letter("FAI", 60) == "S"
    assert scaling_letter("ARC", 9) == "E"
    assert scaling_letter("ARC", 80) == "S"


def test_stat_match_tone_compares_weapon_and_character_letters():
    assert stat_match_tone("A", "S") == "good"
    assert stat_match_tone("B", "B") == "good"
    assert stat_match_tone("A", "D") == "bad"
    assert stat_match_tone("C", "E") == "bad"
    assert stat_match_tone("E", "A") == "neutral"
    assert stat_match_tone("-", "A") == "neutral"
    assert stat_match_tone("A", None) == "neutral"
    assert stat_match_tone("A", "") == "neutral"
    assert stat_match_tone("?", "A") == "neutral"
    assert stat_match_tone("A", "?") == "neutral"


def test_stat_display_marks_match_and_missing_scaling():
    assert stat_display("B", "good") == "B+"
    assert stat_display("C", "neutral") == "C"
    assert stat_display("E", "bad") == "E-"
    assert stat_display("-", "neutral") == "·"
    assert stat_display("-", "bad") == "·"
    assert stat_display("A", "unknown") == "A"


def test_scaling_stats_stay_white_without_a_nightfarer():
    weapon = next(item for item in load_fixture("armaments.json") if item["name"] == "Test Greatsword")
    stats = scaling_stats(None, weapon, lang="en")
    assert [item["label"] for item in stats] == ["STR", "DEX", "INT", "FAI", "ARC"]
    assert all(item["tone"] == "neutral" and item["color"] == "#ffffff" for item in stats)
    assert [item["display"] for item in stats] == ["B", "C", "·", "·", "·"]


def test_scaling_stats_mark_a_weak_character_stat_in_red():
    weapon = {
        "name": "Magic Staff",
        "type": "Glintstone Staff",
        "STR": 0,
        "DEX": 0,
        "INT": 70,
        "FAI": 0,
        "ARC": 0,
    }
    wylder = dict(next(item for item in load_fixture("characters.json") if item["name"] == "Wylder"))
    wylder["INT"] = "E"
    stats = {item["stat"]: item for item in scaling_stats(wylder, weapon, lang="pt")}
    assert stats["INT"]["label"] == "Int"
    assert stats["INT"]["letter"] == "S"
    assert stats["INT"]["display"] == "S-"
    assert stats["INT"]["tone"] == "bad"
    assert stats["INT"]["color"] == "#e07a6a"
    assert stats["STR"]["letter"] == "-"
    assert stats["STR"]["display"] == "·"
    assert stats["STR"]["tone"] == "neutral"
    medium = dict(wylder)
    medium["INT"] = "C"
    medium_stats = {item["stat"]: item for item in scaling_stats(medium, weapon, lang="en")}
    assert medium_stats["INT"]["tone"] == "neutral"
    assert medium_stats["INT"]["display"] == "S"


def test_poor_match_when_weapon_misses_main_stats():
    weapon = {
        "name": "Glass Staff",
        "type": "Glintstone Staff",
        "STR": 0,
        "DEX": 0,
        "INT": 0,
        "FAI": 0,
        "ARC": 0,
    }
    wylder = next(item for item in load_fixture("characters.json") if item["name"] == "Wylder")
    rec = recommendation(wylder, weapon, lang="en")
    assert rec["grade"] == "poor"
    assert rec["grade_label"] == "Poor match"
    assert rec["preferred_type"] is False


def test_ocr_text_finds_fixture_name():
    match = match_weapon("Test Greatsword\nAttack 58", load_fixture("armaments.json"))
    assert match is not None
    assert match["name"] == "Test Greatsword"


def test_catalog_paths_are_language_specific():
    assert armaments_path("en") != armaments_path("pt")
    assert characters_path("en") != characters_path("pt")
    assert armaments_path("en").parent.name == "en"
    assert armaments_path("pt").parent.name == "pt"


def _game_installed() -> bool:
    try:
        find_game_dir()
    except Exception:
        return False
    return True


def _assert_wylder_greatsword(lang: str, weapon_name: str, character_name: str) -> None:
    from nightreign_armory.catalog import load_armaments, load_characters

    set_language(lang)
    armaments = load_armaments(lang)
    characters = load_characters(lang)
    weapon = next(item for item in armaments if item["name"] == weapon_name)
    wylder = next(item for item in characters if item["name"] == character_name)
    other_lang = "pt" if lang == "en" else "en"
    other_name = starter_greatsword(other_lang)
    assert all(item["name"] != other_name for item in armaments)
    assert scaling_letters(weapon) == {
        "STR": "B",
        "DEX": "C",
        "INT": "-",
        "FAI": "-",
        "ARC": "-",
    }
    rec = recommendation(wylder, weapon, lang=lang)
    assert rec["preferred_type"] is True
    assert rec["grade"] in {"great", "decent"}


@pytest.mark.skipif(not _game_installed(), reason="Nightreign is not installed")
def test_local_extract_wylder_greatsword():
    _assert_wylder_greatsword("en", "Wylder's Greatsword", "Wylder")


@pytest.mark.skipif(not _game_installed(), reason="Nightreign is not installed")
def test_local_extract_portuguese_when_requested():
    _assert_wylder_greatsword("pt", "Espada Grande do Selvagem", "Selvagem")
