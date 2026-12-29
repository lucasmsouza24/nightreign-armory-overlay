from __future__ import annotations

import os
import subprocess
import tempfile
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

from nightreign_armory.paths import TESSDATA_DIR

# Região do nome da arma no inventário, relativa à janela 16:9.
# Um pouco mais alta que uma linha só, para pegar tipo + nome.
NAME_BOX = (0.250, 0.360, 0.360, 0.720)
CHARACTER_BOX = (0.035, 0.095, 0.028, 0.170)
TESSDATA_URL = "https://github.com/tesseract-ocr/tessdata/raw/main/por.traineddata"


def ensure_tessdata() -> Path:
    trained = TESSDATA_DIR / "por.traineddata"
    if trained.exists() and trained.stat().st_size > 0:
        return trained
    TESSDATA_DIR.mkdir(parents=True, exist_ok=True)
    tmp_path = trained.with_suffix(".download")
    urllib.request.urlretrieve(TESSDATA_URL, tmp_path)
    tmp_path.replace(trained)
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


def run_tesseract(image: Image.Image, psm: int = 6) -> str:
    tessdata = TESSDATA_DIR
    ensure_tessdata()
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as handle:
        temp_path = Path(handle.name)
    try:
        preprocess(image).save(temp_path)
        env = os.environ.copy()
        env["TESSDATA_PREFIX"] = str(tessdata)
        result = subprocess.run(
            [
                "tesseract",
                str(temp_path),
                "stdout",
                "-l",
                "por",
                "--psm",
                str(psm),
            ],
            check=False,
            capture_output=True,
            text=True,
            env=env,
        )
        return result.stdout.strip()
    finally:
        temp_path.unlink(missing_ok=True)


def read_weapon_text(image: Image.Image) -> str:
    return run_tesseract(crop_rel(image, NAME_BOX), psm=6)


def read_character_text(image: Image.Image) -> str:
    return run_tesseract(crop_rel(image, CHARACTER_BOX), psm=7)
