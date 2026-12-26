"""Відповідь із незавершеним складом → примірка → вибір стилістки → звичайний суд."""
import json
from unittest import TestCase
from unittest.mock import patch

from ядро import величини, запит, під_день, пул, розбір, руки, суд
from ядро.поняття import Збій, Ситуація
from ядро.тести.тест_вимоги_дня import _рядок
from ядро.тести.тест_н2 import _відповідь as _відповідь_з_полями
from ядро.тести.тест_склад_вимог import _номери


def _відповідь(*склади):
    return {"текст": json.dumps({"version": "1", "outfits": [
        {"id": номер, "items": речі} for номер, речі in склади]})}


def _з_пряжкою(рядок):
    """K-CRA-07 судить видимий метал: записуємо, що фурнітуру видно."""
    запис = рядок["запис"]
    return dict(рядок, запис=dict(запис, рядки="d buckle at closure, at once: пряжка\n" + запис["рядки"]))


class ПриміркаНестачі(TestCase):
    def setUp(self):
        self.день = Ситуація(1)
        self.каталог = [_з_пряжкою(_рядок(місце + тон, місце, kind=вид, metal_tone=тон))
                        for місце, вид in (("сукня", "dress"), ("взуття", "shoes"))
                        for тон in ("white", "yellow")]

    def _добір(self, каталог):
        self.пул = пул.зібрати(self.день, 1, 37, каталог)
        номери = _номери(self.пул)
        return tuple(номери[р["id"]] for р in каталог)

    def _почати(self, *зріз):
        self.обмін = руки._обмін("складання", self.пул, self.день, {}, {}, [], дозволені=зріз)
        return next(self.обмін)

    def test_на_тому_самому_пулі_інший_склад_має_іншу_вибірку(self):
        # K-CRA-07. Метал фурнітури змінюється лише в основі. Друга пара поза першим зрізом.
        біла, жовта, пара1, пара2 = self._добір(self.каталог)
        перший = self._почати(біла, жовта, пара1)
        self.assertNotIn(пара2, перший.номери)
        неповні = _відповідь(("o1", [біла]), ("o2", [жовта]))
        self.assertIsInstance(розбір.прочитати(неповні, "складання", self.пул), Збій)
        with (patch.object(під_день, "судити", wraps=під_день.судити) as осі,
              patch.object(величини, "з_ремонтом", wraps=величини.з_ремонтом) as ремонт):
            повтор = self.обмін.send(неповні)
            осі.assert_not_called()
            ремонт.assert_not_called()
        тіло = json.loads(повтор.модель["messages"][0]["content"])
        self.assertEqual(тіло["retry"]["outfits"], [
            {"id": "o1", "items": [біла], "missing": [{"kind": "shoes", "options": [пара1]}]},
            {"id": "o2", "items": [жовта], "missing": [{"kind": "shoes", "options": [пара2]}]}])
        self.assertEqual(set(повтор.номери), {біла, жовта, пара1, пара2})
        with self.assertRaises(StopIteration) as кінець:
            self.обмін.send(_відповідь(("o1", [біла, пара1]), ("o2", [жовта, пара2])))
        образи = кінець.exception.value[0]
        self.assertEqual(len(образи), 2)
        for образ in образи:
            вирок = суд.судити(образ, self.день, self.пул, {})
            self.assertNotIsInstance(вирок, Збій)
            self.assertFalse(any(з.правило == "K-CRA-07" for з in вирок.заяви))

    def test_заміна_й_доповнення_показують_ті_самі_сумісні_варіанти(self):
        каталог = [*self.каталог, _рядок("попередня", "взуття", kind="shoes")]
        біла, жовта, пара1, пара2, стара = self._добір(каталог)
        for основа, сумісна in ((біла, пара1), (жовта, пара2)):
            with self.subTest(основа=основа):
                образ, = розбір.прочитати(_відповідь(("o1", [основа, стара])), "складання", self.пул)
                обмін = руки.заміна(образ, self.день, 37, каталог, {}, {}, [], "попередня", ())
                запит = next(обмін)
                тіло = json.loads(запит.модель["messages"][0]["content"])
                self.assertEqual([р[0] for р in тіло["candidates"]["rows"]], [сумісна])
                self.assertEqual(запит.номери, (сумісна,))
                чернетка = {"id": "o1", "items": [основа], "worn": [{"item": основа, "hem_visible": "no"}]}
                self._почати(основа, пара1, пара2, стара)
                повтор = self.обмін.send({"текст": json.dumps({"version": "1", "outfits": [чернетка]})})
                підказка, = json.loads(повтор.модель["messages"][0]["content"])["retry"]["outfits"]
                self.assertEqual(підказка["worn"], чернетка["worn"])
                варіант, = підказка["missing"]
                self.assertEqual(set(варіант["options"]) - {стара}, set(запит.номери))

    def test_без_сумісної_пари_не_дописує_її_і_зберігає_повний_образ(self):
        біла, жовта, пара = self._добір(self.каталог[:-1])
        self._почати(біла, жовта, пара)
        відповідь = _відповідь(("o1", [біла, пара]), ("o2", [жовта]))
        повтор = self.обмін.send(відповідь)
        тіло = json.loads(повтор.модель["messages"][0]["content"])
        self.assertEqual(тіло["retry"]["outfits"], [
            {"id": "o2", "items": [жовта], "missing": [{"kind": "shoes", "options": []}]}])
        with self.assertRaises(StopIteration) as кінець:
            self.обмін.send(відповідь)
        єдиний, = кінець.exception.value[0]
        self.assertEqual(єдиний.номер, "o1")
        self.assertEqual([р["н"] for р in єдиний.речі], [біла, пара])

    def test_названі_сережки_входять_до_примірки_взуття_і_лишаються_в_образі(self):
        _, сукня, пара = self._добір(self.каталог[:-1])
        сережки = [{"name": "Сережки", "kind": "drops"}]
        for носіння in ([], [{"item": "a1", "near_face": "yes"}]):
            with self.subTest(носіння=носіння):
                self._почати(сукня, пара)
                рядок = {"id": "o1", "items": [сукня], "additions": сережки}
                if носіння:
                    рядок["worn"] = носіння
                контроль = {"id": "o2", "items": [сукня]}
                повтор = self.обмін.send(_відповідь_з_полями(outfits=[рядок, контроль]))
                підказки = json.loads(повтор.модель["messages"][0]["content"])["retry"]["outfits"]
                self.assertEqual(підказки, [
                    {**рядок, "missing": [{"kind": "shoes", "options": [пара]}]},
                    {**контроль, "missing": [{"kind": "shoes", "options": []}]},
                ])
                with self.assertRaises(StopIteration) as кінець:
                    self.обмін.send(_відповідь_з_полями(outfits=[dict(рядок, items=[сукня, пара])]))
                образ, = кінець.exception.value[0]
                додаток, = образ.додатки
                self.assertEqual((додаток["н"], додаток["назва"], додаток["без_каталогу"]), ("a1", "Сережки", True))
                self.assertEqual(образ.носіння, tuple(носіння))
                вирок = суд.судити(образ, self.день, self.пул, {})
                self.assertNotIsInstance(вирок, Збій)
                self.assertFalse(any(з.правило == "K-CRA-07" for з in вирок.заяви))
                self.assertEqual(вирок.чекліст["excess.one_metal"], {"стан": "немає_входу", "поле": "metal_tone"})

    def test_менше_образів_ніж_просили_добирає_решту(self):
        """Прогін 26.12: замість десяти образів прийшов один, і збір пішов далі з ним."""
        _, сукня, пара = self._добір(self.каталог[:-1])

        def образи(*іди):
            return _відповідь_з_полями(outfits=[{"id": ід, "items": [сукня, пара]} for ід in іди])

        with patch.dict(запит.ДОБІР, скласти=3):
            for друга, стало in ((("o1", "o2", "o3"), ["o1", "o2", "o3"]), (("o2",), ["o1", "o2"]), ((), ["o1"])):
                with self.subTest(друга=друга):
                    self._почати(сукня, пара)
                    повтор = json.loads(self.обмін.send(образи("o1")).модель["messages"][0]["content"])["retry"]
                    self.assertRegex(повтор["reason"], "only 1 of 3 outfits came.*id o1, .*Return only the other 2")
                    with self.assertRaises(StopIteration) as кінець:
                        self.обмін.send(образи(*друга))
                    self.assertEqual([о.номер for о in кінець.exception.value[0]], стало)
            self._почати(сукня, пара)
            with self.assertRaises(StopIteration):
                self.обмін.send(образи("o1", "o2", "o3"))

    @patch.dict(запит.ДОБІР, скласти=1)
    def test_носіння_доповнення_за_назвою_не_складає_вдруге(self):
        """Прогін 22.12, похорон: «щільні теплі чорні колготки» у worn назвою, а не номером, забракували всі десять
        образів, і складачка складала їх удруге."""
        _, сукня, пара = self._добір(self.каталог[:-1])
        self._почати(сукня, пара)
        рядок = {"id": "o1", "items": [сукня, пара], "additions": [{"name": "Сережки", "kind": "drops"}],
                 "worn": [{"item": "Сережки", "near_face": "yes"}, {"item": сукня, "hem_visible": "yes"}]}
        with self.assertRaises(StopIteration) as кінець:
            self.обмін.send(_відповідь_з_полями(outfits=[рядок]))
        образ, = кінець.exception.value[0]
        self.assertEqual(({"item": "a1", "near_face": "yes"}, {"item": сукня, "hem_visible": "yes"}), образ.носіння)

    def test_носіння_за_чужою_адресою_не_дає_примірки(self):
        _, сукня, пара = self._добір(self.каталог[:-1])
        self._почати(сукня, пара)
        рядок = {"id": "o1", "items": [сукня], "additions": [{"name": "Сережки", "kind": "drops"}],
                 "worn": [{"item": "a2", "near_face": "yes"}]}
        повтор = self.обмін.send(_відповідь_з_полями(outfits=[рядок]))
        self.assertNotIn("outfits", json.loads(повтор.модель["messages"][0]["content"])["retry"])
        with self.assertRaises(StopIteration) as кінець:
            self.обмін.send(_відповідь_з_полями(outfits=[dict(рядок, items=[сукня, пара])]))
        збій = кінець.exception.value[0]
        self.assertIsInstance(збій, Збій)
        self.assertIn("item outside outfit", збій.що)

    def test_названі_сережки_у_продажу_не_вдягнені_до_вибору(self):
        _, сукня, пара, сумка, сережки = self._добір([
            *self.каталог[:-1],
            _з_пряжкою(_рядок("сумка", "сумка", kind="bag", metal_tone="yellow")),
            dict(_рядок("сережки", "сережки", kind="drops", metal_tone="white"),
                 url="https://example.org/сережки"),
        ])
        for носіння in ([], [{"item": "a1", "near_face": "yes"}]):
            with self.subTest(носіння=носіння):
                self._почати(сукня, пара, сумка, сережки)
                рядок = {"id": "o1", "items": [сукня, сумка], "additions": [{"name": "Сережки", "kind": "drops"}]}
                if носіння:
                    рядок["worn"] = носіння
                повтор = self.обмін.send(_відповідь_з_полями(outfits=[рядок]))
                підказка = json.loads(повтор.модель["messages"][0]["content"])["retry"]
                if носіння:
                    self.assertNotIn("outfits", підказка)
                    continue
                склад, = підказка["outfits"]
                self.assertEqual(склад["items"], [сукня, сумка])
                self.assertEqual(склад["missing"], [{"kind": "shoes", "options": []}])
                with self.assertRaises(StopIteration) as кінець:
                    self.обмін.send(_відповідь_з_полями(outfits=[dict(рядок, items=[сукня, сумка, пара])]))
                образ, = кінець.exception.value[0]
                self.assertFalse(образ.додатки)
                self.assertEqual(образ.запити_доповнень, tuple(рядок["additions"]))
                вирок = суд.судити(образ, self.день, self.пул, {})
                self.assertNotIsInstance(вирок, Збій)
                заява, = [з for з in вирок.заяви if з.правило == "K-CRA-07"]
                self.assertEqual(заява.речі, (пара,))

    def test_повтор_зберігає_першу_причину_відхилення_одного_номера(self):
        біла, жовта, пара1, пара2 = self._добір(self.каталог)
        self._почати(біла, жовта, пара1, пара2)
        повтор = self.обмін.send(_відповідь(("o1", ["#99·99"]), ("o1", [біла])))
        збій = json.loads(повтор.модель["messages"][0]["content"])["retry"]
        self.assertIn("not in pool", збій["reason"])
        self.assertNotIn("outfits", збій)

    def test_менше_вікно_не_лишає_варіантів_без_адрес(self):
        каталог = [self.каталог[0], *(dict(self.каталог[2], id=f"пара{і}") for і in range(6))]
        сукня, пара, *_ = self._добір(каталог)

        def повтор(модель):
            обмін = руки._обмін("складання", self.пул, self.день, {}, модель, [], дозволені=(сукня, пара))
            next(обмін)
            виклик = обмін.send(_відповідь(("o1", [сукня])))
            тіло = json.loads(виклик.модель["messages"][0]["content"])
            чернетка, = тіло["retry"]["outfits"]
            потреба, = чернетка["missing"]
            self.assertTrue(set(потреба["options"]).issubset(виклик.номери))
            return виклик.розмір["messages_utf16_units"], потреба["options"]

        межа, варіанти = повтор({})
        довжина, короткі = повтор({"межа_повідомлень": межа - 1})
        self.assertLess(довжина, межа)
        self.assertTrue(короткі)
        self.assertEqual(короткі, варіанти[:len(короткі)])
