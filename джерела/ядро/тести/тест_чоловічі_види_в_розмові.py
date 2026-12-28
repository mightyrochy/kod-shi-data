"""Чоловік називає в розмові речі словами своєї таблиці — «хочу смокінг», «без чиносів», «під запонки», — і вони діють
(#7493, крок 2). Для жінки договір той самий."""
import json
import unittest

import мовний_шар
from читання_запису import прочитати
from ядро import договір_розмови, питання_речі, пошук_покупки, протокол, ситуація, слова_умов, умови_речі, читач
from ядро.збережений_день import _чинний
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.умови_речі import Збіг, звірити, порушує

ЙОГО, ЇЇ = питання_речі.ЧОЛОВІЧА.РЕДАКЦІЯ, питання_речі.РЕДАКЦІЯ


def річ(рядки, редакція=ЙОГО):
    return прочитати(рядки, редакція)


def _записане(стать, репліка, **поля):
    """Поля відповіді моделі, як їх прийняло ядро: (прийняті, відкинуті)."""
    слова = договір_розмови.слова_її([{"хто": "вона", "текст": репліка}])
    факти = dict.fromkeys(договір_розмови.схема()["properties"]["facts"]["required"])
    відповідь = {"reply": "Добре.", "facts": факти, "app_action": {"intent": "not_requested"}, **поля}
    прочитане = читач.читати(json.dumps(відповідь, ensure_ascii=False), договір_розмови.межа(None, стать),
                             ситуація._Записи(слова, None, стать=стать))
    return прочитане.прийняті, [в.поле for в in прочитане.відкинуті]


class Договір(unittest.TestCase):
    def слова(self, стать):
        запис = договір_розмови.схема(стать=стать)["$defs"][договір_розмови.ЗАПИС_РЕЧІ]["properties"]
        return {ключ: set(опис["items"].get("enum", ())) for ключ, опис in запис.items()}

    def test_кожна_стать_має_слова_своєї_таблиці(self):
        її, його = self.слова(ЖІНКА), self.слова(ЧОЛОВІК)
        self.assertEqual({*його} - {*її}, {"shirt cuff", "shirt hem", "trousers held by"})
        self.assertFalse({"dinner jacket", "chinos", "derbies", "neckwear"} & {с for сс in її.values() for с in сс})
        self.assertLessEqual({"dinner jacket", "suit", "chinos", "derbies", "bow tie"}, його["kind"])
        self.assertEqual(договір_розмови.схема(), договір_розмови.схема(стать=ЖІНКА))

    def test_кожне_слово_має_назву_на_картці(self):
        for ключ, слова in умови_речі.УСІ_СЛОВА.items():
            for слово in слова:
                self.assertTrue(слова_умов.умова({ключ: (слово,)}), (ключ, слово))


class ЙогоСлова(unittest.TestCase):
    def test_костюм_йому_без_спідниці(self):
        """#7493: «костюм не хочу» картка дня казала йому як «костюм, костюм зі спідницею»."""
        решта = ("skirt suit", "dinner suit")
        self.assertEqual(слова_умов.умова({"kind": ("suit", *решта)}), "костюм, смокінг")
        self.assertEqual(слова_умов.умова({"kind": ("trouser suit", *решта)}),
                         "брючний костюм, костюм зі спідницею, смокінг")

    def test_бажання_відмова_й_названа_річ_записуються(self):
        прийняті, відкинуті = _записане(
            ЧОЛОВІК, "хочу смокінг без чиносів і моя краватка",
            wishes=[{"record": {"kind": ["dinner jacket"]}, "words": [1, 2]}],
            refusals=[{"kind": "item", "record": {"kind": ["chinos"]}, "words": [3, 4]}],
            named_items=[{"record": {"kind": ["necktie"]}, "hers": "yes", "words": [6, 7]}])
        self.assertEqual(відкинуті, [])
        self.assertEqual(прийняті["wishes"].значення, ({"kind": ("dinner jacket",)},))
        self.assertEqual(прийняті["refusals"][0], {"речі": [{"kind": ("chinos",)}]})
        self.assertEqual(прийняті["named_items"][0].запис, {"kind": ("necktie",), "place": ("neckwear",)})

    def test_у_жінки_краватка_лишається_шарфом_а_його_слів_нема(self):
        прийняті, _ = _записане(ЖІНКА, "хочу краватку", wishes=[{"record": {"kind": ["necktie"]}, "words": [1, 2]}])
        self.assertEqual(прийняті["wishes"].значення, ({"kind": ("necktie",)},))
        _, відкинуті = _записане(ЖІНКА, "хочу чиноси", wishes=[{"record": {"kind": ["chinos"]}, "words": [1, 2]}])
        self.assertTrue(відкинуті)

    def test_краватка_поруч_з_іншою_річчю_не_звужує_місця(self):
        self.assertEqual(умови_речі.з_місцем({"without": [{"kind": ["necktie", "buckle belt"]}]}, ЧОЛОВІК),
                         {"without": [{"kind": ["necktie", "buckle belt"], "place": ["belt", "neckwear"]}]})

    def test_річ_з_його_слів_стоїть_на_своєму_місці(self):
        for умови, місце, вид in (({"kind": ("derbies",)}, "shoes", "derbies"),
                                  ({"kind": ("necktie",), "place": ("neckwear",)}, "neckwear", "necktie")):
            with self.subTest(вид=вид):
                запис = умови_речі.з_її_слів(умови)
                self.assertEqual((запис["place"].точні, запис["kind"].точні), ((місце,), (вид,)))
                self.assertIs(звірити(запис, умови), Збіг.ТАК)

    def test_збережений_день_із_його_словами_чинний(self):
        self.assertTrue(_чинний({"kind": ["dinner jacket"], "shirt cuff": ["for cufflinks"]}))


