"""Місця образу, які є лише в нього (#7493): краватка чи метелик, костюмний жилет, нагрудна хустка, запонки, затискач."""
import json
from unittest import TestCase

from читання_запису import прочитати

from ядро import додатки, докупити, зайняте, зміна_образу, питання_речі, протокол, пул, розбір, умови_речі
from ядро.величини import тепло
from ядро.види_доповнень import ВИБІР_ВИДУ, ВИДИ_СТАТІ, ДАВНІ_НАЗВИ, вибір_виду, види_речі, запитані
from ядро.місце_речі import ЙОГО_СЛОТИ, за_записом
from ядро.поняття import Етап, Ситуація, Факт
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


def _день(*бажання, **сказала):
    """День із тим, що людина сказала; бажання — умовами таблиці речі."""
    факти = {поле: значення if поле == "етапи" else Факт(значення, "форма") for поле, значення in сказала.items()}
    return Ситуація(1, {**факти, **({"бажання": Факт(бажання, "форма")} if бажання else {})})


# День, у який він сам просить усі п'ять своїх місць.
УСІ_МІСЦЯ = _день(*({"kind": [вид]} for вид in ("bow tie", "waistcoat", "pocket square", "cufflinks", "tie clip")))


def _пул(хто, день=УСІ_МІСЦЯ, **зміни):
    return пул.зібрати(день, 1, 37, КАТАЛОГ, профіль={"sex": хто}, **зміни)


def _місця(день, **зміни):
    """Його місця, які добір цього дня має."""
    добір = _пул(ЧОЛОВІК, день, **зміни)
    return {слот for слот in добір.слоти if слот in ЙОГО_СЛОТИ}


