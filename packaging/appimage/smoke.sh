#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
APPIMAGE="${1:-$ROOT/packaging/appimage/NightreignArmoryOverlay-x86_64.AppImage}"
if [[ "$APPIMAGE" != /* ]]; then
  APPIMAGE="$PWD/$APPIMAGE"
fi
WORKDIR="$(mktemp -d)"
trap 'rm -rf "$WORKDIR"' EXIT

if [[ ! -f "$APPIMAGE" ]]; then
  echo "AppImage not found: $APPIMAGE" >&2
  exit 1
fi

# shellcheck source=packaging/appimage/pins.sh
source "$ROOT/packaging/appimage/pins.sh"

cd "$WORKDIR"
chmod +x "$APPIMAGE"
"$APPIMAGE" --appimage-extract >/dev/null
APPDIR="$WORKDIR/squashfs-root"

if [[ ! -x "$APPDIR/usr/bin/python3" ]]; then
  echo "Bundled Python is missing." >&2
  exit 1
fi
if [[ ! -x "$APPDIR/usr/bin/tesseract" ]]; then
  echo "Bundled Tesseract is missing." >&2
  exit 1
fi
for typelib in \
  Gio-2.0.typelib \
  GLib-2.0.typelib \
  GObject-2.0.typelib \
  GModule-2.0.typelib \
  GioUnix-2.0.typelib \
  GLibUnix-2.0.typelib
do
  if [[ ! -f "$APPDIR/usr/lib/girepository-1.0/$typelib" ]]; then
    echo "Bundled GI typelib is missing: $typelib" >&2
    exit 1
  fi
done
if [[ -e "$APPDIR/usr/lib/libgtk-3.so.0" || -e "$APPDIR/usr/lib/libncursesw.so.6" ]]; then
  echo "AppImage bundled host GTK or ncurses libraries." >&2
  exit 1
fi
if [[ ! -f "$APPDIR/usr/plugins/platforms/libqwayland.so" && ! -f "$APPDIR/usr/lib/python3.14/site-packages/PyQt6/Qt6/plugins/platforms/libqwayland.so" ]]; then
  echo "Wayland Qt plugin is missing from the AppImage." >&2
  exit 1
fi
if grep -a -F "/.local/share/uv/python" "$APPDIR/usr/bin/python3" >/dev/null 2>&1; then
  echo "AppImage Python still points at a host uv interpreter." >&2
  exit 1
fi
if grep -a -E "/home/.+/\.local/share/uv/python" "$APPDIR/usr/bin/python3" >/dev/null 2>&1; then
  echo "AppImage Python still contains a host interpreter path." >&2
  exit 1
fi

APPDIR_REAL="$(readlink -f "$APPDIR")"
while IFS= read -r -d '' link; do
  if [[ ! -e "$link" ]]; then
    echo "Broken symlink in AppImage: $link -> $(readlink "$link")" >&2
    exit 1
  fi
  resolved="$(readlink -f "$link")"
  case "$resolved" in
    "$APPDIR_REAL"|"$APPDIR_REAL"/*) ;;
    *)
      echo "AppImage symlink points outside the AppDir: $link -> $resolved" >&2
      exit 1
      ;;
  esac
done < <(find "$APPDIR" -type l -print0)

VERSION="$("$APPDIR/usr/bin/python3" -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')"
if [[ "$VERSION" != "$PYTHON_STANDALONE_VERSION" ]]; then
  echo "Expected standalone Python $PYTHON_STANDALONE_VERSION, found $VERSION" >&2
  exit 1
fi

export APPDIR
export PYTHONHOME="$APPDIR/usr"
export PYTHONPATH="$APPDIR/usr/lib/python3.14/site-packages"
export GI_TYPELIB_PATH="$APPDIR/usr/lib/girepository-1.0"
export LD_LIBRARY_PATH="$APPDIR/usr/lib/python3.14/site-packages/PyQt6/Qt6/lib:$APPDIR/usr/lib:${LD_LIBRARY_PATH:-}"
export QT_PLUGIN_PATH="$APPDIR/usr/plugins"
export QT_QPA_PLATFORM=offscreen

if ldd "$APPDIR/usr/plugins/platforms/libqwayland.so" | grep -q "not found"; then
  echo "Wayland Qt plugin has unresolved libraries." >&2
  ldd "$APPDIR/usr/plugins/platforms/libqwayland.so" >&2
  exit 1
fi
if ldd "$APPDIR/usr/bin/tesseract" | grep -q "not found"; then
  echo "Bundled Tesseract has unresolved libraries." >&2
  ldd "$APPDIR/usr/bin/tesseract" >&2
  exit 1
fi
if ! env LD_LIBRARY_PATH="$APPDIR/usr/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" \
  TESSDATA_PREFIX="$APPDIR/usr/share/tessdata" \
  "$APPDIR/usr/bin/tesseract" --version >/dev/null; then
  echo "Bundled Tesseract failed to start." >&2
  exit 1
fi

"$APPDIR/usr/bin/python3" - <<'PY'
from PyQt6.QtWidgets import QApplication
from gi.repository import Gio, GLib
from nightreign_armory.fonts import FONT_FILES, font_dir, load_overlay_fonts
import nightreign_armory

app = QApplication.instance() or QApplication([])
assert Gio is not None and GLib is not None
assert Gio.UnixFDList is not None
assert nightreign_armory is not None
for name in FONT_FILES:
    assert (font_dir() / name).is_file()
assert load_overlay_fonts() == "Noto Sans"
print("smoke imports ok")
PY

"$APPDIR/AppRun" --help >/dev/null

echo "AppImage smoke checks passed"
