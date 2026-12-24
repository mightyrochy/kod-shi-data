"""Норма виходу та інтервал придатності речі на одній шкалі.

Тема 5 §§1.1–1.6, тема 4 K-KOH-05…07, «Е2-частина-дня» (01.11).
Норму розпізнає стилістка. Підстава не виводиться з назви події чи місця.
Числа потрібні для запису й порівняння інтервалів. Дріт використовує слова.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Норма:
    гілка: str | None
    опис: str
    вимоги: tuple = ()


@dataclass(frozen=True)
class Щабель:
    код: str
    смуга: tuple
    підписи: tuple
    норми: tuple


ДРАБИНА = (
    Щабель("home", (1, 2), ("Домашнє", "лише ваша норма"), (
        Норма(None, "only her own: nobody outside her household sees her, or the activity sets its own"),)),
    Щабель("everyday", (3, 4), ("Буденне", "норма вулиці"), (
        Норма(None, "the street's: out among strangers, nobody she is with sets a standard", ("casual",)),)),
    Щабель("neat", (5, 6), ("Охайне", "звична норма місця чи людей"), (
        Норма("business", "the usual one of her workplace or of the colleagues she joins as one of them",
              ("business_casual",)),
        Норма("social", "the usual one of the place or the people she joins for her own leisure as one of them, a birthday or "
              "another party of friends or family included",
              ("smart_casual", "dressy_casual")))),
    Щабель("smart", (7, 7), ("Ошатне", "господарі вшановують нагоду"), (
        Норма("business", "her workplace's, one step up because her look is judged there or she represents others"),
        Норма("social", "the hosts' when the event itself asks every guest to dress for it: a ceremony with its reception, a "
              "banquet, an invitation that says so",
              ("cocktail", "semi_formal", "festive")))),
    Щабель("formal", (8, 8), ("Строге", "строга норма господарів чи місця"), (
        Норма("business", "a strict dress code her workplace keeps", ("business_formal",)),
        Норма("social", "protocol that the hosts or the place keep", ("black_tie_optional",)))),
    Щабель("very_smart", (9, 9), ("Вечірнє вбрання", "письмова вимога"), (
        Норма("social", "only a written requirement for evening dress", ("black_tie", "creative_black_tie")),)),
    Щабель("ceremonial", (10, 10), ("Урочисте", "найстрогіша письмова вимога"), (
        Норма("social", "only the strictest written requirement", ("white_tie",)),)),
)
ЩАБЕЛЬ = {щ.код: щ for щ in ДРАБИНА}
ЩАБЛІ = tuple(ЩАБЕЛЬ)
НОМЕР = {код: і for і, код in enumerate(ЩАБЛІ)}
ПІДПИСИ_ЩАБЛІВ = {щ.код: щ.підписи for щ in ДРАБИНА}
_ПИСЬМОВІ = {к: (щ.код, н.гілка) for щ in ДРАБИНА for н in щ.норми for к in н.вимоги}
ГІЛКИ = tuple(dict.fromkeys(н.гілка for щ in ДРАБИНА for н in щ.норми if н.гілка))


def смуга_щабля(код):
    щ = ЩАБЕЛЬ.get(код) if isinstance(код, str) else None
    return щ.смуга if щ else None


def щабель_смуги(число):
    if isinstance(число, (int, float)) and not isinstance(число, bool):
        return next((щ.код for щ in ДРАБИНА if число <= щ.смуга[1]), ЩАБЛІ[-1])


def один_щабель(а, б=None):
    """Історична пара дня дає нижчий щабель. Для інтервалу речі читають обидва кінці."""
    б = а if б is None else б
    if щабель_смуги(а) and щабель_смуги(б):
        return щабель_смуги(min(а, б))


def щабель_дрес_коду(код):
    if isinstance(код, str):
        return _ПИСЬМОВІ.get(код)


def гілка_щабля(код, гілка):
    """Гілку встановлює свідчення про норму, тільки в межах цього щабля."""
    if код in ЩАБЕЛЬ and any(н.гілка == гілка for н in ЩАБЕЛЬ[код].норми):
        return гілка


def стеля_норми(номер):
    """Найвищий щабель, ошатність якого ще доречна там, де норма — щабель `номер` (індекс `ЩАБЛІ`).

    Буденному дню норми ніхто не ставить («nobody she is with sets a standard»), і корпус дозволяє там усе, крім
    домашнього й спортивного: «Casual — anything except levels 1–2 in public contexts» (тема 4, K-KOH-05). Наскільки
    ошатніше: «Prefer over- to under-dressed — by at most one step» (тема 12, K-MEN-11, спільне). Норму роботи, місця чи
    господарів читаємо точно, а дома й на тренуванні ошатніше нікого не вшановує.
    """
    return номер + 1 if номер == НОМЕР["everyday"] else номер


def стеля_дня(номер, вулиця):
    """Найвищий доречний щабель дня з нормою `номер`, коли частина його минає на вулиці (`під_день.надворі`): дорогою
    на тренування жінка серед чужих людей, тож буденне там доречне, хоч сама нагода норми не ставить (K-KOH-05)."""
    return max(стеля_норми(номер), НОМЕР["everyday"]) if вулиця else стеля_норми(номер)


def вечір(частина):
    return частина in ("evening", "night")


def смуга_норми(смуга, гілка, частина, подія, місце):
    """Після явних вимог лишається виведена норма. Вечір змінює лише світську.

    Умови K-KOH-06, виняток запрошення (власник 31.10, тема 5 §1.3).
    Без свідчення, яка норма діє, підстав для суворішої вимоги немає.
    """
    щабель = один_щабель(*смуга)
    if not щабель:
        return None
    if (гілка == "social" and вечір(частина)
            and подія != "wedding_guest" and місце != "wedding"):
        щабель = {"neat": "smart", "smart": "formal"}.get(щабель, щабель)
    return смуга_щабля(щабель)
