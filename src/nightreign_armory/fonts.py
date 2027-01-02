from __future__ import annotations

from pathlib import Path

from PyQt6.QtGui import QFontDatabase

FONT_FAMILY = "Noto Sans"
FONT_FILES = ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf")


def font_dir() -> Path:
    return Path(__file__).resolve().parent / "fonts"


def load_overlay_fonts() -> str:
    loaded = False
    for name in FONT_FILES:
        path = font_dir() / name
        if path.is_file() and QFontDatabase.addApplicationFont(str(path)) != -1:
            loaded = True
    return FONT_FAMILY if loaded else "Sans Serif"
