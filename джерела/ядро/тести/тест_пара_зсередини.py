"""З чого пара всередині й зовні — теж її відмова (перевірка десяти жінок 26.12, #7448, #5652): веганка дістала черевики на
шкіряній підкладці з порадою «не взувай», а «тільки натуральні тканини» — чоботи «Стрейч, натуральна замша»."""
import json
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

import параметри_крамниці
from ядро import записи_таблиці, запит, пошук_покупки, протокол, розбір, рядок_запису, умови_речі
from ядро.річ import читати
from ядро.річ_таблиці import КОД_ПАРИ, Крамниця
from ядро.тести import обвязка
from ядро.тести.записи_проб import збережений, місце_слота
from ядро.тести.тест_н2 import _запис
from ядро.тести.тест_н3 import _складач
from ядро.умови_речі import Збіг, порушує, тема

_НАТУРАЛЬНІ_ШКІРИ = {"material.what": ["leather", "patent leather", "suede", "shearling"], "origin": ["natural", "blend"]}
_ВЕГАНКА = dict(_НАТУРАЛЬНІ_ШКІРИ, **{"composition.where": ["any part"]})
_СИНТЕТИКА = {"composition": ["polyester", "polyamide", "acrylic"]}


def _матеріали(**параметри):
    факти = параметри_крамниці.факти({f"~{к.replace('_', ' ')}": в for к, в in параметри.items()}, "взуття")
    return факти.get("pair_materials", {}).get("значення")


def _пара(*коди, рядки="\nmaterial rubber; where outside", **решта):
    річ = читати(_запис("п", "взуття", назва="черевики", запис=збережений(f"place shoes | kind heeled ankle boots{рядки}")))
    return replace(річ.запис, крамниця=Крамниця(пара=коди, **решта))


class Читання(TestCase):
    def test_дві_картки_з_перевірки(self):
        self.assertEqual(_матеріали(Матеріал_верху="Лак", Внутрішнє_оздоблення="Шкіра"), ["lining leather"])
        self.assertEqual(_матеріали(Матеріал="Стрейч, Натуральна замша", Матеріал_підкладки="Натуральна шкіра"),
                         ["upper synthetic", "upper suede", "lining leather"])

    def test_частини_в_параметрі_складу(self):
        self.assertEqual(_матеріали(Склад="верх – замша; підкладка – байка; устілка – натуральна шкіра"),
                         ["upper suede", "lining textile", "insole leather"])

    def test_замінник_не_натуральне(self):
        for слово, код in (("еко-шкіра", "imitation_leather"), ("штучна шкіра", "imitation_leather"),
                           ("натур.шкіра", "leather"), ("єврохутро", "imitation_fur"), ("натуральне хутро", "fur"),
                           ("хутро", "fur_unnamed"), ("щось своє", "other")):
            with self.subTest(слово):
                self.assertEqual(_матеріали(Матеріал_підкладки=слово), [f"lining {код}"])

    def test_сітка_окремо_від_тканини(self):
        """28.12: крамниця пише «Текстиль - Сітка», а запис верху не мав, і код не бачив, що кросівки не для морозу."""
        for слово, коди in (("Текстиль - Сітка", ["upper mesh"]), ("Текстиль/Сітка", ["upper textile", "upper mesh"]),
                            ("Спилок-замша/нейлонова сітка", ["upper suede", "upper mesh", "upper polyamide"]),
                            ("текстиль (взуттєва сітка) + натуральна шкіра Premium", ["upper mesh", "upper leather"])):
            with self.subTest(слово):
                self.assertEqual(_матеріали(Матеріал=слово), коди)
        self.assertEqual(_матеріали(Підкладка="сітка;"), ["lining mesh"])
        self.assertIsNone(_матеріали(Верх="натуральна нубук з вставками з текстильної сітки."))

    def test_незнайоме_слово_про_верх_каже_запис(self):
        self.assertIsNone(_матеріали(Матеріал_верху="Лак"))
        self.assertIsNone(_матеріали(Матеріал_підкладки="без підкладки"))

    def test_запис_несе_матеріали_і_переживає_збереження(self):
        дані = Крамниця(пара=("lining leather",))
        self.assertEqual(Крамниця.з_json(json.loads(json.dumps(дані.в_json()))), дані)
        with self.assertRaises(ValueError):
            Крамниця(пара=("lining silk",))


