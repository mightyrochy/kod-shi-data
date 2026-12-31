"""Чоловічі версії правил у коді ядра (#6704, #7493): хто несе правило, відмінне для чоловіка, і що він чує. Без моделі."""
import json
from pathlib import Path
from unittest import TestCase

import ядро
from ядро import величини, питання_речі, правила_речі, під_день, ситуація, слова_правил
from ядро.поняття import Етап, Ситуація, Факт
from ядро.правила_речі.основа import МОВЧИТЬ, НЕ, ТАК
from ядро.річ_таблиці import Крамниця
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести.записи_проб import день_прохання, річ_запису

_ТАБЛИЦЯ = json.loads((Path(ядро.__file__).parent / "дані" / "перемикач_статі.json").read_text(encoding="utf-8"))["правила"]
# Носії правил класу «інакше» чи «лише жінці» без позначки: чому однаковий носій правдивий для обох.
СПІЛЬНІ_НОСІЇ = {
    "K-WEA-04-M": "Щільне в спеку, низька тепла пара й сітка в мороз, річ на теплішу пору: погода й крамниця для обох ті самі.",
    "K-KOH-07": "Рівень ошатності речі й нагоди порівнює одна драбина; хто носить, вона не питає.",
    "K-OUT-30": "Чи товстий светр лізе під верхній шар, судить запис обох речей, і піджак тут уже пораховано.",
    "outer_will_not_fit_over_bulky": "Місце під товстим светром міряють щаблі посадки запису, а не жіночий обхват грудей.",
    "outfit_saturated_hues_over_two": "Три яскраві барви — забагато для обох; чоловіча межа «одна» має свою заяву.",
    "outfit_saturated_hues_with_hair": "Яскраве волосся лічиться одним елементом для обох; без нього чоловіча межа має свою заяву.",
    "outfit_dress_alone": "Річ, що сама тримає образ, у чоловіка — комбінезон, який він назвав сам.",
    "outfit_boot_shaft_at_widest_calf": "Край халяви на литці видно лише з високими чобітьми, які він обрав сам.",
    "outer_edges_nearly_coincide": "Подол і випущений верх під курткою судять однаково; край піджака каже чоловіча заява.",
    "large_item_repeats_makeup_colour": "Без макіяжу правило мовчить, а хто фарбується, тому факт той самий.",
    "outfit_gap_between_hem_and_shoes": "Відстань від краю низу до взуття — факт без оцінки.",
    "outfit_leg_line_high_vamp": "Де взуття ріже ногу, — факт про відкриту ногу, зокрема з шортами.",
    "outfit_leg_line_low_vamp": "Низький виріз є лише в туфель, які він обрав сам.",
    "outfit_leg_line_shoe_edge": "Де взуття ріже ногу, — факт про відкриту ногу, зокрема з шортами.",
    "print_no_lead": "Котрий рисунок головний, видно з рисунків, а не з людини.",
    "print_colour_echo": "Спільний колір двох рисунків видно з рисунків, а не з людини.",
    "print_different_scale": "Різний масштаб двох рисунків видно з рисунків, а не з людини.",
    "print_same_size": "Однаковий масштаб двох рисунків видно з рисунків, а не з людини.",
    "print_several_leads": "Котрий рисунок головний, видно з рисунків, а не з людини.",
    "print_mix_no_shared_colour": "Спільний колір двох рисунків видно з рисунків, а не з людини.",
    "item_colour_toward_eye_class": "Код каже це як підказку без ремонту — саме так, як правило слабшає для чоловіка.",
    "item_colour_away_from_eye_class": "Код каже це як підказку без ремонту — саме так, як правило слабшає для чоловіка.",
    "item_longer_than_her_body": "Річ, довша за тіло, порівняно з його власним зростом.",
    "outfit_vertical_creases": "Стрілка штанів дає лінію обом.",
    "outfit_open_layer_vertical_edges": "Розстебнутий шар дає лінію обом.",
    "outfit_visible_colour_column": "Один тон верху й низу дає лінію обом.",
    "outfit_leg_line_tonal_shoes": "Взуття в тон штанів продовжує ногу обом.",
}

# Слова правил, чия позначка не збігається з класом таблиці: чому так правильно.
ІНШЕ_СЛОВО = {
    "K-BOD-02": "Слово постатей не називає: каже зони, які людина назвала сама, тож воно те саме для обох.",
    "K-MUA-01": "Говорить лише про макіяж, названий самою людиною.",
    "K-COL-02": "Говорить лише про яскраво фарбоване волосся самої людини.",
    "R-MUA-04": "Говорить лише про макіяж, названий самою людиною.",
    "K-CRA-03": "Чоловікові корпус дозволяє два такі жести, а не один (K-CRA-05, K-MEN-14).",
    "K-OUT-42": "Піджак і пальто чоловік бере за плечима: їх кравець не переробляє (K-MEN-27).",
    "K-PAL-08": "На прощанні чоловікові біля обличчя вже біла сорочка з краваткою, тож відкритого коміра не радять.",
    "K-SHO-13": "Те саме, лише взуття чоловік міряє в шкарпетках, а не в колготках.",
    "K-MEN-11": "Рівень нагоди жінці вже підносить сама драбина; чоловікові слово каже, чим його піднести.",
    "K-SHO-05": "Позначка про найширше місце литки; халяву під штанами не видно, а довжину штанів каже «т10 §II.2».",
    "K-SHO-08-TONE": "Говорить лише там, де край низу відкриває ногу; під довгими штанами мовчить в обох.",
    "K-GLV-02": "Чоловікові — лише про довгі рукавички, які він назвав чи має сам.",
    "K-HOS-01": "Чоловікові — лише про колготки, які він назвав чи має сам.",
    "K-HOS-02-FIX": "Чоловікові — лише про колготки, які він назвав чи має сам.",
    "K-KOH-10": "Чоловікові — лише зі спідницею, сукнею, відкритими плечима чи спиною: їх він обирає сам.",
    "K-SHO-16": "Чоловікові — лише про помітний підбор, який він обирає сам.",
    "K-SIL-10": "Чоловікові — лише про спідницю чи сукню, яку він назвав сам.",
    "R-CHEV-18": "Чоловікові — лише коли він сам назвав макіяж.",
    "т6 §3.1a": "Заправлений перед показує талію; коли заправляти сорочку чоловікові, каже K-MEN-29.",
}
# Чоловічі правила без власного носія: код, що каже їхнє замість них. Чи каже все — `аудит/звіти/суд-з-корпусу/чоловік.md`.
НЕСЕ_ІНШИЙ = {
    "K-MEN-07": "K-FIT-06", "K-MEN-15": "K-CON-01", "K-MEN-21": "K-BOD-02",
    "K-MEN-25": "K-MEN-01", "K-MEN-27": "K-MEN-01", "K-MEN-31": "K-LEN-01", "K-MEN-32": "K-MEN-34",
    "K-MEN-33": "K-MEN-34", "K-MEN-35": "K-MEN-22", "K-MEN-40": "K-CRA-01", "K-MEN-41": "K-MEN-46",
    "K-MEN-57": "K-OCC-01", "K-MEN-64": "K-ACC-01", "K-MEN-65": "K-COL-10", "K-MEN-66": "K-MEN-09",
    "K-MEN-69": "K-REG-01", "K-MEN-70": "K-MEN-28", "K-MEN-73": "K-REG-10",
    "K-MEN-74": "K-REG-11", "K-MEN-75": "K-REG-12", "K-MEN-76": "K-REG-13", "K-MEN-77": "K-REG-14",
    "K-MEN-78": "K-REG-15", "K-MEN-79": "K-REG-16", "K-MEN-80": "K-REG-17", "K-MEN-81": "K-REG-18",
    "K-MEN-82": "K-REG-19", "K-MEN-83": "K-REG-20", "K-MEN-84": "K-REG-21",
}
# Чоловічі правила, яких не несе ніщо.
НЕ_НЕСЕ = {}


def _носії():
    """(код правила, код заяви чи осі, позначка) кожного носія ядра."""
    for частина in правила_речі.ЧАСТИНИ.values():
        for код, правило in частина.ПРАВИЛА:
            yield код, код, getattr(частина, "КОМУ", {}).get(правило)
    for заява, код in величини.ПРАВИЛА.items():
        yield код, заява, величини.КОМУ.get(заява)


def _рядок(код):
    """Рядок таблиці: м'яка вісь правила («K-FIT-03-M») живе під його кодом."""
    return _ТАБЛИЦЯ.get(код) or _ТАБЛИЦЯ.get(код.removesuffix("-M"))


def _рядок_слова(код):
    """(код, рядок таблиці) слова: «K-MEN-02.casual» і «K-OCC-01-CARD» живуть під кодом свого правила."""
    основа = next((к for к in sorted(_ТАБЛИЦЯ, key=len, reverse=True) if код == к or код.startswith((к + ".", к + "-"))), код)
    return основа, _ТАБЛИЦЯ.get(основа, {})


def _слова():
    """{код: {позначки}} слів і позначок пулу."""
    кому = {}
    for слово in (*слова_правил.СЛОВА, *слова_правил.ПОЗНАЧКИ):
        кому.setdefault(слово.код, set()).add(слово.кому)
    return кому


