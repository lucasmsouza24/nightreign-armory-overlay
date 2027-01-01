#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
APPDIR="$ROOT/packaging/appimage/AppDir"
OUT="$ROOT/packaging/appimage/NightreignArmoryOverlay-x86_64.AppImage"
CACHE="$ROOT/packaging/appimage/.cache"
PYVER="3.14"
SITE="$APPDIR/usr/lib/python${PYVER}/site-packages"

# shellcheck source=packaging/appimage/pins.sh
source "$ROOT/packaging/appimage/pins.sh"

download_verified() {
  local url="$1"
  local dest="$2"
  local expected="$3"
  mkdir -p "$(dirname "$dest")"
  if [[ -f "$dest" ]] && echo "${expected}  ${dest}" | sha256sum --check --status; then
    return
  fi
  local tmp="${dest}.download"
  curl -L --fail --retry 3 --retry-delay 2 -o "$tmp" "$url"
  echo "${expected}  ${tmp}" | sha256sum --check --status
  mv "$tmp" "$dest"
}

excluded_lib() {
  local name="$1"
  case "$name" in
    linux-vdso.so.*|ld-linux*.so.*|libc.so.*|libm.so.*|libdl.so.*|libpthread.so.*|librt.so.*|libresolv.so.*|libgcc_s.so.*|libstdc++.so.*|libGL.so.*|libEGL.so.*|libGLdispatch.so.*|libGLX.so.*|libdrm.so.*|libgbm.so.*|libncurses.so.*|libncursesw.so.*|libreadline.so.*|libtinfo.so.*)
      return 0
      ;;
  esac
  return 1
}

copy_shared_lib() {
  local lib="$1"
  [[ -e "$lib" ]] || return 0
  local requested_base real real_base
  requested_base="$(basename "$lib")"
  real="$(readlink -f "$lib")"
  [[ -f "$real" ]] || return 0
  real_base="$(basename "$real")"
  if excluded_lib "$requested_base" || excluded_lib "$real_base"; then
    return 0
  fi
  mkdir -p "$APPDIR/usr/lib"
  if [[ ! -e "$APPDIR/usr/lib/$real_base" ]]; then
    cp -a "$real" "$APPDIR/usr/lib/$real_base"
  fi
  if [[ "$requested_base" != "$real_base" && ! -e "$APPDIR/usr/lib/$requested_base" ]]; then
    ln -s "$real_base" "$APPDIR/usr/lib/$requested_base"
  fi
}

copy_libs() {
  local binary="$1"
  ldd "$binary" | awk '/=> \// {print $3} /^\// {print $1}' | while read -r lib; do
    copy_shared_lib "$lib"
  done
}

copy_needed_modules() {
  local module
  while read -r module; do
    [[ -f "$module" ]] || continue
    chmod a+x "$module" || true
    copy_libs "$module"
  done
}

REQUIRED_TYPELIBS=(
  Gio-2.0.typelib
  GLib-2.0.typelib
  GObject-2.0.typelib
  GModule-2.0.typelib
  GioUnix-2.0.typelib
  GLibUnix-2.0.typelib
)

typelib_dir_has_required() {
  local candidate="$1"
  local typelib
  for typelib in "${REQUIRED_TYPELIBS[@]}"; do
    [[ -f "$candidate/$typelib" ]] || return 1
  done
  return 0
}

find_typelib_dir() {
  local candidate
  if command -v pkg-config >/dev/null 2>&1; then
    candidate="$(pkg-config --variable=typelibdir gobject-introspection-1.0 2>/dev/null || true)"
    if [[ -n "$candidate" ]] && typelib_dir_has_required "$candidate"; then
      printf '%s\n' "$candidate"
      return
    fi
  fi
  for candidate in \
    /usr/lib/girepository-1.0 \
    /usr/lib64/girepository-1.0 \
    /usr/lib/x86_64-linux-gnu/girepository-1.0
  do
    if typelib_dir_has_required "$candidate"; then
      printf '%s\n' "$candidate"
      return
    fi
  done
  return 1
}

rm -rf "$APPDIR"
mkdir -p \
  "$CACHE" \
  "$APPDIR/usr/bin" \
  "$APPDIR/usr/lib/nightreign-armory-overlay" \
  "$APPDIR/usr/lib/girepository-1.0" \
  "$APPDIR/usr/plugins" \
  "$APPDIR/usr/share/tessdata" \
  "$APPDIR/usr/share/applications" \
  "$APPDIR/usr/share/icons/hicolor/scalable/apps" \
  "$SITE"

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is required to install locked AppImage dependencies." >&2
  exit 1
