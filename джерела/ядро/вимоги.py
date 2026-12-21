"""Вимоги до складу (#5652, #6007, план §3 пп. 2–6).

Поки каталог ще цілий, день уже знає точні адреси. Для кожної речі визначаємо, які
прохання вона виконує. Після жеребу в кожної вимоги лишається множина всіх доступних
адрес або порожня множина. Зріз, розбір, суд і кожна примірка читають те саме рішення.
"""
from collections import defaultdict
from dataclasses import dataclass
from functools import cached_property
from hashlib import blake2s
import json

from . import частина_прохання
from .місце_речі import ДОБІР, СЛОТИ
from .поняття import НЕВІДОМО, Факт
from .придатність import збігається_прохання, зіставити_названу


def умови_дня(ситуація, профіль):
    """Версія зростає в межах однієї розмови. В іншої жінки чи іншої проби може бути та сама версія."""
    дані = (ситуація.в_json(), ситуація.план_палітри, ситуація.риси_портрета, профіль or {})
    return blake2s(json.dumps(дані, sort_keys=True, default=str).encode()).hexdigest()


def _уривки(факт, кількість):
    """Уривки, паралельні елементам факту; підтримує одиночний уривок старого запису."""
    у = факт.уривок
    if isinstance(у, (tuple, list)) and len(у) == кількість:
        return tuple(у)
    return (у,) if isinstance(у, str) and кількість == 1 else (None,) * кількість


def бажання(ситуація, каталог=(), бажані=()):
    """Зберігає частковий запис бажання і точну назву, навіть коли названу річ не вдалося встановити."""
    бажання = ситуація.сказала["бажання"]
    вихід = []
    if isinstance(бажання, Факт) and isinstance(бажання.значення, tuple):
        уривки = _уривки(бажання, len(бажання.значення))
        вихід.extend({"source": "wishes", "her_wish": запис, "уривок": у}
                     for запис, у in zip(бажання.значення, уривки, strict=True) if isinstance(запис, dict))
    названі = ситуація.сказала["названі_речі"]
    if названі == НЕВІДОМО:
        return tuple(вихід)
    for названа in названі:
        if not названа.впізнана:
            continue
        прохання = {"source": "named_items",
                    "her_wish": названа.запис if названа.запис != НЕВІДОМО else {}}
        if названа.її_річ is True:
            вихід.append(dict(прохання, own=True))
            continue
        if названа.окремо_словами:
            прохання["standalone"] = названа.окремо_словами
        if "standalone" in прохання or названа.колір != НЕВІДОМО:
            поля = {к: frozenset(в) for к, в in прохання["her_wish"].items()}
            вихід = [п for п in вихід if not (п["source"] == "wishes" and п["уривок"] == названа.уривок
                                              and {к: frozenset(в) for к, в in п["her_wish"].items()} == поля)]
        if названа.крамниця != НЕВІДОМО:
            прохання["shop"] = названа.крамниця
        if названа.назва != НЕВІДОМО:
            прохання["name"] = названа.назва
            if названа.колір != НЕВІДОМО:
                прохання["color"] = названа.колір
            ід = next((п["item_id"] for п in бажані if "item_id" in п and
                       all(п.get(к) == в for к, в in прохання.items())), None)
            if ід is not None:
                прохання["item_id"] = ід
            elif каталог:
                річ = зіставити_названу(прохання, каталог)
                if річ is not None:
                    прохання.update(item_id=річ.ід, slot=річ.слот)
        if названа.колір != НЕВІДОМО and "color" not in прохання:
            прохання["колір_не_передано"] = True
        вихід.append(dict(прохання, уривок=названа.уривок))
    return tuple(вихід)


def види(запис):
    коди = запис.get("kind", ())
    return (коди,) if isinstance(коди, str) else tuple(коди)


def місця(запис):
    from .запис import місця_виду
    return frozenset(м for код in види(запис) for м in місця_виду(код))


def _місце(прохання):
    if "slot" in прохання:
        return прохання["slot"]
    де = місця(прохання["her_wish"])
    return next(iter(де)) if len(де) == 1 else None


def _підходить(річ, прохання):
    запис = прохання["her_wish"]
    if (прохання["source"] == "wishes" and запис.keys() == {"metal_tone"}
            and річ.слот not in ДОБІР["прикраси"]):
        return False
    return збігається_прохання(річ, прохання)


def _за(прохання):
    return {"code": "her_wish", "source": "код",
            "from": (прохання["source"], *sorted(прохання["her_wish"]))}


