"""Річ за новою таблицею в рядку кандидата: стилістка читає запис моделі дослівно, а поруч — точні слова крамниці.

Відповідей запису код не переказує й не перекладає: опис, тепло, рівень і стиль у рядку ті самі, що їх читають правила;
рядок пулу пише їх коротше, але до знака відновно (`стислий_запис`).
Звичного запис не каже (`питання_речі.json`, «форма»), тож його один раз на запит називає `легенда`.
"""
from functools import cache

from стислий_запис import стиснути

from . import питання_речі as таблиця
from .запис import лицьові_тканини

_ПІДКЛАДКА = {"full": "fully lined", "partial": "partly lined", "none": "unlined"}
_ВОДА = {"waterproof": "waterproof", "water_repellent": "water_repellent", "not_protected": "not protected from water"}
_ШКАЛИ = ("dressiness", "warms")


def опис(запис):
    """Рядки моделі й під ними — її відповідь на повторне питання; без запису — порожньо."""
    return "" if запис is None else "\n".join(filter(None, (запис.рядки, запис.доповнення)))


def опис_у_пулі(запис, вид):
    """`опис` для рядка пулу речі виду `вид` — стисло (`стислий_запис`); читання — `легенда`."""
    return стиснути(опис(запис), вид)


@cache
def легенда():
    """Як читати запис: порядок шкал і відповіді, які модель пропускає, бо вони звичні."""
    шкали = "; ".join(f"{ш}: {' < '.join(с for с in п['слова'] if с not in п.get('поза_порядком', ()))}"
                      for ш in _ШКАЛИ for п in (таблиця.ПИТАННЯ[ш],))
    # Питання з частинами модель пише назвою питання й частини, тож тут вони названі так само.
    відповіді = [(п if о is ч else f"{п} {ч['частина']}", ч) for п, о in таблиця.ПИТАННЯ.items()
                 for ч in о.get("частини", (о,))]
    звичне = "; ".join(f"{назва} — {ч['звичне']}" for назва, ч in відповіді
                       if "звичне" in ч and "звичне_до_редакції" not in ч)
    return ("what is seen in the item's photos, written shortly: its lines are separated by ¦. Lines d are its "
            "details as what@where,noticeability:name — @ means at, noticeability 1 is main, 2 at once, 3 up close. "
            "Lines c are its colours (where, how much, plain name, family, lightness, purity, undertone: exact name); "
            "= as the family means the same word as the plain name. The other lines are answers as question answer, "
            "separated by |. The item's place is column kind, so it is not repeated: a line starting with | had it "
            "first (outerwear is an outer layer). A record with real line breaks instead of ¦ is written in full. "
            "a / b lies between a and b, ? is not known. Scales — "
            f"{шкали}. Left out because it is usual — {звичне}. For fibre content use shop. warms, rain and snow and "
            "wind are estimates from the photos, not the shop's words: to her, call them your estimate («за моєю "
            "оцінкою»)")


def _число(значення):
    return f"{round(значення, 2):g}" if isinstance(значення, (int, float)) else str(значення)


def _волокна(склад):
    """Волокна за частинами речі: верх без підпису, решта — з назвою частини; друга тканина верху — окремо."""
    пункти = [{"part": в.частина, "fiber": в.волокно, "share": в.частка} for в in склад]
    інші = {id(п) for тканина in лицьові_тканини(пункти)[1:] for п in тканина}
    частини = {}
    for п in пункти:
        частка = "" if п["share"] is None else f"{_число(п['share'])}% "
        частини.setdefault("other fabric" if id(п) in інші else п["part"], []).append(частка + п["fiber"])
    верх = частини.pop("shell", None)
    return ([", ".join(верх)] if верх else []) + [f"{частина}: {', '.join(вв)}" for частина, вв in частини.items()]


def _підбор(крамниця):
    if крамниця.підбор_см is not None:
        return "no heel" if крамниця.підбор_см == 0 else f"heel {_число(крамниця.підбор_см)} cm"
    return None if крамниця.підбор_до_см is None else f"heel up to {_число(крамниця.підбор_до_см)} cm"


def слова_крамниці(крамниця):
    """Склад, погода, підбор і щільність зі слів крамниці; чого вона не каже, того тут нема. Мірки додає запит."""
    к = крамниця
    наповнювач = None if к.наповнювач is None else (
        "no insulation" if к.наповнювач == "none" else f"filling {к.наповнювач}")
    return [с for с in (*_волокна(к.склад), _ПІДКЛАДКА.get(к.підкладка), *(f"{м} sole" for м in к.підошва),
                        "season " + ", ".join(к.сезон) if к.сезон else None, наповнювач, _ВОДА.get(к.водостійкість),
                        _підбор(к), None if к.ден is None else f"{_число(к.ден)} den") if с]
