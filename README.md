# Nightreign Armory Overlay

Native Linux/Wayland overlay for Elden Ring: Nightreign. It captures the game window through KWin, reads the selected inventory weapon name, and shows scaling plus whether the weapon matches the current Nightfarer.

The app does not inject into the game and does not write to the Nightreign folder. Reads of `regulation.bin`, `data*.bhd`/`data*.bdt`, and the game's Oodle DLL are read-only.

This project is unofficial and is not affiliated with FromSoftware or Bandai Namco. The repository contains code, tests, and documentation. Names, IDs, and scaling values come from the player's local installation.

Portuguese documentation: [README.pt-BR.md](README.pt-BR.md).

## Requirements

- KDE Plasma on Wayland
- Nightreign in **borderless windowed** mode, 1920x1080
- Game language matching the overlay language: English by default, Portuguese if selected
- Tesseract OCR
- Wine, to load `Game/oo2core_9_win64.dll`
- clang and lld, to build the local Oodle helper
- Python 3.11+, PyQt6, Pillow, numpy, pycryptodome, zstandard

In v1 the overlay needs a borderless window so KWin can keep it visible above the game. Ground items, chests, and shops are out of scope.

## Launch

```bash
PYTHONPATH=src python3 -m nightreign_armory --character Wylder
```

English is the default. To use Portuguese for the UI, OCR, and game names:

```bash
PYTHONPATH=src python3 -m nightreign_armory --lang pt --character Selvagem
```

The language can also be changed in the overlay panel. The choice is saved in `~/.config/nightreign-armory.json`.

On first run the app:

- finds the Steam installation of Nightreign
- builds `~/.cache/nightreign-armory-overlay/<lang>/armaments.json` and `characters.json`
- downloads the matching Tesseract trained data (`eng.traineddata` or `por.traineddata`) into `~/.cache/nightreign-armory-overlay/tessdata/`

If the game updates, the catalog is rebuilt. To force a rebuild:

```bash
PYTHONPATH=src python3 -m nightreign_armory --rebuild-catalog
```

Capture proof, without the overlay:

```bash
PYTHONPATH=src python3 -m nightreign_armory --capture-proof /tmp/nightreign-armory-proof.png
```

1. Open Nightreign from Steam.
2. Open the overlay.
3. Choose the Nightfarer in the panel. The choice is saved for the next launch.
4. Open the inventory and select a weapon.

The overlay writes window rules to `~/.config/kwinrulesrc` so it stays above the game.

## What it shows

- Weapon name read from the inventory
- Weapon type
- Scaling: STR, DEX, INT, FAI, ARC
- Match grade for the selected Nightfarer

## License

The code in this repository is MIT licensed. Tesseract trained data is downloaded at runtime and follows Apache 2.0; see `NOTICE`.