class Місця(TestCase):
    def test_на_краватку_спершу_краватки_а_метелики_за_ними(self):
        """«Додай краватку» показувало самих метеликів: каталог має і тих, і тих, а черги між ними не було (#7528, вада 5)."""
        краватка = next(iter(ЙОГО_СЛОТИ))
        каталог = [_рядок(f"{вид}-{н}", f"place neckwear | kind {вид}") for вид in ("bow tie", "necktie") for н in range(3)]

        def перші(вид, каталог):
            нове = {"record": умови_речі.з_місцем({"kind": [вид]}, ЧОЛОВІК)}
            черга = зміна_образу.просимі(каталог, краватка, нове, None, Ситуація(1), {"sex": ЧОЛОВІК}, (), ()).черга
            return {ід[:-2] for ід, місце in черга.items() if місце == 0}

        self.assertEqual([перші(вид, каталог) for вид in ("necktie", "bow tie")], [{"necktie"}, {"bow tie"}])
        self.assertEqual(перші("necktie", каталог[:3]), {"bow tie"})      # краваток нема — лишається найближче

    def test_кожна_його_річ_має_своє_місце_в_доборі(self):
        добір = _пул(ЧОЛОВІК)
        слоти = {р.ід: р.слот for р in добір.записи.values()}
        self.assertEqual(set(слоти), set(_РЕЧІ))
        self.assertEqual([слоти[ід] for ід in ("краватка", "жилет", "хустка", "запонки", "затискач")], list(ЙОГО_СЛОТИ))
        self.assertEqual((добір.стать, tuple(ЙОГО_СЛОТИ.values())), (ЧОЛОВІК, _МІСЦЯ))

    def test_жінка_його_місць_не_чекає_а_він_сукні(self):
        порожній = {хто: пул.зібрати(УСІ_МІСЦЯ, 1, 37, КАТАЛОГ[:1], профіль={"sex": хто}) for хто in (ЖІНКА, ЧОЛОВІК)}
        нема = {хто: {р["слот"] for р in добір.нестача} for хто, добір in порожній.items()}
        self.assertTrue(нема[ЖІНКА].isdisjoint(ЙОГО_СЛОТИ))
        self.assertEqual(нема[ЧОЛОВІК], (нема[ЖІНКА] | set(ЙОГО_СЛОТИ)) - {"сукня"})

    def test_які_його_місця_потрібні_дню(self):
        краватка, жилет, хустка, запонки, затискач = ЙОГО_СЛОТИ
        з_краваткою = {краватка, хустка, затискач}
        for день, місця in (
                (Ситуація(1), set()), (_день(подія="everyday"), set()), (_день(подія="theatre"), set()),
                (_день(письмовий_код="smart_casual"), set()), (_день(письмовий_код="cocktail"), {хустка}),
                (_день(письмовий_код="festive", подія="celebration"), {хустка}),
                (_день(письмовий_код="business_formal"), з_краваткою), (_день(подія="job_interview"), з_краваткою),
                (_день(подія="formal_event"), з_краваткою), (_день(подія="mourning"), з_краваткою),
                (_день(етапи=(Етап("е", місце="funeral"),)), з_краваткою),
                (_день(подія="wedding_guest"), {*з_краваткою, жилет}),
                (_день(письмовий_код="black_tie"), {краватка, хустка, запонки}),
                (_день(письмовий_код="white_tie"), {краватка, хустка, запонки, жилет}),
                (_день(письмовий_код="black_tie", подія="wedding_guest"), {краватка, хустка, запонки, жилет})):
            self.assertEqual(_місця(день), місця, день.сказала)

    def test_день_без_краватки_її_не_чекає_ні_в_пулі_ні_в_нестачі(self):
        добір = _пул(ЧОЛОВІК, _день(подія="everyday"))
        self.assertTrue({р["слот"] for р in добір.нестача}.isdisjoint(ЙОГО_СЛОТИ))
        self.assertTrue(ЙОГО_СЛОТИ.keys().isdisjoint(р.слот for р in добір.записи.values()))
        self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто},
                         dict.fromkeys(("краватка", "жилет", "хустка", "запонки", "затискач"), "day_does_not_call_for_it"))

    def test_його_слово_відкриває_лише_назване_місце(self):
        for умови, місце in (({"kind": ["necktie"], "place": ["neckwear"]}, "краватка_метелик"), ({"place": ["waistcoat"]}, "костюмний_жилет")):
            день = _день(умови, подія="everyday")
            self.assertEqual(_місця(день), {місце})
            self.assertEqual(_пул(ЧОЛОВІК, день).вимоги[-1][0]["kind"], ЙОГО_СЛОТИ[місце])

    def test_краватка_образу_який_він_міняє_лишається(self):
        self.assertEqual(_місця(_день(подія="everyday"), образу={"краватка": None}), {"краватка_метелик"})
        self.assertEqual(_місця(_день(подія="everyday"), шукає={"запонки"}), {"запонки"})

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

    def test_жіночого_йому_сама_не_пропонує_а_назване_ним_є(self):
        звичайне = set(вибір_виду(ЧОЛОВІК))
        self.assertTrue(звичайне.isdisjoint(("dress", "skirt", "pumps", "clutch", "tights", "hoops", "bra", "hair clip")))
        self.assertLessEqual({"jumpsuit", "chain", "ring", "cord bracelet", "loafers", "thermal underwear", "socks",
                              "backpack", "swim shorts"}, звичайне)
        for умови, додано in (({"kind": ["skirt"]}, {"skirt"}), ({"place": ["earrings"]}, {"studs", "drops", "hoops", "ear cuffs"}),
                              ({"place": ["shoes"]}, set()), ({"kind": ["loafers"]}, set())):
            добір = _пул(ЧОЛОВІК, _день(умови, подія="wedding_guest", письмовий_код="black_tie"))
            self.assertEqual(set(докупити.види_для_стилістки(добір)) - звичайне, додано, умови)

    def test_відповідь_із_жіночим_видом_читається(self):
        поля = розбір.межа("складання", ЧОЛОВІК).схема["properties"]["outfits"]["items"]["properties"]["additions"]["items"]
        for вид in ("skirt", "bow tie", "derbies"):
            self.assertIn(вид, поля["properties"]["kind"]["enum"])

    def test_місць_якого_день_не_потребує_доповненням_не_наповнює(self):
        його = {"necktie", "bow tie", "waistcoat", "pocket square", "cufflinks", "tie clip"}
        буденні, на_весілля = (його.intersection(докупити.види_для_стилістки(_пул(ЧОЛОВІК, _день(подія=подія))))
                               for подія in ("everyday", "wedding_guest"))
        self.assertEqual((буденні, на_весілля), (set(), його - {"cufflinks"}))

    def test_плавки_серед_потрібного_коли_купувати_не_хоче(self):
        ощадний = _день(подія="everyday", купівля="own_first")
        self.assertIn("swim shorts", докупити.види_для_стилістки(_пул(ЧОЛОВІК, ощадний, лише_потрібне=True)))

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
        добір = _пул(ЧОЛОВІК, _день(подія="wedding_guest"))
        номер = {р["ід"]: р["н"] for р in добір.речі}
        текст = json.dumps({"version": "1", "outfits": [{
            "id": "o1", "items": [номер["сорочка"], номер["штани"], номер["дербі"]],
            "additions": [{"kind": "bow tie", "name": "чорний метелик"}]}]}, ensure_ascii=False)
        образ, = розбір.прочитати({"текст": текст}, "складання", добір)
        додане, = образ.додатки
        self.assertEqual((додане["слот"], додане["вид_доповнення"]), ("краватка_метелик", "метелик"))
        self.assertEqual([р.слот for р in додатки.записи_складу(образ, добір)][-1], "краватка_метелик")


class Збір(TestCase):
    def _запит_складання(self, хто, подія="wedding_guest", код="black_tie"):
        вхід = обвязка.вхід_с5(розмова="місця", каталог=КАТАЛОГ, факти={"подія": подія, "письмовий_код": код},
                               профіль={"sex": хто, "палітра": {"схема": "нейтрали+акцент",
                                                                "місце_акценту": "other_accessories"}})
        _, журнал = обвязка.прогнати(протокол, вхід, _складач)
        модель = next(з["модель"] for з in журнал["запити"] if з["вид"] == "складання")
        return json.loads(модель["messages"][0]["content"])

    def test_у_запиті_є_його_місця(self):
        речі = ("necktie", "waistcoat", "pocket square", "cufflinks", "tie clip")
        for подія, код, є in (("wedding_guest", "black_tie", речі[:4]), ("everyday", "smart_casual", ())):
            запит = self._запит_складання(ЧОЛОВІК, подія, код)
            рядки = json.dumps(запит["pool"]["rows"])
            види = запит["answer_schema"]["properties"]["outfits"]["items"]["properties"]["additions"]["items"]["properties"]
            self.assertEqual(tuple(р for р in речі if f"|kind {р}" in рядки), є)
            self.assertEqual(tuple(р for р in речі if р in запит["addition_kinds"]), є)
            self.assertEqual(запит["addition_kinds"], види["kind"]["enum"])
            self.assertTrue(set(запит["kinds_missing"]).isdisjoint(_МІСЦЯ), запит["kinds_missing"])