class Повнота(TestCase):
    """Для якої стопи пара, пише крамниця: жінці з широкою стопою казали «про повноту нічого не відомо» (#7463)."""

    def _крамниця(self, **параметри):
        return записи_таблиці.крамниця({"факти_крамниці": параметри_крамниці.факти(параметри, "взуття")})

    def test_від_параметра_до_слів_стилістці(self):
        for параметри, коди, слова in (
                ({"~Повнота": "G (середня), H (широка)"}, ("medium", "wide"), ["for a medium or wide foot"]),
                ({"~Повнота:": "Середня"}, ("medium",), ["for a medium foot"]),
                ({"Повнота": "N (вузька)"}, ("narrow",), ["for a narrow foot"]),
                ({"~Повнота взуття": "Стандартне"}, ("medium",), ["for a medium foot"]),
                ({"~Повнота": "регулюється шнурівкою"}, (), []),
                ({"~Повнота": "Широка", "~Повнота взуття": "Вузьке"}, (), [])):
            with self.subTest(параметри):
                к = self._крамниця(**параметри)
                self.assertEqual((к.повнота, рядок_запису.слова_крамниці(к)), (коди, слова))
                self.assertEqual(Крамниця.з_json(json.loads(json.dumps(к.в_json()))), к)

    def test_пошук_читає_повноту_разом_із_описом(self):
        self.assertEqual(пошук_покупки.слова_читачеві(_пара(повнота=("wide",))), "shop: for a wide foot")
        self.assertEqual(пошук_покупки.слова_читачеві(_пара()), "")


class Розмірність(TestCase):
    """«Модель маломірить» пише крамниця, а розмір радили так, ніби цього не сказано."""

    def _крамниця(self, місце, **параметри):
        return записи_таблиці.крамниця({"факти_крамниці": параметри_крамниці.факти(параметри, місце)})

    def test_від_параметра_до_слів_стилістці(self):
        for параметри, код, слова in (
                ({"~Відповідність розміру": "Модель маломірить"}, "small", ["runs small"]),
                ({"~Відповідність розміру": "Дана модель йде розмір на розмір"}, "true", ["true to size"]),
                ({"~Відповідність розміру": "Якраз"}, "true", ["true to size"]),
                ({"~Розмір S": "більшомірить"}, "large", ["runs large"]),
                ({"~Розмірний ряд": "36–41. Модель маломірна — рекомендуємо обирати на розмір більше."}, "small", ["runs small"]),
                ({"~Розмір XS": "співпадає розміру", "~Розмір M": "маломірить"}, None, []),
                ({"~Відповідність розміру": "Модель не маломірить"}, None, []),
                ({"~Розмір": "38"}, None, []),
                ({"~Відгук": "маломірить"}, None, [])):
            with self.subTest(параметри):
                к = self._крамниця("сукня", **параметри)
                self.assertEqual((к.розмірність, рядок_запису.слова_крамниці(к)), (код, слова))
                self.assertEqual(Крамниця.з_json(json.loads(json.dumps(к.в_json()))), к)

    def test_посадка_поруч_із_розмірами_в_пошуку_й_у_показаної_речі(self):
        запис = _пара(повнота=("medium",), розмірність="small", розміри=(38, 39))
        self.assertEqual(пошук_покупки.рядок_речі(запис)["shop_fit"], "for a medium foot; runs small")
        self.assertNotIn("shop_fit", пошук_покупки.рядок_речі(_пара()))
        річ = читати(_запис("п", "взуття", назва="черевики", запис=збережений("place shoes | kind heeled ankle boots")))
        self.assertEqual(запит.мірки_для_опису(replace(річ, запис=запис))["shop_fit"], "for a medium foot; runs small")
        self.assertNotIn("shop_fit", запит.мірки_для_опису(річ))


