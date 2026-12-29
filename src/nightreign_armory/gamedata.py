from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zlib
from dataclasses import dataclass
from pathlib import Path

import zstandard

from nightreign_armory.download import download_verified
from nightreign_armory.i18n import game_msg_lang, get_language, starter_greatsword
from nightreign_armory.paths import (
    CACHE_DIR,
    OODLE_HELPER_PATH,
    PARAMDEX_DIR,
    armaments_path,
    catalog_dir,
    catalog_meta_path,
    characters_path,
)
from nightreign_armory.runtime import find_bundled_helper, find_wine, wine_environment

try:
    from Cryptodome.Cipher import AES
    from Cryptodome.PublicKey import RSA
except ImportError:  # pragma: no cover
    from Crypto.Cipher import AES
    from Crypto.PublicKey import RSA

NR_REGULATION_KEY = bytes.fromhex(
    "9a8ee90c4c01a43168a17d9d75e4a7d02107ebcf43d5acb0554f941601b57918"
)
STEAM_APP_DIR = "ELDEN RING NIGHTREIGN"
PARAMDEX_COMMIT = "c3f96d436cd8f99e8a1646241e370145884159a0"
PARAMDEX_BASE = f"https://raw.githubusercontent.com/soulsmods/Paramdex/{PARAMDEX_COMMIT}/NR/Defs"
PARAMDEX_FILES = (
    "EquipParamWeapon.xml",
    "HeroParam.xml",
    "HeroStatusParam.xml",
    "HeroMenuParam.xml",
    "CharaInitParam.xml",
)
PARAMDEX_SHA256 = {
    "EquipParamWeapon.xml": "13809b9ad3829b92f330c42883f76de2cac06be6d98e15eef3687fa59153eba5",
    "HeroParam.xml": "c55b0d8caead67c527a74b724e3f24d677ae6d468b24568d55db1b6cc457638a",
    "HeroStatusParam.xml": "1b05e7e15be1792973476b3a8fff46575fa863172750a0d0fac369ad06be9d7e",
    "HeroMenuParam.xml": "4c6514e2ad6d196262845e0440f0ac64825edbd25c75df0a2c58735a5ce8f7a2",
    "CharaInitParam.xml": "7aa60b3b5176a2bf8cb573fa4b45507d3aa0ec02e61fe3fce9ac14cf147998dd",
}


def msg_paths(lang: str | None = None) -> tuple[str, ...]:
    code = game_msg_lang(lang)
    return (
        f"/msg/{code}/item.msgbnd.dcx",
        f"/msg/{code}/item_dlc01.msgbnd.dcx",
        f"/msg/{code}/menu.msgbnd.dcx",
        f"/msg/{code}/menu_dlc01.msgbnd.dcx",
    )


