from pathlib import Path

from nightreign_armory import runtime
from nightreign_armory.gamedata import GameDataError
from nightreign_armory.runtime import (
    find_bundled_helper,
    find_tesseract,
    find_traineddata,
    find_wine,
    host_library_environment,
    proton_wine_candidates,
    tesseract_environment,
    wine_environment,
)
from nightreign_armory.startup import missing_runtime


def test_find_wine_prefers_env_then_path_then_proton(tmp_path, monkeypatch):
    env_wine = tmp_path / "custom-wine"
    env_wine.write_text("wine", encoding="utf-8")
    monkeypatch.setenv("NIGHTREIGN_WINE", str(env_wine))
    assert find_wine() == str(env_wine)

    monkeypatch.delenv("NIGHTREIGN_WINE")
    monkeypatch.setattr(runtime.shutil, "which", lambda name: "/usr/bin/wine" if name == "wine" else None)
    assert find_wine() == "/usr/bin/wine"

    monkeypatch.setattr(runtime.shutil, "which", lambda name: None)
    proton = tmp_path / "proton-wine"
    proton.write_text("wine", encoding="utf-8")
    monkeypatch.setattr(runtime, "proton_wine_candidates", lambda: [proton])
    assert find_wine() == str(proton)


def test_find_tesseract_prefers_env_then_appdir(tmp_path, monkeypatch):
    env_bin = tmp_path / "custom-tesseract"
    env_bin.write_text("ocr", encoding="utf-8")
    monkeypatch.setenv("NIGHTREIGN_TESSERACT", str(env_bin))
    assert find_tesseract() == str(env_bin)

    monkeypatch.delenv("NIGHTREIGN_TESSERACT")
    appdir = tmp_path / "AppDir"
    bundled = appdir / "usr/bin/tesseract"
    bundled.parent.mkdir(parents=True)
    bundled.write_text("ocr", encoding="utf-8")
    monkeypatch.setenv("APPDIR", str(appdir))
    assert find_tesseract() == str(bundled)


def test_find_bundled_helper_from_env_and_appdir(tmp_path, monkeypatch):
    helper = tmp_path / "oodledec.exe"
    helper.write_bytes(b"MZ")
    monkeypatch.setenv("NIGHTREIGN_OODLE_HELPER", str(helper))
    assert find_bundled_helper() == helper

    monkeypatch.delenv("NIGHTREIGN_OODLE_HELPER")
    appdir = tmp_path / "AppDir"
    packaged = appdir / "usr/lib/nightreign-armory-overlay/oodledec.exe"
    packaged.parent.mkdir(parents=True)
    packaged.write_bytes(b"MZ")
    monkeypatch.setenv("APPDIR", str(appdir))
    assert find_bundled_helper() == packaged


def test_find_traineddata_from_cache_and_appdir(tmp_path, monkeypatch):
    cache = tmp_path / "tessdata"
    cache.mkdir()
    eng = cache / "eng.traineddata"
    eng.write_bytes(b"eng")
    monkeypatch.setattr(runtime, "TESSDATA_DIR", cache)
    monkeypatch.delenv("TESSDATA_PREFIX", raising=False)
    monkeypatch.delenv("APPDIR", raising=False)
    monkeypatch.setattr(runtime, "SYSTEM_TESSDATA_DIRS", ())
    assert find_traineddata("en") == eng

    appdir = tmp_path / "AppDir"
    por = appdir / "usr/share/tessdata/por.traineddata"
    por.parent.mkdir(parents=True)
    por.write_bytes(b"por")
    monkeypatch.setattr(runtime, "TESSDATA_DIR", tmp_path / "missing")
    monkeypatch.setenv("APPDIR", str(appdir))
    assert find_traineddata("pt") == por


def test_missing_runtime_lists_each_absent_dependency(monkeypatch):
    def missing_game():
        raise GameDataError("missing")

    def missing_helper():
        raise GameDataError("missing")

    monkeypatch.setattr("nightreign_armory.startup.find_game_dir", missing_game)
    monkeypatch.setattr("nightreign_armory.startup.find_tesseract", lambda: None)
    monkeypatch.setattr("nightreign_armory.startup.find_wine", lambda: None)
    monkeypatch.setattr("nightreign_armory.startup.ensure_oodle_helper", missing_helper)
    missing = missing_runtime()
    assert len(missing) == 4


def test_host_library_environment_restores_appimage_host_path(monkeypatch):
    monkeypatch.setenv("LD_LIBRARY_PATH", "/tmp/appimage-libs")
    monkeypatch.setenv("NIGHTREIGN_HOST_LD_LIBRARY_PATH", "/usr/lib")
    env = host_library_environment()
    assert env["LD_LIBRARY_PATH"] == "/usr/lib"

    monkeypatch.setenv("NIGHTREIGN_HOST_LD_LIBRARY_PATH", "")
    env = host_library_environment()
    assert "LD_LIBRARY_PATH" not in env


def test_host_library_environment_keeps_current_path_outside_appimage(monkeypatch):
    monkeypatch.delenv("NIGHTREIGN_HOST_LD_LIBRARY_PATH", raising=False)
    monkeypatch.setenv("LD_LIBRARY_PATH", "/opt/custom")
    env = host_library_environment()
    assert env["LD_LIBRARY_PATH"] == "/opt/custom"


def test_wine_environment_sets_proton_paths(tmp_path):
    files = tmp_path / "files"
    wine = files / "bin" / "wine"
    wine.parent.mkdir(parents=True)
    wine.write_text("wine", encoding="utf-8")
    (files / "bin" / "wineserver").write_text("server", encoding="utf-8")
    (files / "lib").mkdir()
    env = wine_environment(str(wine))
    assert str(wine.parent) in env["PATH"]
    assert str(files / "lib") in env["LD_LIBRARY_PATH"]


def test_wine_environment_restores_host_path_for_system_wine(tmp_path, monkeypatch):
    wine = tmp_path / "wine"
    wine.write_text("wine", encoding="utf-8")
    monkeypatch.setenv("LD_LIBRARY_PATH", "/tmp/appimage-libs")
    monkeypatch.setenv("NIGHTREIGN_HOST_LD_LIBRARY_PATH", "/usr/lib")
    env = wine_environment(str(wine))
    assert env["LD_LIBRARY_PATH"] == "/usr/lib"


def test_tesseract_environment_uses_traineddata_parent(tmp_path, monkeypatch):
    trained = tmp_path / "eng.traineddata"
    trained.write_bytes(b"eng")
    monkeypatch.setattr(runtime, "find_tesseract", lambda: "/usr/bin/tesseract")
    env = tesseract_environment(trained)
    assert env["TESSDATA_PREFIX"] == str(tmp_path)


def test_proton_wine_candidates_includes_known_paths():
    candidates = proton_wine_candidates()
    assert candidates
    assert all(path.name == "wine" for path in candidates)
