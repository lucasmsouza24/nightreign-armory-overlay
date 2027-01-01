from pathlib import Path

from PIL import Image

from nightreign_armory import ocr
from nightreign_armory.i18n import set_language, t
from nightreign_armory.ocr import CHARACTER_BOX, NAME_BOX, crop_rel, ensure_tessdata, preprocess, run_tesseract


def test_crop_rel_uses_inventory_boxes():
    image = Image.new("RGB", (1920, 1080), "black")
    name = crop_rel(image, NAME_BOX)
    character = crop_rel(image, CHARACTER_BOX)
    assert name.size == (
        int(NAME_BOX[3] * 1920) - int(NAME_BOX[2] * 1920),
        int(NAME_BOX[1] * 1080) - int(NAME_BOX[0] * 1080),
    )
    assert character.size == (
        int(CHARACTER_BOX[3] * 1920) - int(CHARACTER_BOX[2] * 1920),
        int(CHARACTER_BOX[1] * 1080) - int(CHARACTER_BOX[0] * 1080),
    )


def test_preprocess_returns_larger_binary_image():
    image = Image.new("RGB", (40, 20), "white")
    processed = preprocess(image)
    assert processed.size == (120, 60)
    assert processed.mode == "L"
    assert set(processed.get_flattened_data()) <= {0, 255}


def test_run_tesseract_uses_language_and_deletes_temp_file(monkeypatch, tmp_path):
    image = Image.new("RGB", (30, 20), "white")
    seen: dict[str, object] = {}

    def fake_run(command, check, capture_output, text, env):
        seen["command"] = command
        seen["env"] = env
        temp_path = Path(command[1])
        assert temp_path.exists()
        seen["temp"] = temp_path

        class Result:
            stdout = "Wylder's Greatsword\n"
            stderr = ""
            returncode = 0

        return Result()

    monkeypatch.setattr(ocr, "find_tesseract", lambda: "/usr/bin/tesseract")
    monkeypatch.setattr(ocr, "ensure_tessdata", lambda lang=None: tmp_path / "eng.traineddata")
    (tmp_path / "eng.traineddata").write_bytes(b"data")
    monkeypatch.setattr(ocr.subprocess, "run", fake_run)

    text = run_tesseract(image, psm=6, lang="en")
    assert text == "Wylder's Greatsword"
    assert seen["command"][0] == "/usr/bin/tesseract"
    assert seen["command"][seen["command"].index("-l") + 1] == "eng"
    assert not Path(seen["temp"]).exists()

    text_pt = run_tesseract(image, lang="pt")
    assert seen["command"][seen["command"].index("-l") + 1] == "por"
    assert text_pt == "Wylder's Greatsword"


def test_run_tesseract_raises_when_binary_fails(monkeypatch, tmp_path):
    image = Image.new("RGB", (10, 10), "white")

    def fake_run(command, check, capture_output, text, env):
        class Result:
            stdout = ""
            stderr = "error while loading shared libraries: liblept.so.5\n"
            returncode = 127

        return Result()

    monkeypatch.setattr(ocr, "find_tesseract", lambda: "/usr/bin/tesseract")
    monkeypatch.setattr(ocr, "ensure_tessdata", lambda lang=None: tmp_path / "eng.traineddata")
    (tmp_path / "eng.traineddata").write_bytes(b"data")
    monkeypatch.setattr(ocr.subprocess, "run", fake_run)

    try:
        run_tesseract(image, lang="en")
    except RuntimeError as exc:
        assert str(exc) == t(
            "tesseract_failed",
            lang="en",
            detail="error while loading shared libraries: liblept.so.5",
        )
    else:
        raise AssertionError("expected RuntimeError")

    try:
        run_tesseract(image, lang="pt")
    except RuntimeError as exc:
        assert str(exc) == t(
            "tesseract_failed",
            lang="pt",
            detail="error while loading shared libraries: liblept.so.5",
        )
        assert "falhou ao iniciar" in str(exc)
    else:
        raise AssertionError("expected RuntimeError")


def test_run_tesseract_failure_uses_returncode_and_deletes_temp_file(monkeypatch, tmp_path):
    image = Image.new("RGB", (10, 10), "white")
    seen: dict[str, object] = {}

    def fake_run(command, check, capture_output, text, env):
        temp_path = Path(command[1])
        assert temp_path.exists()
        seen["temp"] = temp_path

        class Result:
            stdout = ""
            stderr = ""
            returncode = 127

        return Result()

    monkeypatch.setattr(ocr, "find_tesseract", lambda: "/usr/bin/tesseract")
    monkeypatch.setattr(ocr, "ensure_tessdata", lambda lang=None: tmp_path / "eng.traineddata")
    (tmp_path / "eng.traineddata").write_bytes(b"data")
    monkeypatch.setattr(ocr.subprocess, "run", fake_run)

    try:
        run_tesseract(image, lang="en")
    except RuntimeError as exc:
        assert str(exc) == t("tesseract_failed", lang="en", detail="127")
    else:
        raise AssertionError("expected RuntimeError")
    assert not Path(seen["temp"]).exists()


def test_run_tesseract_requires_binary(monkeypatch):
    monkeypatch.setattr(ocr, "find_tesseract", lambda: None)
    set_language("en")
    try:
        run_tesseract(Image.new("RGB", (10, 10), "white"), lang="en")
    except RuntimeError as exc:
        assert str(exc) == t("tesseract_missing", lang="en")
    else:
        raise AssertionError("expected RuntimeError")
    try:
        run_tesseract(Image.new("RGB", (10, 10), "white"), lang="pt")
    except RuntimeError as exc:
        assert str(exc) == t("tesseract_missing", lang="pt")
        assert "não foi encontrado" in str(exc)
    else:
        raise AssertionError("expected RuntimeError")


def test_read_weapon_and_character_text_use_boxes(monkeypatch):
    image = Image.new("RGB", (1920, 1080), "white")
    seen = []

    def fake_run(crop, psm=6, lang=None):
        seen.append((crop.size, psm, lang))
        return "ok"

    monkeypatch.setattr(ocr, "run_tesseract", fake_run)
    assert ocr.read_weapon_text(image, lang="en") == "ok"
    assert ocr.read_character_text(image, lang="pt") == "ok"
    assert seen[0][1] == 6
    assert seen[1][1] == 7


def test_ensure_tessdata_downloads_when_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(ocr, "find_traineddata", lambda lang=None: None)
    monkeypatch.setattr(ocr, "TESSDATA_DIR", tmp_path)
    seen = {}

    def fake_download(url, dest, expected_sha256, timeout=60):
        seen["url"] = url
        seen["sha"] = expected_sha256
        dest.write_bytes(b"downloaded")
        return dest

    monkeypatch.setattr(ocr, "download_verified", fake_download)
    path = ensure_tessdata("en")
    assert path == tmp_path / "eng.traineddata"
    assert path.read_bytes() == b"downloaded"
    assert ocr.TESSDATA_COMMIT in seen["url"]
    assert seen["sha"] == ocr.TESSDATA_SHA256["eng.traineddata"]


def test_ensure_tessdata_reuses_existing_file(monkeypatch, tmp_path):
    trained = tmp_path / "eng.traineddata"
    trained.write_bytes(b"trained")
    monkeypatch.setattr(ocr, "find_traineddata", lambda lang=None: trained)

    def fail_download(*_args, **_kwargs):
        raise AssertionError("download should not run")

    monkeypatch.setattr(ocr, "download_verified", fail_download)
    assert ensure_tessdata("en") == trained
