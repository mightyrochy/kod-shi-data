"""Те, чого вона не хоче, і те, що цей день річ зіпсує, тримається на кожному етапі однаково: добір, суд складеного,
заміна, пошук, «що до неї докупити», доповнення, питання про одну річ (знахідки 02 і 03 PR #7431)."""
import unittest
from types import SimpleNamespace

from ядро import (відмови, додатки, до_речі, картка, зміна_образу, покупка, пошук_покупки, пул, під_день, ситуація,
                  суд, умови_речі)
from ядро.величини import прохання
from ядро.поняття import Факт
from ядро.річ import читати
from ядро.тести.записи_проб import до_кінця, річ_запису
from ядро.тести.тест_н2 import _запис
from ядро.тести.тест_незнане_відмови import _річ
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.умови_речі import СКРІЗЬ, Збіг, порушує

ДАТА = "2026-12-26"
СКРІЗЬ_ТАК = {СКРІЗЬ: ["any part"]}


def _рядок(ід, місце, запис, **крамниця):
    return {**_запис(ід, місце, назва=ід, запис={"редакція": РЕДАКЦІЯ, "рядки": запис, "крамниця": крамниця}), "ціна": 100}


def _склад(*частини):
    return {"склад": [[*ч, 100] if len(ч) == 2 else [*ч] for ч in частини]}


# (назва, місце, її відмова, річ, що її порушує, річ, що ні)
ВИДИ = (
    ("матеріал", "верхній_шар", {"речі": [{"composition": ["wool"]}]},
     ("place outer layer | kind coat", _склад(("shell", "cotton"), ("lining", "wool"))),
     ("place outer layer | kind coat", _склад(("shell", "cotton"), ("lining", "viscose")))),
    ("алергія", "верхній_шар", {"речі": [{"composition": ["wool"], **СКРІЗЬ_ТАК}]},
     ("place outer layer | kind coat", _склад(("shell", "cotton"), ("lining", "viscose"), ("trim", "wool"))),
     ("place outer layer | kind coat", _склад(("shell", "cotton"), ("lining", "viscose"), ("trim", "cotton")))),
    ("підбор", "взуття", {"підбор_до_см": 5},
     ("place shoes | kind heeled ankle boots | warms well | shoe top ends at ankle; heel block; toes closed", {"підбор_см": 9}),
     ("place shoes | kind flat ankle boots | warms well | shoe top ends at ankle; heel none; toes closed", {})),
    ("довжина", "низ", {"речі": [{"hem": ["mid-thigh"], "kind": ["skirt"]}]},
     ("place bottom | kind skirt | hem mid-thigh", {}), ("place bottom | kind skirt | hem below knee", {})),
    ("колір", "низ", {"речі": [{"colours.family": ["black"]}]},
     ("place bottom | kind skirt\nc base, main, black, black, black, neutral, neutral: black", {}),
     ("place bottom | kind skirt\nc base, main, red, red, medium, clear, neutral: red", {})),
    ("річ", "низ", {"речі": [{"kind": ["skirt"]}]},
     ("place bottom | kind skirt", {}), ("place bottom | kind trousers", {})),
)


def _день(межі=None, **факти):
    сказала = {п: Факт(в, "форма") for п, в in факти.items()}
    if межі:
        сказала["відмови"] = відмови.факт(межі, {ід: "її слова" for ід, _, _ in відмови.умови(межі)})
    return ситуація.скласти(1, сказала, ДАТА)


class ЇїВідмова(unittest.TestCase):
    def test_кожен_етап_питає_одне_визначення(self):
        for назва, місце, межі, погана, добра in ВИДИ:
            каталог = [_рядок(ід, місце, запис, **дані) for ід, (запис, дані) in (("погана", погана), ("добра", добра))]
            день = _день(межі)
            д = під_день.день(день)
            опис = {"record": {"place": [{"верхній_шар": "outer layer", "взуття": "shoes", "низ": "bottom"}[місце]]}}
            етапи = {
                "добір": {р["ід"] for р in пул.зібрати(день, 1, 37, каталог).речі},
                "суд": {р["id"] for р in каталог if not прохання._відмови(д, (читати(р),))[0]},
                "заміна": set(зміна_образу.просимі(каталог, місце, опис, None, день, {}, (), ()).черга),
                "пошук": {з.рядок["id"] for ряд in пошук_покупки.знайти(каталог, опис, межі)[:2] for з in ряд},
                "докупити": {ід for ряд in до_кінця(до_речі._знайдене(
                    {"опис": опис, "ситуація": день.в_json()}, каталог, (), день, None))[1].values()
                    for з in ряд for ід in (з.рядок["id"],)},
                "одна річ": {р["id"] for р in каталог if not покупка._про_відмови(читати(р), день)[1]},
            }
            for етап, лишились in етапи.items():
                with self.subTest(обмеження=назва, етап=етап):
                    self.assertEqual(лишились, {"добра"})

    def test_саме_це_вона_тепер_і_просить(self):
        """«Без вовни» — а сьогодні «знайди вовняне пальто»: відмова поступається цьому слову, інші лишаються."""
        вовна = _рядок("вовна", "верхній_шар", "place outer layer | kind coat", **_склад(("shell", "wool")))
        чорна = _рядок("чорна", "верхній_шар", "place outer layer | kind coat\nc base, main, black, black, black, neutral, "
                       "neutral: black", **_склад(("shell", "wool")))
        межі = {"речі": [{"composition": ["wool"]}, {"colours.family": ["black"]}]}
        for опис, є in (({"record": {"kind": ["coat"]}}, set()),
                        ({"record": {"kind": ["coat"], "composition": ["wool"]}}, {"вовна"}),
                        ({"record": {"composition": ["wool"]}, "colour_names": ["black"]}, {"чорна", "вовна"})):
            with self.subTest(опис=опис):
                знайдені = пошук_покупки.знайти([вовна, чорна], опис, межі)[:2]
                self.assertEqual({з.рядок["id"] for ряд in знайдені for з in ряд}, є)

    def test_назване_стилісткою_доповнення(self):
        добір = SimpleNamespace(види_докупити=None, види_продажу=(), відмови=({"речі": [{"material.what": ["leather"]}]}, ()))
        for матеріал, стан, словом in (("leather", "no_pool_match", False), ("lace", "not_in_catalogue", True)):
            група, = додатки.потреби(добір, [{"kind": "gloves", "name": "рукавички", "must_match": {"material": матеріал}}])
            self.assertEqual((група.стан, група.словом), (стан, словом))


