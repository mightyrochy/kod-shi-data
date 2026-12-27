"""Місця образу, які є лише в нього (#7493): краватка чи метелик, костюмний жилет, нагрудна хустка, запонки, затискач."""
import json
from unittest import TestCase

from читання_запису import прочитати

from ядро import додатки, зайняте, питання_речі, протокол, пул, розбір
from ядро.величини import тепло
from ядро.види_доповнень import ВИБІР_ВИДУ, ВИДИ_СТАТІ, ДАВНІ_НАЗВИ, вибір_виду, види_речі, запитані
from ядро.місце_речі import ЙОГО_СЛОТИ, за_записом
from ядро.поняття import Ситуація
from ядро.річ import читати
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести import обвязка
from ядро.тести.тест_н3 import _складач

_ЙОГО = питання_речі.ЧОЛОВІЧА.РЕДАКЦІЯ
_МІСЦЯ = ("neckwear", "waistcoat", "pocket square", "cufflinks", "tie clip")
_РЕЧІ = {
    "піджак": "place outer layer | kind suit jacket", "сорочка": "place top | kind shirt",
    "штани": "place bottom | kind trousers", "дербі": "place shoes | kind derbies", "сумка": "place bag | kind briefcase",
    "краватка": "place neckwear | kind necktie", "жилет": "place waistcoat | kind waistcoat",
    "хустка": "place pocket square | kind pocket square", "запонки": "place cufflinks | kind cufflinks",
    "затискач": "place tie clip | kind tie clip"}


def _рядок(ід, рядки):
    запис = прочитати(рядки, _ЙОГО)
    return {"id": ід, "слот": за_записом(запис), "назва": ід, "ціна": 1200, "url": "https://example.org/" + ід,
            "фото": ["https://example.org/" + ід + ".jpg"], "запис": запис.в_json()}


КАТАЛОГ = [_рядок(ід, рядки) for ід, рядки in _РЕЧІ.items()]


def _пул(хто):
    return пул.зібрати(Ситуація(1), 1, 37, КАТАЛОГ, профіль={"sex": хто})


class Місця(TestCase):
    def test_кожна_його_річ_має_своє_місце_в_доборі(self):
        добір = _пул(ЧОЛОВІК)
        слоти = {р.ід: р.слот for р in добір.записи.values()}
        self.assertEqual(set(слоти), set(_РЕЧІ))
        self.assertEqual([слоти[ід] for ід in ("краватка", "жилет", "хустка", "запонки", "затискач")], list(ЙОГО_СЛОТИ))
        self.assertEqual((добір.стать, tuple(ЙОГО_СЛОТИ.values())), (ЧОЛОВІК, _МІСЦЯ))

    def test_жінка_його_місць_не_чекає_а_він_сукні(self):
        порожній = {хто: пул.зібрати(Ситуація(1), 1, 37, КАТАЛОГ[:1], профіль={"sex": хто}) for хто in (ЖІНКА, ЧОЛОВІК)}
        нема = {хто: {р["слот"] for р in добір.нестача} for хто, добір in порожній.items()}
        self.assertTrue(нема[ЖІНКА].isdisjoint(ЙОГО_СЛОТИ))
        self.assertEqual(нема[ЧОЛОВІК], (нема[ЖІНКА] | set(ЙОГО_СЛОТИ)) - {"сукня"})

    def test_трійка_закриває_жилет_а_краватки_ні(self):
        трійка = читати({**_рядок("трійка", "place set | kind suit"), "слот": "комплект", "запис": прочитати(
            "place set | kind suit\n+ 1\nplace outer layer | kind suit jacket\n+ 2\nplace bottom | kind trousers\n"
            "+ 3\nplace waistcoat | kind waistcoat\n", _ЙОГО).в_json()})
        його = {р["id"]: зайняте.запис(читати(р)) for р in КАТАЛОГ}
        комплект = зайняте.запис(трійка)
        self.assertEqual([зайняте.за_частинами(комплект, його[ід]) for ід in ("жилет", "краватка", "сорочка")],
                         [True, False, False])

    def test_краватка_й_запонки_тепла_не_додають_а_жилет_додає(self):
        межі = {р["id"]: тепло.тепло_речі(читати(р)) for р in КАТАЛОГ}
        self.assertEqual([межі[ід] for ід in ("краватка", "хустка", "запонки", "затискач")], [None] * 4)
        self.assertGreater(межі["жилет"][1], 0)


