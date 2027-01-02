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
    assert settings.load_overlay_position() is None


def test_save_overlay_position_preserves_other_settings(tmp_path, monkeypatch):
    config = tmp_path / "nightreign-armory.json"
    monkeypatch.setattr(settings, "CONFIG_PATH", config)
    settings.save_lang("pt")
    settings.save_character_id(4)
    settings.save_overlay_position(0.36, 0.18)
    payload = json.loads(config.read_text(encoding="utf-8"))
    assert payload["lang"] == "pt"
    assert payload["character_id"] == 4
    assert payload["overlay_x"] == 0.36
    assert payload["overlay_y"] == 0.18
    assert settings.load_overlay_position() == (0.36, 0.18)


def test_overlay_position_rejects_out_of_range_values(tmp_path, monkeypatch):
    config = tmp_path / "nightreign-armory.json"
    monkeypatch.setattr(settings, "CONFIG_PATH", config)
    settings.save_overlay_position(0.2, 0.3)
    settings.save_overlay_position(1.4, 0.3)
    settings.save_overlay_position(0.2, -0.1)
    assert settings.load_overlay_position() == (0.2, 0.3)
    config.write_text('{"overlay_x": "nope", "overlay_y": 0.2}', encoding="utf-8")
    assert settings.load_overlay_position() is None
    config.write_text('{"overlay_x": 0.2, "overlay_y": 1.2}', encoding="utf-8")
    assert settings.load_overlay_position() is None


def test_clear_overlay_position_keeps_language(tmp_path, monkeypatch):
    config = tmp_path / "nightreign-armory.json"
    monkeypatch.setattr(settings, "CONFIG_PATH", config)
    settings.save_lang("en")
    settings.save_overlay_position(0.4, 0.1)
    settings.clear_overlay_position()
    payload = json.loads(config.read_text(encoding="utf-8"))
    assert payload == {"lang": "en"}
    assert settings.load_overlay_position() is None


def test_normalize_lang_accepts_common_aliases():
    assert normalize_lang("en") == "en"
    assert normalize_lang("pt") == "pt"
    assert normalize_lang("pt-BR") == "pt"
    assert normalize_lang("pt_BR") == "pt"
    assert normalize_lang("nope") is None