class ДеВоноВРечі(unittest.TestCase):
    """«Колеться» — тканина й те, що торкається шкіри; «алергія, взагалі без» — жодної частини, а чого крамниця не
    назвала, того не знаємо (рішення менеджера 26.12)."""

    def test_частини(self):
        пальто = "place outer layer | kind coat"
        for склад, колеться, взагалі in (
                ((("shell", "wool"),), Збіг.ТАК, Збіг.ТАК),
                ((("shell", "cotton"), ("lining", "wool")), Збіг.ТАК, Збіг.ТАК),
                ((("shell", "cotton"), ("lining", "viscose"), ("filling", "wool")), Збіг.НІ, Збіг.ТАК),
                ((("shell", "cotton"), ("lining", "viscose"), ("trim", "wool")), Збіг.НЕ_ЗНАЄМО, Збіг.ТАК),
                ((("shell", "cotton"),), Збіг.НІ, Збіг.НЕ_ЗНАЄМО),
                ((("shell", "cotton", 70), ("lining", "viscose")), Збіг.НЕ_ЗНАЄМО, Збіг.НЕ_ЗНАЄМО),
                ((("shell", "cotton"), ("lining", "viscose", 60)), Збіг.НІ, Збіг.НЕ_ЗНАЄМО),
                ((("shell", "cotton"), ("lining", "viscose"), ("trim", "silk", 60)), Збіг.НІ, Збіг.НЕ_ЗНАЄМО),
                ((("shell", "cotton"), ("shell", "linen"), ("lining", "viscose")), Збіг.НІ, Збіг.НІ),
                ((), Збіг.НЕ_ЗНАЄМО, Збіг.НЕ_ЗНАЄМО)):
            with self.subTest(склад=склад):
                запис = читати(_рядок("р", "верхній_шар", пальто, **_склад(*склад))).запис
                self.assertEqual((порушує(запис, "речі", {"composition": ["wool"]}),
                                  порушує(запис, "речі", {"composition": ["wool"], **СКРІЗЬ_ТАК})), (колеться, взагалі))

    def test_невідомий_утеплювач_може_бути_пухом_і_без_складу_верху(self):
        """Рецензія #7441: мовчання крамниці про тканину верху ховало питання про утеплювач."""
        пуховик = "place outer layer | kind puffer\nmaterial padding; where inside"
        for крамниця, пух in (({}, Збіг.НЕ_ЗНАЄМО), (_склад(("shell", "polyester")), Збіг.НЕ_ЗНАЄМО),
                              (_склад(("filling", "polyester")), Збіг.НІ), ({"наповнювач": "synthetic"}, Збіг.НІ),
                              ({"наповнювач": "down"}, Збіг.ТАК)):
            запис = читати(_рядок("р", "верхній_шар", пуховик, **крамниця)).запис
            self.assertIsNotNone(запис)
            for скрізь in ({}, СКРІЗЬ_ТАК):
                with self.subTest(крамниця=крамниця, скрізь=скрізь):
                    self.assertEqual(порушує(запис, "речі", {"composition": ["down"], **скрізь}), пух)

    def test_картка_каже_про_яку_частину_не_знаємо(self):
        запис = читати(_рядок("р", "верхній_шар", "place outer layer | kind coat", **_склад(("shell", "cotton")))).запис
        self.assertEqual(умови_речі.тема(запис, "речі", {"composition": ["wool"], **СКРІЗЬ_ТАК}), "склад підкладки")

    def test_скрізь_без_матеріалу_нічого_не_знімає(self):
        self.assertIs(порушує(читати(_річ("р")).запис, "речі", СКРІЗЬ_ТАК), Збіг.НІ)


