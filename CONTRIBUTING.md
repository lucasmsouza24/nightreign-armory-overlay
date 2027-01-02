# Contributing

This guide is for anyone who wants to change the overlay, run it from source, or add tests. Portuguese version: [CONTRIBUTING.pt-BR.md](CONTRIBUTING.pt-BR.md).

The repository uses [uv](https://docs.astral.sh/uv/) and Python 3.14. The lockfile is `uv.lock`. Do not install the project with system `pip` for development.

## What you need

### Always

- Git
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A C compiler and the headers used to build PyGObject

On Arch / CachyOS:

```bash
sudo pacman -S --needed uv base-devel cairo gobject-introspection pkgconf
```

On Debian / Ubuntu:

```bash
sudo apt install build-essential libcairo2-dev libgirepository-2.0-dev pkg-config
```

If `libgirepository-2.0-dev` is not available, install `libgirepository1.0-dev`.

uv reads `.python-version` and uses Python 3.14. If that interpreter is missing, uv can download it.

### To run the overlay

The automated tests do not need the game. Running the overlay does:

- KDE Plasma on Wayland
- Nightreign in borderless windowed mode, 1920x1080
- Tesseract OCR
- Wine, or the Wine that comes with Steam Proton
- Game language matching the overlay language

### To rebuild the packaged Oodle helper

Only needed when changing `src/nightreign_armory/oodledec.c`:

```bash
sudo pacman -S --needed clang lld wine
bash packaging/build-oodle-helper.sh
```

## Install the environment

```bash
git clone https://github.com/lucasmsouza24/nightreign-armory-overlay.git
cd nightreign-armory-overlay
uv sync
```

`uv sync` creates `.venv`, installs the app, and installs the development tools (`pytest` and `coverage`).

Activate the environment if you want a regular shell session:

```bash
source .venv/bin/activate
```

Leave it with `deactivate`. You can skip activation and prefix commands with `uv run`.

## Run the tests

The suite must pass without Nightreign installed. Two live catalog tests run only when the game is found; otherwise pytest skips them.

```bash
uv run pytest
```

Useful variants:

```bash
uv run pytest tests/test_catalog.py
uv run pytest tests/test_recommend.py::test_fixture_greatsword_matches_wylder
uv run pytest -k scaling
```

Coverage:

```bash
uv run coverage run -m pytest
uv run coverage report -m
```

The tests do not write `~/.config/nightreign-armory.json` or `~/.config/kwinrulesrc`. Overlay window placement and real KWin capture stay manual.

## Run the overlay from source

```bash
uv run nightreign-armory
uv run nightreign-armory --lang pt --character Selvagem
uv run nightreign-armory --rebuild-catalog
uv run nightreign-armory --ocr-image inventory.png --character Wylder
uv run nightreign-armory --capture-proof /tmp/nightreign-proof.png
```

Equivalent module form:

```bash
uv run python -m nightreign_armory --character Wylder
```

English is the default. `--lang` accepts `en` or `pt` and saves the choice. `--ocr-image` reads a saved inventory screenshot. `--capture-proof` captures the current Nightreign window and writes the full image to the given path.

While the overlay runs, it captures the Nightreign window, crops the inventory name and Nightfarer regions, reads them with Tesseract, and matches the result against the local catalog. Wine is used only to build that catalog.

If the game is not in the default Steam library:

```bash
export NIGHTREIGN_GAME_DIR="/path/to/ELDEN RING NIGHTREIGN/Game"
```

Other optional overrides:

- `NIGHTREIGN_WINE`: Wine binary used only to read the local catalog
- `NIGHTREIGN_TESSERACT`: Tesseract binary
- `NIGHTREIGN_OODLE_HELPER`: packaged `oodledec.exe`

Local catalog and OCR data live in `~/.cache/nightreign-armory-overlay/`. The saved Nightfarer and language live in `~/.config/nightreign-armory.json`.

On first launch, or when that cache is empty, the app downloads Tesseract trained data and Paramdex definition files into the same cache. Each download uses a pinned revision, a 60-second timeout, and SHA-256 verification. A mismatched hash deletes the file and fails setup.

## Layout

- `src/nightreign_armory/`: application code
- `src/nightreign_armory/fonts/`: bundled Noto Sans files used by the overlay
- `tests/`: unit tests and JSON fixtures
- `packaging/`: Arch package, AppImage, and the Oodle helper build
- `.github/workflows/appimage.yml`: CI build of the portable AppImage
- `pyproject.toml`, `.python-version`, `uv.lock`: environment and dependencies

## Development rules

- Use sound programming practices: small functions, clear errors, and the existing modules.
- Protect end-user security and privacy. Read the game; do not write to it, inject, or collect extra data.
- Keep runtime performance in mind. Catalog extraction and downloads stay off the overlay loop.
- Document every implemented feature in the English and Portuguese README and contributor guides.
- For each feature or fix, add tests for the main scenarios, keep previous tests passing, and keep coverage decent. Run `uv run pytest` and `uv run coverage report -m`.

## Before you open a pull request

1. Keep Nightreign vanilla. Do not add writes to the game folder, injection, or mods.
2. Run `uv run pytest` and check coverage.
3. Add or update tests for the new behavior and the failure cases that can break it.
4. Update `README.md`, `README.pt-BR.md`, and these contributor guides when behavior or setup changes.
5. Do not commit `.venv/`, catalog JSON extracted from the game, or `oodledec.exe`.

## AppImage

`bash packaging/appimage/build.sh` downloads a pinned standalone Python 3.14, installs dependencies from `uv.lock`, and packs Tesseract plus Qt Wayland plugins. The build machine needs `uv`, Tesseract, `clang`, `lld`, and Wine. On Ubuntu, also install `libwine-dev` so the Oodle helper can link against `libkernel32.a`, plus `libgirepository-2.0-dev` and `libcairo2-dev` because PyGObject and pycairo are built from source, and `gir1.2-glib-2.0` so the build can copy the GLib typelibs, including GModule, GioUnix, and GLibUnix. `bash packaging/appimage/smoke.sh` checks that AppDir libraries resolve inside the AppImage, that the bundled Tesseract starts, and that the AppImage can import PyQt6 and GObject.

GitHub Actions runs that build on Ubuntu 24.04 for pull requests and pushes to `main`. Those jobs upload a workflow artifact. They do not create a GitHub Release. When you publish a release yourself, the same workflow attaches `NightreignArmoryOverlay-x86_64.AppImage` to it.

A local CachyOS build is useful while developing. The file on the Releases page should come from CI.