class Доповнення(TestCase):
    def test_види_його_й_її(self):
        його, її = set(вибір_виду(ЧОЛОВІК)), set(вибір_виду(ЖІНКА))
        self.assertEqual(вибір_виду(ЖІНКА), ВИБІР_ВИДУ)
        self.assertLessEqual({"bow tie", "waistcoat", "cufflinks", "derbies"}, його - її)
        for хто, види in ((ЖІНКА, її), (ЧОЛОВІК, його)):
            поля = розбір.схема("складання", хто)["properties"]["outfits"]["items"]["properties"]["additions"]["items"]
            self.assertEqual(set(поля["properties"]["kind"]["enum"]), види)

    def test_давнє_слово_читає_таблиця_людини(self):
        """Кожна назва, яку пропускає схема читання, дає лише види таблиці цієї людини, тож місце їм завжди є."""
        for хто, види in ВИДИ_СТАТІ.items():
            for слово in (*вибір_виду(хто), *ДАВНІ_НАЗВИ):
                with self.subTest(хто=хто, слово=слово):
                    self.assertLessEqual(set(запитані(слово, хто)), set(види))
        self.assertEqual((запитані("жакет"), запитані("жакет", ЧОЛОВІК)),
                         (("blazer",), ("tailored jacket", "suit jacket", "dinner jacket")))
        добір = _пул(ЧОЛОВІК)
        for слово in ("жакет", "outer layer"):
            група, = додатки.потреби(добір, [{"kind": слово, "name": "піджак"}])
            self.assertEqual(група.слот, "верхній_шар")

    def test_вид_речі_каже_його_таблиця(self):
        self.assertEqual({р["id"]: види_речі(читати(р)) for р in КАТАЛОГ if р["id"] in ("дербі", "краватка", "жилет")},
                         {"дербі": ("derbies",), "краватка": ("necktie",), "жилет": ("waistcoat",)})

    def test_названий_метелик_стоїть_на_місці_краватки(self):
        добір = _пул(ЧОЛОВІК)
        номер = {р["ід"]: р["н"] for р in добір.речі}
        текст = json.dumps({"version": "1", "outfits": [{
            "id": "o1", "items": [номер["сорочка"], номер["штани"], номер["дербі"]],
            "additions": [{"kind": "bow tie", "name": "чорний метелик"}]}]}, ensure_ascii=False)
        образ, = розбір.прочитати({"текст": текст}, "складання", добір)
        додане, = образ.додатки
        self.assertEqual((додане["слот"], додане["вид_доповнення"]), ("краватка_метелик", "метелик"))
        self.assertEqual([р.слот for р in додатки.записи_складу(образ, добір)][-1], "краватка_метелик")


class Збір(TestCase):
    def _запит_складання(self, хто):
        вхід = обвязка.вхід_с5(розмова="місця", каталог=КАТАЛОГ, факти={"подія": "everyday"},
                               профіль={"sex": хто, "палітра": {"схема": "нейтрали+акцент",
                                                                "місце_акценту": "other_accessories"}})
        _, журнал = обвязка.прогнати(протокол, вхід, _складач)
        модель = next(з["модель"] for з in журнал["запити"] if з["вид"] == "складання")
        return json.dumps(модель, ensure_ascii=False)

    def test_у_запиті_є_його_місця(self):
        запит = self._запит_складання(ЧОЛОВІК)
        for місце in _МІСЦЯ:
            self.assertIn(місце, запит)
