import json

from nightreign_armory import settings
from nightreign_armory.i18n import normalize_lang


def test_save_character_id_preserves_lang(tmp_path, monkeypatch):
    config = tmp_path / "nightreign-armory.json"
    monkeypatch.setattr(settings, "CONFIG_PATH", config)
    settings.save_lang("pt")
    settings.save_character_id(9)
    payload = json.loads(config.read_text(encoding="utf-8"))
    assert payload == {"lang": "pt", "character_id": 9}
    assert settings.load_lang() == "pt"
    assert settings.load_character_id() == 9


def test_save_lang_preserves_character_id(tmp_path, monkeypatch):
    config = tmp_path / "nightreign-armory.json"
    monkeypatch.setattr(settings, "CONFIG_PATH", config)
    settings.save_character_id(3)
    settings.save_lang("en")
    payload = json.loads(config.read_text(encoding="utf-8"))
    assert payload["character_id"] == 3
    assert payload["lang"] == "en"


def test_save_lang_ignores_invalid_language(tmp_path, monkeypatch):
    config = tmp_path / "nightreign-armory.json"
    monkeypatch.setattr(settings, "CONFIG_PATH", config)
    settings.save_lang("pt")
    settings.save_lang("nope")
    payload = json.loads(config.read_text(encoding="utf-8"))
    assert payload["lang"] == "pt"
    assert settings.load_lang() == "pt"


def test_invalid_config_json_is_ignored(tmp_path, monkeypatch):
    config = tmp_path / "nightreign-armory.json"
    config.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(settings, "CONFIG_PATH", config)
    assert settings.load_character_id() is None
    assert settings.load_lang() is None


def test_normalize_lang_accepts_common_aliases():
    assert normalize_lang("en") == "en"
    assert normalize_lang("pt") == "pt"
    assert normalize_lang("pt-BR") == "pt"
    assert normalize_lang("pt_BR") == "pt"
    assert normalize_lang("nope") is None
