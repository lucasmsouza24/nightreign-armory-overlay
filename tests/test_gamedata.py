import json
import struct
import zlib

import pytest
import zstandard

from nightreign_armory.gamedata import (
    DefField,
    GameDataError,
    OodleDecompressor,
    _level15_status,
    _path_hash,
    _preferred_types,
    _read_bhd5,
    _reverse_bits,
    _win_path,
    catalog_is_current,
    dcx_decompress,
    decrypt_regulation,
    ensure_catalog,
    ensure_oodle_helper,
    find_game_dir,
    msg_paths,
    nightfarer_letter,
    parse_param,
    load_paramdefs,
    parse_paramdef,
    read_bnd4,
    read_fmg,
    sha256_file,
)
from nightreign_armory.i18n import set_language, t
from nightreign_armory.recommend import recommendation


def test_msg_paths_follow_language():
    assert all("/engus/" in path for path in msg_paths("en"))
    assert all("/porbr/" in path for path in msg_paths("pt"))


def test_catalog_is_current_requires_files_hash_and_lang(tmp_path, monkeypatch):
    game_dir = tmp_path / "Game"
    game_dir.mkdir()
    regulation = game_dir / "regulation.bin"
    regulation.write_bytes(b"regulation")
    digest = sha256_file(regulation)

    cache = tmp_path / "cache"
    monkeypatch.setattr("nightreign_armory.paths.CACHE_DIR", cache)
    set_language("en")
    assert catalog_is_current(game_dir, "en") is False

    lang_dir = cache / "en"
    lang_dir.mkdir(parents=True)
    (lang_dir / "armaments.json").write_text("[]\n", encoding="utf-8")
    (lang_dir / "characters.json").write_text("[]\n", encoding="utf-8")
    (lang_dir / "catalog_meta.json").write_text(
        json.dumps({"regulationSha256": digest, "lang": "en"}) + "\n",
        encoding="utf-8",
    )
    assert catalog_is_current(game_dir, "en") is True

    (lang_dir / "catalog_meta.json").write_text(
        json.dumps({"regulationSha256": "deadbeef", "lang": "en"}) + "\n",
        encoding="utf-8",
    )
    assert catalog_is_current(game_dir, "en") is False

    (lang_dir / "catalog_meta.json").write_text(
        json.dumps({"regulationSha256": digest, "lang": "pt"}) + "\n",
        encoding="utf-8",
    )
    assert catalog_is_current(game_dir, "en") is False


def test_ensure_oodle_helper_uses_packaged_binary(monkeypatch, tmp_path):
    helper = tmp_path / "oodledec.exe"
    helper.write_bytes(b"MZ")
    monkeypatch.setattr("nightreign_armory.gamedata.find_bundled_helper", lambda: helper)

    def fail_which(_name):
        raise AssertionError("clang should not be required")

    monkeypatch.setattr("nightreign_armory.gamedata.shutil.which", fail_which)
    assert ensure_oodle_helper() == helper


def test_nightfarer_letter_cuts():
    assert nightfarer_letter("STR", 0) == "E"
    assert nightfarer_letter("STR", 11) == "D"
    assert nightfarer_letter("STR", 54) == "A"
    assert nightfarer_letter("DEX", 60) == "S"
    assert nightfarer_letter("ARC", 9) == "D"
    assert nightfarer_letter("STR", 10) == "E"


def test_find_game_dir_uses_env(tmp_path, monkeypatch):
    game = tmp_path / "Game"
    game.mkdir()
    (game / "regulation.bin").write_bytes(b"reg")
    (game / "oo2core_9_win64.dll").write_bytes(b"dll")
    monkeypatch.setenv("NIGHTREIGN_GAME_DIR", str(game))
    assert find_game_dir() == game


def test_find_game_dir_raises_when_missing(monkeypatch, tmp_path):
    monkeypatch.setenv("NIGHTREIGN_GAME_DIR", str(tmp_path / "missing"))
    monkeypatch.setattr("nightreign_armory.gamedata.Path.home", lambda: tmp_path)
    set_language("en")
    with pytest.raises(GameDataError, match="Nightreign installation not found"):
        find_game_dir()
    set_language("pt")
    with pytest.raises(GameDataError, match="Instalação do Nightreign não encontrada"):
        find_game_dir()
    assert t("game_dir_missing", lang="en") != t("game_dir_missing", lang="pt")


def test_ensure_catalog_skips_rebuild_when_current(monkeypatch):
    monkeypatch.setattr("nightreign_armory.gamedata.find_game_dir", lambda: "game")
    monkeypatch.setattr("nightreign_armory.gamedata.catalog_is_current", lambda game_dir, lang: True)
    called = {"build": False}

    def fail_build(*_args, **_kwargs):
        called["build"] = True

    monkeypatch.setattr("nightreign_armory.gamedata.build_catalog", fail_build)
    ensure_catalog(lang="en")
    assert called["build"] is False


