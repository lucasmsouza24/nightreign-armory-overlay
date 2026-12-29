from PIL import Image

from nightreign_armory import __main__ as main_mod
from nightreign_armory import settings


def test_resolve_runtime_lang_saves_flag(tmp_path, monkeypatch):
    config = tmp_path / "nightreign-armory.json"
    monkeypatch.setattr(settings, "CONFIG_PATH", config)
    monkeypatch.setattr(main_mod, "save_lang", settings.save_lang)
    monkeypatch.setattr(main_mod, "load_lang", settings.load_lang)
    assert main_mod.resolve_runtime_lang("pt") == "pt"
    assert settings.load_lang() == "pt"


def test_main_rebuild_catalog(monkeypatch):
    monkeypatch.setattr(main_mod, "resolve_runtime_lang", lambda flag: "en")
    called = {}
    monkeypatch.setattr(main_mod, "ensure_catalog", lambda rebuild, lang: called.update(rebuild=rebuild, lang=lang))
    monkeypatch.setattr("sys.argv", ["nightreign-armory", "--rebuild-catalog"])
    assert main_mod.main() == 0
    assert called == {"rebuild": True, "lang": "en"}


def test_main_ocr_image(tmp_path, monkeypatch):
    image_path = tmp_path / "inv.png"
    Image.new("RGB", (8, 8), "white").save(image_path)
    monkeypatch.setattr(main_mod, "resolve_runtime_lang", lambda flag: "en")
    monkeypatch.setattr(main_mod, "ensure_tessdata", lambda lang: None)
    monkeypatch.setattr(main_mod, "read_weapon_text", lambda image, lang=None: "Test Greatsword")
    monkeypatch.setattr(
        main_mod,
        "load_armaments",
        lambda lang: [{"id": 1, "name": "Test Greatsword", "type": "Greatsword", "STR": 54, "DEX": 44, "INT": 0, "FAI": 0, "ARC": 0}],
    )
    monkeypatch.setattr(main_mod, "match_weapon", lambda text, armaments: armaments[0])
    monkeypatch.setattr(
        "nightreign_armory.catalog.load_characters",
        lambda lang: [{"id": 1, "name": "Wylder", "armament_types": ["Greatsword"], "STR": "A", "DEX": "B", "INT": "C", "FAI": "C", "ARC": "C"}],
    )
    monkeypatch.setattr("sys.argv", ["nightreign-armory", "--ocr-image", str(image_path), "--character", "Wylder"])
    assert main_mod.main() == 0


def test_main_capture_proof(tmp_path, monkeypatch):
    monkeypatch.setattr(main_mod, "resolve_runtime_lang", lambda flag: "en")
    monkeypatch.setattr(main_mod, "save_proof", lambda path: {"path": str(path)})
    monkeypatch.setattr("sys.argv", ["nightreign-armory", "--capture-proof", str(tmp_path / "proof.png")])
    assert main_mod.main() == 0


def test_main_runs_overlay(monkeypatch):
    monkeypatch.setattr(main_mod, "resolve_runtime_lang", lambda flag: "en")
    monkeypatch.setattr(main_mod, "run", lambda character, lang=None: 0)
    monkeypatch.setattr("sys.argv", ["nightreign-armory"])
    assert main_mod.main() == 0
