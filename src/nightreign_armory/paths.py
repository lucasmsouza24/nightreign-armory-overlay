from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = Path.home() / ".cache" / "nightreign-armory-overlay"
ARMAMENTS_PATH = CACHE_DIR / "armaments.json"
CHARACTERS_PATH = CACHE_DIR / "characters.json"
CATALOG_META_PATH = CACHE_DIR / "catalog_meta.json"
PARAMDEX_DIR = CACHE_DIR / "paramdex"
TESSDATA_DIR = CACHE_DIR / "tessdata"
OODLE_HELPER_PATH = CACHE_DIR / "oodledec.exe"
CONFIG_PATH = Path.home() / ".config" / "nightreign-armory.json"
KWIN_RULES_PATH = Path.home() / ".config" / "kwinrulesrc"