def _неможливий_збіг(річ, запис, крамниця, місця):
    """Певний конфлікт з одним полем часткового запису, або з відомими слотом чи крамницею."""
    from .договір_розмови import ЧАСТИНИ_ЗАПИСУ
    from .правила_речі import основа
    from .величини.метали import тони_металу

    if крамниця != НЕВІДОМО and річ.крамниця not in (НЕВІДОМО, крамниця):
        return True
    if річ.слот == "комплект" and "комплект" not in місця:
        return False
    if місця and річ.слот not in (НЕВІДОМО, "інше") and річ.слот not in місця:
        return True
    for поле, коди in запис.items():
        # Частина складеного поля може бути неповною. Шкіра в старому записі може
        # вказувати на замшу й нубук лише разом з поверхнею.
        if ЧАСТИНИ_ЗАПИСУ.get(поле) is not None:
            continue
        варіанти = тони_металу(річ) if поле == "metal_tone" else основа.кандидати(річ, поле)
        if поле == "material" and set(коди) & set(основа.ШКІРА_З_ВОРСОМ) and any(в in основа.ШКІРА for в in варіанти):
            continue
        if варіанти and all(в not in коди and not основа.каже_й(річ, поле, в).intersection(коди) for в in варіанти):
            return True
    return False


class Звірка:
    """Одна пара «річ, прохання» для винятків осей, переваги при доборі й перевірки складу."""

    def __init__(self, бажання, виконання):
        self.бажання = бажання
        self.за_ід = dict(виконання.збіги) if виконання is not None else {}
        self.конфлікти = виконання.конфлікти if виконання is not None else {}

    def збіги(self, річ):
        if not self.бажання:
            return ()
        if річ.ід not in self.за_ід:
            self.за_ід[річ.ід] = tuple(і for і, п in enumerate(self.бажання) if _підходить(річ, п))
        return self.за_ід[річ.ід]

    def вибір_цілого(self, річ):
        """Збіг у частині виконує прохання, але не звільняє весь комплект від осей."""
        return tuple(і for і in self.збіги(річ)
                     if not частина_прохання.застосовується(річ, self.бажання[і]))

    def спростовано(self, річ, і, тон_окремо):
        """Брак підтвердження ще не є доказом невиконання. Відомий конфлікт
        потрібен тільки для заяви, його повторно використовують усі примірки."""
        ключ = (річ.ід, і, тон_окремо)
        if ключ not in self.конфлікти:
            п = self.бажання[і]
            запис = п["her_wish"]
            if тон_окремо:
                запис = {к: в for к, в in запис.items() if к != "metal_tone"}
            if річ.слот == "комплект" and п.get("standalone"):
                self.конфлікти[ключ] = True
                return True
            if частина_прохання.застосовується(річ, п):
                self.конфлікти[ключ] = частина_прохання.звірити(річ, {**п, "her_wish": запис}).суперечить
                return self.конфлікти[ключ]
            self.конфлікти[ключ] = _неможливий_збіг(річ, запис, п.get("shop", НЕВІДОМО), місця(запис))
        return self.конфлікти[ключ]


def бажана(річ, день):
    """Підстава для однієї речі поза добором повного каталогу."""
    return next((_за(день.бажання[і]) for і in день.звірка.збіги(річ)), None)


def _потреби_дня(день, закриті):
    """Повнота за договором Ч5. Відсутність виду в каталозі не скасовує потреби.
    K-WEA-01, Рішення-26 та п.16 паспорта: поза літніми смугами надворі потрібен верхній одяг.
    Числа шарів і потребу в легкому знімному шарі визначає стилістка.
    """
    from .величини.схема import одяг_заняття

    if "взуття" not in закриті and not одяг_заняття(день.ситуація):
        yield "shoes"
    if "верхній_шар" not in закриті and верхній_потрібен(день):
        yield "outerwear"


def верхній_потрібен(день):
    """K-WEA-01, Рішення-26, п.16 паспорта: поза літніми смугами надворі образ має верхній шар. День має одну погоду —
    названу нею чи звичайну для місяця (`Ситуація.смуга_погоди_дня`, п.11 паспорта `Е2-смуга-погоди`); погоди нема,
    коли дороги надворі нема."""
    from сценарій import ЛІТНІ_СМУГИ, СМУГИ_ПОГОДИ

    return день.погода in СМУГИ_ПОГОДИ and день.погода not in ЛІТНІ_СМУГИ


