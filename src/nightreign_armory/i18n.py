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
        "move_overlay": "Move overlay",
        "done_moving": "Done moving",
        "reset_position": "Reset position",
        "overlay_placeholder": "Drag this card",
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
        "tesseract_missing": "Tesseract OCR was not found.",
        "tesseract_failed": "Tesseract OCR failed to start: {detail}",
        "game_dir_missing": "Nightreign installation not found. Set NIGHTREIGN_GAME_DIR to the Game folder.",
        "extract_weapon_missing": "Local extraction did not find {name}.",
        "extract_nightfarers_missing": "Local extraction did not find the Nightfarers.",
        "hero_status_missing": "HeroStatusParam has no rows for {base_id}",
        "invalid_param_field": "Invalid field in {file}: {field}",
        "regulation_missing_tables": "regulation.bin is missing tables: {tables}",
        "krak_needs_oodle": "KRAK files need the Oodle library from the game installation.",
        "dcx_unsupported": "Unsupported DCX compression: {fmt}",
        "dcx_size": "DCX decompressed to an unexpected size.",
        "not_bnd4": "File is not BND4.",
        "bnd4_big_endian": "Big-endian BND4 is not supported.",
        "bnd4_header": "Unexpected BND4 header size.",
        "param_big_endian": "Big-endian PARAM is not supported.",
        "unsupported_field_type": "Unsupported field type: {type}",
        "oodle_dll_missing": "oo2core_9_win64.dll is not in the Game folder.",
        "wine_required": "Wine is required to load the game's Oodle DLL.",
        "oodle_decompress_failed": "Failed to decompress with the game's Oodle library. {detail}",
        "helper_missing": "The packaged Oodle helper is missing, and this install cannot build it.",
        "helper_compile_failed": "Failed to compile the Oodle helper.",
        "helper_build_failed": "Failed to build the Oodle helper.",
        "fmg_big_endian": "Big-endian FMG is not supported.",
        "bhd_not_bhd5": "{archive}.bhd is not BHD5 after decryption.",
        "bhd_big_endian": "Big-endian {archive}.bhd is not supported.",
        "download_checksum": "Downloaded file failed checksum verification: {name}",
        "download_timeout": "Download of {name} timed out.",
        "download_failed": "Failed to download {name}: {detail}",
    },
    "pt": {
        "searching": "Procurando o Nightreign...",
        "choose": "Escolher...",
        "turn_off": "Desligar",
        "turn_on": "Ligar",
        "quit": "Sair",
        "move_overlay": "Mover overlay",
        "done_moving": "Concluir movimento",
        "reset_position": "Redefinir posição",
        "overlay_placeholder": "Arraste este cartão",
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
        "tesseract_missing": "O Tesseract OCR não foi encontrado.",
        "tesseract_failed": "O Tesseract OCR falhou ao iniciar: {detail}",
        "game_dir_missing": "Instalação do Nightreign não encontrada. Defina NIGHTREIGN_GAME_DIR para a pasta Game.",
        "extract_weapon_missing": "A extração local não encontrou {name}.",
        "extract_nightfarers_missing": "A extração local não encontrou os Nightfarers.",
        "hero_status_missing": "HeroStatusParam não tem linhas para {base_id}",
        "invalid_param_field": "Campo inválido em {file}: {field}",
        "regulation_missing_tables": "regulation.bin está sem as tabelas: {tables}",
        "krak_needs_oodle": "Arquivos KRAK precisam da biblioteca Oodle da instalação do jogo.",
        "dcx_unsupported": "Compressão DCX não suportada: {fmt}",
        "dcx_size": "O DCX descomprimiu para um tamanho inesperado.",
        "not_bnd4": "O arquivo não é BND4.",
        "bnd4_big_endian": "BND4 big-endian não é suportado.",
        "bnd4_header": "Tamanho de cabeçalho BND4 inesperado.",
        "param_big_endian": "PARAM big-endian não é suportado.",
        "unsupported_field_type": "Tipo de campo não suportado: {type}",
        "oodle_dll_missing": "oo2core_9_win64.dll não está na pasta Game.",
        "wine_required": "O Wine é necessário para carregar a DLL Oodle do jogo.",
        "oodle_decompress_failed": "Falha ao descomprimir com a biblioteca Oodle do jogo. {detail}",
        "helper_missing": "O leitor Oodle empacotado está ausente, e esta instalação não consegue compilá-lo.",
        "helper_compile_failed": "Falha ao compilar o leitor Oodle.",
        "helper_build_failed": "Falha ao montar o leitor Oodle.",
        "fmg_big_endian": "FMG big-endian não é suportado.",
        "bhd_not_bhd5": "{archive}.bhd não é BHD5 depois da descriptografia.",
        "bhd_big_endian": "{archive}.bhd big-endian não é suportado.",
        "download_checksum": "O arquivo baixado falhou na verificação de checksum: {name}",
        "download_timeout": "O download de {name} excedeu o tempo limite.",
        "download_failed": "Falha ao baixar {name}: {detail}",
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
