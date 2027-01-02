import configparser
import re

from PIL import Image

from nightreign_armory.capture import (
    PANEL_HEIGHT,
    PANEL_RIGHT_MARGIN,
    PANEL_WIDTH,
    GameWindow,
    available_geometry_for_rect,
    capture_game,
    ensure_overlay_rules,
    find_game_window,
    image_is_black,
    panel_origin,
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


def _read_rules(path):
    parser = configparser.ConfigParser()
    parser.optionxform = str
    parser.read(path, encoding="utf-8")
    return parser


def test_ensure_overlay_rules_writes_temp_config(tmp_path, monkeypatch):
    rules = tmp_path / "kwinrulesrc"
    monkeypatch.setattr("nightreign_armory.capture.KWIN_RULES_PATH", rules)
    monkeypatch.setattr("nightreign_armory.capture.subprocess.run", lambda *args, **kwargs: None)
    ensure_overlay_rules()
    parser = _read_rules(rules)
    assert parser.has_section("nightreign-armory-overlay")
    assert parser.get("nightreign-armory-overlay", "layer") == "overlay"
    assert parser.get("nightreign-armory-overlay", "skiptaskbar") == "true"
    assert parser.get("nightreign-armory-overlay", "skipswitcher") == "true"
    assert parser.get("nightreign-armory-panel", "skiptaskbar") == "false"
    assert parser.get("nightreign-armory-panel", "skipswitcher") == "false"
    assert parser.get("nightreign-armory-panel", "layer") == "overlay"
    assert parser.get("nightreign-armory-panel", "above") == "true"
    assert parser.get("nightreign-armory-panel", "title") == "Nightreign Armory"


def test_ensure_overlay_rules_updates_old_panel_skip_flags(tmp_path, monkeypatch):
    rules = tmp_path / "kwinrulesrc"
    rules.write_text(
        "\n".join(
            [
                "[General]",
                "rules=nightreign-armory-overlay,nightreign-armory-panel",
                "count=2",
                "",
                "[nightreign-armory-overlay]",
                "skiptaskbar=true",
                "skipswitcher=true",
                "",
                "[nightreign-armory-panel]",
                "skiptaskbar=true",
                "skipswitcher=true",
                "",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr("nightreign_armory.capture.KWIN_RULES_PATH", rules)
    monkeypatch.setattr("nightreign_armory.capture.subprocess.run", lambda *args, **kwargs: None)
    ensure_overlay_rules()
    parser = _read_rules(rules)
    assert parser.get("nightreign-armory-overlay", "skiptaskbar") == "true"
    assert parser.get("nightreign-armory-overlay", "skipswitcher") == "true"
    assert parser.get("nightreign-armory-panel", "skiptaskbar") == "false"
    assert parser.get("nightreign-armory-panel", "skipswitcher") == "false"


def test_ensure_overlay_rules_leaves_current_panel_visibility(tmp_path, monkeypatch):
    rules = tmp_path / "kwinrulesrc"
    reconfigure_calls: list[list[str]] = []
    monkeypatch.setattr("nightreign_armory.capture.KWIN_RULES_PATH", rules)
    monkeypatch.setattr(
        "nightreign_armory.capture.subprocess.run",
        lambda command, **kwargs: reconfigure_calls.append(list(command)),
    )
    ensure_overlay_rules()
    first = rules.read_text(encoding="utf-8")
    reconfigure_calls.clear()
    ensure_overlay_rules()
    assert rules.read_text(encoding="utf-8") == first
    assert reconfigure_calls == []
    parser = _read_rules(rules)
    assert parser.get("nightreign-armory-panel", "skiptaskbar") == "false"
    assert parser.get("nightreign-armory-overlay", "skiptaskbar") == "true"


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
    monkeypatch.setattr(
        "nightreign_armory.capture.available_geometry_for_rect",
        lambda x, y, width, height: (x, y, width, height - 48),
    )
    game = GameWindow("uuid", "ELDEN RING NIGHTREIGN", 1600, 0, 1920, 1080)
    place_armory_windows(game)
    assert seen["plugin"] == "nightreign-armory-place"
    assert seen["collect_output"] is False
    panel_x, panel_y = panel_origin(game.x, game.y, game.width, game.height, (1600, 0, 1920, 1032))
    assert panel_x == 1600 + 1920 - PANEL_WIDTH - PANEL_RIGHT_MARGIN
    assert panel_y == 1032 - PANEL_HEIGHT - 32
    assert f"x: {panel_x}" in seen["script"]
    assert f"y: {panel_y}" in seen["script"]
    overlay_block, panel_block = seen["script"].split('caption === "Nightreign Armory Overlay"', 1)[1].split(
        'caption === "Nightreign Armory"', 1
    )
    assert "minimized" not in overlay_block
    assert "workspace.raiseWindow(w)" in overlay_block
    assert "if (w.minimized)" in panel_block
    assert "continue;" in panel_block
    assert "workspace.raiseWindow(w)" in panel_block


def test_panel_origin_aligns_with_the_available_work_area():
    assert panel_origin(0, 0, 200, 100, (0, 0, 200, 100)) == (0, 0)
    assert panel_origin(10, 20, 1920, 1080, (10, 20, 1920, 1032)) == (
        10 + 1920 - PANEL_WIDTH - PANEL_RIGHT_MARGIN,
        20 + 1032 - PANEL_HEIGHT - 32,
    )
    assert panel_origin(0, 0, 1920, 1080, (0, 36, 1920, 1044)) == (
        1920 - PANEL_WIDTH - PANEL_RIGHT_MARGIN,
        36 + 1044 - PANEL_HEIGHT - 32,
    )


def test_available_geometry_falls_back_without_a_qt_app(monkeypatch):
    monkeypatch.setattr("PyQt6.QtGui.QGuiApplication.instance", lambda: None)
    assert available_geometry_for_rect(10, 20, 1920, 1080) == (10, 20, 1920, 1080)


def test_available_geometry_reads_the_qt_work_area():
    import os

    from PyQt6.QtWidgets import QApplication

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    assert app is not None
    x, y, width, height = available_geometry_for_rect(0, 0, 1920, 1080)
    assert width > 0
    assert height > 0
    assert panel_origin(0, 0, 1920, 1080)[1] == y + height - PANEL_HEIGHT - 32


def test_place_armory_windows_does_not_read_journal(monkeypatch):
    commands: list[list[str]] = []

    def fake_run(command, check=False, capture_output=False, text=False, env=None):
        commands.append(list(command))

        class Result:
            stdout = ""

        return Result()

    monkeypatch.setattr("nightreign_armory.capture.subprocess.run", fake_run)
    monkeypatch.setattr("nightreign_armory.capture.time.sleep", lambda _seconds: None)
    place_armory_windows(GameWindow("uuid", "ELDEN RING NIGHTREIGN", 1600, 0, 1920, 1080))
    assert commands
    assert all(command[0] != "journalctl" for command in commands)


def test_kwin_host_tools_restore_appimage_library_path(monkeypatch):
    seen_envs: list[dict[str, str] | None] = []

    def fake_run(command, check=False, capture_output=False, text=False, env=None):
        seen_envs.append(env)

        class Result:
            stdout = ""

        return Result()

    monkeypatch.setenv("LD_LIBRARY_PATH", "/tmp/appimage-libs")
    monkeypatch.setenv("NIGHTREIGN_HOST_LD_LIBRARY_PATH", "/usr/lib")
    monkeypatch.setattr("nightreign_armory.capture.subprocess.run", fake_run)
    monkeypatch.setattr("nightreign_armory.capture.time.sleep", lambda _seconds: None)
    place_armory_windows(GameWindow("uuid", "ELDEN RING NIGHTREIGN", 1600, 0, 1920, 1080))
    assert seen_envs
    assert all(env is not None and env.get("LD_LIBRARY_PATH") == "/usr/lib" for env in seen_envs)