class Прохання:
    """Розв'язуємо прохання за днем до жеребу, фіксуємо доступні адреси після нього."""

    def __init__(self, день, закриті):
        self.види = tuple(_потреби_дня(день, закриті))
        self.усі = день.бажання
        self.точні = frozenset(п["item_id"] for п in self.усі if "item_id" in п)
        self.комплект = any("set" in види(п["her_wish"]) or п.get("slot") == "комплект"
                            for п in self.усі if not п.get("own"))
        self.за_місцем = defaultdict(list)
        self.вимоги = []
        self.звірка = день.звірка
        for i, п in enumerate(self.усі):
            if п.get("own"):
                continue
            місце = _місце(п)
            вид = СЛОТИ.get(місце)
            if вид is not None and місце not in закриті:
                self.за_місцем[місце].append(i)
            elif "name" not in п:
                continue
            поля = {к: з for к, з in п.items() if к not in ("source", "slot", "уривок")}
            поля["kind"] = вид
            група = next((ряд for в, ряд in self.вимоги if в == поля), None)
            if група is None:
                група = []
                self.вимоги.append((поля, група))
            група.append(i)

    def звірити(self, річ):
        """Один збіг дає підставу для жеребу й адреси для всіх її окремих прохань."""
        окремі = self.за_місцем.get(річ.слот)
        return next((_за(self.усі[і]) for і in self.звірка.збіги(річ) if not окремі or і in окремі), None)

    def завершити(self, записи, допустимі, її):
        """Рішення про день вже надійшло з осями, а відповідники — з добору."""

        збіги = {р.ід: self.звірка.збіги(р) for р in (*записи.values(), *її)} if self.усі else {}
        # Її точний вибір серед допущених до пулу речей та доказ, що річ сама тримає
        # умови дня, — різні свідчення. За другим звіряємо нестачу й загальні прохання.
        наявні = {р.ід for р in записи.values()}
        придатні = defaultdict(list)
        for річ in записи.values():
            if річ.ід in допустимі:
                придатні[допустимі[річ.ід]].append(річ.ід)
        умови = [({"kind": вид}, tuple(придатні[вид])) for вид in self.види]
        for в, група in self.вимоги:
            if any(self.усі[i]["source"] == "named_items" for i in група):
                в = dict(в, source="named_items")
            точна = в.get("item_id")
            адреси = (точна,) if точна in наявні else придатні[в["kind"]]
            if "name" not in в and в["kind"] != "set" and "kind" in в["her_wish"]:
                адреси = (*адреси, *придатні["set"])
            іди = tuple(ід for ід in адреси if any(i in збіги[ід] for i in група))
            умови.append((в, іди))
        return tuple(умови), збіги


@dataclass(frozen=True)
class Виконання:
    """Рішення про наявність і групи допустимих адрес. Воно спільне для всіх складів руки."""
    умови: tuple
    бажання: tuple
    збіги: dict
    осі: dict
    день: str | None
    допустимі: dict

    @cached_property
    def конфлікти(self):
        return {}

    @cached_property
    def потрібні(self):
        return tuple(п for п, іди in self.умови if not іди)

    @cached_property
    def бажані(self):
        return tuple(п for п, іди in self.умови if іди and "her_wish" in п)

    @cached_property
    def групи(self):
        """Кожне точне прохання має окрему адресу. Для загального вибору виду лишаємо всі варіанти."""
        групи, загальні, день = {}, defaultdict(set), {}
        for п, іди in self.умови:
            if not іди:
                continue
            вид = п["kind"]
            ряд = групи.setdefault(вид, [])
            if "name" in п:
                ряд.append(frozenset(іди))
            elif "her_wish" in п:
                загальні[вид].update(іди)
            else:
                день[вид] = frozenset(іди)
        for вид, ряд in групи.items():
            if загальні[вид]:
                ряд.append(frozenset(загальні[вид]))
            if not ряд:
                ряд.append(день[вид])
        return {вид: tuple(ряд) for вид, ряд in групи.items()}

    @cached_property
    def обовʼязкові(self):
        return tuple(self.групи)

    @cached_property
    def бракує_тепла_верхнього(self):
        """Оболонка є, але сама не засвідчує тепла. Читаємо вже прийняте рішення добору."""
        return (any(п["kind"] == "outerwear" and "her_wish" not in п for п in self.потрібні)
                and any("K-OUT-20" in осі for осі in self.осі.values()))

    def нестача_на_картці(self, речі):
        """Враховує також доповнення, знайдені в каталозі вже під час ремонту.
        Словесна порада не є товаром. Для точної назви потрібна саме її адреса.
        """
        іди = {р["ід"] for р in речі if not р.get("без_каталогу") and р["ід"] in self.допустимі}
        види = {self.допустимі[ід] for ід in іди}
        for п in self.потрібні:
            if "name" in п:
                if п.get("item_id") not in іди:
                    yield {"код": "named_request_unfulfilled", "назва": п["name"]}
            elif "her_wish" not in п and п["kind"] not in види:
                брак = {"код": "day_kind_unavailable", "вид": п["kind"]}
                if п["kind"] == "outerwear" and self.бракує_тепла_верхнього:
                    брак["поле"] = "тепло"
                yield брак

    def пропуски(self, речі):
        """Вид, якого бракує, і причина для розбору. Кожна примірка звіряє лише адреси."""
        склад = {р.ід for р in речі}
        for вид, групи in self.групи.items():
            if any(г.isdisjoint(склад) for г in групи):
                if not any(СЛОТИ.get(р.слот) == вид for р in речі):
                    yield вид, "missing"
                elif any(п["kind"] == вид for п in self.бажані):
                    yield вид, "wish"
                else:
                    yield вид, "weather"

    def підходить(self, речі):
        return next(self.пропуски(речі), None) is None
