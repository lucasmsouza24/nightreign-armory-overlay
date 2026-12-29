#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
APPDIR="$ROOT/packaging/appimage/AppDir"
OUT="$ROOT/packaging/appimage/NightreignArmoryOverlay-x86_64.AppImage"
PYVER="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
SITE="$APPDIR/usr/lib/python${PYVER}/site-packages"

rm -rf "$APPDIR"
mkdir -p \
  "$APPDIR/usr/bin" \
  "$APPDIR/usr/lib/nightreign-armory-overlay" \
  "$APPDIR/usr/lib/girepository-1.0" \
  "$APPDIR/usr/share/tessdata" \
  "$APPDIR/usr/share/applications" \
  "$APPDIR/usr/share/icons/hicolor/scalable/apps" \
  "$SITE"

bash "$ROOT/packaging/build-oodle-helper.sh" \
  "$APPDIR/usr/lib/nightreign-armory-overlay/oodledec.exe"

if python3 -m pip --version >/dev/null 2>&1; then
  PIP=(python3 -m pip)
else
  VENV="$ROOT/packaging/appimage/.venv"
  python3 -m venv "$VENV"
  PIP=("$VENV/bin/pip")
fi
"${PIP[@]}" install --upgrade --target "$SITE" \
  "$ROOT" \
  PyQt6 PyGObject Pillow numpy pycryptodome zstandard

# Bundle the host interpreter and standard library so the AppImage does not
# depend on the user's Python packages.
cp -a "$(readlink -f "$(command -v python3)")" "$APPDIR/usr/bin/python3"
if [[ -d "/usr/lib/python${PYVER}" ]]; then
  mkdir -p "$APPDIR/usr/lib/python${PYVER}"
  # Keep the system stdlib available next to the bundled interpreter.
  for item in "/usr/lib/python${PYVER}/"*; do
    base="$(basename "$item")"
    if [[ "$base" == "site-packages" ]]; then
      continue
    fi
    cp -a "$item" "$APPDIR/usr/lib/python${PYVER}/"
  done
fi

copy_libs() {
  local binary="$1"
  ldd "$binary" | awk '/=> \// {print $3} /^\// {print $1}' | while read -r lib; do
    [[ -f "$lib" ]] || continue
    local dest="$APPDIR/usr/lib/$(basename "$lib")"
    if [[ ! -e "$dest" ]]; then
      cp -a "$lib" "$dest"
    fi
  done
}

copy_libs "$APPDIR/usr/bin/python3"
copy_libs /usr/bin/tesseract
cp -a /usr/bin/tesseract "$APPDIR/usr/bin/tesseract"

# PyQt6 and PyGObject native modules need their shared libraries.
find "$SITE" -name '*.so*' -type f | while read -r module; do
  chmod a+x "$module" || true
  copy_libs "$module"
done

for typelib in /usr/lib/girepository-1.0/Gio-2.0.typelib /usr/lib/girepository-1.0/GLib-2.0.typelib /usr/lib/girepository-1.0/GObject-2.0.typelib; do
  if [[ -f "$typelib" ]]; then
    cp -a "$typelib" "$APPDIR/usr/lib/girepository-1.0/"
  fi
done

copy_tessdata() {
  local name="$1"
  local dest="$APPDIR/usr/share/tessdata/$name"
  if [[ -f "$HOME/.cache/nightreign-armory-overlay/tessdata/$name" ]]; then
    cp -a "$HOME/.cache/nightreign-armory-overlay/tessdata/$name" "$dest"
  elif [[ -f "/usr/share/tessdata/$name" ]]; then
    cp -a "/usr/share/tessdata/$name" "$dest"
  else
    curl -L --fail -o "$dest" "https://github.com/tesseract-ocr/tessdata/raw/main/$name"
  fi
}
copy_tessdata eng.traineddata
copy_tessdata por.traineddata

cp -a "$ROOT/packaging/linux/nightreign-armory-overlay.desktop" \
  "$APPDIR/nightreign-armory-overlay.desktop"
cp -a "$ROOT/packaging/linux/nightreign-armory-overlay.desktop" \
  "$APPDIR/usr/share/applications/nightreign-armory-overlay.desktop"
cp -a "$ROOT/packaging/linux/nightreign-armory-overlay.svg" \
  "$APPDIR/nightreign-armory-overlay.svg"
cp -a "$ROOT/packaging/linux/nightreign-armory-overlay.svg" \
  "$APPDIR/usr/share/icons/hicolor/scalable/apps/nightreign-armory-overlay.svg"
if [[ -f "$ROOT/packaging/linux/nightreign-armory-overlay.png" ]]; then
  cp -a "$ROOT/packaging/linux/nightreign-armory-overlay.png" \
    "$APPDIR/nightreign-armory-overlay.png"
  mkdir -p "$APPDIR/usr/share/icons/hicolor/256x256/apps"
  cp -a "$ROOT/packaging/linux/nightreign-armory-overlay.png" \
    "$APPDIR/usr/share/icons/hicolor/256x256/apps/nightreign-armory-overlay.png"
fi
install -m755 "$ROOT/packaging/appimage/AppRun" "$APPDIR/AppRun"

TOOL="$ROOT/packaging/appimage/appimagetool-x86_64.AppImage"
if [[ ! -x "$TOOL" ]]; then
  curl -L --fail -o "$TOOL" \
    "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
  chmod +x "$TOOL"
fi

ARCH=x86_64 "$TOOL" --appimage-extract-and-run "$APPDIR" "$OUT"
echo "Wrote $OUT"