ARCHIVE_KEYS = {
    "data0": """-----BEGIN RSA PUBLIC KEY-----
MIIBDAKCAQEAz8F9U1V9hgKs40gdzl1ZOf3IBirf6xUEzXtDd6oSEBE6XiYocvAB
ykiK+WMdAaJL7HJ58Gt2xSRxA3t9toCGKMI/3gNAfcR0BV83gsQo0O0dVP0fqyxX
lA2pGN5B4IE8aLWPX2cNNFSFKAdjYnzsYSevzef/pgnpV1ZgPf2j2SQwNGSufYeN
3Owji8l0K2C0fKIx6gSO0cK9kvTIm8AdpvzZbBkTylT1jF3m8DsSA1OFzFJTdFyZ
bTRi85M6bmv6rHtvZc5OW21dye7Q6fmLlxOyMetLTu4dpOXjHAAf/LFTbfQpXFr9
aXO4O6I7nWDJn7FRzNlLkb8RwSyZ1/KWyQIFALEDsAc=
-----END RSA PUBLIC KEY-----
""",
    "data1": """-----BEGIN RSA PUBLIC KEY-----
MIIBDAKCAQEA0E6dtnDmT6d2+VaNkPzomUNv+T6896H//RAaTR2guPACMDNZpAsF
vV3MfNcR2BS6Cbxl55MmMWsmsZs1s293MuOdS+c99vmZbNYcXWjx0uJGO+VrRXe4
3TRzmQFh1uD+Xcq6+wYfTrGyLOdAtmwdDXNvW8jYoFDM7nsuoPKOXKtKd0uz7/MK
ZYLk1J7pAoBQqw9VD5qi2Ih86zn0VWm5lLMTI0qnutOzpZVDvZWBg/jr4Nbnr/Ox
PLeJO1tFuRuHUPuBAWtYM/J23MPqqKkQrG5z2r7PexUI744UPdmo3Sn+Mqynuxxv
V9SEhska6pStzn8R9i94wOKPTQ32HEFuUQIFAP////8=
-----END RSA PUBLIC KEY-----
""",
    "data2": """-----BEGIN RSA PUBLIC KEY-----
MIIBDAKCAQEAqpkf9yHnx8k84+WXITLFUW/STypXjZMPuw842pzNHa5L7v9gU4M5
hBHwTQs0YIcfnf+mbjqoJYnmYPBblxLjFXgwT4ICJdpnPMY75BwD0Nv28/CvvIsA
0QQWOhUeOXnm5BT26dGYi3CHHPvD14F76tJt3TO/CC3fyhdxne9Cra5G87aGTJGv
0ImsU0KPCizYX/RHQ2jdJdlB5BHzkMgLhIaEdhC3nhIqMJDNQNGKMo7rRV1tAEGf
0zIZ23PGEsPsbVg31nnnRoq338WfD9ArZZG6bM11vlfVcYmrJs7v4vBjKXnYVwVX
0rQGIfSNDnaZcEj4tsl04AqnupTdvSrHXwIFANOg6RU=
-----END RSA PUBLIC KEY-----
""",
    "data3": """-----BEGIN RSA PUBLIC KEY-----
MIIBCwKCAQEAwm2Rcw4eoP8FgWijxw1X8b9rEVFsVqy7rXWcH2yVm61yYBlzPlTq
Kqnc2VeqZSh/TLXeFY3+Om2X78RQxZNS3L3OokvD7l/0wqPIpXSSumeeL8UAZm5k
7nFA2m2HJfc+F07kNwwCEqhmFs5YQIMnWyIrqnEax/qSncFErLjIYMBMArVnVLE8
WqgsD7N8lW937dlUcT2TaPh1HfjavKOSUy/OHM9zaneyDL4NRmDdU8GmNXTSm5kP
YoSRCDIvFVj0g5iaXr60eRh0d+40TctoBUdtaoJCPOyRlmkE7qU6Q9FyyvMNbhtf
D95d+6IJejNd7kvyV/ISlB37kb2Uh9TavwIEOqKLtw==
-----END RSA PUBLIC KEY-----
""",
    "dlc01": """-----BEGIN RSA PUBLIC KEY-----
MIIBDAKCAQEA1q4MOehlD++h5Ietq9Jk97eGOJL2zDpDcu9Wk6RXK1+R3LycMBQl
L/hnPg/qqvcoViA7wLX5GOFr5lo6dtKaQqlBkBqgYHGIdBvioBPZ8BuXAjYr3sm8
N0SYC2TNHXmfw6yFC+ePsrl+gNldrO//XXY27hsGgcegfWr6JuQaJti/BOKlGb8A
RbKwyIqGc5WiWj/v0tGE1cdPi0fLQRbTrLFaQtx1roQVqsQuJ5zRGTpnj/mhaJtq
J7V0s5gLG5CCevx71lN8m7oyWk2JemzSLvllwv4tjtzrw3jNQtiYb8nzy2Spjibs
vX1iRCg5btMSiNPcSeIJ5jX+FUW9LSnrkwIFAKhopbM=
-----END RSA PUBLIC KEY-----
""",
}
WEP_TYPE_NAMES = {
    1: "Dagger",
    3: "Straight Sword",
    5: "Greatsword",
    7: "Colossal Sword",
    9: "Curved Sword",
    11: "Curved Greatsword",
    13: "Katana",
    14: "Twinblade",
    15: "Thrusting Sword",
    16: "Heavy Thrusting Sword",
    17: "Axe",
    19: "Greataxe",
    21: "Hammer",
    23: "Great Hammer",
    24: "Flail",
    25: "Spear",
    28: "Great Spear",
    29: "Halberd",
    31: "Reaper",
    35: "Fist",
    37: "Claw",
    39: "Whip",
    41: "Colossal Weapon",
    50: "Light Bow",
    51: "Bow",
    53: "Greatbow",
    55: "Crossbow",
    56: "Ballista",
    57: "Glintstone Staff",
    61: "Sacred Seal",
    65: "Small Shield",
    67: "Medium Shield",
    69: "Greatshield",
    87: "Torch",
}
SKIP_PREFERRED_TYPES = {"Small Shield", "Medium Shield"}
# Explicit conversion of HeroStatusParam level-15 stats into recommendation letters.
# The cuts follow each stat's range across the Nightfarer roster.
NIGHTFARER_LETTER_CUTS = {
    "STR": ((60, "S"), (45, "A"), (35, "B"), (18, "C"), (11, "D")),
    "DEX": ((60, "S"), (45, "A"), (35, "B"), (18, "C"), (12, "D")),
    "INT": ((50, "S"), (40, "A"), (30, "B"), (15, "C"), (1, "D")),
    "FAI": ((50, "S"), (40, "A"), (25, "B"), (15, "C"), (1, "D")),
    "ARC": ((28, "S"), (20, "A"), (12, "B"), (10, "C"), (1, "D")),
}
BIT_TYPES = {
    "s8": (8, True),
    "u8": (8, False),
    "s16": (16, True),
    "u16": (16, False),
    "s32": (32, True),
    "u32": (32, False),
    "dummy8": (8, False),
}
FIXED_SIZE = {"b32": 4, "f32": 4, "angle32": 4, "f64": 8}
DEF_OUTER = re.compile(r"^(?P<type>\S+)\s+(?P<name>.+?)(?:\s*=\s*(?P<default>\S+))?$")
DEF_BIT = re.compile(r"^(?P<name>.+?)\s*:\s*(?P<size>\d+)$")
DEF_ARRAY = re.compile(r"^(?P<name>.+?)\s*\[\s*(?P<length>\d+)\]$")
OODLE_SOURCE = Path(__file__).with_name("oodledec.c")


