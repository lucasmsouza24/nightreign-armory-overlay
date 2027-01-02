from __future__ import annotations

from nightreign_armory.i18n import get_language, t

STAT_ORDER = ("STR", "DEX", "INT", "FAI", "ARC")
STAT_LABELS = {
    "en": {
        "STR": "STR",
        "DEX": "DEX",
        "INT": "INT",
        "FAI": "FAI",
        "ARC": "ARC",
    },
    "pt": {
        "STR": "For",
        "DEX": "Des",
        "INT": "Int",
        "FAI": "Fé",
        "ARC": "Arc",
    },
}
HIGH_LETTERS = {"S", "A", "B"}
LOW_LETTERS = {"D", "E"}
WEAPON_ASKS = {"S", "A", "B", "C"}
STAT_MATCH_COLORS = {
    "good": "#7dce82",
    "neutral": "#ffffff",
    "bad": "#e07a6a",
}
STAT_MATCH_MARKS = {
    "good": "+",
    "neutral": "",
    "bad": "-",
}
NO_SCALING_MARK = "·"
TYPE_LABELS_PT = {
    "Dagger": "Adaga",
    "Straight Sword": "Espada Reta",
    "Greatsword": "Espada Grande",
    "Colossal Sword": "Espada Colossal",
    "Curved Sword": "Espada Curva",
    "Curved Greatsword": "Espada Grande Curva",
    "Katana": "Katana",
    "Twinblade": "Lâmina Dupla",
    "Thrusting Sword": "Espada de Estocada",
    "Heavy Thrusting Sword": "Espada de Estocada Pesada",
    "Axe": "Machado",
    "Greataxe": "Machado Grande",
    "Hammer": "Martelo",
    "Flail": "Mangual",
    "Great Hammer": "Martelo Grande",
    "Colossal Weapon": "Arma Colossal",
    "Spear": "Lança",
    "Great Spear": "Lança Grande",
    "Halberd": "Alabarda",
    "Reaper": "Foice",
    "Whip": "Chicote",
    "Fist": "Punho",
    "Claw": "Garra",
    "Bow": "Arco",
    "Light Bow": "Arco Leve",
    "Greatbow": "Arco Grande",
    "Crossbow": "Besta",
    "Ballista": "Balista",
    "Glintstone Staff": "Cajado de Pedrilhante",
    "Sacred Seal": "Selo Sagrado",
    "Small Shield": "Escudo Pequeno",
    "Medium Shield": "Escudo Médio",
    "Greatshield": "Escudo Grande",
    "Torch": "Tocha",
}


def rating_value(letter: str) -> int:
    return {"S": 32, "A": 16, "B": 8, "C": 4, "D": 2, "E": 1}.get(letter, 0)


def scaling_letter(stat: str, value: int) -> str:
    if value <= 0:
        return "-"
    if stat in {"STR", "DEX"}:
        cuts = ((15, "E"), (30, "D"), (45, "C"), (60, "B"), (75, "A"))
    elif stat in {"INT", "FAI"}:
        cuts = ((20, "E"), (30, "D"), (40, "C"), (50, "B"), (60, "A"))
    else:
        cuts = ((10, "E"), (20, "D"), (40, "C"), (60, "B"), (80, "A"))
    for limit, letter in cuts:
        if value < limit:
            return letter
    return "S"


def scaling_letters(armament: dict) -> dict[str, str]:
    return {stat: scaling_letter(stat, int(armament.get(stat, 0))) for stat in STAT_ORDER}


def format_stat_line(stats: list[dict[str, str]]) -> str:
    return "  ".join(f"{item['label']} {item['display']}" for item in stats)


def stat_display(letter: str, tone: str) -> str:
    if letter == "-":
        return NO_SCALING_MARK
    return f"{letter}{STAT_MATCH_MARKS.get(tone, '')}"


def stat_match_tone(weapon_letter: str, character_letter: str | None) -> str:
    if not character_letter or weapon_letter == "-":
        return "neutral"
    if weapon_letter in HIGH_LETTERS and character_letter in HIGH_LETTERS:
        return "good"
    if weapon_letter in WEAPON_ASKS and character_letter in LOW_LETTERS:
        return "bad"
    return "neutral"


def scaling_stats(
    character: dict | None,
    armament: dict,
    lang: str | None = None,
) -> list[dict[str, str]]:
    lang = lang or get_language()
    letters = scaling_letters(armament)
    labels = STAT_LABELS.get(lang, STAT_LABELS["en"])
    stats: list[dict[str, str]] = []
    for stat in STAT_ORDER:
        weapon_letter = letters[stat]
        character_letter = None if character is None else str(character.get(stat, "") or "")
        tone = stat_match_tone(weapon_letter, character_letter)
        stats.append(
            {
                "stat": stat,
                "label": labels[stat],
                "letter": weapon_letter,
                "display": stat_display(weapon_letter, tone),
                "tone": tone,
                "color": STAT_MATCH_COLORS[tone],
            }
        )
    return stats


def type_label(armament_type: str, lang: str | None = None) -> str:
    lang = lang or get_language()
    if lang == "pt":
        return TYPE_LABELS_PT.get(armament_type, armament_type)
    return armament_type


def recommendation(character: dict, armament: dict, lang: str | None = None) -> dict:
    lang = lang or get_language()
    letters = scaling_letters(armament)
    score = 0
    for stat in STAT_ORDER:
        score += rating_value(letters[stat]) * rating_value(character[stat])
    best = sorted((rating_value(character[stat]) for stat in STAT_ORDER), reverse=True)
    denom = max((best[0] + best[1]) * 32, 1)
    final_score = round(score / denom, 2)
    preferred = armament.get("type") in character.get("armament_types", [])
    if final_score >= 0.3:
        grade = "great"
        grade_label = t("grade_great", lang=lang)
    elif final_score > 0.1:
        grade = "decent"
        grade_label = t("grade_decent", lang=lang)
    else:
        grade = "poor"
        grade_label = t("grade_poor", lang=lang)
    stats = scaling_stats(character, armament, lang=lang)
    return {
        "score": final_score,
        "grade": grade,
        "grade_label": grade_label,
        "preferred_type": preferred,
        "scaling": letters,
        "scaling_text": format_stat_line(stats),
        "scaling_stats": stats,
        "type_label": type_label(str(armament.get("type", "")), lang=lang),
    }