class Відмови(TestCase):
    def _збіг(self, запис, умова, збіг, про=None):
        self.assertIs(порушує(запис, "речі", умова), збіг)
        if про:
            self.assertEqual(тема(запис, "речі", умова), про)

    def test_шкіра_всередині(self):
        for умова in (_ВЕГАНКА, _НАТУРАЛЬНІ_ШКІРИ):
            for коди, збіг in ((("lining leather",), Збіг.ТАК), (("lining textile", "insole leather"), Збіг.ТАК),
                               (("lining textile",), Збіг.НІ), (("lining imitation_leather",), Збіг.НІ),
                               (("lining textile", "insole other"), Збіг.НЕ_ЗНАЄМО)):
                with self.subTest(умова=умова, коди=коди):
                    self._збіг(_пара(*коди), умова, збіг)
        self._збіг(_пара(), _ВЕГАНКА, Збіг.НЕ_ЗНАЄМО, "матеріал підкладки")

    def test_шкіряна_підошва_лише_коли_шкіри_не_має_бути_ніде(self):
        запис = _пара("lining textile", підошва=("leather",))
        self._збіг(запис, _ВЕГАНКА, Збіг.ТАК)
        self._збіг(запис, _НАТУРАЛЬНІ_ШКІРИ, Збіг.НІ)

    def test_хутро_без_слова_чи_справжнє(self):
        хутро = {"material.what": ["fur", "shearling"], "origin": ["natural", "blend"]}
        for код, збіг in (("fur", Збіг.ТАК), ("shearling", Збіг.ТАК), ("fur_unnamed", Збіг.НЕ_ЗНАЄМО), ("imitation_fur", Збіг.НІ)):
            with self.subTest(код):
                self._збіг(_пара(f"lining {код}", наповнювач="fur"), хутро, збіг)

    def test_стрейч_синтетика(self):
        self._збіг(_пара("upper synthetic", "upper suede", "lining leather"), _СИНТЕТИКА, Збіг.ТАК)
        self._збіг(_пара("upper suede", "lining leather"), _СИНТЕТИКА, Збіг.НІ)
        self._збіг(_пара("upper suede", "lining textile"), _СИНТЕТИКА, Збіг.НЕ_ЗНАЄМО, "матеріал підкладки")
        self._збіг(_пара("upper synthetic", "lining leather"), {"composition": ["acrylic"]}, Збіг.НЕ_ЗНАЄМО)
        self._збіг(_пара("lining wool"), {"composition": ["wool"]}, Збіг.ТАК)

    def test_замша_без_слова_чи_справжня(self):
        """Про замінник крамниця каже сама, тож мовчання про замшу взуття — не рівні шанси; про сумку лишається «не знаємо»."""
        замша = "\nmaterial suede; where outside\norigin suede ?"
        self._збіг(_пара("lining textile", рядки=замша), _ВЕГАНКА, Збіг.МЕЖА)
        self._збіг(_пара("upper imitation_leather", "lining textile", рядки=замша), _ВЕГАНКА, Збіг.НЕ_ЗНАЄМО)

    def test_замінник_коли_відмова_саме_від_нього(self):
        """«Ні штучної шкіри»: еко-шкіра верху — її відмова, натуральна — ні."""
        штучна = {"material.what": ["leather"], "origin": ["imitation"]}
        self._збіг(_пара("upper leather", "lining imitation_leather"), штучна, Збіг.ТАК)
        self._збіг(_пара("upper leather", "lining leather"), штучна, Збіг.НІ)

    def test_запис_вагається_між_шовком_та_іншим(self):
        """Сумка з перевірки: «атлас чи спортивна тканина», складу крамниця не дала."""
        сумка = читати(_запис("с", "сумка", запис=збережений("place bag | kind bag\nmaterial satin or silk / technical sports; where outside")))
        self._збіг(сумка.запис, {"composition": ["silk"], "composition.where": ["any part"]}, Збіг.НЕ_ЗНАЄМО)

    def test_кожен_матеріал_пари_має_опис(self):
        self.assertEqual({м for _, м in КОД_ПАРИ.values()}, set(умови_речі.ДАНІ["матеріал_пари"]))


