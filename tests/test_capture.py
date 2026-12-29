import re

from PIL import Image

from nightreign_armory.capture import (
    GameWindow,
    capture_game,
    ensure_overlay_rules,
    find_game_window,
    image_is_black,
    place_armory_windows,
    save_proof,
)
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


def _marker_from_script(script: str) -> str:
    match = re.search(r"NIGHTREIGN_ARMORY_\d+", script)
    assert match is not None
    return match.group(0)


def test_find_game_window_reads_marked_script_line(monkeypatch):
    def fake_script(script, plugin):
        marker = _marker_from_script(script)
        return f"noise\n{marker}|{{uuid}}|ELDEN RING NIGHTREIGN|1600|0|1920|1080\n"

    monkeypatch.setattr("nightreign_armory.capture._run_kwin_script", fake_script)
    window = find_game_window()
    assert window == GameWindow("{uuid}", "ELDEN RING NIGHTREIGN", 1600, 0, 1920, 1080)


def test_find_game_window_ignores_incomplete_or_unmarked_output(monkeypatch):
    def incomplete(script, plugin):
        marker = _marker_from_script(script)
        return f"{marker}|only-two-parts\nother window\n"

    monkeypatch.setattr("nightreign_armory.capture._run_kwin_script", incomplete)
    assert find_game_window() is None
    monkeypatch.setattr("nightreign_armory.capture._run_kwin_script", lambda script, plugin: "no marker here")
    assert find_game_window() is None


def test_save_proof_writes_captured_image(tmp_path, monkeypatch):
    image = Image.new("RGB", (16, 8), (40, 40, 40))
    window = GameWindow("uuid", "ELDEN RING NIGHTREIGN", 0, 0, 16, 8)
    monkeypatch.setattr("nightreign_armory.capture.capture_game", lambda: (window, image))
    path = tmp_path / "proof" / "nightreign.png"
    payload = save_proof(path)
    assert path.exists()
    assert payload["uuid"] == "uuid"
    assert payload["size"] == (16, 8)
    assert payload["black"] is False
    assert payload["path"] == str(path)


def test_place_armory_windows_runs_kwin_script(monkeypatch):
    seen = {}

    def fake_script(script, plugin, collect_output=True):
        seen["plugin"] = plugin
        seen["script"] = script
        seen["collect_output"] = collect_output
        return ""

    monkeypatch.setattr("nightreign_armory.capture._run_kwin_script", fake_script)
    place_armory_windows(GameWindow("uuid", "ELDEN RING NIGHTREIGN", 1600, 0, 1920, 1080))
    assert seen["plugin"] == "nightreign-armory-place"
    assert seen["collect_output"] is False
    assert "Nightreign Armory" in seen["script"]


def test_place_armory_windows_does_not_read_journal(monkeypatch):
    commands: list[list[str]] = []

    def fake_run(command, check=False, capture_output=False, text=False):
        commands.append(list(command))

        class Result:
            stdout = ""

        return Result()

    monkeypatch.setattr("nightreign_armory.capture.subprocess.run", fake_run)
    monkeypatch.setattr("nightreign_armory.capture.time.sleep", lambda _seconds: None)
    place_armory_windows(GameWindow("uuid", "ELDEN RING NIGHTREIGN", 1600, 0, 1920, 1080))
    assert commands
    assert all(command[0] != "journalctl" for command in commands)