def _день(хто=ЧОЛОВІК, **сказала):
    поля = {п: в if п == "етапи" else Факт(в, "форма") for п, в in сказала.items()}
    return під_день.день(Ситуація(1, поля) if поля else ситуація.порожня("2026-12-27"), профіль={"sex": хто})


def _стиль(день, *стилі):
    return день_прохання(день, style=стилі)


_ОСІ = dict(правила_речі.ПРАВИЛА)


def _його(рядки, ід="р"):
    """Річ із запису його таблиці питань."""
    return річ_запису(рядки, ід, редакція=питання_речі.ЧОЛОВІЧА.РЕДАКЦІЯ)


def _вісь(код, рядки, день, читати=річ_запису):
    вирок = _ОСІ[код](читати(рядки), день)
    return None if вирок is None or вирок[0] != НЕ else вирок[1]


def _склад(*рядки):
    return tuple(річ_запису(р, f"р{н}") for н, р in enumerate(рядки))


def _коди(день, *рядки, **вдягнено):
    """Коди причин складу; `вдягнено` — {"р0": рядок носіння}."""
    return set(величини._причини(_склад(*рядки), день, 0, вдягнено).рядки)


class Носії(TestCase):
    def test_відмінне_правило_каже_кому_або_чому_однаково(self):
        без_позначки = {заява for код, заява, кому in _носії() if кому is None
                        and (_рядок(код) or {}).get("клас") in ("лише жінці", "інакше")}
        self.assertEqual(без_позначки, set(СПІЛЬНІ_НОСІЇ))
        for заява, чому in СПІЛЬНІ_НОСІЇ.items():
            self.assertTrue(чому.endswith("."), заява)

    def test_чоловіче_правило_лише_чоловікові(self):
        чоловічі = [(заява, кому) for код, заява, кому in _носії() if (_рядок(код) or {}).get("клас") == "лише чоловікові"]
        self.assertTrue(чоловічі)
        self.assertEqual({кому for _, кому in чоловічі}, {ЧОЛОВІК})

    def test_спільного_правила_не_відбирають(self):
        """Жіночу позначку має лише правило, яке таблиця відрізняє."""
        for код, заява, кому in _носії():
            if кому == ЖІНКА:
                with self.subTest(заява=заява):
                    self.assertIn(_рядок(код)["клас"], ("лише жінці", "інакше"))

    def test_чоловіча_величина_жінці_мовчить(self):
        склад = ("place top | kind shirt | sleeve above elbow", "place accessory | kind necktie",
                 "place bottom | kind jeans", "place shoes | kind flat sandals", "place accessory | kind socks")
        self.assertTrue(_коди(_день(), *склад) & {к for к, кому in величини.КОМУ.items() if кому == ЧОЛОВІК})
        self.assertFalse({к for к in _коди(_день(ЖІНКА), *склад) if величини.КОМУ.get(к) == ЧОЛОВІК})


class НосіїСлів(TestCase):
    def test_позначка_слова_за_класом_таблиці(self):
        слова, рядки = _слова(), {}
        for код, кому in слова.items():
            рядки.setdefault(_рядок_слова(код)[0], set()).update(кому)
        вірно = {"спільне": lambda кому, _рядок: кому == {None},
                 "лише жінці": lambda кому, _рядок: кому == {ЖІНКА},
                 "лише чоловікові": lambda кому, _рядок: кому == {ЧОЛОВІК},
                 "інакше": lambda кому, рядок: None not in кому and ЧОЛОВІК in рядок,
                 None: lambda кому, _рядок: кому in ({None}, {ЖІНКА, ЧОЛОВІК})}
        інші = {код for код, кому in слова.items()
                if not вірно[_рядок_слова(код)[1].get("клас")](кому, рядки[_рядок_слова(код)[0]])}
        self.assertEqual(інші, set(ІНШЕ_СЛОВО))
        for код, чому in ІНШЕ_СЛОВО.items():
            self.assertTrue(чому.endswith("."), код)

    def test_жіноче_слово_мовчить_про_звичайний_чоловічий_одяг(self):
        """Правило «лише жінці» оживає для чоловіка тільки з його річчю чи словом (K-MEN-72)."""
        склад = tuple(map(_його, (
            "place top | kind shirt | sleeve wrist | collar type shirt", "place bottom | kind trousers | hem foot",
            "place bottom | kind shorts | hem above knee", "place outer layer | kind tailored jacket | hem widest hips",
            "place outer layer | kind overcoat | hem knee", "place shoes | kind oxfords | toes closed",
            "place gloves | kind gloves | accessory length wrist"), "абвгґде"))
        for подія in ("everyday", "work", "date", "wedding_guest", "formal_event", "celebration", "mourning"):
            for погода in ("hot", "mild", "cold"):
                день = _день(подія=подія, смуга_погоди=погода)
                чує = {с["id"] for вид in (слова_правил.СКЛАДАННЯ, слова_правил.РЕМОНТ, слова_правил.ВИБІР, слова_правил.ОПИС)
                       for с in слова_правил.для(вид, день, склад)}
                with self.subTest(подія=подія, погода=погода):
                    self.assertTrue(чує)
                    self.assertFalse({код for код in чує if _рядок_слова(код)[1].get("клас") == "лише жінці"})

    def test_кожне_чоловіче_правило_має_носія_або_причину(self):
        чоловічі = {код for код in _ТАБЛИЦЯ if код.startswith("K-MEN-")}
        self.assertEqual(len(чоловічі), 84)
        його = {код for код, кому in _слова().items() if кому & {None, ЧОЛОВІК}}
        його |= {код for код, _, кому in _носії() if кому != ЖІНКА}
        без_власного = чоловічі - {_рядок_слова(код)[0] for код in його}
        self.assertEqual(без_власного, set(НЕСЕ_ІНШИЙ) | set(НЕ_НЕСЕ))
        self.assertFalse(set(НЕСЕ_ІНШИЙ) & set(НЕ_НЕСЕ))
        self.assertLessEqual(set(НЕСЕ_ІНШИЙ.values()), його)
        for код, чому in НЕ_НЕСЕ.items():
            self.assertTrue(чому.endswith("."), код)


_ТЕМНИЙ_КОСТЮМ = ("place set | kind suit | material wool suiting; where outside\n"
                  "c base, main, blue, blue, very dark, muted: темно-синій")
_ФУТБОЛКА, _ДЖИНСИ, _КЕДИ = "place top | kind t-shirt", "place bottom | kind jeans", "place shoes | kind sneakers"
_СОРОЧКА_Ч, _ПОЛО = "place top | kind shirt | sleeve wrist | collar type shirt", "place top | kind polo"


