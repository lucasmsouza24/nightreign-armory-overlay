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
```

Equivalent module form:

```bash
uv run python -m nightreign_armory --character Wylder
```

English is the default. `--lang` accepts `en` or `pt` and saves the choice.

If the game is not in the default Steam library:

```bash
export NIGHTREIGN_GAME_DIR="/path/to/ELDEN RING NIGHTREIGN/Game"
```

Other optional overrides:

- `NIGHTREIGN_WINE`: Wine binary used only to read the local catalog
- `NIGHTREIGN_TESSERACT`: Tesseract binary
- `NIGHTREIGN_OODLE_HELPER`: packaged `oodledec.exe`

Local catalog and OCR data live in `~/.cache/nightreign-armory-overlay/`. The saved Nightfarer and language live in `~/.config/nightreign-armory.json`.

## Layout

- `src/nightreign_armory/`: application code
- `tests/`: unit tests and JSON fixtures
- `packaging/`: Arch package, AppImage, and the Oodle helper build
- `pyproject.toml`, `.python-version`, `uv.lock`: environment and dependencies

## Before you open a pull request

1. Keep Nightreign vanilla. Do not add writes to the game folder, injection, or mods.
2. Run `uv run pytest`.
3. If you changed matching, scaling, OCR, catalog, or startup, add or update tests.
4. Keep user-facing text in English in `README.md` and in Portuguese in `README.pt-BR.md`.
5. Do not commit `.venv/`, catalog JSON extracted from the game, or `oodledec.exe`.