class GameDataError(RuntimeError):
    pass


@dataclass
class DefField:
    type: str
    name: str
    bit_size: int = -1
    array_len: int = 1


@dataclass
class ArchiveEntry:
    padded: int
    size: int
    offset: int
    archive: str
    aes_key: bytes | None = None
    aes_ranges: list[tuple[int, int]] | None = None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def nightfarer_letter(stat: str, value: int) -> str:
    if value <= 0:
        return "E"
    for limit, letter in NIGHTFARER_LETTER_CUTS[stat]:
        if value >= limit:
            return letter
    return "E"


def find_game_dir() -> Path:
    env = os.environ.get("NIGHTREIGN_GAME_DIR")
    candidates: list[Path] = []
    if env:
        candidates.append(Path(env))
    steam_roots = [
        Path.home() / ".local/share/Steam",
        Path.home() / ".steam/steam",
        Path.home() / ".steam/root",
    ]
    for root in steam_roots:
        candidates.append(root / "steamapps/common" / STEAM_APP_DIR / "Game")
        libraries = root / "steamapps/libraryfolders.vdf"
        if libraries.exists():
            text = libraries.read_text(encoding="utf-8", errors="ignore")
            for match in re.finditer(r'"path"\s+"([^"]+)"', text):
                lib = Path(match.group(1).replace("\\\\", "/"))
                candidates.append(lib / "steamapps/common" / STEAM_APP_DIR / "Game")
    seen: set[Path] = set()
    for candidate in candidates:
        resolved = candidate.expanduser()
        if resolved in seen:
            continue
        seen.add(resolved)
        if (resolved / "regulation.bin").is_file() and (resolved / "oo2core_9_win64.dll").is_file():
            return resolved
    raise GameDataError(
        "Nightreign installation not found. Set NIGHTREIGN_GAME_DIR to the Game folder."
    )


def catalog_is_current(game_dir: Path | None = None, lang: str | None = None) -> bool:
    lang = lang or get_language()
    armaments = armaments_path(lang)
    characters = characters_path(lang)
    meta_path = catalog_meta_path(lang)
    if not (armaments.exists() and characters.exists() and meta_path.exists()):
        return False
    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        game_dir = game_dir or find_game_dir()
        return (
            meta.get("regulationSha256") == sha256_file(game_dir / "regulation.bin")
            and meta.get("lang") == lang
        )
    except (OSError, GameDataError, json.JSONDecodeError):
        return False


def ensure_catalog(rebuild: bool = False, lang: str | None = None) -> None:
    lang = lang or get_language()
    game_dir = find_game_dir()
    if not rebuild and catalog_is_current(game_dir, lang):
        return
    build_catalog(game_dir, lang)


