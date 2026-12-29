import json
from pathlib import Path

from nightreign_armory.catalog import best_match, load_armaments, load_characters, match_character, match_weapon, normalize

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> list[dict]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_normalize_strips_accents_and_punctuation():
    assert normalize("Wylder's Greatsword") == "wylder s greatsword"
    assert normalize("Espada Grande do Selvagem") == "espada grande do selvagem"
    assert normalize("Fé") == "fe"


def test_best_match_exact_and_partial():
    armaments = load_fixture("armaments.json")
    exact = best_match("Test Greatsword", armaments)
    partial = best_match("Greatsword", armaments)
    assert exact is not None and exact["name"] == "Test Greatsword"
    assert partial is not None and partial["name"] == "Test Greatsword"


def test_best_match_rejects_short_or_unrelated_text():
    armaments = load_fixture("armaments.json")
    assert best_match("ab", armaments) is None
    assert best_match("Completely Unrelated Item", armaments) is None


def test_match_weapon_prefers_longest_name():
    armaments = [
        {"id": 1, "name": "Test Greatsword"},
        {"id": 2, "name": "Test Greatsword Extra"},
    ]
    match = match_weapon("Test Greatsword Extra\nAttack 58", armaments)
    assert match is not None
    assert match["name"] == "Test Greatsword Extra"


def test_match_character_finds_fixture_names():
    characters = [
        {"id": 1, "name": "Wylder"},
        {"id": 2, "name": "Selvagem"},
    ]
    assert match_character("Wylder", characters)["name"] == "Wylder"
    assert match_character("Selvagem", characters)["name"] == "Selvagem"


def test_load_catalog_reads_cached_json(tmp_path, monkeypatch):
    monkeypatch.setattr("nightreign_armory.catalog.ensure_catalog", lambda lang=None: None)
    monkeypatch.setattr("nightreign_armory.paths.CACHE_DIR", tmp_path)
    lang_dir = tmp_path / "en"
    lang_dir.mkdir()
    (lang_dir / "armaments.json").write_text('[{"name": "Test Greatsword"}]\n', encoding="utf-8")
    (lang_dir / "characters.json").write_text('[{"name": "Wylder"}]\n', encoding="utf-8")
    assert load_armaments("en")[0]["name"] == "Test Greatsword"
    assert load_characters("en")[0]["name"] == "Wylder"


def test_best_match_skips_empty_names():
    assert best_match("Test Greatsword", [{"name": ""}]) is None