def test_dcx_passthrough_and_dflt_zstd():
    assert dcx_decompress(b"plain", None) == b"plain"
    payload = b"nightreign"
    compressed = zlib.compress(payload)
    header = bytearray(0x4C)
    header[0:4] = b"DCX\0"
    struct.pack_into(">I", header, 0x1C, len(payload))
    struct.pack_into(">I", header, 0x20, len(compressed))
    header[0x28:0x2C] = b"DFLT"
    assert dcx_decompress(bytes(header) + compressed, None) == payload

    zpayload = zstandard.ZstdCompressor().compress(payload)
    header[0x28:0x2C] = b"ZSTD"
    struct.pack_into(">I", header, 0x20, len(zpayload))
    assert dcx_decompress(bytes(header) + zpayload, None) == payload


def test_dcx_krak_requires_oodle():
    header = bytearray(0x4C)
    header[0:4] = b"DCX\0"
    struct.pack_into(">I", header, 0x1C, 4)
    struct.pack_into(">I", header, 0x20, 4)
    header[0x28:0x2C] = b"KRAK"
    with pytest.raises(GameDataError):
        dcx_decompress(bytes(header) + b"data", None)


def test_dcx_rejects_unsupported_compression():
    header = bytearray(0x4C)
    header[0:4] = b"DCX\0"
    struct.pack_into(">I", header, 0x1C, 4)
    struct.pack_into(">I", header, 0x20, 4)
    header[0x28:0x2C] = b"XXXX"
    set_language("en")
    with pytest.raises(GameDataError, match="Unsupported DCX compression"):
        dcx_decompress(bytes(header) + b"data", None)
    set_language("pt")
    with pytest.raises(GameDataError, match="Compressão DCX não suportada"):
        dcx_decompress(bytes(header) + b"data", None)


def test_read_bnd4_rejects_invalid_header():
    set_language("en")
    with pytest.raises(GameDataError, match="File is not BND4"):
        read_bnd4(b"XXXX", None)
    set_language("pt")
    with pytest.raises(GameDataError, match="não é BND4"):
        read_bnd4(b"XXXX", None)


def test_oodle_decompressor_requires_dll_and_wine(tmp_path, monkeypatch):
    set_language("en")
    with pytest.raises(GameDataError, match="oo2core_9_win64.dll"):
        OodleDecompressor(tmp_path)
    (tmp_path / "oo2core_9_win64.dll").write_bytes(b"dll")
    helper = tmp_path / "oodledec.exe"
    helper.write_bytes(b"MZ")
    monkeypatch.setattr("nightreign_armory.gamedata.ensure_oodle_helper", lambda: helper)
    monkeypatch.setattr("nightreign_armory.gamedata.find_wine", lambda: None)
    with pytest.raises(GameDataError, match="Wine is required"):
        OodleDecompressor(tmp_path)
    set_language("pt")
    with pytest.raises(GameDataError, match="Wine é necessário"):
        OodleDecompressor(tmp_path)


def test_decrypt_regulation_roundtrip():
    from nightreign_armory.gamedata import AES, NR_REGULATION_KEY

    iv = b"0123456789abcdef"
    plain = b"abcdefghijklmnop"
    encrypted = iv + AES.new(NR_REGULATION_KEY, AES.MODE_CBC, iv).encrypt(plain)
    assert decrypt_regulation(encrypted) == plain


def _fmg_bytes(text_id: int, text: str) -> bytes:
    encoded = text.encode("utf-16-le") + b"\0\0"
    header = bytearray(0x28)
    header[8] = 1
    struct.pack_into("<i", header, 0x0C, 1)
    struct.pack_into("<i", header, 0x14, 0x28)
    struct.pack_into("<iii", header, 0x1C, 0, text_id, text_id)
    offsets = struct.pack("<i", 0x2C)
    return bytes(header) + offsets + encoded


def test_read_fmg_unicode_string():
    texts = read_fmg(_fmg_bytes(10, "Wylder"))
    assert texts[10] == "Wylder"


def test_read_bnd4_reads_named_entry():
    name = "WeaponName.fmg".encode("utf-16-le") + b"\0\0"
    data = b"payload"
    header_size = 0x28
    name_off = 0x40 + header_size
    data_off = name_off + len(name)
    buf = bytearray(data_off + len(data))
    buf[0:4] = b"BND4"
    buf[9] = 0
    buf[10] = 0
    struct.pack_into("<i", buf, 0x0C, 1)
    struct.pack_into("<q", buf, 0x20, header_size)
    buf[0x30] = 1
    buf[0x31] = 0x3E
    pos = 0x40
    buf[pos] = 0
    struct.pack_into("<q", buf, pos + 8, len(data))
    struct.pack_into("<q", buf, pos + 24, data_off)
    struct.pack_into("<I", buf, pos + 36, name_off)
    buf[name_off:name_off + len(name)] = name
    buf[data_off:data_off + len(data)] = data
    entries = read_bnd4(bytes(buf), None)
    assert entries[0]["name"] == "WeaponName.fmg"
    assert entries[0]["data"] == data


