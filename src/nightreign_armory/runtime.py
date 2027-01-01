from __future__ import annotations

import os
import shutil
from pathlib import Path

from nightreign_armory.i18n import ocr_lang
from nightreign_armory.paths import CACHE_DIR, TESSDATA_DIR

HELPER_NAME = "oodledec.exe"
SYSTEM_TESSDATA_DIRS = (
    Path("/usr/share/tessdata"),
    Path("/usr/share/tesseract-ocr/5/tessdata"),
    Path("/usr/share/tesseract-ocr/4.00/tessdata"),
)


def appdir() -> Path | None:
    value = os.environ.get("APPDIR")
    return Path(value) if value else None


def helper_candidates() -> list[Path]:
    candidates: list[Path] = []
    env = os.environ.get("NIGHTREIGN_OODLE_HELPER")
    if env:
        candidates.append(Path(env))
    here = Path(__file__).resolve().parent
    candidates.append(here / HELPER_NAME)
    candidates.append(Path("/usr/lib/nightreign-armory-overlay") / HELPER_NAME)
    root = appdir()
    if root is not None:
        candidates.append(root / "usr/lib/nightreign-armory-overlay" / HELPER_NAME)
        candidates.append(root / "usr/share/nightreign-armory-overlay" / HELPER_NAME)
    return candidates


def find_bundled_helper() -> Path | None:
    for candidate in helper_candidates():
        if candidate.is_file() and candidate.stat().st_size > 0:
            return candidate
    return None


def _steam_roots() -> list[Path]:
    return [
        Path.home() / ".local/share/Steam",
        Path.home() / ".steam/steam",
        Path.home() / ".steam/root",
    ]


def proton_wine_candidates() -> list[Path]:
    candidates = [
        Path("/usr/share/steam/compatibilitytools.d/proton-cachyos-slr/files/bin/wine"),
        Path("/usr/share/steam/compatibilitytools.d/proton-cachyos/files/bin/wine"),
    ]
    search_roots = [
        Path("/usr/share/steam/compatibilitytools.d"),
        Path.home() / ".local/share/Steam/compatibilitytools.d",
        Path.home() / ".steam/root/compatibilitytools.d",
    ]
    for root in _steam_roots():
        search_roots.append(root / "compatibilitytools.d")
        search_roots.append(root / "steamapps/common")
    seen: set[Path] = set()
    ordered: list[Path] = []
    for candidate in candidates:
        if candidate not in seen:
            seen.add(candidate)
            ordered.append(candidate)
    for root in search_roots:
        if not root.is_dir():
            continue
        for child in sorted(root.iterdir()):
            wine = child / "files/bin/wine"
            if wine not in seen:
                seen.add(wine)
                ordered.append(wine)
            dist_wine = child / "dist/bin/wine"
            if dist_wine not in seen:
                seen.add(dist_wine)
                ordered.append(dist_wine)
    return ordered


def find_wine() -> str | None:
    env = os.environ.get("NIGHTREIGN_WINE")
    if env and Path(env).is_file():
        return env
    for name in ("wine", "wine64"):
        found = shutil.which(name)
        if found:
            return found
    for candidate in proton_wine_candidates():
        if candidate.is_file():
            return str(candidate)
    return None


def host_library_environment() -> dict[str, str]:
    env = os.environ.copy()
    if "NIGHTREIGN_HOST_LD_LIBRARY_PATH" not in env:
        return env
    host = env["NIGHTREIGN_HOST_LD_LIBRARY_PATH"]
    if host:
        env["LD_LIBRARY_PATH"] = host
    else:
        env.pop("LD_LIBRARY_PATH", None)
    return env


def wine_environment(wine: str) -> dict[str, str]:
    env = host_library_environment()
    wine_path = Path(wine).resolve()
    files_dir = wine_path.parent.parent
    proton_like = (files_dir / "bin" / "wineserver").exists() and (
        (files_dir / "lib").exists() or (files_dir / "lib64").exists()
    )
    if not proton_like:
        return env
    env["PATH"] = f"{wine_path.parent}:{env.get('PATH', '')}"
    lib_paths = [
        files_dir / "lib",
        files_dir / "lib64",
        files_dir / "lib" / "x86_64-linux-gnu",
        files_dir / "lib" / "wine" / "x86_64-unix",
    ]
    existing = env.get("LD_LIBRARY_PATH", "")
    parts = [str(path) for path in lib_paths if path.exists()]
    if existing:
        parts.append(existing)
    if parts:
        env["LD_LIBRARY_PATH"] = ":".join(parts)
    env.setdefault("WINEPREFIX", str(CACHE_DIR / "wineprefix"))
    return env


def find_tesseract() -> str | None:
    env = os.environ.get("NIGHTREIGN_TESSERACT")
    if env and Path(env).is_file():
        return env
    root = appdir()
    if root is not None:
        bundled = root / "usr/bin/tesseract"
        if bundled.is_file():
            return str(bundled)
    return shutil.which("tesseract")


def tessdata_search_dirs() -> list[Path]:
    dirs: list[Path] = [TESSDATA_DIR]
    prefix = os.environ.get("TESSDATA_PREFIX")
    if prefix:
        prefix_path = Path(prefix)
        dirs.append(prefix_path)
        dirs.append(prefix_path / "tessdata")
    root = appdir()
    if root is not None:
        dirs.append(root / "usr/share/tessdata")
    dirs.extend(SYSTEM_TESSDATA_DIRS)
    seen: set[Path] = set()
    ordered: list[Path] = []
    for directory in dirs:
        resolved = directory.expanduser()
        if resolved in seen:
            continue
        seen.add(resolved)
        ordered.append(resolved)
    return ordered


def find_traineddata(lang: str | None = None) -> Path | None:
    name = f"{ocr_lang(lang)}.traineddata"
    for directory in tessdata_search_dirs():
        candidate = directory / name
        if candidate.is_file() and candidate.stat().st_size > 0:
            return candidate
    return None


def tesseract_environment(traineddata: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["TESSDATA_PREFIX"] = str(traineddata.parent)
    tesseract = find_tesseract()
    if tesseract:
        env["PATH"] = f"{Path(tesseract).parent}:{env.get('PATH', '')}"
    root = appdir()
    if root is not None:
        lib_dir = root / "usr/lib"
        if lib_dir.is_dir():
            existing = env.get("LD_LIBRARY_PATH", "")
            env["LD_LIBRARY_PATH"] = f"{lib_dir}:{existing}" if existing else str(lib_dir)
    return env