class Коментар(unittest.TestCase):
    """Коментар до картки перекладає міст, а вимоги з нього записує ядро — обидва його словами."""
    СЛОВА = "без дербі"
    ВИМОГИ = {"refusals": [{"kind": "item", "record": {"kind": ["derbies"]}, "words": [1, 2]}]}

    def міст(self, **вхід):
        return json.loads(мовний_шар.мова({"вхід": "verdict_comment", "слова": self.СЛОВА, "речі": [], **вхід}))

    def test_модель_бачить_його_слова_а_в_жінки_запит_той_самий(self):
        self.assertIn("derbies", self.міст(sex=ЧОЛОВІК)["промпт"])
        self.assertNotIn("derbies", self.міст(sex=ЖІНКА)["промпт"])
        self.assertEqual(self.міст(sex=ЖІНКА), self.міст())

    def test_відмова_доходить_до_дня(self):
        відповідь = json.dumps({"requirements": self.ВИМОГИ})
        внутрішня = self.міст(sex=ЧОЛОВІК, відповідь_моделі=відповідь)["внутрішня"]
        self.assertEqual(внутрішня["requirements"], self.ВИМОГИ)
        self.assertNotIn("requirements", self.міст(відповідь_моделі=відповідь)["внутрішня"])
        вихід = протокол.коментар({"розмова": "к", "ситуація": None, "дата": "2026-12-27", "репліки": [], "коментар": self.СЛОВА,
                                   "внутрішня": внутрішня, "sex": ЧОЛОВІК})
        self.assertIsNone(вихід["збій"])
        self.assertEqual(вихід["ситуація"]["сказала"]["відмови"]["межі"], {"речі": [{"kind": ["derbies"]}]})


class Звірка(unittest.TestCase):
    def test_назване_його_словом(self):
        випадки = (("place outer layer | kind dinner jacket", ЙОГО, {"kind": ["dinner jacket"]}, Збіг.ТАК),
                   ("place outer layer | kind dinner jacket", ЙОГО, {"kind": ["suit jacket"]}, Збіг.НІ),
                   ("place bottom | kind trousers", ЙОГО, {"kind": ["chinos"]}, Збіг.НІ),
                   ("place bottom | kind trousers", ЇЇ, {"kind": ["chinos"]}, Збіг.НЕ_ЗНАЄМО),
                   ("place top | kind shirt | shirt cuff for cufflinks", ЙОГО, {"shirt cuff": ["for cufflinks"]}, Збіг.ТАК),
                   ("place top | kind shirt", ЇЇ, {"shirt cuff": ["for cufflinks"]}, Збіг.НІ),
                   ("place bottom | kind trousers", ЙОГО, {"shirt cuff": ["for cufflinks"]}, Збіг.НІ))
        for рядки, редакція, умови, очікую in випадки:
            with self.subTest(рядки=рядки, умови=умови, редакція=редакція):
                self.assertIs(звірити(річ(рядки, редакція), умови), очікую)
                self.assertIs(порушує(річ(рядки, редакція), "речі", умови), очікую)

    def test_точніша_за_назване_річ_іде_після_названої(self):
        """«Краватку» виконує й метелик, але після краваток; відмову від краваток він теж порушує."""
        умови = {"kind": ["necktie"], "place": ["neckwear"]}
        self.assertIs(звірити(річ("place neckwear | kind necktie"), умови), Збіг.ТАК)
        self.assertIs(звірити(річ("place neckwear | kind bow tie"), умови), Збіг.МЕЖА)
        self.assertIs(звірити(річ("place bottom | kind chinos"), {"kind": ["trousers"]}), Збіг.МЕЖА)

    def test_без_шарфів_краватки_не_чіпає(self):
        self.assertIs(порушує(річ("place neckwear | kind necktie"), "речі", {"place": ["scarf"]}), Збіг.НІ)
        self.assertIs(порушує(річ("place scarf | kind long scarf"), "речі", {"place": ["scarf"]}), Збіг.ТАК)

    def test_костюм_це_комплект(self):
        self.assertTrue(умови_речі.про_комплект({"kind": ["suit"]}))
        self.assertTrue(умови_речі.про_комплект({"kind": ["dinner suit"]}))


class Пошук(unittest.TestCase):
    def test_знаходить_дербі_а_не_оксфорди(self):
        каталог = [{"id": ід, "слот": "взуття", "запис": {"редакція": ЙОГО, "рядки": f"place shoes | kind {вид}"}}
                   for ід, вид in (("д", "derbies"), ("о", "oxfords"))]
        точні, _, _ = пошук_покупки.знайти(каталог, {"record": {"kind": ["derbies"]}})
        self.assertEqual([з.рядок["id"] for з in точні], ["д"])

    def test_така_сама_тягне_його_слово(self):
        опис = пошук_покупки.схожа(річ("place shoes | kind derbies"), {"record": {"colours.family": ["brown"]}})
        self.assertEqual(опис["record"]["kind"], ["derbies"])


if __name__ == "__main__":
    unittest.main()
