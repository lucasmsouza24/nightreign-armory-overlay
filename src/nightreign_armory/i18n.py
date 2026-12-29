from __future__ import annotations

SUPPORTED_LANGS = ("en", "pt")
DEFAULT_LANG = "en"

GAME_MSG_LANG = {
    "en": "engus",
    "pt": "porbr",
}
OCR_LANG = {
    "en": "eng",
    "pt": "por",
}
STARTER_GREATSWORD = {
    "en": "Wylder's Greatsword",
    "pt": "Espada Grande do Selvagem",
}
DEFAULT_CHARACTER_NAME = {
    "en": "Wylder",
    "pt": "Selvagem",
}

STRINGS = {
    "en": {
        "searching": "Looking for Nightreign...",
        "choose": "Choose...",
        "turn_off": "Turn off",
        "turn_on": "Turn on",
        "quit": "Quit",
        "hint": "Open the inventory and select a weapon. Borderless window.",
        "language": "Language",
        "not_running": "Nightreign is not running.",
        "overlay_off": "Overlay is off.",
        "preferred_type": "  preferred type",
        "choose_nightfarer": "Choose a Nightfarer",
        "weapon_read": "Weapon read. Choose a character.",
        "no_weapon": "No recognized weapon in the inventory.",
        "error": "Error: {detail}",
        "preparing": "Preparing the {language} catalog...",
        "game_window_missing": "Nightreign window not found.",
        "grade_great": "Good match",
        "grade_decent": "Match",
        "grade_poor": "Poor match",
        "lang_en": "English",
        "lang_pt": "Português",
        "missing_title": "Nightreign Armory Overlay",
        "missing_intro": "The overlay cannot start until these items are available:",
        "missing_nightreign": "Nightreign installation",
        "missing_tesseract": "Tesseract OCR",
        "missing_wine": "Wine, or the Wine bundled with Steam Proton",
        "missing_helper": "Oodle helper",
        "preparing_title": "Preparing Nightreign Armory Overlay",
        "preparing_body": "Reading the local Nightreign installation and preparing OCR. This happens on first launch and after a game update.",
        "prepare_failed": "Could not prepare the overlay:\n{detail}",
    },
    "pt": {
        "searching": "Procurando o Nightreign...",
        "choose": "Escolher...",
        "turn_off": "Desligar",
        "turn_on": "Ligar",
        "quit": "Sair",
        "hint": "Abra o inventário e selecione uma arma. Janela sem borda.",
        "language": "Idioma",
        "not_running": "Nightreign não está aberto.",
        "overlay_off": "Overlay desligado.",
        "preferred_type": "  tipo preferido",
        "choose_nightfarer": "Escolha o Nightfarer",
        "weapon_read": "Arma lida. Escolha o personagem.",
        "no_weapon": "Inventário sem arma reconhecida.",
        "error": "Erro: {detail}",
        "preparing": "Preparando o catálogo em {language}...",
        "game_window_missing": "Janela do Nightreign não encontrada.",
        "grade_great": "Combina bem",
        "grade_decent": "Combina",
        "grade_poor": "Combina pouco",
        "lang_en": "English",
        "lang_pt": "Português",
        "missing_title": "Nightreign Armory Overlay",
        "missing_intro": "O overlay não pode abrir enquanto estes itens não estiverem disponíveis:",
        "missing_nightreign": "Instalação do Nightreign",
        "missing_tesseract": "Tesseract OCR",
        "missing_wine": "Wine, ou o Wine que vem com o Proton da Steam",
        "missing_helper": "Leitor Oodle",
        "preparing_title": "Preparando o Nightreign Armory Overlay",
        "preparing_body": "Lendo a instalação local do Nightreign e preparando o OCR. Isso acontece na primeira abertura e depois de uma atualização do jogo.",
        "prepare_failed": "Não foi possível preparar o overlay:\n{detail}",
    },
}

_current = DEFAULT_LANG


def normalize_lang(value: str | None) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower().replace("_", "-")
    if text in {"en", "eng", "engus", "english"}:
        return "en"
    if text in {"pt", "pt-br", "por", "porbr", "portuguese", "portugues", "português"}:
        return "pt"
    return None


def set_language(lang: str) -> str:
    global _current
    resolved = normalize_lang(lang) or DEFAULT_LANG
    _current = resolved
    return _current


def get_language() -> str:
    return _current


def t(key: str, lang: str | None = None, **kwargs: object) -> str:
    resolved = normalize_lang(lang) or _current
    table = STRINGS.get(resolved, STRINGS[DEFAULT_LANG])
    text = table.get(key) or STRINGS[DEFAULT_LANG][key]
    return text.format(**kwargs) if kwargs else text


def game_msg_lang(lang: str | None = None) -> str:
    return GAME_MSG_LANG[normalize_lang(lang) or _current]


def ocr_lang(lang: str | None = None) -> str:
    return OCR_LANG[normalize_lang(lang) or _current]


def starter_greatsword(lang: str | None = None) -> str:
    return STARTER_GREATSWORD[normalize_lang(lang) or _current]


def default_character_name(lang: str | None = None) -> str:
    return DEFAULT_CHARACTER_NAME[normalize_lang(lang) or _current]
