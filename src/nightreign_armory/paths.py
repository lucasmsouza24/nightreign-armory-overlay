from pathlib import Path

from nightreign_armory.i18n import DEFAULT_LANG, normalize_lang

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = Path.home() / ".cache" / "nightreign-armory-overlay"
PARAMDEX_DIR = CACHE_DIR / "paramdex"
TESSDATA_DIR = CACHE_DIR / "tessdata"
OODLE_HELPER_PATH = CACHE_DIR / "oodledec.exe"
CONFIG_PATH = Path.home() / ".config" / "nightreign-armory.json"
KWIN_RULES_PATH = Path.home() / ".config" / "kwinrulesrc"


def resolve_lang(lang: str | None = None) -> str:
    return normalize_lang(lang) or DEFAULT_LANG


def catalog_dir(lang: str | None = None) -> Path:
    return CACHE_DIR / resolve_lang(lang)


def armaments_path(lang: str | None = None) -> Path:
    return catalog_dir(lang) / "armaments.json"


def characters_path(lang: str | None = None) -> Path:
    return catalog_dir(lang) / "characters.json"


def catalog_meta_path(lang: str | None = None) -> Path:
    return catalog_dir(lang) / "catalog_meta.json"
