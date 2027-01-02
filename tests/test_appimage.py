from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = (ROOT / "packaging/appimage/build.sh").read_text(encoding="utf-8")
PINS = (ROOT / "packaging/appimage/pins.sh").read_text(encoding="utf-8")
APPRUN = (ROOT / "packaging/appimage/AppRun").read_text(encoding="utf-8")
SMOKE = (ROOT / "packaging/appimage/smoke.sh").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github/workflows/appimage.yml").read_text(encoding="utf-8")


def test_build_script_uses_pinned_standalone_python_and_lockfile():
    assert "python-build-standalone" in PINS
    assert "PYTHON_STANDALONE_SHA256=" in PINS
    assert "uv export --frozen --no-dev" in BUILD
    assert "--require-hashes" in BUILD
    assert 'cp -a "$(readlink -f "$(command -v python3)")"' not in BUILD
    assert "/usr/bin/tesseract" in BUILD
    assert "copy_shared_lib" in BUILD
    assert 'real="$(readlink -f "$lib")"' in BUILD
    assert 'ln -s "$real_base" "$APPDIR/usr/lib/$requested_base"' in BUILD
    assert 'TESSERACT_BIN="$(readlink -f "$(command -v tesseract)")"' in BUILD
    assert "copy_shared_lib \"$qtlib\"" in BUILD
    assert "libqwayland.so" in BUILD
    assert "continuous/appimagetool" not in BUILD
    assert "APPIMAGETOOL_VERSION=\"1.9.1\"" in PINS
    assert "LINUXDEPLOY_SHA256=" in PINS
    assert "LINUXDEPLOY_PLUGIN_QT_SHA256=" in PINS
    assert "--plugin qt" not in BUILD
    assert "Qt Widgets only" in BUILD
    assert 'rm -rf "$SITE/PyQt6/Qt6/qml"' in BUILD
    assert "copy_needed_modules" in BUILD
    assert 'find "$SITE" -name \'*.so*\'' not in BUILD
    assert "QtWidgets" in BUILD
    assert "platformthemes" not in BUILD
    assert "pkg-config --variable=typelibdir gobject-introspection-1.0" in BUILD
    assert "GModule-2.0.typelib" in BUILD
    assert "GioUnix-2.0.typelib" in BUILD
    assert "GLibUnix-2.0.typelib" in BUILD
    assert '[[ -f "$candidate/$typelib" ]] || return 1' in BUILD
    assert 'if [[ -d "$candidate" ]]; then' not in BUILD


def test_package_data_includes_bundled_overlay_fonts():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "fonts/*.ttf" in pyproject
    assert "fonts/OFL.txt" in pyproject
    assert (ROOT / "src/nightreign_armory/fonts/NotoSans-Regular.ttf").is_file()
    assert (ROOT / "src/nightreign_armory/fonts/NotoSans-Bold.ttf").is_file()


def test_build_script_rejects_checksum_mismatch_before_packaging():
    assert "sha256sum --check --status" in BUILD
    assert "download_verified" in BUILD
    assert "TESSDATA_ENG_SHA256" in BUILD
    assert "TESSDATA_POR_SHA256" in BUILD


def test_apprun_sets_relocatable_python_and_qt_plugin_paths():
    assert 'PYTHONHOME="$APPDIR/usr"' in APPRUN
    assert "QT_PLUGIN_PATH=" in APPRUN
    assert "NIGHTREIGN_TESSERACT=" in APPRUN
    assert "NIGHTREIGN_HOST_LD_LIBRARY_PATH=" in APPRUN
    assert "wayland" in APPRUN


def test_smoke_script_checks_imports_and_wayland_plugin():
    assert "from PyQt6.QtWidgets import QApplication" in SMOKE
    assert "from gi.repository import Gio, GLib" in SMOKE
    assert "load_overlay_fonts" in SMOKE
    assert "Noto Sans" in SMOKE
    assert "Gio.UnixFDList" in SMOKE
    assert "GModule-2.0.typelib" in SMOKE
    assert "GioUnix-2.0.typelib" in SMOKE
    assert "GLibUnix-2.0.typelib" in SMOKE
    assert "Bundled GI typelib is missing" in SMOKE
    assert "libqwayland.so" in SMOKE
    assert "PYTHON_STANDALONE_VERSION" in SMOKE
    assert 'APPIMAGE="$PWD/$APPIMAGE"' in SMOKE
    assert "grep -a -F" in SMOKE
    assert "unresolved libraries" in SMOKE
    assert '"$APPDIR/AppRun" --help' in SMOKE
    assert "libncursesw.so.6" in SMOKE
    assert "libgtk-3.so.0" in SMOKE
    assert "Broken symlink in AppImage" in SMOKE
    assert "AppImage symlink points outside the AppDir" in SMOKE
    assert '"$APPDIR/usr/bin/tesseract" --version' in SMOKE


def test_workflow_builds_on_pull_request_and_uploads_only_on_release():
    assert "ubuntu-24.04" in WORKFLOW
    assert "pull_request:" in WORKFLOW
    assert "release:" in WORKFLOW
    assert "types: [published]" in WORKFLOW
    assert "gh release upload" in WORKFLOW
    assert "if: github.event_name == 'release'" in WORKFLOW
    assert "packaging/appimage/smoke.sh" in WORKFLOW
    assert "libwine-dev" in WORKFLOW
    assert "libgirepository-2.0-dev" in WORKFLOW
    assert "libgirepository1.0-dev" not in WORKFLOW
    assert "gir1.2-glib-2.0" in WORKFLOW