fi
if ! command -v tesseract >/dev/null 2>&1; then
  echo "tesseract is required on the build machine." >&2
  exit 1
fi

bash "$ROOT/packaging/build-oodle-helper.sh" \
  "$APPDIR/usr/lib/nightreign-armory-overlay/oodledec.exe"

PYTHON_ARCHIVE="$CACHE/$PYTHON_STANDALONE_FILENAME"
download_verified "$PYTHON_STANDALONE_URL" "$PYTHON_ARCHIVE" "$PYTHON_STANDALONE_SHA256"
tar -xzf "$PYTHON_ARCHIVE" -C "$CACHE"
rm -rf "$APPDIR/usr/bin" "$APPDIR/usr/lib/python${PYVER}" "$APPDIR/usr/include" "$APPDIR/usr/share/python${PYVER}" || true
mkdir -p "$APPDIR/usr"
cp -a "$CACHE/python/." "$APPDIR/usr/"
PYTHON="$APPDIR/usr/bin/python3"
if [[ ! -x "$PYTHON" ]]; then
  echo "Standalone Python was not extracted to $PYTHON" >&2
  exit 1
fi
# The standalone tarball ships ncurses, which breaks host tools if it lands
# on LD_LIBRARY_PATH. The overlay does not use curses or Tk.
rm -f "$APPDIR/usr/lib/libncursesw.so.6" "$APPDIR/usr/lib/libncurses.so.6"
rm -rf "$APPDIR/usr/lib/tcl9" "$APPDIR/usr/lib/tcl9.0" "$APPDIR/usr/lib/tk9.0" \
  "$APPDIR/usr/lib/itcl4.3.9" "$APPDIR/usr/lib/thread3.0.7" \
  "$APPDIR/usr/lib/libtcl9.0.so" "$APPDIR/usr/lib/libtcl9tk9.0.so"
mkdir -p "$SITE"

REQ="$CACHE/requirements.txt"
uv export --frozen --no-dev --no-emit-project --project "$ROOT" -o "$REQ"
"$PYTHON" -m pip install --upgrade pip
"$PYTHON" -m pip install --require-hashes --target "$SITE" -r "$REQ"
"$PYTHON" -m pip install --no-deps --target "$SITE" "$ROOT"
cat > "$APPDIR/usr/bin/nightreign-armory" <<'EOF'
#!/usr/bin/env bash
exec "$(dirname "$(readlink -f "$0")")/python3" -m nightreign_armory "$@"
EOF
chmod 755 "$APPDIR/usr/bin/nightreign-armory"

TESSERACT_BIN="$(readlink -f "$(command -v tesseract)")"
cp -a "$TESSERACT_BIN" "$APPDIR/usr/bin/tesseract"
copy_libs "$APPDIR/usr/bin/tesseract"
copy_libs "$PYTHON"
# Copy only the native modules the overlay imports. Scanning every PyQt6
# library pulls unused QML, Qt3D, and multimedia dependencies.
{
  find "$SITE/gi" "$SITE/cairo" "$SITE/PIL" "$SITE/numpy" "$SITE/Crypto" \
    "$SITE/zstandard" -name '*.so*' -type f 2>/dev/null
  find "$SITE/PyQt6" -maxdepth 1 \( -name 'QtCore*.so*' -o -name 'QtGui*.so*' -o -name 'QtWidgets*.so*' -o -name 'QtDBus*.so*' -o -name 'QtSvg*.so*' -o -name 'QtOpenGL*.so*' -o -name 'sip*.so*' \) -type f 2>/dev/null
} | copy_needed_modules

if ! TYPELIB_DIR="$(find_typelib_dir)"; then
  echo "Could not find GI typelibs for Gio, GLib, GObject, GModule, GioUnix, and GLibUnix." >&2
  exit 1
fi
for typelib in "${REQUIRED_TYPELIBS[@]}"; do
  if [[ ! -f "$TYPELIB_DIR/$typelib" ]]; then
    echo "Missing GI typelib: $TYPELIB_DIR/$typelib" >&2
    exit 1
  fi
  cp -a "$TYPELIB_DIR/$typelib" "$APPDIR/usr/lib/girepository-1.0/"
done

QT_PLUGIN_SRC=""
for candidate in \
  "$SITE/PyQt6/Qt6/plugins" \
  "$SITE/PyQt6/Qt/plugins"