class ДеньПсуєРіч(unittest.TestCase):
    ДУБЛЯНКА = "place outer layer | kind coat | rain and snow gets ruined\nmaterial suede; where outside"

    def _вологе(self, запис, опади, бажання=(), **день):
        річ = річ_запису(запис)
        д = під_день.День(погода="cold", опади=опади, бажання=бажання, **день)
        осі = під_день.судити(річ, д).свідчення
        return next((осі[в][:2] for в in ("K-WEA-05", "K-WEA-08", "K-WEA-01-M") if в in осі), None)

    def test_замшевий_верхній_шар(self):
        """Сухий сніг — застереження з дією; дощ — умова; мокрий сніг і злива — лише на її прохання."""
        замшу = ({"source": "wishes", "her_wish": {"material.what": ("suede",)}},)
        for опади, непогода, просила, чекаємо in (
                ("snow", None, (), ("так", "suede_in_dry_snow")), ("rain", None, (), ("так", "pile_on_wet_road")),
                ("sleet", None, (), ("не", "pile_on_wet_road")), ("sleet", None, замшу, ("так", "pile_on_wet_road")),
                ("downpour", "downpour", (), ("не", "pile_on_wet_road")),
                ("downpour", "downpour", замшу, ("так", "pile_on_wet_road")), ("none", None, (), None)):
            with self.subTest(опади=опади, просила=bool(просила)):
                self.assertEqual(self._вологе(self.ДУБЛЯНКА, опади, просила, непогода=непогода), чекаємо)

    def test_що_псується_від_води_на_картці_або_не_радиться(self):
        for місце, вирок in (("shoes | kind pumps", ("не", "not_protected_from_wet")),
                             ("bag | kind clutch", ("не", "not_protected_from_wet")),
                             ("outer layer | kind cardigan", ("так", "ruined_when_wet")),
                             ("headwear | kind beret", ("так", "ruined_when_wet")),
                             ("scarf | kind square scarf", ("так", "ruined_when_wet"))):
            for опади in ("rain", "snow", "sleet", "downpour"):
                with self.subTest(місце=місце, опади=опади):
                    self.assertEqual(self._вологе(f"place {місце} | rain and snow gets ruined\nmaterial velvet; where outside",
                                                  опади), вирок)

    def test_її_точний_вибір_лишається_і_картка_каже(self):
        своя = ({"source": "named_items", "name": "р", "item_id": "р", "her_wish": {}},)
        вирок = self._вологе("place shoes | kind pumps | rain and snow gets ruined\nmaterial velvet; where outside", "rain", своя)
        self.assertEqual(вирок, ("так", "not_protected_from_wet"))
        self.assertIn(вирок[1], під_день.УМОВИ)

    def test_кожна_умова_має_слова_для_неї(self):
        for код in ("suede_in_dry_snow", "ruined_when_wet"):
            self.assertEqual(set(картка.слова_знахідки(код, {})), {"причина", "дія"})

    def test_під_іншим_верхнім_шаром_застерігати_нема_про_що(self):
        from ядро.правила_речі import ЗА_СКЛАДОМ

        кардиган = річ_запису("place outer layer | kind cardigan | rain and snow gets ruined", "к")
        пальто = річ_запису("place outer layer | kind coat", "п")
        накрито = ЗА_СКЛАДОМ["K-WEA-01-M"]
        self.assertIsNone(накрито(кардиган, {}, [кардиган, пальто]))
        self.assertEqual(накрито(кардиган, {}, [кардиган]), {})
        self.assertEqual(накрито(пальто, {}, [кардиган, пальто]), {})

    def test_низ_закриває_лише_верхній_шар_не_коротший_за_нього(self):
        """Рецензія #7441: куртка до талії прибирала застереження оксамитових штанів до щиколотки."""
        from ядро.правила_речі import ЗА_СКЛАДОМ

        накрито = ЗА_СКЛАДОМ["K-WEA-01-M"]
        верхні = {край: річ_запису(f"place outer layer | kind coat{край and ' | hem ' + край}", "п")
                  for край in ("waist", "below calf", "")}
        for низ, закриває in (("place bottom | kind trousers | hem ankle", ()),
                              ("place bottom | kind midi skirt | hem below knee | material suede", ("below calf",)),
                              ("place dress | kind dress | hem knee / below knee", ("below calf",)),
                              ("place dress | kind dress | hem ?", ())):
            for край, верхній in верхні.items():
                with self.subTest(низ=низ, край=край):
                    річ = річ_запису(низ + " | rain and snow gets ruined", "н")
                    self.assertEqual(накрито(річ, {}, [річ, верхній]), None if край in закриває else {})

    def test_суд_однієї_речі_каже_про_сніг(self):
        вирок = суд.судити_річ(читати(_рядок("р", "верхній_шар", self.ДУБЛЯНКА)), _день(опади="snow", смуга_погоди="cold"), {})
        заява, = (з for з in вирок.заяви if з.код == "suede_in_dry_snow")
        self.assertEqual(заява.значення["ремонт"], "shake_off_snow_then_dry_and_brush")


if __name__ == "__main__":
    unittest.main()