def test_parse_paramdef_and_param(tmp_path):
    xml = tmp_path / "EquipParamWeapon.xml"
    xml.write_text(
        """<PARAMDEF><Fields>
        <Field Def="u8 wepType"/>
        <Field Def="f32 correctStrength"/>
        </Fields></PARAMDEF>""",
        encoding="utf-8",
    )
    fields = parse_paramdef(xml)
    assert [field.name for field in fields] == ["wepType", "correctStrength"]
    buf = bytearray(0x60)
    struct.pack_into("<H", buf, 0x0A, 1)
    struct.pack_into("<iII", buf, 0x30, 7, 0x50, 0)
    buf[0x50] = 5
    struct.pack_into("<f", buf, 0x51, 54.0)
    rows = parse_param(bytes(buf), fields)
    assert rows[0]["id"] == 7
    assert rows[0]["wepType"] == 5
    assert rows[0]["correctStrength"] == pytest.approx(54.0)


def test_read_cells_bitfields():
    from nightreign_armory.gamedata import read_cells

    fields = [
        DefField("u8", "low", bit_size=3),
        DefField("u8", "high", bit_size=5),
    ]
    values = read_cells(bytes([0b10101_011]), 0, fields)
    assert values["low"] == 0b011
    assert values["high"] == 0b10101


def test_helper_functions_for_catalog_build():
    assert _reverse_bits(0b00000001) == 0b10000000
    assert _path_hash("msg/engus/item.msgbnd.dcx") == _path_hash("/msg/engus/item.msgbnd.dcx")
    assert _win_path(__import__("pathlib").Path("/tmp/file")).startswith("Z:")
    status = _level15_status({10: {"totalLevel": 1}, 11: {"totalLevel": 15}}, 10)
    assert status["totalLevel"] == 15
    types = _preferred_types(
        {"charaInitParamId": 1},
        {1: {"equip_Wep_Right_1": 9, "equip_Wep_Left_1": 8}},
        {9: {"wepType": 5}, 8: {"wepType": 65}},
    )
    assert types == ["Greatsword"]


def test_read_bhd5_rejects_invalid_header():
    with pytest.raises(GameDataError):
        _read_bhd5(b"XXXX", "data0")


def test_ensure_oodle_helper_reuses_cache(monkeypatch, tmp_path):
    helper = tmp_path / "oodledec.exe"
    helper.write_bytes(b"MZ")
    source = tmp_path / "oodledec.c"
    source.write_text("int main(){}", encoding="utf-8")
    helper.touch()
    monkeypatch.setattr("nightreign_armory.gamedata.find_bundled_helper", lambda: None)
    monkeypatch.setattr("nightreign_armory.gamedata.CACHE_DIR", tmp_path)
    monkeypatch.setattr("nightreign_armory.gamedata.OODLE_HELPER_PATH", helper)
    monkeypatch.setattr("nightreign_armory.gamedata.OODLE_SOURCE", source)
    assert ensure_oodle_helper() == helper


def test_load_paramdefs_downloads_missing_files(tmp_path, monkeypatch):
    monkeypatch.setattr("nightreign_armory.gamedata.PARAMDEX_DIR", tmp_path)
    downloaded = []

    def fake_download(url, dest, expected_sha256, timeout=60):
        downloaded.append((url, dest.name, expected_sha256))
        dest.write_text(
            """<PARAMDEF><Fields><Field Def="u8 wepType"/></Fields></PARAMDEF>""",
            encoding="utf-8",
        )
        return dest

    monkeypatch.setattr("nightreign_armory.gamedata.download_verified", fake_download)
    loaded = load_paramdefs()
    assert set(loaded) == {
        "EquipParamWeapon.xml",
        "HeroParam.xml",
        "HeroStatusParam.xml",
        "HeroMenuParam.xml",
        "CharaInitParam.xml",
    }
    assert len(downloaded) == 5
    assert all("c3f96d436cd8f99e8a1646241e370145884159a0" in url for url, _name, _sha in downloaded)


def test_load_paramdefs_reuses_existing_files(tmp_path, monkeypatch):
    monkeypatch.setattr("nightreign_armory.gamedata.PARAMDEX_DIR", tmp_path)
    xml = """<PARAMDEF><Fields><Field Def="u8 wepType"/></Fields></PARAMDEF>"""
    for name in (
        "EquipParamWeapon.xml",
        "HeroParam.xml",
        "HeroStatusParam.xml",
        "HeroMenuParam.xml",
        "CharaInitParam.xml",
    ):
        (tmp_path / name).write_text(xml, encoding="utf-8")

    def fail_download(*_args, **_kwargs):
        raise AssertionError("download should not run")

    monkeypatch.setattr("nightreign_armory.gamedata.download_verified", fail_download)
    loaded = load_paramdefs()
    assert loaded["HeroParam.xml"][0].name == "wepType"


def test_great_recommendation_grade():
    character = {"STR": "S", "DEX": "S", "INT": "E", "FAI": "E", "ARC": "E", "armament_types": ["Greatsword"]}
    weapon = {"type": "Greatsword", "STR": 80, "DEX": 80, "INT": 0, "FAI": 0, "ARC": 0}
    rec = recommendation(character, weapon, lang="en")
    assert rec["grade"] == "great"
    assert rec["grade_label"] == "Good match"
