"""Колір губ із запису форми ж3 с7 (Ядро_ПоляФормиВСитуації) у вироку, ремонті та картці."""
import json
from dataclasses import replace
from unittest import TestCase

from реєстр_константи import C

from ядро.барви_складу import барви_запису, типова_точка
from ядро.вимір_кольору import de00, hx
from ядро.відтінки import ВІДТІНКИ
from ядро.готові_палітри import блок_кольору
from ядро import величини, запит, картка, пул, розбір, суд, під_день
from ядро.величини import макіяж
from ядро.поняття import Ситуація, Факт
from ядро.тести.записи_проб import річ_запису
from ядро.тести.тест_н2 import _запис, _збір
from ядро.тести.тест_слова_барви import _записана

КОД = "large_item_repeats_makeup_colour"
ГУБИ = "#b0203a"


class КолірГуб(TestCase):
    def setUp(self):
        self.день = Ситуація(1, {"макіяж": Факт({"рівень": "noticeable", "губи": ГУБИ}, "форма")})
        рядки = [_запис(ід, слот) for ід, слот in (("а", "верх"), ("б", "низ"), ("в", "сумка"),
                                                    ("г", "верх"), ("д", "верх"))]
        кандидати = пул.зібрати(Ситуація(1), 1, 37, рядки)
        self.номери = {р.ід: н for н, р in кандидати.записи.items()}
        self.кандидати = кандидати

    def _вимір(self, річ, lab):
        return replace(річ, поля={**річ.поля, "колір": Факт({"lab": lab}, "фото")})

    def test_збіг_за_виміром_доходить_до_стилістки_й_речення(self):
        губи = hx(ГУБИ)
        # Те саме око назве сусіднім відтінком те, що світліше на крок кольору; похибка фото й екрана менша за нього.
        поруч, майже = (губи[0] + 14, *губи[1:]), (губи[0] + 4, *губи[1:])
        записи = {н: self._вимір(р, поруч if р.ід in ("б", "г") else майже) if р.ід != "д" else р
                  for н, р in self.кандидати.записи.items()}
        вибір = replace(self.кандидати, записи=записи)
        образ, = розбір.прочитати(_збір(вибір, "а", "б", "в"), "складання", вибір)
        вирок = суд.судити(образ, self.день, вибір, {})
        заяви = [з for з in вирок.заяви if з.код == КОД]
        self.assertEqual(len(заяви), 1)
        заява, = заяви
        self.assertEqual(заява.речі, (self.номери["а"],))
        ремонт = запит.запит("ремонт", вибір, self.день, {}, образи=(образ,), вироки={образ.ід: вирок}, без_фото=True)
        тіло = json.loads(ремонт.модель["messages"][0]["content"])
        рядок, = [з for з in тіло["verdict"][0]["findings"] if з["code"] == КОД]
        self.assertEqual(рядок["values"], {"zone": "lips"})
        варіанти = тіло["fixes"][рядок["repair_ref"]] if "repair_ref" in рядок else рядок["repair"]
        self.assertEqual(варіанти, [{"item": self.номери["а"], "options": [self.номери["г"]]}])
        показ = картка.зібрати(образ, вирок, None, вибір, (), ситуація=self.день)
        текст, = [з["для_неї"] for з in показ.заяви_картки if з["код"] == КОД]
        self.assertIn("колір губ", текст["причина"])
        self.assertIn("відтінок губ", текст["дія"])
        self.assertFalse(any(з.код == КОД for з in суд.судити(образ, Ситуація(1), вибір, {}).заяви))

    def test_той_самий_блок_відтінку_що_й_губи(self):
        """Запис речі каже колір блоком: тотожність — блок губ, сусідній відтінок того самого тону дозволено.

        Губи тут — `vivid_red`: самі слова запису, без виміру, називають саме цей блок і жоден інший."""
        губи = Факт({"рівень": "noticeable", "губи": ВІДТІНКИ["vivid_red"]["hex"]}, "форма")
        день = під_день.день(Ситуація(1, {"макіяж": губи}))
        низ, шар = _записана("низ", "black"), _записана("верхній_шар", "black")
        for назва, речі, збіг, невідомо in (
                ("той самий", (_записана("верх", "vivid_red"), низ), {"верх-vivid_red"}, False),
                ("сусідній", (_записана("верх", "deep_red"), низ), set(), False),
                ("сумка не велика", (_записана("верх", "black"), низ, _записана("сумка", "vivid_red")), set(), False),
                ("під пальтом, чи видно — не сказано", (_записана("верх", "vivid_red"), низ, шар), set(), True)):
            with self.subTest(назва):
                заяви, невідомі = макіяж.причини(речі, день)
                self.assertEqual({ід for _, _, іди, _ in заяви for ід in іди}, збіг)
                self.assertEqual(КОД in невідомі, невідомо)
        self.assertFalse(макіяж.мовчить(КОД, _записана("верх", "deep_red")))

    def test_без_виміру_вистачає_слова_чий_блок_містить_губи(self):
        """т6 §3.8: без точки фото досить слова. Слова пудрової рожевої означають і `dark_purplish_pink`, та вужчої назви
        в них нема, тож збіг — лише коли їхня середина ближча до губ за крок кольору."""
        верх = _записана("верх", "dark_purplish_pink")
        барва, = барви_запису(верх)
        self.assertIsNone(барва.lab)
        self.assertGreater(len(барва.коди), 1)
        for губи, збіг in (("#aa7a8e", True), ("#d3859e", False)):
            self.assertEqual(блок_кольору(губи), "dark_purplish_pink")
            self.assertIs(de00(hx(губи), типова_точка(барва)) < C["крок_ΔE00"], збіг)
            день = під_день.день(Ситуація(1, {"макіяж": Факт({"рівень": "noticeable", "губи": губи}, "форма")}))
            заяви, _ = макіяж.причини((верх, _записана("низ", "black")), день)
            self.assertEqual([іди for _, _, іди, _ in заяви], [[верх.ід]] if збіг else [])

    def test_строката_річ_губ_не_повторює(self):
        """Квіти на всю сукню, помітні іншим кольором, — це візерунок, а не барва губ; дрібка чи вишивка в одному місці — ні."""
        день = під_день.день(Ситуація(1, {"макіяж": Факт({"рівень": "noticeable", "губи": "#cfa5b2"}, "форма")}))
        тло = "place top\nc base, main, pink, light, muted, cool: dusty powder pink\n"
        for назва, далі, збіг in (
                ("гладка", "", True),
                ("квіти", "c pattern, noticeable, green, dark, clear, cool: leaf green\n"
                          "pattern what floral; size medium; contrast sharp; where all over", False),
                ("дрібні квіти", "c pattern, small, green, dark, clear, cool: leaf green\n"
                                 "pattern what floral; size small; contrast sharp; where all over", True),
                ("одна вишивка", "c pattern, noticeable, green, dark, clear, cool: leaf green\n"
                                 "pattern what floral; size medium; contrast sharp; where one spot", True)):
            верх = річ_запису(тло + далі, "верх")
            with self.subTest(назва):
                заяви, _ = макіяж.причини((верх, _записана("низ", "black")), день)
                self.assertEqual([іди for _, _, іди, _ in заяви], [[верх.ід]] if збіг else [])

    def test_без_виміру_збіг_за_назвою_й_близькою_точкою(self):
        """Вишнева сукня до вишневих губ, хоч запис зве її блоком поруч; інша назва чи далека точка слова — ні. Слова
        кольорів — такі, якими каталог зве ці речі."""
        for губи, назва, слова, збіг in (
                ("#870b31", "deep cherry red", "red, medium / dark, clear, cool / neutral", True),
                ("#870b31", "deep plum red", "red, dark, clear, cool / neutral", False),
                ("#870b31", "bright cherry red", "red, medium, vivid, cool", False),
                ("#c22138", "bright true red", "red, medium, vivid, warm", True),
                ("#7b1e2b", "deep wine burgundy", "red, dark, muted, warm", True),
                ("#b44873", "rich true red", "red, medium, vivid, cool", False),
                ("#c0202f", "warm coral red", "red, medium, vivid, warm", False),
                ("#cb6d43", "burnt terracotta orange", "orange, medium, clear, warm", True),
                ("#cb6d43", "bright tangerine orange", "orange, medium, clear, warm", False),
                ("#956570", "dusty rose pink", "pink, medium, muted, cool", False),
                ("#6a4532", "cocoa brown", "brown, dark, muted, warm", True),
                ("#6a4532", "warm camel brown", "brown, medium, muted, warm", False),
                ("#aa164d", "bright scarlet red", "red, medium, vivid, neutral", False),
                ("#cfa5b2", "dusty powder pink", "pink, light, muted, cool", True),
                ("#cfa5b2", "pale powder pink", "pink, very light, muted, warm", False)):
            день = під_день.день(Ситуація(1, {"макіяж": Факт({"рівень": "noticeable", "губи": губи}, "форма")}))
            верх = річ_запису(f"place top\nc base, main, {слова.split(',')[0]}, {слова}: {назва}", "верх")
            with self.subTest(губи=губи, назва=назва, коди=барви_запису(верх)[0].коди):
                заяви, _ = макіяж.причини((верх, _записана("низ", "black")), день)
                self.assertEqual([іди for _, _, іди, _ in заяви], [[верх.ід]] if збіг else [])

    def test_непевний_колір_не_дає_збігу(self):
        from ядро.поняття import НЕ_ПЕВНИЙ

        річ = self.кандидати.записи[self.номери["а"]]
        for колір in (Факт(НЕ_ПЕВНИЙ, "фото", межі={"відтінки": ("strong_red", "deep_red")}),
                      Факт(НЕ_ПЕВНИЙ, "фото", межі={"lab": hx(ГУБИ)})):
            with self.subTest(колір=колір):
                р = replace(річ, поля={**річ.поля, "колір": колір})
                причини, _, невідомі = величини._причини([р], під_день.день(self.день))
                self.assertNotIn(КОД, причини)
                self.assertIn(КОД, невідомі)
