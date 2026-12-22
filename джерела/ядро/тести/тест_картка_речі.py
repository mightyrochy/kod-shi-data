"""Картка речі: таблиця слів, читання відповіді й шлях запису до правил, назви та суду."""
import json
import unittest

from ядро import запис as З, картка_речі as К, записи_речей
from ядро.item_record import decode, encode
from ядро.назва_з_запису import назва
from ядро.річ import читати, частини

СУКНЯ = {"type": "dress", "colours": [{"name": "off-white", "share": 0.9, "on": "body"},
                                      {"name": "gold", "share": 0.1, "on": "metal"}],
         "wear_to": ["office", "celebration"], "fabric": ["satin"], "shine": "soft sheen", "pattern": ["plain"],
         "decoration": ["sequins"], "decoration_strength": "main feature", "length": "mid-calf", "sleeves": "straps",
         "neckline": "cowl", "bare": ["back", "high slit"], "fit": "close", "walking": "full"}


class КарткаРечі(unittest.TestCase):
    def прочитана(self, *картки):
        запис = К.запис("A dress.", К.прочитати(json.dumps({"items": list(картки)})))
        return читати(записи_речей.вкласти([{"id": "р", "слот": None, "фото": ["a"]}], {"р": К.розгорнути(запис)})[0])

    def test_кожне_слово_дає_правилам_значення_яке_вони_знають(self):
        службові = {"motif", "scale", "contrast", "placement", "bare", "details_scale"}
        for питання in К.ПИТАННЯ.values():
            for слово, опис in питання["слова"].items():
                for поле, значення in опис.get("факти", {}).items():
                    if поле in службові:
                        continue
                    if поле == "details" and isinstance(значення, str):
                        значення = [{"what": значення}]
                    with self.subTest(питання=питання["поле"], слово=слово, поле=поле):
                        self.assertIn(поле, З.ПОЛЯ)
                        if поле not in З.ВИВЕДЕНІ:
                            self.assertIsNone(З.поле_запису(поле, значення, "інше", повний=True)[1])
                            self.assertNotEqual("невідомо", З.поле_запису(поле, значення, "інше", повний=True)[0])

    def test_види_й_кольори_мають_місце_та_назву(self):
        for слово, опис in К.ПИТАННЯ["type"]["слова"].items():
            with self.subTest(слово=слово):
                self.assertIn(опис["факти"]["slot"], З.МІСЦЯ)
                if "kind" in опис["факти"]:
                    self.assertIn(опис["факти"]["slot"], З.місця_виду(опис["факти"]["kind"]))
        for слово in К.КОЛЬОРИ:
            with self.subTest(колір=слово):
                р = self.прочитана({"type": "coat", "colours": [{"name": слово, "share": 1, "on": "body"}]})
                self.assertTrue(назва(р)["н"].endswith("пальто"))
                self.assertNotEqual("пальто", назва(р)["н"])

    def test_запит_ставить_кожне_питання_й_кожне_слово(self):
        запит = К.запит_картки("A dress.")
        for поле, питання in К.ПИТАННЯ.items():
            self.assertIn(f"\n{поле} ({питання['скільки']})", запит)
            self.assertIn(" | ".join(питання["слова"]), запит)
        self.assertIn('"A dress."', запит)

    def test_зі_слів_жінки_колір_може_бути_незнаний(self):
        відповідь = json.dumps({"items": [{"type": "shirt", "fabric": ["linen"]}]})
        with self.assertRaises(ValueError):
            К.прочитати(відповідь)
        запис = К.розгорнути(К.запис("лляна сорочка", К.прочитати(відповідь, зі_слів=True)))
        р = читати(записи_речей.вкласти([{"id": "р", "слот": None, "фото": ["a"]}], {"р": запис})[0])
        self.assertEqual(((), "сорочка"), (р.збої, назва(р)["н"]))

    def test_річ_доходить_до_правил_і_назви(self):
        р = self.прочитана(СУКНЯ)
        self.assertEqual(((), "сукня", "A dress."), (р.збої, р.слот, р.опис))
        self.assertEqual("молочна сукня", назва(р)["н"])
        self.assertEqual((5, 7), р.поля["ошатність"].значення)
        self.assertEqual("mid_calf", р.код["length"].значення)
        self.assertEqual("waist", р.код["exposure"].значення["back_depth"])
        self.assertEqual({"sequins", "slit"}, {д["what"] for д in р.код["details"].значення})
        self.assertEqual(tuple(К.КОЛЬОРИ["off-white"]["lab"]), р.поля["колір"].значення["lab"])

    def test_комплект_має_картку_на_кожен_одяг(self):
        жакет = {"type": "blazer", "colours": [{"name": "navy", "share": 1, "on": "body"}], "fabric": ["suiting"]}
        р = self.прочитана(жакет, {**жакет, "type": "trousers", "length": "ankle"})
        self.assertEqual(("комплект", "suit"), (р.слот, р.код["nickname"].значення))
        self.assertEqual(["верхній_шар", "низ"], [ч.слот for ч in частини(р)])
        self.assertEqual("ankle", частини(р)[1].код["length"].значення)

    def test_зайві_слова_не_проходять_а_без_виду_чи_кольору_картки_нема(self):
        картка, = К.прочитати({"items": [{**СУКНЯ, "length": "somewhere", "pattern": ["plain", "clouds"]}]})
        self.assertNotIn("length", картка)
        self.assertEqual(["plain"], картка["pattern"])
        for зіпсоване in ("no", "{}", {"items": []}, {"items": [{"type": "dress"}]}, {"items": [{**СУКНЯ, "type": "x"}]}):
            with self.subTest(зіпсоване=зіпсоване), self.assertRaises(ValueError):
                К.прочитати(зіпсоване)

    def test_гардероб_зберігає_опис_і_картку_а_поля_рахує_читач(self):
        збережене = encode(К.запис("A dress.", К.прочитати({"items": [СУКНЯ]})))
        self.assertEqual({"description", "card"}, set(збережене))
        self.assertEqual("dress", decode(json.loads(json.dumps(збережене)))["код"]["kind"])


if __name__ == "__main__":
    unittest.main()