do
  if [[ -d "$candidate/platforms" ]]; then
    QT_PLUGIN_SRC="$candidate"
    break
  fi
done
if [[ -z "$QT_PLUGIN_SRC" ]]; then
  echo "PyQt6 platform plugins were not found in the AppDir." >&2
  exit 1
fi
if [[ ! -f "$QT_PLUGIN_SRC/platforms/libqwayland.so" && ! -f "$QT_PLUGIN_SRC/platforms/libqwayland-generic.so" ]]; then
  echo "PyQt6 Wayland platform plugin is missing." >&2
  exit 1
fi
mkdir -p "$APPDIR/usr/plugins"
KEEP_QT_PLUGINS=(
  platforms
  platforminputcontexts
  imageformats
  iconengines
  xcbglintegrations
  wayland-decoration-client
  wayland-graphics-integration-client
  wayland-shell-integration
)
for plugin_dir in "${KEEP_QT_PLUGINS[@]}"; do
  if [[ -d "$QT_PLUGIN_SRC/$plugin_dir" ]]; then
    cp -a "$QT_PLUGIN_SRC/$plugin_dir" "$APPDIR/usr/plugins/"
  fi
done
# Qt Wayland plugins come from the PyQt6 wheel. linuxdeploy-plugin-qt walks
# unused QML modules and is not used here.
# The overlay is Qt Widgets only. Unused QML modules pull optional Qt3D
# libraries that are not shipped in the PyQt6 wheel.
rm -rf "$SITE/PyQt6/Qt6/qml" "$SITE/PyQt6/Qt6/qsci"
if [[ -d "$QT_PLUGIN_SRC" ]]; then
  for plugin_path in "$QT_PLUGIN_SRC"/*; do
    plugin_name="$(basename "$plugin_path")"
    keep=false
    for plugin_dir in "${KEEP_QT_PLUGINS[@]}"; do
      if [[ "$plugin_name" == "$plugin_dir" ]]; then
        keep=true
        break
      fi
    done
    if [[ "$keep" == false ]]; then
      rm -rf "$plugin_path"
    fi
  done
fi
# Copied plugins look for Qt libraries in usr/lib via $ORIGIN/../../lib.
if [[ -d "$SITE/PyQt6/Qt6/lib" ]]; then
  export LD_LIBRARY_PATH="$SITE/PyQt6/Qt6/lib:${LD_LIBRARY_PATH:-}"
  find "$SITE/PyQt6/Qt6/lib" -maxdepth 1 \( \
    -name 'libQt6Widgets.so*' -o -name 'libQt6Gui.so*' -o -name 'libQt6Core.so*' \
    -o -name 'libQt6DBus.so*' -o -name 'libQt6WaylandClient.so*' -o -name 'libQt6XcbQpa.so*' \
    -o -name 'libQt6OpenGL.so*' -o -name 'libQt6Svg.so*' -o -name 'libQt6WlShellIntegration.so*' \
    -o -name 'libicudata.so*' -o -name 'libicuuc.so*' -o -name 'libicui18n.so*' \
  \) | while read -r qtlib; do
    copy_shared_lib "$qtlib"
  done
fi
find "$APPDIR/usr/plugins" -name '*.so*' -type f | copy_needed_modules

download_verified "$TESSDATA_URL/eng.traineddata" "$APPDIR/usr/share/tessdata/eng.traineddata" "$TESSDATA_ENG_SHA256"
download_verified "$TESSDATA_URL/por.traineddata" "$APPDIR/usr/share/tessdata/por.traineddata" "$TESSDATA_POR_SHA256"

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

APPIMAGETOOL="$CACHE/appimagetool-x86_64.AppImage"
download_verified "$APPIMAGETOOL_URL" "$APPIMAGETOOL" "$APPIMAGETOOL_SHA256"
chmod +x "$APPIMAGETOOL"
install -m755 "$ROOT/packaging/appimage/AppRun" "$APPDIR/AppRun"

if [[ ! -f "$APPDIR/usr/plugins/platforms/libqwayland.so" && ! -f "$APPDIR/usr/plugins/platforms/libqwayland-generic.so" ]]; then
  echo "Wayland Qt plugin is missing from the AppDir." >&2
  exit 1
fi

ARCH=x86_64 "$APPIMAGETOOL" --appimage-extract-and-run "$APPDIR" "$OUT"
echo "Wrote $OUT"
