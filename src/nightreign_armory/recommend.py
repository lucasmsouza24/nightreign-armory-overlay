from __future__ import annotations

STAT_ORDER = ("STR", "DEX", "INT", "FAI", "ARC")
STAT_LABELS = {
    "STR": "For",
    "DEX": "Des",
    "INT": "Int",
    "FAI": "Fé",
    "ARC": "Arc",
}
TYPE_LABELS = {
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


def format_scaling(armament: dict) -> str:
    letters = scaling_letters(armament)
    return "  ".join(f"{STAT_LABELS[stat]} {letters[stat]}" for stat in STAT_ORDER)


def type_label(armament_type: str) -> str:
    return TYPE_LABELS.get(armament_type, armament_type)


def recommendation(character: dict, armament: dict) -> dict:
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
        grade_label = "Combina bem"
    elif final_score > 0.1:
        grade = "decent"
        grade_label = "Combina"
    else:
        grade = "poor"
        grade_label = "Combina pouco"
    return {
        "score": final_score,
        "grade": grade,
        "grade_label": grade_label,
        "preferred_type": preferred,
        "scaling": letters,
        "scaling_text": format_scaling(armament),
        "type_label": type_label(str(armament.get("type", ""))),
    }
