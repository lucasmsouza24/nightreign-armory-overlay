#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/src/nightreign_armory/oodledec.exe}"
SRC="$ROOT/src/nightreign_armory/oodledec.c"

clang="${CLANG:-$(command -v clang)}"
lld="${LLD_LINK:-$(command -v lld-link)}"
kernel32=""
for candidate in \
  /usr/lib/wine/x86_64-windows/libkernel32.a \
  /usr/lib64/wine/x86_64-windows/libkernel32.a \
  /usr/lib/x86_64-linux-gnu/wine/x86_64-windows/libkernel32.a \
  /usr/lib/wine/wine64/lib/wine/x86_64-windows/libkernel32.a
do
  if [[ -f "$candidate" ]]; then
    kernel32="$candidate"
    break
  fi
done
if [[ -z "$kernel32" ]]; then
  kernel32="$(find /usr/lib /usr/lib64 -name libkernel32.a 2>/dev/null | head -n 1 || true)"
fi

if [[ -z "$clang" || -z "$lld" || -z "$kernel32" ]]; then
  echo "Need clang, lld-link, and Wine's libkernel32.a to build the Oodle helper." >&2
  exit 1
fi

tmpdir="$(mktemp -d)"
trap 'rm -rf "$tmpdir"' EXIT
obj="$tmpdir/oodledec.obj"

"$clang" \
  --target=x86_64-w64-windows-gnu \
  -ffreestanding \
  -fno-stack-protector \
  -mno-stack-arg-probe \
  -c \
  -o "$obj" \
  "$SRC"

"$lld" \
  /entry:mainCRTStartup \
  /subsystem:console \
  /nodefaultlib \
  "/out:$OUT" \
  "$obj" \
  "$kernel32"

echo "Wrote $OUT"