class СловаЗаЗвіркою(TestCase):
    """Де чоловіче слово говорить і де мовчить — за корпусом і звіркою (`аудит/звіти/суд-з-корпусу/чоловік.md`)."""

    def _слово(self, код, день, *рядки, вид=слова_правил.СКЛАДАННЯ):
        """Текст слова чи None."""
        речі = tuple(_його(р, f"р{н}") for н, р in enumerate(рядки))
        return next((с["rule"] for с in слова_правил.для(вид, день, речі) if с["id"] == код), None)

    def _етап(self, місце, **ще):
        return (Етап("е", місце=місце, **ще),)

    def test_костюм_без_краватки(self):
        """K-MEN-17: де краватка належить дню, слово просить її, а не поло."""
        def слово(**сказала):
            return self._слово("K-MEN-17.absent", _день(**сказала), _ТЕМНИЙ_КОСТЮМ, вид=слова_правил.РЕМОНТ)
        for поля in ({"подія": "mourning"}, {"подія": "job_interview"}, {"подія": "wedding_guest"}, {"письмовий_код": "cocktail"},
                     {"письмовий_код": "business_formal"}, {"етапи": self._етап("office_corporate")}):
            with self.subTest(поля):
                self.assertIn("asks for a tie", слово(**поля))
                self.assertNotIn("polo", слово(**поля))
        self.assertIn("not black", слово(подія="wedding_guest"))
        for поля in ({"подія": "theatre"}, {"подія": "job_interview", "письмовий_код": "smart_casual"}):
            self.assertIn("polo", слово(**поля))
        self.assertIsNone(слово(письмовий_код="black_tie"))
        self.assertIsNone(self._слово("K-MEN-17.absent", _день(подія="theatre"), _ТЕМНИЙ_КОСТЮМ, "place neckwear | kind necktie",
                                      вид=слова_правил.РЕМОНТ))

    def test_слово_про_вузол_не_метеликові(self):
        for вид, є in (("necktie", True), ("bow tie", False)):
            self.assertEqual(self._слово("K-MEN-17", _день(письмовий_код="black_tie"), f"place neckwear | kind {вид}",
                                         вид=слова_правил.ОПИС) is not None, є, вид)

    def test_хустка_не_з_тканини_краватки(self):
        """K-MEN-18 і K-ACC-10."""
        хустка, краватка = "place pocket square | kind pocket square", "place neckwear | kind necktie"
        for вид in (слова_правил.СКЛАДАННЯ, слова_правил.РЕМОНТ, слова_правил.ОПИС):
            self.assertIn("exact colour", self._слово("K-MEN-18", _день(подія="wedding_guest"), хустка, краватка, вид=вид))
            self.assertIsNone(self._слово("K-MEN-18", _день(подія="wedding_guest"), хустка, вид=вид))

    def test_штанина_за_стилем(self):
        речі = "place bottom | kind jeans | hem floor | fit hips straight | toward hem even", _КЕДИ
        for стиль, є in ((None, True), ("rock", True), ("streetwear", False), ("dramatic", False)):
            день = _стиль(_день(), стиль) if стиль else _день()
            with self.subTest(стиль):
                self.assertEqual(self._слово("т10 §II.2", день, *речі) is not None, є)
                self.assertEqual(self._слово("K-MEN-05", день, *речі, вид=слова_правил.ОПИС) is not None, є)
        self.assertIn("heavy boots", self._слово("т10 §II.2", _день(), *речі))
        self.assertNotIn("heavy boots", self._слово("т10 §II.2", _стиль(_день(), "rock"), *речі))

    def test_спека_без_светра_й_шару(self):
        for поля, код in (({"подія": "work"}, "K-MEN-54"), ({"подія": "date"}, "K-MEN-58"), ({"подія": "theatre"}, "K-MEN-59")):
            слово = self._слово(код, _день(смуга_погоди="hot", **поля))
            for зайве in ("sweater", "jacket", "blazer", "overshirt"):
                self.assertNotIn(зайве, слово, код)
            self.assertNotEqual(слово, self._слово(код, _день(смуга_погоди="mild", **поля)))
        for подія in ("everyday", "date", "church"):
            self.assertIn("linen", self._слово("K-MEN-51", _день(смуга_погоди="hot", подія=подія)))
        self.assertIsNone(self._слово("K-MEN-51", _день(смуга_погоди="hot", подія="sport")))
        self.assertIsNone(self._слово("K-MEN-51", _день(смуга_погоди="warm", подія="date")))

    def test_літнє_весілля(self):
        for погода, частина, є in (("hot", "day", True), ("warm", "day", True), ("hot", "evening", False), ("cool", "day", False)):
            день = _день(подія="wedding_guest", смуга_погоди=погода, етапи=self._етап("wedding", частина_дня=частина))
            self.assertEqual("linen" in self._слово("K-KOH-08B", день), є, (погода, частина))

    def test_непомітний_не_той_хто_назвав_зону(self):
        self.assertIsNotNone(self._слово("K-MEN-67", _день(подія="everyday", мета="conceal")))
        із_зоною = _день(подія="everyday", мета="conceal", мета_зони=("belly",))
        self.assertIsNone(self._слово("K-MEN-67", із_зоною))
        self.assertIsNotNone(self._слово("K-MEN-68", із_зоною), "основа дня лишається")

    def test_окремий_чорний_піджак_не_костюм(self):
        for вид, є in (("suit jacket", True), ("tailored jacket", False)):
            річ, день = f"place outer layer | kind {вид}\nc base, main, black, black, very dark, greyish: чорний", _день(подія="work")
            self.assertEqual(self._слово("K-MEN-13", день, річ, вид=слова_правил.РЕМОНТ) is not None, є, вид)
            self.assertEqual(_вісь("K-MEN-13", річ, день, _його) is not None, є, вид)

    def test_піджак_не_на_пляж(self):
        for місце, є in (("beach", False), ("park", False), ("house_party", True), ("restaurant_upscale", True)):
            день = _день(подія="celebration", етапи=self._етап(місце))
            for код in ("K-MEN-11", "K-MEN-59"):
                self.assertEqual(self._слово(код, день) is not None, є, (місце, код))
        self.assertIsNotNone(self._слово("K-MEN-11", _день(етапи=self._етап("school_parents_meeting"))))
        self.assertIsNone(self._слово("K-MEN-11", _день(етапи=self._етап("cafe"))))

    def test_шорти_на_спорт(self):
        шорти = "place bottom | kind shorts"
        self.assertIsNone(self._слово("K-MEN-44", _день(подія="sport", смуга_погоди="cold"), шорти))
        self.assertIsNotNone(self._слово("K-MEN-44", _день(подія="walk", смуга_погоди="cold"), шорти))
        self.assertIsNotNone(self._слово("K-MEN-44", _день(подія="sport", етапи=self._етап("office")), шорти))

    def test_змінна_пара_в_мороз(self):
        пальто, чоботи, туфлі = "place outer layer | kind coat", "place shoes | kind chelsea boots", "place shoes | kind derbies"
        for подія, пара, є in (("walk", чоботи, False), ("walk", туфлі, True), ("work", чоботи, True)):
            слово = self._слово("K-MEN-52", _день(подія=подія, смуга_погоди="frost"), пальто, пара)
            self.assertEqual("dress shoes" in слово, є, (подія, пара))

    def test_виступ_і_співбесіда(self):
        for поля in ({"подія": "job_interview"}, {"етапи": self._етап("presentation")}):
            self.assertTrue(self._слово("K-MEN-55", _день(**поля)).startswith("Interview or talk:"))

    def test_розмова_чоловікові(self):
        for код, слово in (("K-OUT-42", "shoulders"), ("K-SHO-13", "socks"), ("T6-3.6b", "another colour"),
                           ("K-MEN-01", "plain navy wool"), ("K-MEN-28", "his own blazer")):
            його = self._слово(код, _день(), вид=слова_правил.РОЗМОВА)
            self.assertIn(слово, його)
            for зайве in ("tights", "heels", "the larger"):
                self.assertNotIn(зайве, його, код)
        for код in ("K-OUT-42", "K-SHO-13", "T6-3.6b"):
            self.assertLessEqual(len(self._слово(код, _день(), вид=слова_правил.РОЗМОВА)),
                                 len(self._слово(код, _день(ЖІНКА), вид=слова_правил.РОЗМОВА)))

    def test_поло_між_футболкою_й_сорочкою(self):
        for поля, є in (({"подія": "date", "смуга_погоди": "hot"}, True), ({"подія": "date", "смуга_погоди": "cool"}, False),
                        ({"подія": "wedding_guest", "смуга_погоди": "hot"}, False), ({"подія": "home", "смуга_погоди": "hot"}, False)):
            self.assertEqual(self._слово("K-MEN-38", _день(**поля), _ПОЛО) is not None, є, поля)
        self.assertIsNone(self._слово("K-MEN-38", _день(подія="date", смуга_погоди="hot"), _СОРОЧКА_Ч))

    def test_спершу_взуття(self):
        for подія, речі, є in (("date", (_ДЖИНСИ, _СОРОЧКА_Ч, _КЕДИ), True), ("date", (_ДЖИНСИ, _ФУТБОЛКА, _КЕДИ), False),
                               ("date", (_ДЖИНСИ, _СОРОЧКА_Ч, "place shoes | kind chukka boots"), False),
                               ("walk", (_ДЖИНСИ, _СОРОЧКА_Ч, _КЕДИ), False)):
            self.assertEqual(self._слово("K-MEN-49", _день(подія=подія), *речі, вид=слова_правил.РЕМОНТ) is not None, є)
        кава = _день(етапи=(Етап("е", подія="date", місце="cafe"),))
        self.assertIsNone(self._слово("K-MEN-49", кава, _ДЖИНСИ, _СОРОЧКА_Ч, _КЕДИ, вид=слова_правил.РЕМОНТ))

    def test_капелюх_і_шарф(self):
        капелюх, шарф = "place headwear | kind brimmed hat", "place scarf | kind long scarf"
        self.assertIsNotNone(self._слово("K-MEN-63", _день(), капелюх))
        self.assertIsNone(self._слово("K-MEN-63", день_прохання(_день(), kind=("brimmed hat",)), капелюх))
        self.assertIsNone(self._слово("K-MEN-63", _день(), "place headwear | kind knit hat"))
        for поля, є in (({"смуга_погоди": "cold"}, True), ({"смуга_погоди": "mild"}, False),
                        ({"смуга_погоди": "cold", "подія": "mourning"}, False)):
            self.assertEqual("one colour" in (self._слово("K-ACC-01", _день(**поля), шарф) or ""), є, поля)

    def test_футболка_й_комір(self):
        def слово(код, *рядки):
            return self._слово(код, _день(), *рядки, вид=слова_правил.ОПИС)
        піджак, светр = "place outer layer | kind tailored jacket", "place top | kind sweater"
        self.assertIsNotNone(слово("K-MEN-37", _ФУТБОЛКА, _ДЖИНСИ))
        self.assertIsNone(слово("K-MEN-37", _ФУТБОЛКА, піджак))
        self.assertIsNone(слово("K-MEN-37", _ФУТБОЛКА + " | fit top loose"))
        self.assertIsNotNone(слово("K-MEN-50", _СОРОЧКА_Ч))
        self.assertIsNone(слово("K-MEN-50", _СОРОЧКА_Ч, светр))
        self.assertIsNone(слово("K-MEN-50", _СОРОЧКА_Ч, "place neckwear | kind necktie"))


