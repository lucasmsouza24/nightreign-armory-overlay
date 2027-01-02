# Nightreign Armory Overlay

Native Linux/Wayland overlay for Elden Ring: Nightreign. It captures the game window through KWin, reads the selected inventory weapon name, and shows scaling plus whether the weapon matches the current Nightfarer.

The app does not inject into the game and does not write to the Nightreign folder. Reads of `regulation.bin`, `data*.bhd`/`data*.bdt`, and the game's Oodle DLL are read-only.

This project is unofficial and is not affiliated with FromSoftware or Bandai Namco. The repository contains code, tests, and documentation. Names, IDs, and scaling values come from the player's local installation.

Portuguese documentation: [README.pt-BR.md](README.pt-BR.md).  
Contributor guide: [CONTRIBUTING.md](CONTRIBUTING.md).

## Requirements

- KDE Plasma on Wayland
- Nightreign in **borderless windowed** mode, 1920x1080
- Game language matching the overlay language: English by default, Portuguese if selected

In v1 the overlay needs a borderless window so KWin can keep it visible above the game. Ground items, chests, and shops are out of scope.

## Install

Download the files from the [latest GitHub release](https://github.com/lucasmsouza24/nightreign-armory-overlay/releases/latest).

### Arch / CachyOS package

Install the package from the release:

```bash
sudo pacman -U nightreign-armory-overlay-*.pkg.tar.zst
```

From a clone of this repository:

```bash
cd packaging/arch
makepkg -si
```

`pacman` installs Wine, Tesseract, and the Python libraries. After that, open **Nightreign Armory Overlay** from the Plasma menu.

### AppImage

Download `NightreignArmoryOverlay-x86_64.AppImage` from the release, then:

```bash
chmod +x NightreignArmoryOverlay-x86_64.AppImage && ./NightreignArmoryOverlay-x86_64.AppImage
```

The release AppImage is built in GitHub Actions on Ubuntu 24.04. It already includes Python, Tesseract, the OCR language data, and the libraries those bundled binaries need. It uses system Wine, or the Wine that comes with Steam Proton. The host still needs KDE Plasma 6 on Wayland, KWin, and `qdbus6`. If the bundled Tesseract cannot start, the control panel shows an error instead of treating the inventory as empty.

## First launch

On first open the app:

- finds the Steam installation of Nightreign
- builds `~/.cache/nightreign-armory-overlay/<lang>/armaments.json` and `characters.json`
- prepares OCR data if it is not already available

If the cache is empty, the app downloads Tesseract trained data and Paramdex definition files into `~/.cache/nightreign-armory-overlay/`. Each download uses a pinned revision, a 60-second timeout, and SHA-256 verification. If the hash does not match, the file is discarded and setup shows an error.

Wine, or the Wine bundled with Steam Proton, is used only to read the local catalog. The overlay itself stays native.

A progress window appears while the catalog is generated. Later launches open the overlay directly.

English is the default. The language can be changed in the overlay panel. The choice is saved in `~/.config/nightreign-armory.json`.

1. Open Nightreign from Steam.
2. Open the overlay from the Plasma menu or the AppImage.
3. Choose the Nightfarer in the panel. The choice is saved for the next launch.
4. Open the inventory and select a weapon.
5. To move the card, click **Move overlay**, drag the card, then click **Done moving** or press Escape. **Reset position** restores the default place. The chosen place is saved in `~/.config/nightreign-armory.json`. During the move, only the card receives the mouse, so the panel and other windows stay usable.

The overlay writes window rules to `~/.config/kwinrulesrc` so it stays above the game. The **Nightreign Armory** panel stays in the taskbar and Alt+Tab, so you can minimize it and restore it from there. Closing the panel quits the overlay. The inventory text window stays out of the taskbar and the window switcher.

While it runs, the overlay captures the Nightreign window, crops the inventory name and Nightfarer regions, reads them with Tesseract, and matches the result against the local catalog.

If the game is not in the default Steam library:

```bash
export NIGHTREIGN_GAME_DIR="/path/to/ELDEN RING NIGHTREIGN/Game"
```

Optional overrides:

- `NIGHTREIGN_WINE`: Wine binary used only to read the local catalog
- `NIGHTREIGN_TESSERACT`: Tesseract binary
- `NIGHTREIGN_OODLE_HELPER`: packaged `oodledec.exe`

## Command-line tools

```bash
uv run nightreign-armory --rebuild-catalog
uv run nightreign-armory --ocr-image inventory.png --character Wylder
uv run nightreign-armory --capture-proof /tmp/nightreign-proof.png
```

`--ocr-image` reads a saved inventory screenshot. `--capture-proof` captures the current Nightreign window and writes the full image to the given path.

## What it shows

- Weapon name read from the inventory, shown larger than the other lines
- Weapon type
- Match grade for the selected Nightfarer, colored green, yellow, or red
- Scaling: STR, DEX, INT, FAI, ARC. Each attribute is green with a `+` when both the weapon and the Nightfarer are B or better, red with a `-` when the weapon scales at C or better on a Nightfarer D or E, and white otherwise. A `·` means the weapon does not scale on that attribute. The `+`, `-`, and `·` marks stay visible without relying on color.

The overlay draws that card just above the inventory weapon panel so the game's own weapon name stays visible, using the bundled Noto Sans font. Each scaling attribute is spaced apart. The card can be moved from the control panel, and that place is reused on the next launch. The control panel uses the same dark background and cream text, and sits a short gap above the Plasma taskbar.

## Development

Full contributor setup, system packages, and test notes are in [CONTRIBUTING.md](CONTRIBUTING.md).

Install [uv](https://docs.astral.sh/uv/), then from the repository root:

```bash
uv sync
source .venv/bin/activate
```

Run the tests:

```bash
uv run pytest
uv run coverage run -m pytest
uv run coverage report -m
```

Run the overlay from source:

```bash
uv run nightreign-armory --character Wylder
uv run nightreign-armory --lang pt --character Selvagem
uv run nightreign-armory --rebuild-catalog
```

Build the AppImage locally:

```bash
bash packaging/appimage/build.sh
bash packaging/appimage/smoke.sh
```

A local build is for development. The published AppImage comes from the GitHub Actions workflow on Ubuntu 24.04. Pull requests build a workflow artifact; a GitHub Release is still created manually, and only then is the AppImage attached to that release.

## License

The code in this repository is MIT licensed. Tesseract trained data follows Apache 2.0; see `NOTICE`.
