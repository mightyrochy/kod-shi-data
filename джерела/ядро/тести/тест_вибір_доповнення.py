"""Вибір каталожних доповнень у спільному запиті ремонту (#6294). Без викликів моделі."""
import json
from unittest import TestCase

from ядро import пул, розбір, руки, суд, запит
from ядро.поняття import Збій, Ситуація
from ядро.тести.тест_н2 import _відповідь, _облік
from ядро.тести.тест_примірка_додатків import _сережки, _товар
from ядро.тести.тест_ремонт_повтору_металу import _вхід, _каталожний_рядок, _тон


class ВибірДоповнення(TestCase):
    def setUp(self):
        вхід = _вхід("метал_прохання_ж2.json")
        сукня, пояс, взуття, жовті = map(_каталожний_рядок, вхід["речі"])
        білі = _каталожний_рядок(вхід["срібні"])
        # Тут перевіряємо відповідність вибору адресі образу. Варіанти відрізняються
        # тоном, посилення розриву ошатності окремо перевіряє тест примірки.
        жовті = dict(_тон(білі, "yellow"), назва=жовті["назва"])
        взуття = _тон(взуття, "none")
        пояси = [_товар(_тон(пояс, тон), f"пояс-{тон}") for тон in ("white", "yellow")]
        self.товари = {номер: _товар(_сережки(річ), ід) for номер, річ, ід in
                       (("o1", білі, "білі-сережки"), ("o2", жовті, "жовті-сережки"))}
        self.каталог = [сукня, взуття, *пояси, *self.товари.values()]
        self.день = Ситуація(1)
        self.добір = пул.зібрати(self.день, 1, 37, self.каталог)
        адреси = _облік(self.добір)
        self.склади = [{"id": номер, "items": [адреси[р["id"]] for р in (сукня, взуття, пояс)]}
                       for номер, пояс in zip(self.товари, пояси)]
        self.назване = {"name": "Сережки-підвіски", "kind": "drops"}
        self.складання = запит.запит("складання", self.добір, self.день, {})
        self.assertNotIsInstance(self.складання, Збій)

    @staticmethod
    def _тіло(звернення):
        return json.loads(звернення.модель["messages"][0]["content"])

    def _схеми(self, звернення):
        схеми = (self._тіло(звернення)["answer_schema"],
                 звернення.модель["response_format"]["json_schema"]["schema"])
        return [с["properties"]["outfits"]["items"]["properties"] for с in схеми]

    def _до_ремонту(self, назване):
        відповідь = _відповідь(outfits=[dict(склад, additions=[назване]) for склад in self.склади])
        образи = розбір.прочитати(відповідь, "складання", self.добір, дозволені=self.складання.номери)
        self.assertNotIsInstance(образи, Збій)
        self.assertEqual([о.номер for о in образи], ["o1", "o2"])
        вироки = {о.ід: суд.судити(о, self.день, self.добір, {}, каталог=self.каталог) for о in образи}
        for вирок in вироки.values():
            self.assertNotIsInstance(вирок, Збій)
        return образи, вироки

    def _ремонт(self, образи, вироки):
        образи, пропозиції = руки._дібрати_доповнення(образи, self.каталог, self.добір, self.день, {}, (), вироки, [])
        звернення = запит.запит("ремонт", self.добір, self.день, {}, образи=образи, вироки=вироки,
                                доповнення=пропозиції, дозволені=self.складання.номери)
        self.assertNotIsInstance(звернення, Збій)
        return звернення, образи, пропозиції

    def test_прохання_писати_відразу_стоїть_у_ремонті_останнім(self):
        """З середини запиту модель його минає й спершу зважує всі образи."""
        тіло = self._тіло(self._ремонт(*self._до_ремонту(self.назване))[0])
        self.assertEqual(list(тіло)[-1], "now")
        self.assertIn("Your reply starts with { right away.", тіло["now"])

    def _прочитати(self, рядки, ремонт, відкинуті=None):
        звернення, образи, пропозиції = ремонт
        готові = розбір.прочитати(_відповідь(outfits=рядки), "ремонт", self.добір, образи=образи,
                                  доповнення=пропозиції, дозволені=звернення.номери, відкинуті=відкинуті)
        self.assertNotIsInstance(готові, Збій)
        return готові

    def _вибори(self, звернення):
        вибори = {}
        for о in self._тіло(звернення)["verdict"]:
            група, = о["repair_additions"]
            товар, = група["options"]
            self.assertEqual((група["id"], група["status"]), ("a1", "offered"))
            self.assertEqual(товар["name"], self.товари[о["id"]]["назва"])
            вибори[о["id"]] = {група["id"]: товар["n"]}
        self.assertEqual(set(вибори), set(self.товари))
        return вибори

    def test_складання_пропонує_назвати_доповнення(self):
        for поля in self._схеми(self.складання):
            self.assertEqual(поля.keys() & {"additions", "addition_choices"}, {"additions"})

    def test_перестановка_образів_і_повтор_назви_зберігають_каталожний_вибір(self):
        образи, вироки = self._до_ремонту(self.назване)
        ремонт = self._ремонт(образи, вироки)
        вибори = self._вибори(ремонт[0])
        адреси = {вибір["a1"] for вибір in вибори.values()}
        self.assertEqual(len(адреси), 2)
        старий_запис = {**self.назване, "kind": "сережки-підвіски"}
        for порядок in (образи, образи[::-1]):
            with self.subTest(порядок=[о.номер for о in порядок]):
                ремонт = self._ремонт(порядок, вироки)
                звернення = ремонт[0]
                вердикти = self._тіло(звернення)["verdict"]
                self.assertEqual([о["id"] for о in вердикти], [о.номер for о in порядок])
                self.assertEqual(self._вибори(звернення), вибори)
                поля, формат = self._схеми(звернення)
                self.assertNotIn("additions", поля)
                self.assertNotIn("additions", формат)
                схема = поля["addition_choices"]
                self.assertEqual(схема, формат["addition_choices"])
                self.assertFalse(схема["additionalProperties"])
                self.assertEqual(set(схема["properties"]), {"a1"})
                self.assertCountEqual(схема["properties"]["a1"]["enum"], адреси)
                договір = звернення.модель["response_format"]["json_schema"]["schema"]
                гілки = договір["properties"]["outfits"]["items"]["anyOf"]
                для_образів = {г["properties"]["id"]["enum"][0]: г["properties"]["addition_choices"]
                               for г in гілки}
                self.assertEqual(set(для_образів), set(вибори))
                for номер, опис in для_образів.items():
                    self.assertFalse(опис["additionalProperties"])
                    self.assertEqual(опис["properties"]["a1"]["enum"], [вибори[номер]["a1"]])
                рядки = [{"id": о["id"], "items": о["items"], "additions": [старий_запис],
                          "addition_choices": вибори[о["id"]]} for о in вердикти]
                готові = self._прочитати(рядки, ремонт)
                self.assertEqual([о.номер for о in готові], [о.номер for о in порядок])
                for о in готові:
                    річ, = о.додатки
                    товар = self.товари[о.номер]
                    self.assertEqual((річ["ід"], річ["url"]), (товар["id"], товар["url"]))

    def test_адреса_сусіднього_образу_відкидає_лише_цей_запис(self):
        ремонт = self._ремонт(*self._до_ремонту(self.назване))
        вибори = self._вибори(ремонт[0])
        for хибний, добрий in (("o1", "o2"), ("o2", "o1")):
            with self.subTest(хибний=хибний):
                рядки = [dict(склад, addition_choices=вибори[добрий]) for склад in self.склади]
                відкинуті = []
                готові = self._прочитати(рядки, ремонт, відкинуті)
                self.assertEqual([о.номер for о in готові], [добрий])
                готовий, = готові
                річ, = готовий.додатки
                self.assertEqual(річ["ід"], self.товари[добрий]["id"])
                вада, = відкинуті
                self.assertEqual((вада.ключ, вада.поле),
                                 (f"outfits[{хибний}]", f"outfits[{хибний}].addition_choices"))

    def test_без_каталожних_варіантів_ремонт_зберігає_назву(self):
        назване = {"name": "щільні колготи", "kind": "tights"}
        ремонт = self._ремонт(*self._до_ремонту(назване))
        for поля in self._схеми(ремонт[0]):
            self.assertEqual(поля.keys() & {"additions", "addition_choices"}, set())
        for о in self._тіло(ремонт[0])["verdict"]:
            група, = о["repair_additions"]
            self.assertEqual(група, {"id": "a1", **назване, "status": "not_in_catalogue", "stays_by_name": True,
                                     "options": []})
        готові = self._прочитати(self.склади, ремонт)
        self.assertEqual([о.номер for о in готові], ["o1", "o2"])
        for о in готові:
            річ, = о.додатки
            self.assertEqual((річ["назва"], річ["без_каталогу"], річ["url"]), (назване["name"], True, None))
