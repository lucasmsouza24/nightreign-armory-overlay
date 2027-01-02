import pytest

from nightreign_armory.i18n import (
    default_character_name,
    game_msg_lang,
    get_language,
    normalize_lang,
    ocr_lang,
    set_language,
    starter_greatsword,
    t,
)


@pytest.fixture(autouse=True)
def restore_language():
    previous = get_language()
    yield
    set_language(previous)


def test_set_language_and_translate():
    assert set_language("pt-BR") == "pt"
    assert get_language() == "pt"
    assert t("searching") == "Procurando o Nightreign..."
    assert t("searching", lang="en") == "Looking for Nightreign..."
    set_language("en")
    assert get_language() == "en"


def test_language_maps_for_game_and_ocr():
    assert game_msg_lang("en") == "engus"
    assert game_msg_lang("pt") == "porbr"
    assert ocr_lang("en") == "eng"
    assert ocr_lang("pt") == "por"
    assert starter_greatsword("en") == "Wylder's Greatsword"
    assert starter_greatsword("pt") == "Espada Grande do Selvagem"
    assert default_character_name("en") == "Wylder"
    assert default_character_name("pt") == "Selvagem"
    assert normalize_lang("english") == "en"


def test_runtime_error_strings_exist_in_both_languages():
    keys = (
        "tesseract_missing",
        "tesseract_failed",
        "game_dir_missing",
        "download_checksum",
        "download_timeout",
        "download_failed",
        "wine_required",
        "oodle_dll_missing",
        "helper_missing",
        "move_overlay",
        "done_moving",
        "reset_position",
        "overlay_placeholder",
    )
    for key in keys:
        english = t(key, lang="en", name="file", detail="x")
        portuguese = t(key, lang="pt", name="file", detail="x")
        assert english
        assert portuguese
        assert english != portuguese
