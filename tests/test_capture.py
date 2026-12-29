from PIL import Image

from nightreign_armory.capture import GameWindow, capture_game, ensure_overlay_rules, image_is_black, place_armory_windows
from nightreign_armory.i18n import set_language, t


def test_image_is_black_detects_dark_and_bright_frames():
    black = Image.new("RGB", (8, 8), (0, 0, 0))
    bright = Image.new("RGB", (8, 8), (40, 40, 40))
    assert image_is_black(black) is True
    assert image_is_black(bright) is False


def test_capture_game_raises_when_window_missing(monkeypatch):
    set_language("en")
    monkeypatch.setattr("nightreign_armory.capture.find_game_window", lambda: None)
    try:
        capture_game()
    except RuntimeError as exc:
        assert str(exc) == t("game_window_missing", lang="en")
    else:
        raise AssertionError("expected RuntimeError")


def test_ensure_overlay_rules_writes_temp_config(tmp_path, monkeypatch):
    rules = tmp_path / "kwinrulesrc"
    monkeypatch.setattr("nightreign_armory.capture.KWIN_RULES_PATH", rules)
    monkeypatch.setattr("nightreign_armory.capture.subprocess.run", lambda *args, **kwargs: None)
    ensure_overlay_rules()
    text = rules.read_text(encoding="utf-8")
    assert "nightreign-armory-overlay" in text
    assert "layer = overlay" in text


def test_place_armory_windows_runs_kwin_script(monkeypatch):
    seen = {}

    def fake_script(script, plugin):
        seen["plugin"] = plugin
        seen["script"] = script
        return ""

    monkeypatch.setattr("nightreign_armory.capture._run_kwin_script", fake_script)
    place_armory_windows(GameWindow("uuid", "ELDEN RING NIGHTREIGN", 1600, 0, 1920, 1080))
    assert seen["plugin"] == "nightreign-armory-place"
    assert "Nightreign Armory" in seen["script"]