@patch.dict(запит.ДОБІР, скласти=1)   # стенд відповідає одним образом
class ЗнахідкаОпису(TestCase):
    """Річ, у якій етап опису побачив відмовлене, з образу йде: її міняє код, а картка пари не застерігає."""

    def _зібрати(self, назвати, взуття=("ч-1", "ч-2"), відмови=({"material.what": ["fur"]},), її=()):
        каталог = [_запис(ід, слот, назва=вид, запис=збережений(f"place {місце_слота(слот)} | kind {вид}{ще}"))
                   for ід, слот, вид, ще in (
                       ("ж-1", "сукня", "dress", "\nmaterial woven cotton or viscose; where outside"),
                       ("с-1", "сумка", "bag", "\nmaterial leather; where outside"),
                       *((ід, "взуття", "pumps", "\nmaterial leather; where outside, inside\ndetails none") for ід in взуття))]
        описи = []

        def відповідь(з):
            if з["вид"] == "заміна":
                тіло = json.loads(з["модель"]["messages"][0]["content"])
                self.assertEqual([р["why"] for р in тіло["replacement"]["refused"]], [["against_her_refusal"]])
                к = тіло["candidates"]["cols"].index("n")
                return {"текст": json.dumps({"item": тіло["candidates"]["rows"][0][к]})}
            if з["вид"] not in ("опис", "текст_картки"):
                return _складач(з)
            тіло = json.loads(з["модель"]["messages"][0]["content"])
            факти = тіло["facts"]
            описи.append(тіло)
            речі = [н for н, ф in факти.items() if ф["state"] == "item"]
            назвати_зараз = [н for н in речі if факти[н].get("slot") == "shoes"] if len(описи) <= назвати else []
            return {"текст": json.dumps({
                "text": [{"about": речі, "says": "Ці речі я поєднала для твого дня."}],
                "advice": [{"about": речі[:1], "says": "Застебни її на всі ґудзики."}],
                **({розбір.ПРОТИ_ВІДМОВ: [*назвати_зараз, "f999"]}
                   if розбір.ПРОТИ_ВІДМОВ in тіло["answer_schema"]["properties"] else {})}, ensure_ascii=False),
                "фото": [ф["n"] for ф in з.get("фото", ())]}

        вхід = обвязка.вхід_с5(розмова="пара", каталог=каталог,
                               гардероб=[{"id": ід, "catalog": True} for ід in її], модель={"мова_картки": "uk", "вікно": 200_000},
                               факти={"подія": "everyday", **({"відмови": {"речі": list(відмови)}} if відмови else {})})
        в, журнал = обвязка.прогнати(протокол, вхід, відповідь)
        self.картки = {к["рука"]: к for к in в["картки"]}
        return self.картки.get(1), описи, в["звіт"]

    @staticmethod
    def _іди(картка):
        return [р["ід"] for р in картка["речі"]]

    def test_назване_міняє_код(self):
        картка, _, звіт = self._зібрати(1)
        слід, = [з for з in звіт if з.get("заява") == "against_her_refusal" and з["рука"] == 1]
        self.assertIsNone(картка["збій"])
        self.assertNotIn(слід["річ"], self._іди(картка))
        self.assertTrue({"ч-1", "ч-2"} & set(self._іди(картка)))

    def test_дві_руки_міняють_водночас(self):
        """Жива збірка 26.12: опис назвав річ у двох образах, обидві заміни мали один ключ, і збір лишився без карток."""
        _, _, звіт = self._зібрати(2)
        зняте = {з["рука"]: з["річ"] for з in звіт if з.get("заява") == "against_her_refusal"}
        self.assertEqual(set(зняте), {1, 2})
        self.assertEqual({рука: к["збій"] for рука, к in self.картки.items()}, dict.fromkeys((1, 2, 3, 4)))
        for рука, річ in зняте.items():
            self.assertNotIn(річ, self._іди(self.картки[рука]))

    def test_заміни_нема_каже_код(self):
        картка, _, _ = self._зібрати(9, взуття=("ч-1",))
        self.assertIn("ч-1", self._іди(картка))
        self.assertTrue(any("від чого ти відмовилась" in р["текст"] for р in картка["речення"]["unknown"]))

    def test_її_власну_річ_не_міняємо_а_кажемо(self):
        """Пара з її гардероба: заміна є, та цю річ вона купила сама."""
        картка, _, звіт = self._зібрати(9, її=("ч-1", "ч-2"))
        self.assertTrue({"ч-1", "ч-2"} & set(self._іди(картка)))
        self.assertFalse([з for з in звіт if з.get("заява") == "against_her_refusal" and з["рука"] == 1])
        self.assertTrue(any("від чого ти відмовилась" in р["текст"] for р in картка["речення"]["unknown"]))

    def test_без_відмов_не_питаємо(self):
        _, описи, _ = self._зібрати(0, відмови=())
        self.assertTrue(описи)
        for тіло in описи:
            self.assertNotIn(розбір.ПРОТИ_ВІДМОВ, тіло["answer_schema"]["properties"])