class Осі(TestCase):
    def _пари(self, код, день, *рядки):
        """[(запис, причина чи None)] — для чоловіка; жінці жодна з цих причин не звучить."""
        for запис, причина in рядки:
            with self.subTest(код=код, запис=запис):
                self.assertEqual(_вісь(код, запис, день), причина)

    def test_письмовий_код(self):
        ні = "outside_written_dress_code_row"
        self._пари("K-KOH-05", _день(письмовий_код="cocktail"),
                   ("place bottom | kind jeans", ні), ("place bottom | kind trousers", None),
                   ("place top | kind t-shirt", ні), ("place top | kind shirt", None), ("place top | kind polo shirt", None),
                   ("place shoes | kind sneakers", ні), ("place shoes | kind oxfords | toes closed", None),
                   ("place shoes | kind loafers | toes open", ні), ("place bottom | kind jeans / trousers", None))
        self._пари("K-KOH-05", _день(письмовий_код="smart_casual"),
                   ("place bottom | kind jeans", None), ("place bottom | kind shorts", ні))
        self._пари("K-KOH-05", _день(письмовий_код="casual"), ("place shoes | kind sneakers", None),
                   ("place bottom | kind shorts", ні), ("place bottom | kind jeans", None))
        світлий, темний, середній = (f"place outer layer | kind suit jacket\nc base, main, grey, grey, {л}, greyish, neutral: сірий"
                                     for л in ("light", "dark", "medium"))
        for код, костюм, причина in (*((к, світлий, ні) for к in (
                "business_formal", "cocktail", "semi_formal", "black_tie_optional")), ("festive", світлий, None),
                ("cocktail", темний, None), ("cocktail", середній, None)):
            with self.subTest(код=код, костюм=костюм):
                self.assertEqual(_вісь("K-KOH-05", костюм, _день(письмовий_код=код), _його), причина)
        self._пари("K-KOH-05", _день(письмовий_код="black_tie"),
                   ("place shoes | kind oxfords\nc base, main, brown, brown, dark, muted, warm: коричневі", ні),
                   ("place shoes | kind oxfords\nc base, main, black, black, very dark, greyish, neutral: чорні", None))
        назвав = день_прохання(_день(письмовий_код="cocktail"), kind=("sneakers",))
        self.assertIsNone(_вісь("K-KOH-05", "place shoes | kind sneakers", назвав))

    def test_ділова_норма(self):
        self._пари("K-KOH-05", _день(подія="work"), ("place shoes | kind sneakers", None),
                   ("place top | kind tank top", "outside_written_dress_code_row"),
                   ("place shoes | kind slides", "outside_written_dress_code_row"))

    def test_біла_сорочка_на_прощання(self):
        біла = "place top | kind shirt\nc base, main, white, white, very light, greyish: біла"
        д = _день(подія="mourning")
        self.assertIsNone(_вісь("K-OCC-01", біла, д))
        self.assertIsNotNone(_вісь("K-OCC-01", біла, _день(ЖІНКА, подія="mourning")))
        self.assertIsNotNone(_вісь("K-OCC-01", біла.replace("kind shirt", "kind t-shirt"), д))

    def test_строката_біла_сорочка_не_жалобна(self):
        """Справжні сорочки каталогу: біла в малюнках чи з синьою половиною — не біла сорочка до жалобного костюма."""
        біла, д = "place top | kind shirt\nc base, main, white, white, very light, greyish: біла", _день(подія="mourning")
        нитка = "\nc embroidery, noticeable, black, black, very dark, greyish: чорна вишивка"
        for рядки, причина in ((біла + нитка, None),
                               (біла + "\nc stripes, noticeable, blue, blue, medium, clear: сині смуги", "large_bright_or_light_area_in_mourning"),
                               (біла.replace("shirt", "shirt | pattern what picture; size large; contrast soft; where all over"),
                                "large_bright_or_light_area_in_mourning")):
            with self.subTest(рядки):
                self.assertEqual(_вісь("K-OCC-01", рядки, д), причина)

    def test_живіт(self):
        д = _день(мета="conceal", мета_зони=("belly",))
        self._пари("K-FIT-03-M", д, ("place outer layer | kind bomber | hem waist", "jacket_ends_on_belly"),
                   ("place outer layer | kind blazer | hem widest hips", None),
                   ("place outer layer | kind bomber | hem waist / hip bones", None),
                   ("place outer layer | kind bomber | hem hip bones\nd elastic at bottom edge, at once: резинка",
                    "jacket_ends_on_belly"))
        self._пари("K-FIT-04", д, ("place bottom | kind jeans | rise low", "low_rise_under_belly"),
                   ("place bottom | kind jeans | rise mid", None), ("place bottom | kind jeans", None))
        self._пари("K-MEN-30", д, ("place bottom | kind trousers | fit hips fitted | toward hem tapers", "narrow_leg_under_belly"),
                   ("place bottom | kind trousers | fit hips fitted", None))
        self.assertIsNone(_вісь("K-MEN-30", "place bottom | kind trousers | fit hips fitted | toward hem tapers", _день()))
        сорочка = "place top | kind shirt | hem widest hips | fit waist {}; belly straight"
        self._пари("K-MAT-06", д, (сорочка.format("fitted"), "narrow_waist_over_belly"), (сорочка.format("straight"), None),
                   ("place top | kind shirt | hem widest hips | fit belly fitted", "clings_to_goal_zone"),
                   ("place bottom | kind trousers | hem ankle | fit waist fitted; hips straight", None),
                   ("place outer layer | kind blazer | hem widest hips | fit waist fitted; belly straight", None))
        # Приталений піджак, про живіт якого не спитано, — «не знаємо», а не «облягає».
        піджак = "place outer layer | kind blazer | hem widest hips | fit waist "
        self.assertEqual([(_ОСІ["K-MAT-06"](річ_запису(піджак + т), д) or (None,))[0] for т in ("fitted", "straight")],
                         [МОВЧИТЬ, "так"])
        self.assertEqual(_ОСІ["K-MAT-06"](річ_запису(сорочка.format("fitted / straight")), д), (МОВЧИТЬ, "narrow_waist_over_belly"))
        self.assertIsNone(_вісь("K-MAT-06", сорочка.format("fitted"), _день()))
        хоче = день_прохання(д, **{"kind": ("shirt",), "fit.waist": ("fitted",)})
        self.assertIsNone(_вісь("K-MAT-06", сорочка.format("fitted"), хоче))

    def test_вузький_крій_крамниці_обтягує_живіт(self):
        """Тарасові, що просив, аби живіт не стирчав, дали Slim fit: на манекені вона на животі пряма (#7528, вада 6)."""
        д = _день(мета="conceal", мета_зони=("belly",))
        for вид, причина in (("place top | kind shirt", "narrow_waist_over_belly"), ("place outer layer | kind blazer", None)):
            річ = річ_запису(f"{вид} | hem widest hips | fit waist straight; belly straight", дані_крамниці=Крамниця(крій="slim"))
            with self.subTest(вид):
                self.assertEqual(_вісь("K-MAT-06", річ, д, читати=lambda р: р), причина)

    def test_плечі(self):
        реглан, плечики = ("place outer layer | kind coat | shoulder " + с for с in ("raglan", "padded"))
        назвав = _день(мета="conceal", мета_зони=("shoulders",))
        self.assertEqual(_вісь("K-OUT-39", реглан, назвав), "outer_layer_narrows_shoulders")
        self.assertIsNone(_вісь("K-OUT-39", плечики, назвав))
        self.assertIsNone(_вісь("K-OUT-39", реглан, _день()))

    def test_піджак_і_костюм(self):
        self._пари("K-MEN-03", _день(), ("place outer layer | kind blazer | hem hip bones", "blazer_leaves_seat_uncovered"),
                   ("place outer layer | kind blazer | hem hip bones / widest hips", None),
                   ("place outer layer | kind blazer | hem waist", None),
                   ("place outer layer | kind bomber | hem hip bones", None))
        self.assertIsNone(_вісь("K-MEN-03", "place outer layer | kind blazer | hem hip bones", _стиль(_день(), "dramatic")))
        for вид in ("tailored jacket", "suit jacket", "dinner jacket"):   # його таблиця ділить піджаки докладніше
            self.assertIsNotNone(_вісь("K-MEN-03", f"place outer layer | kind {вид} | hem hip bones", _день(), _його), вид)
        чорний = ("place outer layer | kind blazer | material wool suiting; where outside\n"
                  "c base, main, black, black, very dark, greyish: чорний")
        for д, причина in ((_день(подія="work"), "black_suit_by_day"), (_день(подія="mourning"), None), (_день(), None),
                           (_день(подія="work", письмовий_код="black_tie"), None),
                           (_день(етапи=(Етап("е", подія="wedding_guest", частина_дня="day"),)), "black_suit_by_day"),
                           (_день(етапи=(Етап("е", подія="wedding_guest", частина_дня="evening"),)), None)):
            with self.subTest(день=д.ситуація.сказала):
                self.assertEqual(_вісь("K-MEN-13", чорний, д), причина)
        self.assertIsNone(_вісь("K-MEN-13", чорний.replace("wool suiting", "tweed"), _день(подія="work")))
        self.assertEqual(_вісь("K-MEN-13", чорний.replace("blazer", "dinner jacket"), _день(подія="work"), _його),
                         "black_suit_by_day")

    def test_джинси_шорти_джогери(self):
        рвані = "place bottom | kind jeans\nd ripped at knee, at once: діри"
        self._пари("K-MEN-42", _день(), (рвані, "ripped_jeans"), ("place bottom | kind jeans", None))
        self.assertIsNone(_вісь("K-MEN-42", рвані, _стиль(_день(), "rock")))
        потерті = "place bottom | kind jeans\nd distressed at knee, {}: потертість"
        self._пари("K-MEN-42", _день(), (потерті.format("main"), "worn_out_jeans"), (потерті.format("at once"), None))
        необроблений = "place bottom | kind trousers\nd distressed at bottom edge, at once: край без підгину"
        self._пари("K-KOH-05", _день(письмовий_код="cocktail"), (необроблений, None),
                   (необроблений.replace("bottom edge", "front"), "outside_written_dress_code_row"))
        карго = "place bottom | kind shorts\nd cargo pocket at thigh, at once: кишені"
        self._пари("K-MEN-44", _день(), (карго, "cargo_pockets_on_shorts"), ("place bottom | kind shorts", None))
        штани_карго = "place bottom | kind trousers\nd cargo pocket at thigh, at once: кишені"
        self._пари("K-MEN-43", _день(подія="work"), (штани_карго, "cargo_trousers_out_of_place"),
                   ("place bottom | kind trousers", None), (карго, None))
        for вид in ("chinos", "trousers", "jeans", "joggers / trousers"):
            self.assertIsNotNone(_вісь("K-MEN-43", штани_карго.replace("trousers", вид), _день(подія="work"), _його), вид)
        for д in (_день(), _день(подія="walk"), _стиль(_день(подія="work"), "workwear"), _стиль(_день(подія="work"), "streetwear")):
            self.assertIsNone(_вісь("K-MEN-43", штани_карго, д))
        self._пари("K-MEN-44", _день(подія="theatre"), ("place bottom | kind shorts", "shorts_out_of_place"))
        плавальні = "place bottom | kind shorts / swim shorts | purpose workout / beach and water / ordinary"   # так запис каже про «Corsica»
        for день in ({"подія": "work"}, {"подія": "theatre"}, {"подія": "church"}, {"етапи": (Етап("е", місце="office"),)}):
            with self.subTest(день):
                вирок = під_день.судити(_його(плавальні), _день(**день))
                self.assertEqual((вирок.вирок, вирок.правило, вирок.причина), ("не", "K-PUR-04", "swim_shorts_out_of_place"))
        for день, річ in ((_день(подія="walk"), плавальні), (_день(), плавальні), (_день(подія="theatre"), "place bottom | kind shorts"),
                          (_день(етапи=(Етап("е", місце="office"), Етап("п", місце="beach"))), плавальні)):
            self.assertIsNone(_вісь("K-PUR-04", річ, день, _його))
        self._пари("K-MEN-47", _день(подія="date"), ("place bottom | kind joggers", "joggers_out_of_place"))
        # Запис вагається між джогерами й штанами: вирішує зібраний низ чи спортивна тканина.
        for вид, решта, причина in (("joggers / trousers", " | material technical sports; where outside", "joggers_out_of_place"),
                                    ("trousers / joggers", "\nd elastic at bottom edge, at once: резинка", "joggers_out_of_place"),
                                    ("joggers / trousers", " | material wool suiting; where outside", None),
                                    ("trousers", " | material technical sports; where outside", None)):
            with self.subTest(вид=вид, решта=решта):
                self.assertEqual(_вісь("K-MEN-47", f"place bottom | kind {вид}{решта}", _день(подія="date"), _його), причина)
        self._пари("K-MEN-47", _день(подія="walk"), ("place bottom | kind joggers", None),
                   ("place full outfit | kind tracksuit", "tracksuit_not_asked_for"))
        self._пари("K-MEN-47", _день(подія="theatre"), ("place full outfit | kind tracksuit", "tracksuit_not_asked_for"))
        self._пари("K-MEN-47", _день(подія="sport"), ("place full outfit | kind tracksuit", None))

    def test_гладка_підошва(self):
        гладка = "place shoes | kind oxfords | sole smooth"
        self.assertEqual(_вісь("K-MEN-53", гладка, _день(опади="rain")), "smooth_sole_in_rain")
        self.assertIsNone(_вісь("K-MEN-53", гладка, _день(опади="none")))
        self.assertIsNone(_вісь("K-MEN-53", гладка.replace("smooth", "light tread"), _день(опади="rain")))

    def test_відкрита_пара_в_холод_без_колготок(self):
        слінгбеки, холод = "place shoes | kind pumps | heel back strap | warms slightly", {"смуга_погоди": "cold"}
        for хто, код in ((ЧОЛОВІК, "open_shoe_in_cold_short_way"), (ЖІНКА, "open_shoe_in_cold")):
            self.assertEqual(_ОСІ["K-WEA-04"](річ_запису(слінгбеки), _день(хто, **холод)), (ТАК, код))

    def _погода(self, рядки, смуга, хто=ЧОЛОВІК, день=(), **крамниця):
        """(вирок K-WEA-04, причина нижчого ярусу) речі в цей день."""
        річ = річ_запису(рядки, дані_крамниці=Крамниця(**крамниця))
        д = _день(хто, смуга_погоди=смуга, **dict(день))
        return _ОСІ["K-WEA-04"](річ, д), (_ОСІ["K-WEA-04-M"](річ, д) or (None, None))[1]

    def test_пора_яку_назвала_крамниця_важить_на_кожному_місці(self):
        """28.12 (#7552): весняно-літні берці в +2 і штани «весна/літо/осінь» у −3 стали в образ без жодного слова."""
        берці = "place shoes | kind flat ankle boots | shoe top ends at ankle | toes closed | warms moderately"
        штани = "place bottom | kind trousers | hem foot | warms slightly / moderately"
        пальто = "place outer layer | kind coat | hem knee | closure front single-breasted | warms {}"
        вовняне, легше = пальто.format("well"), пальто.format("moderately / well")
        сорочка = "place top | kind shirt | sleeve wrist | warms slightly | neckline shape shirt collar"
        жакет = "place outer layer | kind blazer | hem widest hips | closure front single-breasted | warms slightly / moderately"
        світшот = "place top | kind sweatshirt | sleeve wrist | warms moderately / well"
        футболка = "place top | kind t-shirt | sleeve mid-upper arm | warms slightly"
        лофери = "place shoes | kind loafers | shoe top ends at foot | toes closed | warms moderately"
        тепла_пора, демісезон = ("spring_autumn", "summer"), ("spring_autumn",)
        пара, верхня, не_на_пору = "pair_sold_for_warmer_season", "outerwear_sold_for_half_season", "season_off_temperature"
        for рядки, смуга, сезон, чекаємо in (
                (берці, "cold", тепла_пора, ((ТАК, пара), не_на_пору)), (берці, "frost", демісезон, ((ТАК, пара), не_на_пору)),
                (берці, "cold", демісезон, ((ТАК, None), None)), (берці, "frost", (), ((ТАК, None), None)),
                (берці, "frost", ("spring_autumn", "winter"), ((ТАК, None), None)), (берці, "cool", тепла_пора, ((ТАК, None), None)),
                (штани, "frost", тепла_пора, ((ТАК, None), не_на_пору)), (штани, "cold", демісезон, ((ТАК, None), None)),
                (легше, "frost", демісезон, ((ТАК, верхня), не_на_пору)), (легше, "frost", ("all_season",), ((ТАК, None), None)),
                # до −8 вовняного пальта досить (K-MEN-52), нижче — ні
                (вовняне, "frost", демісезон, ((ТАК, None), None)), (вовняне, "deep_frost", демісезон, ((ТАК, верхня), не_на_пору)),
                # сорочку демісезонною носять і в мороз — під светром; лише літню — ні
                (сорочка, "frost", демісезон, ((ТАК, None), None)), (сорочка, "frost", ("summer",), ((ТАК, None), не_на_пору)),
                (світшот, "frost", демісезон, ((ТАК, None), None)), (футболка, "frost", ("summer",), ((ТАК, None), не_на_пору)),
                (жакет, "cold", ("summer",), ((ТАК, None), не_на_пору)),
                # жакет — під пальтом, та тонкий «весна-літо» холоду чужий; під лофери товстої шкарпетки не вдягти, тож поради нема
                (жакет, "frost", демісезон, (None, None)), (жакет, "cold", тепла_пора, ((ТАК, None), не_на_пору)),
                (світшот, "cold", тепла_пора, ((ТАК, None), None)), (лофери, "cold", тепла_пора, ((ТАК, None), не_на_пору))):
            with self.subTest(рядки=рядки[:40], смуга=смуга, сезон=сезон):
                for хто in (ЧОЛОВІК, ЖІНКА):
                    self.assertEqual(self._погода(рядки, смуга, хто, сезон=сезон), чекаємо)
        # пуховик теплий і демісезонний: до −8 мовчимо, нижче картка зве його демісезонним
        for смуга, чекаємо in (("frost", ((ТАК, None), None)), ("deep_frost", ((ТАК, верхня), не_на_пору))):
            self.assertEqual(self._погода(вовняне, смуга, сезон=демісезон, наповнювач="down"), чекаємо)
        літнє = self._погода(легше, "frost", сезон=("summer",))[0]
        self.assertEqual(літнє, (ТАК, "outerwear_sold_for_warmer_season"))

    def test_осінню_пару_на_зиму_робить_лише_хутро(self):
        """31.12 (#7808, п. 2): −19, шість годин стояти — черевики «Весна, Осінь» на флісі, бо «добре гріють» із фото."""
        черевики = "place shoes | kind flat ankle boots | shoe top ends at ankle | toes closed | warms well"
        підкладка = "\nmaterial {}; where inside"
        чужа, мовчить = ((ТАК, "pair_sold_for_warmer_season"), "season_off_temperature"), ((ТАК, None), None)
        for запис, наповнювач, чекаємо in (
                (черевики, "fleece", чужа), (черевики, "flannel", чужа), (черевики, None, чужа), (черевики, "fur", мовчить),
                (черевики + підкладка.format("fleece"), None, чужа), (черевики + підкладка.format("fur"), None, мовчить),
                (черевики + підкладка.format("fur"), "flannel", чужа)):
            for смуга in ("frost", "deep_frost"):
                with self.subTest(запис=запис, наповнювач=наповнювач, смуга=смуга):
                    for хто in (ЧОЛОВІК, ЖІНКА):
                        self.assertEqual(self._погода(запис, смуга, хто, сезон=("spring_autumn",), наповнювач=наповнювач), чекаємо)
        self.assertEqual(self._погода(черевики, "frost", сезон=("winter",), наповнювач="fleece"), мовчить)

    def test_пару_із_сітки_в_мороз_хутро_не_гріє(self):
        """28.12 (#7552): «мінус двадцять, на льоду сиджу годин чотири» — і кросівки, чий верх «Текстиль - Сітка»."""
        кросівки = "place shoes | kind sneakers | shoe top ends at {} | toes closed | warms well"
        хутро = {"сезон": ("winter",), "наповнювач": "fur"}
        сітка, замша_з_сіткою = ("upper mesh", "lining fur"), ("upper suede", "upper mesh", "lining fur")
        for край, смуга, пара, чекаємо in (
                ("ankle", "deep_frost", сітка, (НЕ, "shoes_not_warm")), ("ankle", "frost", сітка, (ТАК, "mesh_pair_in_frost")),
                ("foot", "frost", сітка, (НЕ, "shoes_not_boots")), ("ankle", "deep_frost", замша_з_сіткою, (ТАК, None)),
                ("ankle", "deep_frost", ("lining mesh",), (ТАК, None)), ("ankle", "cold", сітка, (ТАК, None))):
            with self.subTest(край=край, смуга=смуга, пара=пара):
                for хто in (ЧОЛОВІК, ЖІНКА):
                    вирок, нижче = self._погода(кросівки.format(край), смуга, хто, пара=пара, **хутро)
                    self.assertEqual(вирок, чекаємо)
                    if вирок[0] == ТАК:
                        self.assertEqual(нижче, вирок[1])
        мембрана = self._погода(кросівки.format("ankle"), "deep_frost", пара=сітка, водостійкість="waterproof", **хутро)
        self.assertEqual(мембрана, ((ТАК, None), None))
        лише_запис = кросівки.format("ankle") + " | material mesh; where outside"
        self.assertEqual(self._погода(лише_запис, "deep_frost", **хутро)[0], (НЕ, "shoes_not_warm"))

    def test_поради_про_пору_й_сітку_доходять_до_картки(self):
        from внутрішня_мова import ЗАЯВИ
        from ядро import картка

        for код in ("mesh_pair_in_frost", "pair_sold_for_warmer_season", "outerwear_sold_for_warmer_season",
                    "outerwear_sold_for_half_season"):
            self.assertLessEqual({код, правила_речі.УМОВИ[код]}, ЗАЯВИ.keys())
            self.assertEqual(set(картка.слова_знахідки(код, {"weather_band": "frost"})), {"причина", "дія"})

    def test_чоловічі_осі_лише_відсувають(self):
        коди = {код for код, _ in правила_речі.ЧАСТИНИ["чоловічі"].ПРАВИЛА} | {"K-FIT-03-M", "K-FIT-04", "K-OUT-39", "K-KOH-05"}
        self.assertLessEqual(коди, правила_речі.М_ЯКІ)


