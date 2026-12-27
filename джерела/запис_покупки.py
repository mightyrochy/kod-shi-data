"""Речі, про які вона питає, на її фото й скринах: модель сама знаходить кожну й записує її тією самою таблицею, що
каталог і гардероб, — один запит на всі фото й один повторний про те, чого бракує.

Від `запит_запису` різниться тим, що переліку речей ще нема: номер речі, її назву й мірки зі скрина дає модель.
"""
import re
from dataclasses import dataclass, field, replace

from запит_запису import ЛЮДИНА, ЩЕ_РАЗ, Річ, бракує, доповнити, підписані, текст
from читання_запису import зі_збереженого, розділити
from ядро import питання_речі as таблиця
from ядро.стать import ЖІНКА

_НЕМА = "no items"
_ЗНАЙТИ = (
    "A {person} is thinking of buying the items in these photos. Find every item {they} asks about: several shots of the same "
    "item are one item; different items are separate, even when they are of the same kind or in the same photo. Do not "
    "record items that are merely next to it in the frame. Number the items from 1 and record each one by the form; "
    "right after the line `=` write\n"
    "name <a short name of the item, in Ukrainian: {they} will see it>\n"
    "measurement <label>: <value> — one line for each measurement of the garment that can be seen on a screenshot; the "
    "label word for word, in the shop's language; the value is `118 cm`, or, when the shop names sizes, "
    "`S - 118 cm; M - 120 cm`; leave out body measurements and unreadable ones; there are none — no such line.\n"
    "Words on a screenshot about composition, lining and season are the shop's words. When an item is not in all the "
    f"photos, the numbers in the line `photos show` are required. There is no item in the photos — write only «{_НЕМА}».")

_НАЗВА = re.compile(r"^name[ \t:]+(.*)$", re.M)
_МІРКА = re.compile(r"^measurement[ \t]+(.+?):[ \t]*(.+)$", re.M)


@dataclass(frozen=True)
class Знайдена:
    """`мірки` — позначка зі скрина → значення, дослівно; `запис` — збережений запис (`читання_запису`)."""
    назва: str
    запис: dict
    мірки: dict = field(default_factory=dict)

    def номери_фото(self, скільки_фото):
        """Фото речі, від 1; модель номерів не назвала — усі."""
        усі = range(1, скільки_фото + 1)
        return tuple(н for н in зі_збереженого(self.запис).номери_фото if н in усі) or tuple(усі)


def запит(кадри, питання, стать=ЖІНКА):
    """Блоки першого запиту після сталої частини; `кадри` — блоки зображень."""
    хто = ЛЮДИНА[стать]
    return [текст(f"{_ЗНАЙТИ.format(**хто)}\n{хто['their'].capitalize()} question: {питання}"), *підписані(кадри)]


def прийняти(відповідь, стать=ЖІНКА):
    """Відповідь моделі → {номер речі: `Знайдена`}; речей на фото нема — порожньо; відповідь не за формою — None."""
    знайдені = {номер: _знайдена(рядки, таблиця.для(стать).РЕДАКЦІЯ) for номер, рядки in розділити(відповідь).items() if рядки}
    if not знайдені and _НЕМА not in відповідь.casefold():
        return None
    return {номер: річ for номер, річ in знайдені.items() if _на_фото(річ)}


def _знайдена(рядки, редакція):
    назва, мірки = _НАЗВА.search(рядки), {}
    for позначка, значення in _МІРКА.findall(рядки):
        мірки.setdefault(позначка.strip(), set()).add(значення.strip())
    запис = _МІРКА.sub("", _НАЗВА.sub("", рядки)).strip()
    return Знайдена(назва[1].strip() if назва else "", {"редакція": редакція, "рядки": запис},
                    # Та сама позначка з двома значеннями — невідомо, котре про цю річ.
                    {позначка: з.pop() for позначка, з in мірки.items() if len(з) == 1})


def _на_фото(річ):
    на_фото = зі_збереженого(річ.запис)["photos show"].слова
    return not на_фото or "this item" in на_фото


def чого_бракує(знайдені, кадри):
    """{номер речі: чого бракує в її записі, словами для моделі} — лише речі, де є про що питати."""
    вади = {номер: бракує(Річ(номер, річ.назва, tuple(кадри)), річ.запис) for номер, річ in знайдені.items()}
    return {номер: чого for номер, чого in вади.items() if чого}


def повторний_запит(кадри, знайдені, чого, стать=ЖІНКА):
    речі = [текст(f"Item {номер}. {знайдені[номер].назва}\nYour record:\n{знайдені[номер].запис['рядки']}\nMissing: {вади}")
            for номер, вади in чого.items()]
    return [текст(f"Photos of the items the {ЛЮДИНА[стать]['person']} is thinking of buying:"), *підписані(кадри), *речі, текст(ЩЕ_РАЗ)]


def доповнені(знайдені, відповідь):
    записи = доповнити({номер: річ.запис for номер, річ in знайдені.items()}, відповідь)
    return {номер: replace(річ, запис=записи[номер]) for номер, річ in знайдені.items()}
