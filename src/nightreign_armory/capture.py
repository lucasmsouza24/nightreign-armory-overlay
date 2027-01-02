from __future__ import annotations

import configparser
import os
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from nightreign_armory.i18n import t
from nightreign_armory.paths import KWIN_RULES_PATH
from nightreign_armory.runtime import host_library_environment

GAME_CLASS = "steam_app_2622380"
GAME_CAPTION = "ELDEN RING NIGHTREIGN"
PANEL_WIDTH = 360
PANEL_HEIGHT = 270
PANEL_RIGHT_MARGIN = 24
PANEL_BOTTOM_MARGIN = 32


@dataclass
class GameWindow:
    uuid: str
    caption: str
    x: int
    y: int
    width: int
    height: int


def available_geometry_for_rect(
    x: int, y: int, width: int, height: int
) -> tuple[int, int, int, int]:
    try:
        from PyQt6.QtCore import QPoint
        from PyQt6.QtGui import QGuiApplication
    except ImportError:
        return x, y, width, height
    app = QGuiApplication.instance()
    if app is None:
        return x, y, width, height
    screen = QGuiApplication.screenAt(QPoint(x + max(width // 2, 0), y + max(height // 2, 0)))
    if screen is None:
        screen = QGuiApplication.primaryScreen()
    if screen is None:
        return x, y, width, height
    rect = screen.availableGeometry()
    return rect.x(), rect.y(), rect.width(), rect.height()


def panel_origin(
    game_x: int,
    game_y: int,
    game_width: int,
    game_height: int,
    available: tuple[int, int, int, int] | None = None,
) -> tuple[int, int]:
    if available is None:
        available = available_geometry_for_rect(game_x, game_y, game_width, game_height)
    avail_x, avail_y, avail_w, avail_h = available
    right = min(game_x + game_width, avail_x + avail_w)
    bottom = min(game_y + game_height, avail_y + avail_h)
    panel_x = max(avail_x, right - PANEL_WIDTH - PANEL_RIGHT_MARGIN)
    panel_y = max(avail_y, bottom - PANEL_HEIGHT - PANEL_BOTTOM_MARGIN)
    if panel_x + PANEL_WIDTH > avail_x + avail_w:
        panel_x = max(avail_x, avail_x + avail_w - PANEL_WIDTH)
    if panel_y + PANEL_HEIGHT > avail_y + avail_h:
        panel_y = max(avail_y, avail_y + avail_h - PANEL_HEIGHT)
    return panel_x, panel_y


def _run_kwin_script(script: str, plugin: str, collect_output: bool = True) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as handle:
        handle.write(script)
        script_path = handle.name
    try:
        host_env = host_library_environment()
        subprocess.run(
            ["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.unloadScript", plugin],
            check=False,
            capture_output=True,
            text=True,
            env=host_env,
        )
        loaded = subprocess.run(
            ["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.loadScript", script_path, plugin],
            check=True,
            capture_output=True,
            text=True,
            env=host_env,
        )
        subprocess.run(
            ["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.start"],
            check=True,
            capture_output=True,
            text=True,
            env=host_env,
        )
        time.sleep(0.25)
        if not collect_output:
            return ""
        journal = subprocess.run(
            ["journalctl", "--user", "-n", "250", "--no-pager", "-o", "cat"],
            check=True,
            capture_output=True,
            text=True,
            env=host_env,
        )
        return journal.stdout
    finally:
        os.unlink(script_path)
        subprocess.run(
            ["qdbus6", "org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting.unloadScript", plugin],
            check=False,
            capture_output=True,
            text=True,
            env=host_env,
        )
        _ = loaded


def find_game_window() -> GameWindow | None:
    marker = f"NIGHTREIGN_ARMORY_{int(time.time() * 1000)}"
    script = f"""
var windows = workspace.windowList();
for (var i = 0; i < windows.length; i++) {{
    var w = windows[i];
    var cls = String(w.resourceClass);
    var caption = String(w.caption);
    if (cls === "{GAME_CLASS}" || caption.indexOf("{GAME_CAPTION}") !== -1) {{
        print("{marker}|" + w.internalId + "|" + caption + "|" + w.x + "|" + w.y + "|" + w.width + "|" + w.height);
    }}
}}
"""
    output = _run_kwin_script(script, "nightreign-armory-find")
    for line in output.splitlines():
        if marker not in line:
            continue
        payload = line[line.index(marker) :]
        parts = payload.split("|")
        if len(parts) != 7:
            continue
        return GameWindow(
            uuid=parts[1],
            caption=parts[2],
            x=int(float(parts[3])),
            y=int(float(parts[4])),
            width=int(float(parts[5])),
            height=int(float(parts[6])),
        )
    return None


def ensure_overlay_rules() -> None:
    rules = {
        "nightreign-armory-overlay": {
            "Description": "Nightreign Armory Overlay",
            "title": "Nightreign Armory Overlay",
            "titlematch": "1",
            "layer": "overlay",
            "layerrule": "2",
            "above": "true",
            "aboverule": "2",
            "skiptaskbar": "true",
            "skiptaskbarrule": "2",
            "skipswitcher": "true",
            "skipswitcherrule": "2",
            "acceptfocus": "false",
            "acceptfocusrule": "2",
        },
        "nightreign-armory-panel": {
            "Description": "Nightreign Armory",
            "title": "Nightreign Armory",
            "titlematch": "1",
            "layer": "overlay",
            "layerrule": "2",
            "above": "true",
            "aboverule": "2",
            "skiptaskbar": "false",
            "skiptaskbarrule": "2",
            "skipswitcher": "false",
            "skipswitcherrule": "2",
        },
    }
    parser = configparser.ConfigParser()
    parser.optionxform = str
    if KWIN_RULES_PATH.exists():
        parser.read(KWIN_RULES_PATH, encoding="utf-8")
    if not parser.has_section("General"):
        parser.add_section("General")
    raw_rules = parser.get("General", "rules", fallback="") or parser.get("General", "Order", fallback="")
    existing = [item for item in raw_rules.split(",") if item]
    changed = False
    for rule_id, values in rules.items():
        if rule_id not in existing:
            existing.append(rule_id)
            changed = True
        if not parser.has_section(rule_id):
            parser.add_section(rule_id)
            changed = True
        for key, value in values.items():
            if parser.get(rule_id, key, fallback=None) != value:
                parser.set(rule_id, key, value)
                changed = True
    parser.set("General", "rules", ",".join(existing))
    parser.set("General", "count", str(len(existing)))
    if not changed:
        return
    KWIN_RULES_PATH.parent.mkdir(parents=True, exist_ok=True)
    with KWIN_RULES_PATH.open("w", encoding="utf-8") as handle:
        parser.write(handle)
    subprocess.run(
        ["qdbus6", "org.kde.KWin", "/KWin", "reconfigure"],
        check=False,
        capture_output=True,
        text=True,
        env=host_library_environment(),
    )


def place_armory_windows(game: GameWindow) -> None:
    panel_x, panel_y = panel_origin(
        game.x,
        game.y,
        game.width,
        game.height,
        available_geometry_for_rect(game.x, game.y, game.width, game.height),
    )
    script = f"""
var windows = workspace.windowList();
for (var i = 0; i < windows.length; i++) {{
    var w = windows[i];
    var caption = String(w.caption);
    if (caption === "Nightreign Armory Overlay") {{
        w.keepAbove = true;
        if (w.x !== {game.x} || w.y !== {game.y} || w.width !== {game.width} || w.height !== {game.height}) {{
            w.frameGeometry = {{x: {game.x}, y: {game.y}, width: {game.width}, height: {game.height}}};
        }}
        workspace.raiseWindow(w);
    }}
    if (caption === "Nightreign Armory") {{
        if (w.minimized) {{
            continue;
        }}
        w.keepAbove = true;
        if (Math.abs(w.x - {panel_x}) > 2 || Math.abs(w.y - {panel_y}) > 2) {{
            w.frameGeometry = {{x: {panel_x}, y: {panel_y}, width: w.width, height: w.height}};
        }}
        workspace.raiseWindow(w);
    }}
}}
"""
    _run_kwin_script(script, "nightreign-armory-place", collect_output=False)


def capture_window(uuid: str) -> Image.Image:
    from gi.repository import Gio, GLib

    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    read_fd, write_fd = os.pipe()
    params = GLib.Variant(
        "(sa{sv}h)",
        (
            uuid,
            {
                "include-decoration": GLib.Variant("b", False),
                "include-cursor": GLib.Variant("b", False),
            },
            0,
        ),
    )
    fd_list = Gio.UnixFDList.new_from_array([write_fd])
    result, _ = bus.call_with_unix_fd_list_sync(
        "org.kde.KWin",
        "/org/kde/KWin/ScreenShot2",
        "org.kde.KWin.ScreenShot2",
        "CaptureWindow",
        params,
        GLib.VariantType.new("(a{sv})"),
        Gio.DBusCallFlags.NONE,
        -1,
        fd_list,
        None,
    )
    os.close(write_fd)
    meta = result.unpack()[0]
    chunks: list[bytes] = []
    while True:
        data = os.read(read_fd, 1024 * 1024)
        if not data:
            break
        chunks.append(data)
    os.close(read_fd)
    raw = b"".join(chunks)
    width = int(meta["width"])
    height = int(meta["height"])
    stride = int(meta.get("stride", width * 4))
    image = Image.frombuffer("RGBA", (width, height), raw, "raw", "BGRA", stride, 1)
    return image.convert("RGB")


def capture_game() -> tuple[GameWindow, Image.Image]:
    window = find_game_window()
    if window is None:
        raise RuntimeError(t("game_window_missing"))
    return window, capture_window(window.uuid)


def image_is_black(image: Image.Image, threshold: int = 8) -> bool:
    extrema = image.convert("L").getextrema()
    return extrema[1] <= threshold


def save_proof(path: Path) -> dict:
    window, image = capture_game()
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
    return {
        "uuid": window.uuid,
        "size": image.size,
        "black": image_is_black(image),
        "luma": image.convert("L").getextrema(),
        "path": str(path),
    }