_ЧОРНІ, _БРУНАТНІ = ("\nc base, main, black, black, very dark, greyish: чорний",
                     "\nc base, main, brown, brown, dark, muted: коричневий")
_БІЛА_БАРВА = "\nc base, main, white, white, very light, greyish: білий"
_СОРОЧКА = "place top | kind shirt | sleeve wrist | collar type shirt | surface smooth"
_ШТАНИ = "place bottom | kind trousers | hem foot | material wool suiting; where outside"
_ПІДЖАК = "place outer layer | kind blazer | hem widest hips | sleeve wrist | material wool suiting; where outside"
_ТУФЛІ = "place shoes | kind oxfords | toes closed"


class Величини(TestCase):
    def _є(self, код, день, *рядки, **вдягнено):
        self.assertIn(код, _коди(день, *рядки, **вдягнено))

    def _нема(self, код, день, *рядки, **вдягнено):
        self.assertNotIn(код, _коди(день, *рядки, **вдягнено))

    def test_піджак_під_курткою(self):
        код, довгий = "blazer_not_covered_by_outer_layer", _ПІДЖАК.replace("widest hips", "mid-thigh")
        коротка = "place outer layer | kind jacket | hem hip bones | sleeve wrist"
        self._є(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, довгий, коротка)
        self._нема(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, довгий, коротка.replace("jacket", "coat")
                   .replace("hip bones", "knee"))
        self._нема(код, _день(смуга_погоди="frost"), _СОРОЧКА, _ШТАНИ, довгий, коротка.replace("jacket", "puffer"))
        self.assertIn(код, величини.З_РЕМОНТОМ)
        жінці = _коди(_день(ЖІНКА, смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, довгий, коротка)
        self.assertIn("jacket_peeks_under_coat", жінці)
        self.assertNotIn(код, жінці)

    def test_куртка_на_піджаку(self):
        бомбер = "place outer layer | kind bomber | hem hip bones"
        коди = _коди(_день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, _ПІДЖАК, бомбер)
        self.assertIn("casual_jacket_over_blazer", коди)
        self.assertNotIn("blazer_not_covered_by_outer_layer", коди, "про одну пару — одна заява")
        self._нема("casual_jacket_over_blazer", _день(), _СОРОЧКА, _ШТАНИ, _ПІДЖАК, бомбер.replace("bomber", "coat"))
        # Проста куртка й вітровка каталогу кінчаються на стегнах, як і піджак: коротка для нього й така.
        for вид, край, погода, є in (("jacket", "hip bones", "cool", True), ("windbreaker", "widest hips", "cool", True),
                                     ("jacket", "mid-thigh", "cool", False), ("jacket", "hip bones", "frost", False),
                                     ("puffer", "hip bones", "cold", True), ("parka", "widest hips", "cool", True),
                                     ("puffer", "hip bones", "frost", False), ("parka", "knee", "cold", False)):
            with self.subTest(вид=вид, край=край, погода=погода):
                коди = _коди(_день(смуга_погоди=погода), _СОРОЧКА, _ШТАНИ, _ПІДЖАК, f"place outer layer | kind {вид} | hem {край}")
                self.assertEqual("casual_jacket_over_blazer" in коди, є)

    def test_краї_верхніх_шарів_врівень(self):
        код, кардиган = "outer_layers_end_level", "place outer layer | kind cardigan | hem mid-thigh | sleeve wrist"
        пальто = "place outer layer | kind coat | hem mid-thigh | sleeve wrist | closure front single-breasted"
        self._є(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, кардиган, пальто, р3={"unbuttoned": "yes"})
        self._нема(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, кардиган, пальто, р3={"unbuttoned": "no"})
        self._нема(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, кардиган, пальто.replace("mid-thigh", "knee"),
                   р3={"unbuttoned": "yes"})

    def test_низька_посадка_під_піджаком(self):
        код, джинси = "low_rise_under_closed_blazer", "place bottom | kind jeans | rise low"
        self._є(код, _день(), _СОРОЧКА, джинси, _ПІДЖАК, р2={"unbuttoned": "no"})
        self._нема(код, _день(), _СОРОЧКА, джинси, _ПІДЖАК, р2={"unbuttoned": "yes"})
        self._нема(код, _день(), "place top | kind sweater", джинси, _ПІДЖАК, р2={"unbuttoned": "no"})

    def test_взуття_до_костюма(self):
        код, кеди = "sport_shoes_with_smooth_suit", "place shoes | kind sneakers | sole thickness medium"
        self._є(код, _день(), _СОРОЧКА, _ШТАНИ, _ПІДЖАК, кеди)
        self._нема(код, _день(), _СОРОЧКА, _ШТАНИ, _ПІДЖАК, _ТУФЛІ)
        self._нема(код, _день(), _СОРОЧКА, _ШТАНИ.replace("wool suiting", "linen"), _ПІДЖАК.replace("wool suiting", "linen"), кеди)
        for тканина, мовчить in (("linen; where outside", False), ("?; where outside", True), ("linen; where ?", True)):
            з_тканини = річ_запису(_ПІДЖАК.replace("wool suiting; where outside", тканина), "нова")
            self.assertIs(величини.чоловічий_костюм.мовчить(код, з_тканини), мовчить, тканина)
        масивні = кеди.replace("medium", "thick")
        self._є("chunky_sneakers_with_tailored_trousers", _день(), _СОРОЧКА, _ШТАНИ, масивні)
        self._нема("chunky_sneakers_with_tailored_trousers", _день(), _СОРОЧКА, "place bottom | kind jeans", масивні)

    def test_ремінь_і_туфлі(self):
        код, ремінь = "belt_and_dress_shoes_black_against_brown", "place belt | kind buckle belt"
        заправлена = {"р0": {"hem_visible": "no"}}
        self._є(код, _день(), _СОРОЧКА, _ШТАНИ, ремінь + _ЧОРНІ, _ТУФЛІ + _БРУНАТНІ, **заправлена)
        self._нема(код, _день(), _СОРОЧКА, _ШТАНИ, ремінь + _ЧОРНІ, _ТУФЛІ + _ЧОРНІ, **заправлена)
        self._нема(код, _день(), _СОРОЧКА, "place bottom | kind jeans", ремінь + _ЧОРНІ, _ТУФЛІ + _БРУНАТНІ, **заправлена)
        self._нема(код, _день(), _СОРОЧКА, _ШТАНИ, ремінь, _ТУФЛІ + _БРУНАТНІ, **заправлена)

    def test_прикраси_до_костюма(self):
        код, костюм = "several_jewellery_pieces_with_suit", (_СОРОЧКА, _ШТАНИ, _ПІДЖАК)
        каблучка, браслет, годинник = (f"place {м} | kind {в}" for м, в in (
            ("ring", "ring"), ("bracelet", "bangle"), ("bracelet", "watch")))
        self._є(код, _день(), *костюм, каблучка, браслет)
        self._нема(код, _день(), *костюм, каблучка, годинник)
        self._нема(код, _день(), _СОРОЧКА, "place bottom | kind jeans", каблучка, браслет)

    def test_сорочка_краватка_джинси(self):
        краватка, коротка = "place scarf | kind necktie", _СОРОЧКА.replace("sleeve wrist", "sleeve above elbow")
        self._є("short_sleeve_with_tie_or_suit", _день(), коротка, _ШТАНИ, краватка)
        self._є("short_sleeve_with_tie_or_suit", _день(), коротка, _ШТАНИ, _ПІДЖАК)
        self._нема("short_sleeve_with_tie_or_suit", _день(), _СОРОЧКА, _ШТАНИ, краватка)
        self._нема("short_sleeve_with_tie_or_suit", _день(), коротка, "place bottom | kind trousers")
        джинси = "place bottom | kind jeans"
        self._є("necktie_with_jeans", _день(), _СОРОЧКА, джинси, краватка)
        синій = "\nc base, main, blue, blue, very dark, muted: темно-синій"
        self._є("smooth_suit_jacket_with_jeans", _день(), _СОРОЧКА, джинси, _ПІДЖАК + _ЧОРНІ)
        self._нема("smooth_suit_jacket_with_jeans", _день(), _СОРОЧКА, джинси, _ПІДЖАК + синій)
        self._нема("smooth_suit_jacket_with_jeans", _день(), _СОРОЧКА, джинси, _ПІДЖАК.replace("wool suiting", "tweed") + _ЧОРНІ)
        обидві = день_прохання(_день(), kind=("jeans", "necktie"))
        self._нема("necktie_with_jeans", обидві, _СОРОЧКА, джинси, краватка)

    def test_шкарпетки(self):
        білі = "place accessory | kind socks\nc base, main, white, white, very light, greyish: білі"
        сандалі = "place shoes | kind flat sandals"
        self._є("socks_with_sandals", _день(), _СОРОЧКА, "place bottom | kind shorts", сандалі, білі)
        self._є("white_socks_with_dress_shoes", _день(), _СОРОЧКА, _ШТАНИ, _ТУФЛІ, білі)
        self._нема("white_socks_with_dress_shoes", _стиль(_день(), "preppy"), _СОРОЧКА, _ШТАНИ,
                   "place shoes | kind loafers", білі)

    def test_третя_річ_чоловіка_шар(self):
        код, футболка = "outfit_plain_top_without_layer", "place top | kind t-shirt | collar type none | surface smooth"
        прохолодно = _день(смуга_погоди="cool")
        self._є(код, прохолодно, футболка, _ШТАНИ, _ТУФЛІ)
        for день, верх, інше in ((_день(смуга_погоди="hot"), футболка, ()), (прохолодно, _СОРОЧКА, ()),
                                 (прохолодно, футболка, (_ПІДЖАК,)), (_стиль(прохолодно, "minimalism"), футболка, ()),
                                 (прохолодно, "place top | kind sweatshirt | collar type none | surface smooth", ())):
            self._нема(код, день, верх, _ШТАНИ, _ТУФЛІ, *інше)
        self.assertNotIn("outfit_no_third_piece", _коди(прохолодно, _СОРОЧКА, _ШТАНИ, _ТУФЛІ))

    def test_ноги_без_колготок(self):
        д = _день(смуга_погоди="cold")
        self._є("legs_need_long_warm_socks", д, _СОРОЧКА, "place bottom | kind shorts | hem above knee",
                "place shoes | kind oxfords | shoe top ends at foot")
        self.assertNotIn("legs_without_own_layer", _коди(д, _СОРОЧКА, "place bottom | kind shorts | hem above knee",
                                                       "place shoes | kind oxfords | shoe top ends at foot"))
        for код in ("legs_need_long_warm_socks", "no_thermal_layer_under_trousers_in_frost"):
            self.assertNotIn("колгот", величини.слова(код, {})["дія"])

    def test_яскраве_й_рисунки(self):
        яскраве, код = "\nc base, main, red, red, medium, vivid: червоний", "outfit_two_saturated_items"
        синє = "\nc base, main, blue, blue, medium, vivid: синій"
        верх, сумка = "place top | kind sweater", "place bag | kind tote"
        self._є(код, _день(), верх + яскраве, _ШТАНИ + _ЧОРНІ, сумка + синє)
        рожевий = _день()   # з яскравим волоссям про ті самі дві речі каже спільна заява, а не обидві
        object.__setattr__(рожевий.ситуація, "риси_портрета",
                           {"_колорит": {"поля": {"hair_depth": "mid_light", "hair_tone": "pink"}}})
        self._нема(код, рожевий, верх + яскраве, _ШТАНИ + _ЧОРНІ, сумка + синє)
        self._є("outfit_saturated_hues_with_hair", рожевий, верх + яскраве, _ШТАНИ + _ЧОРНІ, сумка + синє)
        self._нема(код, _день(), верх + яскраве, _ШТАНИ + _ЧОРНІ, сумка + _ЧОРНІ)
        for день in (_день(письмовий_код="smart_casual"), _день(письмовий_код="business_formal"),
                     _стиль(_день(), "rock"), _стиль(_день(), "minimalism"),
                     _день(бажання=({"kind": ["shirt"], "colours.family": ["white"]},))):
            self._є(код, день, верх + яскраве, _ШТАНИ + _ЧОРНІ, сумка + синє)
        for обрав in (_стиль(_день(), "streetwear"), _день(схема="triad"),
                      _день(бажання=({"colours.family": ["blue"]},)),
                      день_прохання(_день(), **{"kind": ("sweater",), "colours.family": ("red",)})):
            self._нема(код, обрав, верх + яскраве, _ШТАНИ + _ЧОРНІ, сумка + синє)
        рисунок = " | pattern what check; size large; contrast sharp; where all over"
        три = [р + рисунок for р in ("place top | kind shirt", "place bottom | kind trousers", "place scarf | kind long scarf")]
        self._є("outfit_three_patterned_items", _день(), *три)
        self._нема("outfit_three_patterned_items", _день(), *три[:2], "place scarf | kind long scarf")


class ЧоловічіВиди(TestCase):
    """Що дають види, яких спільний запис не розрізняє: смокінг, костюм, метелик, чиноси, дербі, чаки."""

    def _коди(self, день, *рядки, читати=_його):
        return set(величини._причини(tuple(читати(р, f"р{н}") for н, р in enumerate(рядки)), день, 0, {}).рядки)

    def test_жилет_третя_річ_а_краватка_й_хустка_ні(self):
        склад = ("place top | kind t-shirt | collar type none | surface smooth", _ШТАНИ, _ТУФЛІ)
        код, день = "outfit_plain_top_without_layer", _день(смуга_погоди="cool")
        self.assertNotIn(код, self._коди(день, *склад, "place waistcoat | kind waistcoat"))
        self.assertIn(код, self._коди(день, *склад, "place neckwear | kind necktie",
                                      "place pocket square | kind pocket square"))

    def test_склад_коду(self):
        ні = "outside_written_dress_code_row"
        for код, пари in {
            "black_tie": (("outer layer | kind suit jacket", ні), ("outer layer | kind tailored jacket", ні),
                          ("outer layer | kind dinner jacket", None), ("set | kind suit", ні), ("set | kind dinner suit", None),
                          ("neckwear | kind necktie", ні), ("neckwear | kind bow tie", None),
                          ("belt | kind buckle belt", ні), ("belt | kind braces", None), ("belt | kind cummerbund", None),
                          ("top | kind fine roll-neck", ні), ("top | kind shirt" + _ЧОРНІ, ні), ("top | kind shirt" + _БІЛА_БАРВА, None),
                          ("top | kind shirt | collar type button-down", ні), ("top | kind shirt | collar type wing", None),
                          ("shoes | kind monks", ні), ("shoes | kind chukka boots", ні), ("shoes | kind oxfords", None),
                          ("shoes | kind oxfords\nd perforation at toe, at once: перфорація", ні),
                          ("shoes | kind loafers | material suede; where outside", ні),
                          ("shoes | kind loafers | material patent leather; where outside", None),
                          ("shoes | kind loafers", None), ("outer layer | kind coat", None)),
            "creative_black_tie": (("outer layer | kind tailored jacket", None), ("outer layer | kind suit jacket", ні)),
            "black_tie_optional": (("top | kind shirt" + _БІЛА_БАРВА, None), ("top | kind shirt" + _ЧОРНІ, ні)),
            "smart_casual": (("bottom | kind swim shorts", ні), ("bottom | kind joggers / trousers", None),
                             ("bottom | kind trousers | material technical sports; where outside", ні)),
            "business_formal": (("bottom | kind chinos", ні), ("bottom | kind trousers", None), ("set | kind suit", None),
                                ("set | kind dinner suit", ні), ("shoes | kind chukka boots", ні), ("shoes | kind derbies", None),
                                ("shoes | kind loafers", None), ("top | kind polo", ні), ("neckwear | kind necktie", None)),
            "business_casual": (("bottom | kind chinos", None), ("top | kind polo", None), ("outer layer | kind dinner jacket", ні),
                                ("top | kind shirt | collar type camp", ні), ("shoes | kind chukka boots", None)),
        }.items():
            день = _день(письмовий_код=код)
            for рядок, причина in пари:
                with self.subTest(код=код, запис=рядок):
                    self.assertEqual(_вісь("K-KOH-05", "place " + рядок, день, _його), причина)

    def test_спільний_запис_про_ці_види_мовчить(self):
        """«Blazer» спільного запису може бути й смокінгом, «necktie» — метеликом: код не знає."""
        день = _день(письмовий_код="black_tie")
        for рядок in ("place outer layer | kind blazer", "place set | kind trouser suit", "place scarf | kind necktie"):
            self.assertIsNone(_вісь("K-KOH-05", рядок, день), рядок)
        self.assertFalse(self._коди(день, "place set | kind trouser suit", "place scarf | kind necktie", читати=річ_запису)
                         & {"written_dress_code_part_missing", "suit_with_bow_tie_is_not_black_tie"})

    def test_чого_бракує_до_коду(self):
        код, костюм, туфлі = "written_dress_code_part_missing", "place set | kind suit", "place shoes | kind oxfords"
        сорочка, краватка, метелик = "place top | kind shirt", "place neckwear | kind necktie", "place neckwear | kind bow tie"

        def бракує(письмовий, *рядки):
            склад = tuple(_його(р, f"р{н}") for н, р in enumerate(рядки))
            рядок = величини._причини(склад, _день(письмовий_код=письмовий), 0, {}).рядки.get(код)
            return None if рядок is None else tuple(next(ф for ф in рядок if isinstance(ф, dict))["missing"])

        self.assertEqual(бракує("business_formal", костюм, сорочка, туфлі), ("tie",))
        self.assertIsNone(бракує("business_formal", костюм, сорочка, туфлі, краватка))
        self.assertEqual(бракує("black_tie", сорочка, туфлі, "place set | kind dinner suit"), ("bow tie",))
        self.assertEqual(бракує("cocktail", сорочка, туфлі, "place bottom | kind chinos"), ("jacket",))
        self.assertIsNone(бракує("cocktail", сорочка, туфлі, "place outer layer | kind tailored jacket"))
        self.assertIsNone(бракує("smart_casual", сорочка, туфлі))
        self.assertIsNone(бракує("business_formal", костюм, сорочка, "place neckwear"), "вид речі невідомий")
        self.assertIn(код, величини.ПІДКАЗКИ)
        self.assertIsNone(бракує("black_tie", костюм, сорочка, метелик, туфлі), "про смокінг каже своя заява")

    def test_костюм_із_метеликом_не_смокінг(self):
        код, метелик = "suit_with_bow_tie_is_not_black_tie", "place neckwear | kind bow tie"
        день = _день(письмовий_код="black_tie")
        self.assertIn(код, self._коди(день, "place set | kind suit", метелик))
        self.assertNotIn(код, self._коди(день, "place set | kind dinner suit", метелик))
        self.assertNotIn(код, self._коди(_день(), "place set | kind suit", метелик))

    def test_оксфорди_до_джинсів(self):
        код, джинси = "plain_black_oxfords_with_jeans", "place bottom | kind jeans"
        чорні, гладкі = "\nc base, main, black, black, very dark, greyish: чорний", "\nd eyelets at top edge, at once: люверси"
        self.assertIn(код, self._коди(_день(), джинси, "place shoes | kind oxfords" + гладкі + чорні))
        for туфлі in ("kind derbies" + гладкі + чорні, "kind oxfords" + гладкі, "kind oxfords" + чорні,
                      "kind oxfords\nd perforation at toe, at once: перфорація" + чорні):
            self.assertNotIn(код, self._коди(_день(), джинси, "place shoes | " + туфлі), туфлі)
        self.assertNotIn(код, self._коди(_день(), джинси, "place shoes | kind oxfords" + гладкі + чорні, читати=річ_запису))

    def test_піджак_від_костюма_до_джинсів(self):
        код, джинси = "smooth_suit_jacket_with_jeans", "place bottom | kind jeans"
        синій = " | material wool suiting; where outside\nc base, main, blue, blue, very dark, muted: темно-синій"
        self.assertIn(код, self._коди(_день(), джинси, "place outer layer | kind suit jacket" + синій))
        self.assertNotIn(код, self._коди(_день(), джинси, "place outer layer | kind tailored jacket"
                                         + синій.replace("blue, blue", "grey, grey")))

    def test_окремий_піджак_не_костюм(self):
        штани = "place bottom | kind trousers | material wool suiting; where outside"
        піджак = "place outer layer | kind {} | material wool suiting; where outside"
        кеди, код = "place shoes | kind sneakers", "sport_shoes_with_smooth_suit"
        self.assertIn(код, self._коди(_день(), штани, піджак.format("suit jacket"), кеди))
        self.assertNotIn(код, self._коди(_день(), штани, піджак.format("tailored jacket"), кеди))
        чорний, робота = "\nc base, main, black, black, very dark, greyish: чорний", _день(подія="work")
        for вид, причина in (("suit jacket", "black_suit_by_day"), ("tailored jacket", None)):
            self.assertEqual(_вісь("K-MEN-13", піджак.format(вид) + чорний, робота, _його), причина)

    def test_курортний_комір(self):
        код, сорочка = "camp_collar_under_jacket_or_tie", "place top | kind shirt | collar type camp"
        self.assertIn(код, self._коди(_день(), сорочка, "place outer layer | kind tailored jacket"))
        self.assertIn(код, self._коди(_день(), сорочка, "place neckwear | kind necktie"))
        self.assertNotIn(код, self._коди(_день(), сорочка, "place outer layer | kind bomber"))
        self.assertNotIn(код, self._коди(_день(), сорочка.replace("camp", "button-down"), "place neckwear | kind necktie"))

    def test_підтяжки_без_ременя(self):
        ремінь, підтяжки = "place belt | kind buckle belt", "place belt | kind braces"
        self.assertIn("belt_with_braces", self._коди(_день(), ремінь, підтяжки))
        self.assertNotIn("belt_with_braces", self._коди(_день(), підтяжки))

    def test_ремінь_до_штанів_без_шльовок(self):
        код, ремінь, штани = "belt_on_trousers_without_loops", "place belt | kind buckle belt", "place bottom | kind trousers"
        for тримає, є in ((" | trousers held by elastic or drawstring", True), (" | trousers held by side adjusters", True),
                          (" | trousers held by belt loops / elastic or drawstring", False), ("", False)):
            with self.subTest(тримає=тримає):
                self.assertEqual(код in self._коди(_день(), ремінь, штани + тримає), є)