def build_catalog(game_dir: Path | None = None, lang: str | None = None) -> None:
    lang = lang or get_language()
    game_dir = game_dir or find_game_dir()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    catalog_dir(lang).mkdir(parents=True, exist_ok=True)
    defs = load_paramdefs()
    regulation_path = game_dir / "regulation.bin"
    regulation_hash = sha256_file(regulation_path)
    params = read_regulation_params(regulation_path)
    archives = Archives(game_dir)
    weapon_names = load_weapon_names(archives, lang)
    hero_names = load_hero_names(archives, lang)
    weapons = parse_param(params["EquipParamWeapon.param"], defs["EquipParamWeapon.xml"])
    heroes = parse_param(params["HeroParam.param"], defs["HeroParam.xml"])
    statuses = parse_param(params["HeroStatusParam.param"], defs["HeroStatusParam.xml"])
    menus = parse_param(params["HeroMenuParam.param"], defs["HeroMenuParam.xml"])
    inits = parse_param(params["CharaInitParam.param"], defs["CharaInitParam.xml"])

    armaments = []
    weapon_by_id = {row["id"]: row for row in weapons}
    for row in weapons:
        name = weapon_names.get(row["id"])
        if not name:
            continue
        armaments.append(
            {
                "id": row["id"],
                "name": name,
                "type": WEP_TYPE_NAMES.get(int(row["wepType"]), str(row["wepType"])),
                "STR": int(round(float(row["correctStrength"]))),
                "DEX": int(round(float(row["correctAgility"]))),
                "INT": int(round(float(row["correctMagic"]))),
                "FAI": int(round(float(row["correctFaith"]))),
                "ARC": int(round(float(row["correctLuck"]))),
            }
        )
    armaments.sort(key=lambda item: item["id"])

    status_by_id = {row["id"]: row for row in statuses}
    menu_by_id = {row["id"]: row for row in menus}
    init_by_id = {row["id"]: row for row in inits}
    characters = []
    for hero in heroes:
        name = hero_names.get(int(hero["characterNameId"]))
        if not name:
            continue
        status = _level15_status(status_by_id, int(hero["heroStatusParamId"]))
        menu = menu_by_id.get(1000 + hero["id"] - 1) or menu_by_id.get(2000 + hero["id"] - 1)
        if menu is None:
            menu = next((item for item in menus if item["id"] in {1000 + hero["id"] - 1, 2000 + hero["id"] - 1}), None)
        preferred = _preferred_types(menu, init_by_id, weapon_by_id)
        characters.append(
            {
                "id": hero["id"],
                "name": name,
                "armament_types": preferred,
                "STR": nightfarer_letter("STR", int(status["statStrength"])),
                "DEX": nightfarer_letter("DEX", int(status["statDexterity"])),
                "INT": nightfarer_letter("INT", int(status["statIntelligence"])),
                "FAI": nightfarer_letter("FAI", int(status["statFaith"])),
                "ARC": nightfarer_letter("ARC", int(status["statArcane"])),
            }
        )

    expected = starter_greatsword(lang)
    if not any(item["name"] == expected for item in armaments):
        raise GameDataError(f"Local extraction did not find {expected}.")
    if len(characters) < 8:
        raise GameDataError("Local extraction did not find the Nightfarers.")

    armaments_path(lang).write_text(json.dumps(armaments, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    characters_path(lang).write_text(json.dumps(characters, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    catalog_meta_path(lang).write_text(
        json.dumps(
            {
                "regulationSha256": regulation_hash,
                "gameDir": str(game_dir),
                "lang": lang,
                "gameMsgLang": game_msg_lang(lang),
                "armaments": len(armaments),
                "characters": len(characters),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def _level15_status(status_by_id: dict[int, dict], base_id: int) -> dict:
    anchors = [status_by_id[base_id + offset] for offset in range(4) if base_id + offset in status_by_id]
    if not anchors:
        raise GameDataError(f"HeroStatusParam has no rows for {base_id}")
    return max(anchors, key=lambda row: int(row["totalLevel"]))


def _preferred_types(menu: dict | None, init_by_id: dict[int, dict], weapon_by_id: dict[int, dict]) -> list[str]:
    if not menu:
        return []
    init = init_by_id.get(int(menu["charaInitParamId"]))
    if not init:
        return []
    types: list[str] = []
    for key in (
        "equip_Wep_Right_1",
        "equip_Wep_Right_2",
        "equip_Wep_Right_3",
        "equip_Wep_Left_1",
        "equip_Wep_Left_2",
        "equip_Wep_Left_3",
    ):
        weapon_id = int(init.get(key, -1))
        weapon = weapon_by_id.get(weapon_id)
        if not weapon:
            continue
        label = WEP_TYPE_NAMES.get(int(weapon["wepType"]))
        if label and label not in SKIP_PREFERRED_TYPES and label not in types:
            types.append(label)
    return types


def load_paramdefs() -> dict[str, list[DefField]]:
    PARAMDEX_DIR.mkdir(parents=True, exist_ok=True)
    loaded = {}
    for name in PARAMDEX_FILES:
        path = PARAMDEX_DIR / name
        if not path.exists():
            download_verified(f"{PARAMDEX_BASE}/{name}", path, PARAMDEX_SHA256[name])
        loaded[name] = parse_paramdef(path)
    return loaded


def parse_paramdef(path: Path) -> list[DefField]:
    root = ET.parse(path).getroot()
    fields: list[DefField] = []
    for node in root.find("Fields"):
        match = DEF_OUTER.match(node.attrib["Def"])
        if match is None:
            raise GameDataError(f"Invalid field in {path.name}: {node.attrib['Def']}")
        field = DefField(match.group("type").strip(), match.group("name").strip())
        bit = DEF_BIT.match(field.name)
        array = DEF_ARRAY.match(field.name)
        if bit:
            field.name = bit.group("name").strip()
            field.bit_size = int(bit.group("size"))
        elif array:
            field.name = array.group("name").strip()
            field.array_len = int(array.group("length"))
        fields.append(field)
    return fields


def read_regulation_params(path: Path) -> dict[str, bytes]:
    raw = path.read_bytes()
    binder = dcx_decompress(decrypt_regulation(raw), oodle=None)
    entries = read_bnd4(binder, oodle=None)
    wanted = {
        "EquipParamWeapon.param",
        "HeroParam.param",
        "HeroStatusParam.param",
        "HeroMenuParam.param",
        "CharaInitParam.param",
    }
    found = {}
    for entry in entries:
        stem = entry["name"].replace("\\", "/").rsplit("/", 1)[-1]
        if stem in wanted:
            found[stem] = entry["data"]
    missing = wanted - found.keys()
    if missing:
        raise GameDataError(f"regulation.bin is missing tables: {', '.join(sorted(missing))}")
    return found


def decrypt_regulation(raw: bytes) -> bytes:
    iv, body = raw[:16], raw[16:]
    body += b"\0" * ((-len(body)) % 16)
    return AES.new(NR_REGULATION_KEY, AES.MODE_CBC, iv).decrypt(body)


def dcx_decompress(data: bytes, oodle: "OodleDecompressor | None") -> bytes:
    if data[:4] != b"DCX\0":
        return data
    fmt = data[0x28:0x2C]
    uncompressed = struct.unpack(">I", data[0x1C:0x20])[0]
    compressed = struct.unpack(">I", data[0x20:0x24])[0]
    dca = data.find(b"DCA\0", 0x40, 0x80)
    if dca < 0:
        payload = data[0x4C : 0x4C + compressed]
    else:
        payload_off = dca + struct.unpack(">I", data[dca + 4 : dca + 8])[0]
        payload = data[payload_off : payload_off + compressed]
    if fmt == b"ZSTD":
        out = zstandard.ZstdDecompressor().decompressobj().decompress(payload)
    elif fmt == b"DFLT":
        out = zlib.decompress(payload)
    elif fmt == b"KRAK":
        if oodle is None:
            raise GameDataError("KRAK files need the Oodle library from the game installation.")
        out = oodle.decompress(payload, uncompressed)
    else:
        raise GameDataError(f"Unsupported DCX compression: {fmt!r}")
    if len(out) != uncompressed:
        raise GameDataError("DCX decompressed to an unexpected size.")
    return out


def read_bnd4(buf: bytes, oodle: "OodleDecompressor | None") -> list[dict]:
    if buf[:4] != b"BND4":
        raise GameDataError("File is not BND4.")
    if buf[9] != 0:
        raise GameDataError("Big-endian BND4 is not supported.")
    file_count = struct.unpack_from("<i", buf, 0x0C)[0]
    file_header_size = struct.unpack_from("<q", buf, 0x20)[0]
    unicode = buf[0x30] != 0
    raw_format = buf[0x31]
    bit_big_endian = buf[10] == 0
    reverse = bit_big_endian or ((raw_format & 1) != 0 and (raw_format & 0x80) == 0)
    fmt = raw_format if reverse else _reverse_bits(raw_format)
    entries = []
    pos = 0x40
    for _ in range(file_count):
        start = pos
        raw_flags = buf[pos]
        rev = bit_big_endian or ((raw_flags & 1) != 0 and (raw_flags & 0x80) == 0)
        flags = raw_flags if rev else _reverse_bits(raw_flags)
        pos += 8
        compressed_size = struct.unpack_from("<q", buf, pos)[0]
        pos += 8
        if fmt & 0x20:
            pos += 8
        if fmt & 0x10:
            data_off = struct.unpack_from("<q", buf, pos)[0]
            pos += 8
        else:
            data_off = struct.unpack_from("<I", buf, pos)[0]
            pos += 4
        if fmt & 0x02:
            pos += 4
        name = ""
        if fmt & 0x0C:
            name_off = struct.unpack_from("<I", buf, pos)[0]
            pos += 4
            name = _cstr_utf16(buf, name_off) if unicode else buf[name_off : buf.index(b"\0", name_off)].decode("shift_jis")
        if pos - start != file_header_size:
            raise GameDataError("Unexpected BND4 header size.")
        data = buf[data_off : data_off + compressed_size]
        if flags & 0x01 or data[:4] == b"DCX\0":
            data = dcx_decompress(data, oodle)
        entries.append({"name": name, "data": data})
    return entries


def parse_param(buf: bytes, fields: list[DefField]) -> list[dict]:
    if buf[0x2C] == 0xFF:
        raise GameDataError("Big-endian PARAM is not supported.")
    flags = buf[0x2D]
    row_count = struct.unpack_from("<H", buf, 0x0A)[0]
    long_offsets = bool(flags & 4)
    pos = 0x40 if (flags & 1 and flags & 2) or long_offsets else 0x30
    rows = []
    for _ in range(row_count):
        if long_offsets:
            row_id = struct.unpack_from("<i", buf, pos)[0]
            data_off = struct.unpack_from("<q", buf, pos + 8)[0]
            pos += 24
        else:
            row_id, data_off, _name_off = struct.unpack_from("<iII", buf, pos)
            pos += 12
        values = read_cells(buf, data_off, fields)
        values["id"] = row_id
        rows.append(values)
    return rows


def read_cells(buf: bytes, offset: int, fields: list[DefField]) -> dict:
    values = {}
    bit_off = -1
    bit_limit = -1
    bit_val = 0
    for field in fields:
        if field.type == "b32":
            values[field.name] = struct.unpack_from("<i", buf, offset)[0]
            offset += 4
        elif field.type in {"f32", "angle32"}:
            values[field.name] = struct.unpack_from("<f", buf, offset)[0]
            offset += 4
        elif field.type == "f64":
            values[field.name] = struct.unpack_from("<d", buf, offset)[0]
            offset += 8
        elif field.type == "fixstr":
            values[field.name] = buf[offset : offset + field.array_len].split(b"\0")[0].decode("shift_jis", "replace")
            offset += field.array_len
        elif field.type == "fixstrW":
            values[field.name] = buf[offset : offset + field.array_len * 2].decode("utf-16-le", "replace").split("\0")[0]
            offset += field.array_len * 2
        elif field.type in BIT_TYPES:
            limit, signed = BIT_TYPES[field.type]
            if field.bit_size == -1:
                if field.type == "dummy8":
                    values[field.name] = buf[offset : offset + field.array_len]
                    offset += field.array_len
                else:
                    fmt = {8: "b", 16: "h", 32: "i"}[limit]
                    values[field.name] = struct.unpack_from("<" + (fmt if signed else fmt.upper()), buf, offset)[0]
                    offset += limit // 8
            else:
                if bit_off == -1 or limit != bit_limit or bit_off + field.bit_size > bit_limit:
                    fmt = {8: "B", 16: "H", 32: "I"}[limit]
                    bit_val = struct.unpack_from("<" + fmt, buf, offset)[0]
                    offset += limit // 8
                    bit_off, bit_limit = 0, limit
                value = (bit_val >> bit_off) & ((1 << field.bit_size) - 1)
                if signed and value & (1 << (field.bit_size - 1)):
                    value -= 1 << field.bit_size
                bit_off += field.bit_size
                values[field.name] = value
                continue
        else:
            raise GameDataError(f"Unsupported field type: {field.type}")
        bit_off = -1
    return values


class Archives:
    def __init__(self, game_dir: Path) -> None:
        self.game_dir = game_dir
        self.index: dict[int, ArchiveEntry] = {}
        for name, pem in ARCHIVE_KEYS.items():
            header = game_dir / f"{name}.bhd"
            if not header.exists():
                continue
            key = RSA.import_key(pem)
            decrypted = _rsa_decrypt_bhd(header.read_bytes(), key)
            for path_hash, entry in _read_bhd5(decrypted, name).items():
                self.index.setdefault(path_hash, entry)

    def has(self, path: str) -> bool:
        return _path_hash(path) in self.index

    def read(self, path: str) -> bytes:
        entry = self.index.get(_path_hash(path))
        if entry is None:
            raise KeyError(path)
        read_size = entry.padded if entry.size <= 0 else max(entry.size, entry.padded)
        with (self.game_dir / f"{entry.archive}.bdt").open("rb") as handle:
            handle.seek(entry.offset)
            data = bytearray(handle.read(read_size))
        if entry.aes_key:
            cipher = AES.new(entry.aes_key, AES.MODE_ECB)
            for start, end in entry.aes_ranges or []:
                if start == -1 or end == -1:
                    continue
                length = (end - start) - (end - start) % 16
                data[start : start + length] = cipher.decrypt(bytes(data[start : start + length]))
        if entry.size > 0:
            return bytes(data[: entry.size])
        return bytes(data[: entry.padded] if entry.padded > 0 else data)


class OodleDecompressor:
    def __init__(self, game_dir: Path) -> None:
        self.dll = game_dir / "oo2core_9_win64.dll"
        if not self.dll.exists():
            raise GameDataError("oo2core_9_win64.dll is not in the Game folder.")
        self.helper = ensure_oodle_helper()
        self.wine = find_wine()
        if not self.wine:
            raise GameDataError("Wine is required to load the game's Oodle DLL.")

    def decompress(self, payload: bytes, uncompressed: int) -> bytes:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.krak"
            dst = Path(tmp) / "out.bin"
            src.write_bytes(payload)
            command = [
                self.wine,
                str(self.helper),
                _win_path(self.dll),
                _win_path(src),
                _win_path(dst),
                str(uncompressed),
            ]
            result = subprocess.run(command, capture_output=True, text=True, env=wine_environment(self.wine))
            if result.returncode != 0 or not dst.exists():
                detail = (result.stderr or result.stdout).strip()
                raise GameDataError(f"Failed to decompress with the game's Oodle library. {detail}")
            return dst.read_bytes()


def ensure_oodle_helper() -> Path:
    bundled = find_bundled_helper()
    if bundled is not None:
        return bundled
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if OODLE_HELPER_PATH.exists() and OODLE_HELPER_PATH.stat().st_mtime >= OODLE_SOURCE.stat().st_mtime:
        return OODLE_HELPER_PATH
    clang = shutil.which("clang")
    lld = shutil.which("lld-link")
    kernel32 = _find_wine_kernel32()
    if not clang or not lld or kernel32 is None:
        raise GameDataError(
            "The packaged Oodle helper is missing, and this install cannot build it."
        )
    with tempfile.TemporaryDirectory() as tmp:
        obj = Path(tmp) / "oodledec.obj"
        compile_cmd = [
            clang,
            "--target=x86_64-w64-windows-gnu",
            "-ffreestanding",
            "-fno-stack-protector",
            "-mno-stack-arg-probe",
            "-c",
            "-o",
            str(obj),
            str(OODLE_SOURCE),
        ]
        compiled = subprocess.run(compile_cmd, capture_output=True, text=True)
        if compiled.returncode != 0:
            raise GameDataError(compiled.stderr.strip() or "Failed to compile the Oodle helper.")
        linked = subprocess.run(
            [
                lld,
                "/entry:mainCRTStartup",
                "/subsystem:console",
                "/nodefaultlib",
                f"/out:{OODLE_HELPER_PATH}",
                str(obj),
                str(kernel32),
            ],
            capture_output=True,
            text=True,
        )
        if linked.returncode != 0 or not OODLE_HELPER_PATH.exists():
            raise GameDataError(linked.stderr.strip() or "Failed to build the Oodle helper.")
    return OODLE_HELPER_PATH


def load_weapon_names(archives: Archives, lang: str | None = None) -> dict[int, str]:
    oodle = OodleDecompressor(archives.game_dir)
    names: dict[int, str] = {}
    for path in msg_paths(lang):
        if "item" not in path or not archives.has(path):
            continue
        binder = dcx_decompress(archives.read(path), oodle)
        for entry in read_bnd4(binder, oodle):
            stem = entry["name"].replace("\\", "/").rsplit("/", 1)[-1].lower()
            if stem.startswith("weaponname") and stem.endswith(".fmg"):
                names.update(read_fmg(entry["data"]))
    return {key: value for key, value in names.items() if value}


def load_hero_names(archives: Archives, lang: str | None = None) -> dict[int, str]:
    oodle = OodleDecompressor(archives.game_dir)
    names: dict[int, str] = {}
    for path in msg_paths(lang):
        if "menu" not in path or not archives.has(path):
            continue
        binder = dcx_decompress(archives.read(path), oodle)
        for entry in read_bnd4(binder, oodle):
            stem = entry["name"].replace("\\", "/").rsplit("/", 1)[-1].lower()
            if stem.endswith(".fmg"):
                texts = read_fmg(entry["data"])
                for text_id in range(288050, 288060):
                    if text_id in texts and texts[text_id]:
                        names[text_id] = texts[text_id]
    return names


def read_fmg(buf: bytes) -> dict[int, str]:
    if buf[1] != 0:
        raise GameDataError("Big-endian FMG is not supported.")
    wide = buf[2] == 2
    unicode = buf[8] != 0
    group_count = struct.unpack_from("<i", buf, 0x0C)[0]
    pos = 0x14
    if wide:
        pos += 4
        offsets_off = struct.unpack_from("<q", buf, pos)[0]
        pos += 16
    else:
        offsets_off = struct.unpack_from("<i", buf, pos)[0]
        pos += 8
    texts: dict[int, str] = {}
    for _ in range(group_count):
        offset_index, first_id, last_id = struct.unpack_from("<iii", buf, pos)
        pos += 16 if wide else 12
        for index in range(last_id - first_id + 1):
            if wide:
                string_off = struct.unpack_from("<q", buf, offsets_off + (offset_index + index) * 8)[0]
            else:
                string_off = struct.unpack_from("<i", buf, offsets_off + (offset_index + index) * 4)[0]
            if string_off <= 0:
                continue
            if unicode:
                end = string_off
                while buf[end : end + 2] != b"\0\0":
                    end += 2
                texts[first_id + index] = buf[string_off:end].decode("utf-16-le")
            else:
                end = buf.index(b"\0", string_off)
                texts[first_id + index] = buf[string_off:end].decode("shift_jis", "replace")
    return texts


def _rsa_decrypt_bhd(encrypted: bytes, key: RSA.RsaKey) -> bytes:
    block = key.size_in_bytes()
    out = bytearray()
    for start in range(0, len(encrypted), block):
        chunk = encrypted[start : start + block]
        value = pow(int.from_bytes(chunk, "big"), key.e, key.n)
        out += value.to_bytes(block, "big")[1:]
    return bytes(out)


def _read_bhd5(data: bytes, archive: str) -> dict[int, ArchiveEntry]:
    if data[:4] != b"BHD5":
        raise GameDataError(f"{archive}.bhd is not BHD5 after decryption.")
    if data[4] != 0xFF:
        raise GameDataError(f"Big-endian {archive}.bhd is not supported.")
    bucket_count, buckets_off = struct.unpack_from("<ii", data, 16)
    entries: dict[int, ArchiveEntry] = {}
    for bucket in range(bucket_count):
        count, offset = struct.unpack_from("<ii", data, buckets_off + bucket * 8)
        for index in range(count):
            path_hash, padded, size, file_off, _sha, aes_off = struct.unpack_from(
                "<QiiQqq", data, offset + index * 40
            )
            entry = ArchiveEntry(padded, size, file_off, archive, None, [])
            if aes_off:
                entry.aes_key = data[aes_off : aes_off + 16]
                range_count = struct.unpack_from("<i", data, aes_off + 16)[0]
                entry.aes_ranges = [
                    struct.unpack_from("<qq", data, aes_off + 20 + item * 16) for item in range(range_count)
                ]
            entries[path_hash] = entry
    return entries


def _path_hash(path: str) -> int:
    normalized = path.lower().replace("\\", "/")
    if not normalized.startswith("/"):
        normalized = "/" + normalized
    value = 0
    for char in normalized:
        value = (value * 0x85 + ord(char)) & 0xFFFFFFFFFFFFFFFF
    return value


def _reverse_bits(value: int) -> int:
    return int(f"{value:08b}"[::-1], 2)


def _cstr_utf16(buf: bytes, offset: int) -> str:
    end = offset
    while buf[end : end + 2] != b"\0\0":
        end += 2
    return buf[offset:end].decode("utf-16-le")


def _win_path(path: Path) -> str:
    return "Z:" + str(path.resolve()).replace("/", "\\")


def _find_wine_kernel32() -> Path | None:
    candidates = [
        Path("/usr/lib/wine/x86_64-windows/libkernel32.a"),
        Path("/usr/lib64/wine/x86_64-windows/libkernel32.a"),
        Path("/usr/lib/x86_64-linux-gnu/wine/x86_64-windows/libkernel32.a"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None
