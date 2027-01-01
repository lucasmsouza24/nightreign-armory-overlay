from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageOps

from nightreign_armory.download import download_verified
from nightreign_armory.i18n import get_language, ocr_lang, t
from nightreign_armory.paths import TESSDATA_DIR
from nightreign_armory.runtime import find_tesseract, find_traineddata, tesseract_environment

# Weapon name region in the inventory, relative to a 16:9 window.
# Slightly taller than a single line so type + name both fit.
NAME_BOX = (0.250, 0.360, 0.360, 0.720)
CHARACTER_BOX = (0.035, 0.095, 0.028, 0.170)
TESSDATA_COMMIT = "ced78752cc61322fb554c280d13360b35b8684e4"
TESSDATA_URL = f"https://github.com/tesseract-ocr/tessdata/raw/{TESSDATA_COMMIT}/{{name}}"
TESSDATA_SHA256 = {
    "eng.traineddata": "daa0c97d651c19fba3b25e81317cd697e9908c8208090c94c3905381c23fc047",
    "por.traineddata": "016c6a371bb1e4c48fe521908cf3ba3d751fade0ab846ad5d4086b563f5c528c",
}


def traineddata_name(lang: str | None = None) -> str:
    return f"{ocr_lang(lang)}.traineddata"


def ensure_tessdata(lang: str | None = None) -> Path:
    lang = lang or get_language()
    existing = find_traineddata(lang)
    if existing is not None:
        return existing
    trained = TESSDATA_DIR / traineddata_name(lang)
    download_verified(
        TESSDATA_URL.format(name=trained.name),
        trained,
        TESSDATA_SHA256[trained.name],
    )
    return trained


def crop_rel(image: Image.Image, box: tuple[float, float, float, float]) -> Image.Image:
    top, bottom, left, right = box
    width, height = image.size
    return image.crop(
        (
            int(left * width),
            int(top * height),
            int(right * width),
            int(bottom * height),
        )
    )


def preprocess(image: Image.Image) -> Image.Image:
    gray = ImageOps.grayscale(image)
    gray = ImageOps.autocontrast(gray)
    scale = 3
    gray = gray.resize((gray.width * scale, gray.height * scale), Image.Resampling.LANCZOS)
    return gray.point(lambda pixel: 255 if pixel > 140 else 0)


def run_tesseract(image: Image.Image, psm: int = 6, lang: str | None = None) -> str:
    lang = lang or get_language()
    tesseract = find_tesseract()
    if not tesseract:
        raise RuntimeError(t("tesseract_missing", lang=lang))
    trained = ensure_tessdata(lang)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as handle:
        temp_path = Path(handle.name)
    try:
        preprocess(image).save(temp_path)
        result = subprocess.run(
            [
                tesseract,
                str(temp_path),
                "stdout",
                "-l",
                ocr_lang(lang),
                "--psm",
                str(psm),
            ],
            check=False,
            capture_output=True,
            text=True,
            env=tesseract_environment(trained),
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or str(result.returncode)).strip()
            raise RuntimeError(t("tesseract_failed", lang=lang, detail=detail))
        return result.stdout.strip()
    finally:
        temp_path.unlink(missing_ok=True)


def read_weapon_text(image: Image.Image, lang: str | None = None) -> str:
    return run_tesseract(crop_rel(image, NAME_BOX), psm=6, lang=lang)


def read_character_text(image: Image.Image, lang: str | None = None) -> str:
    return run_tesseract(crop_rel(image, CHARACTER_BOX), psm=7, lang=lang)
