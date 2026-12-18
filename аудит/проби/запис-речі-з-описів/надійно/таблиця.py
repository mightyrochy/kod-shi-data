"""Кодбук доказу #6473: повна таблиця місця речі — кожне питання, яке модель може закрити з опису.

Питання, означення й межі значень беруться з таблиці продукту (`джерела/ядро/дані/мітки_речі.json`) тим самим
друком, яким її бачить модель від фото (`запис._картка_поля`); полів не добирають і не ріжуть. Поза кодбуком лише
те, що має іншого автора: слова крамниці (`запис._ЛИШЕ_КРАМНИЦЯ`) і виведене кодом.

Одна правка таблиці — підбор. `heel_shape` змішує товщину, обрис і висоту («stiletto» — тонкий від 7 см, «kitten» —
тонкий до 7 см), а висота є ще в `heel_cm`. Тут підбор питають трьома осями, кожна про одне; слово `heel_shape` для
чинних читачів рахує код (`форма_підбора`).

    python3 таблиця.py            # розмір кодбука кожного місця
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "джерела"))
from ядро import запис  # noqa: E402

ПІДБОР = {
    "heel_height_by_eye": ("### heel_height_by_eye (one; from photo)\n"
                           "Heel height in cm as the description estimates it; 0 for a flat sole.\n"
                           'a number (cm); between two — {"uncertain": [from, to]}'),
    "heel_thickness": ("### heel_thickness (one; from photo)\n"
                       "How thick the heel is where it meets the ground.\n"
                       "- none: no separate heel: a flat sole or a wedge\n"
                       "- thin: about 1 cm across or less\n"
                       "- medium: between thin and thick\n"
                       "- thick: about as wide as the heel of the foot"),
    "heel_profile": ("### heel_profile (one; from photo)\n"
                     "Outline of the heel from the side, from its top to the ground.\n"
                     "- none: a flat sole, no heel\n"
                     "- straight: the same width from top to ground\n"
                     "- tapered: narrows towards the ground\n"
                     "- flared: widens towards the ground\n"
                     "- waisted: narrows in the middle and widens again at the ground\n"
                     "- wedge: one piece with the sole from heel to toe"),
}


def поля(місце):
    """Поля кодбука місця в порядку таблиці; три осі підбора стоять на місці `heel_shape`."""
    перелік = []
    for поле in запис.поля_моделі(місце):
        if not запис._видиме(поле) or поле in запис.ВИВЕДЕНІ:
            continue
        перелік.extend(ПІДБОР) if поле == "heel_shape" else перелік.append(поле)
    return перелік


def картка(поле):
    return ПІДБОР.get(поле) or запис._картка_поля(поле)


def кодбук(місце):
    return "\n\n".join(картка(поле) for поле in поля(місце))


def рід(поле):
    """«код» — одне значення з переліку чи шкали (порівнюване), «текст», «будова» — перелік об'єктів, «число»."""
    if поле in ПІДБОР:
        return "число" if поле == "heel_height_by_eye" else "код"
    опис = запис.ПОЛЯ[поле]
    значення = опис["значення"]
    if "текст" in значення:
        return "текст"
    if "число" in значення:
        return "число"
    if опис["кратність"] == "кілька" or any(к in значення for к in ("частини", "реєстр", "речі")):
        return "будова"
    return "код"


def форма_підбора(висота_см, товщина, профіль):
    """Слово `heel_shape` чинної таблиці з трьох осей; висота — з крамниці, а без неї на око."""
    if профіль == "wedge":
        return "wedge"
    if профіль == "none" or (висота_см is not None and висота_см <= 1):
        return "none"
    if товщина == "thin":
        return None if висота_см is None else ("stiletto" if висота_см >= 7 else "kitten")
    return {"straight": "block", "tapered": "cone", "flared": "flared", "waisted": "sculpted"}.get(профіль)


if __name__ == "__main__":
    for м in ("взуття", "сукня", "верх", "низ", "верхній_шар", "сумка", "головний_убір", "шарф"):
        п = поля(м)
        print(м, len(п), "полів,", len(кодбук(м)), "знаків;", {р: sum(рід(x) == р for x in п)
                                                              for р in ("код", "будова", "текст", "число")})
