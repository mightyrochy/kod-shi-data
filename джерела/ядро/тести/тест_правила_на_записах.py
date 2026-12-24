"""Правила постаті й матеріалів на справжніх записах каталогу (звірка з корпусом, #6920). Моделей тест не кличе."""
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase

from читання_запису import прочитати
from ядро import величини, мірки, під_день, примірка, річ, рисунок
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.величини import блиск, обсяг_силуету, перегук_рисунків, силует, третя_річ
from ядро.поняття import Ситуація, Факт
from ядро.тести.величини_спільне import _день
from ядро.тести.записи_проб import деталь as рядок_деталі, річ_запису


class ПравилаНаЗаписах(TestCase):
    @classmethod
    def setUpClass(cls):
        файл = Path(__file__).with_name("фікстури") / "правила_на_записах_v1.json"
        cls.записи = {назва: річ.читати(з) for назва, з in json.loads(файл.read_text(encoding="utf-8"))["речі"].items()}

    def _речі(self, *назви):
        return [self.записи[н] for н in назви]


class Рисунки(ПравилаНаЗаписах):
    def _коди(self, *назви, намір=None):
        сказала = {"намір": (Факт(намір, "форма"),)} if намір else {}
        вимір = перегук_рисунків.виміряти(self._речі(*назви), SimpleNamespace(ситуація=Ситуація(1, сказала)))
        return {код for код, *_ in перегук_рисунків.заяви(вимір)}

    def test_квіти_з_горохом_без_спільного_кольору_змагаються(self):
        """R-PRN-05: два дрібні мотиви без спільної барви. Сантиметрів мотиву каталог не має — вистачає класів."""
        self.assertEqual(self._коди("квіти", "горох"), {"print_power_clash"})
        # Сміливий намір робить зіткнення ходом, якому бракує спокійної нейтральної опори.
        self.assertEqual(self._коди("квіти", "горох", намір="fashion_forward"), {"print_clash_needs_anchor"})

    def test_різний_масштаб_без_спільного_кольору_розпадається(self):
        """K-COL-10: «Without a shared colour the mix falls apart» — самого розриву масштабу не досить."""
        чужі = self._коди("квіти", "інший_масштаб_чужі_барви")
        self.assertIn("print_mix_no_shared_colour", чужі)
        self.assertNotIn("print_different_scale", чужі)
        спільна = self._коди("квіти", "інший_масштаб_спільна_барва")
        self.assertIn("print_different_scale", спільна)
        self.assertNotIn("print_mix_no_shared_colour", спільна)
        self.assertNotIn("print_mix_no_shared_colour", self._коди("квіти", "інший_масштаб_чужі_барви", намір="statement"))

    def test_виразним_робить_рисунок_видимий_контраст(self):
        """R-PRN-08: зебра чорним по білому гучна, білий горох на блідо-рожевому — тихий."""
        for назва, виразний in (("зебра_різка", True), ("горох_тихий", False)):
            with self.subTest(назва):
                self.assertEqual(рисунок.виразний(self.записи[назва]), виразний)

    def test_рисунок_що_може_бути_тлом_за_розмір_не_корять(self):
        """R-PRN-02: тон у тон читається й гладким тлом; доки ролі нема, його розмір ні з чим не змагається."""
        речі = self._речі("тональний_верх", "дрібний_низ")
        день = SimpleNamespace(ситуація=Ситуація(1, {}))
        for ролі, є in ((None, False), ({речі[0].ід: {"print_role": "support"}, речі[1].ід: {"print_role": "lead"}}, True)):
            with self.subTest(ролі=ролі):
                вимір = перегук_рисунків.виміряти(речі, день, вдягнено=ролі)
                self.assertEqual("print_same_size" in {код for код, *_ in перегук_рисунків.заяви(вимір)}, є)
                self.assertEqual("роль рисунка в образі" in вимір.вхід[1], not є)

    def test_самого_розриву_масштабу_споріднених_рисунків_не_досить(self):
        """R-PRN-03: «Both conditions, not either» — ті самі барви й фактура з іншим розміром пару не розділяють."""
        for пара in (("абстракція_велика", "абстракція_мала"), ("велике_листя", "мале_листя")):
            with self.subTest(пара=пара):
                вимір = перегук_рисунків.виміряти(self._речі(*пара), SimpleNamespace(ситуація=Ситуація(1, {})))
                self.assertNotIn("print_family_separated", {код for код, *_ in перегук_рисунків.заяви(вимір)})
                self.assertIn("світлота, хрома або фактура рисунка", вимір.вхід[1])

    def test_бурий_леопард_приглушений_червоний_ні(self):
        """R-PRN-06: «muted colouring» — не лише нейтралі за назвою й не лише теплі; гучним рисунок робить насичена барва
        чи чорне на білому."""
        for назва, тихий in (("леопард_бурий", True), ("леопард_сірий", True), ("леопард_бежевий", True),
                             ("леопард_червоний", False), ("зебра_різка", False)):
            with self.subTest(назва):
                р = self.записи[назва]
                звіриний = next(з for з in рисунок.спостереження(р) if з["motif"] == "animal_skin")
                self.assertEqual(рисунок.приглушений_звіриний(р, звіриний), тихий)


class Матеріали(ПравилаНаЗаписах):
    def _блиск(self, *назви):
        вимір = блиск.виміряти(self._речі(*назви), None)
        return вимір.полиск, вимір.поверхні + вимір.метал

    def test_тло_полиску_дає_лише_великий_одяг(self):
        """K-MAT-04: шкіряні сумка й взуття та срібні сережки з м'яким відсвітом — не друге тло образу."""
        низ, сумка, взуття, сережки = self._речі("шовковий_низ", "сумка", "взуття", "сережки")
        тло, поверхні = self._блиск("шовковий_низ", "сумка", "взуття", "сережки")
        self.assertEqual(тло, (низ.ід,))
        self.assertEqual(поверхні, (сережки.ід,))
        верх = self.записи["шовковий_верх"]
        self.assertEqual(self._блиск("шовковий_верх", "шовковий_низ")[0], (верх.ід, низ.ід))

    def test_атлас_і_люрекс_блиск_за_матеріалом(self):
        """K-MAT-04: «Counted as shine: metal, sequins, patent, satin, lurex» — фото каже про них лише «silky»."""
        for назва in ("атлас", "люрекс"):
            with self.subTest(назва):
                тло, поверхні = self._блиск(назва, "шовковий_низ")
                self.assertEqual((тло, поверхні), ((self.записи["шовковий_низ"].ід,), (self.записи[назва].ід,)))

    def test_атлас_на_зоні_притягує_погляд(self):
        """K-COL-08: той самий атлас, що й у K-MAT-04, — блиск на декольте, від якого вона просить відвести погляд."""
        день = під_день.день(Ситуація(1, {"мета_зони": Факт(("neckline",), "форма")}))
        for назва, клас, вирок in (("атлас", "shiny", "не"), ("шовковий_верх", "faint", "так")):
            with self.subTest(назва):
                річ_блиску = replace(self.записи[назва], запис=річ_запису(f"place top | shine amount {клас}").запис)
                self.assertEqual(під_день.судити(річ_блиску, день).свідчення["K-COL-08"][0], вирок)


class Постать(ПравилаНаЗаписах):
    КРОЇ = {"обʼємний_верх": "place top | kind sweater | hem widest hips",
            "туніка": "place top | kind tunic | hem mid-thigh",
            "розкльошений_низ": "place bottom | kind trousers | rise high | hem floor",
            "довгий_шар": "place outer layer | kind kimono | hem below knee | closure front does not meet",
            "короткий_шар": "place outer layer | kind blazer | hem waist | closure front does not meet"}

    def _речі(self, *назви):
        """Записані речі з краєм, поясом і полами в новому записі."""
        return [replace(р, запис=прочитати(self.КРОЇ[н], РЕДАКЦІЯ)) if н in self.КРОЇ else р
                for н, р in zip(назви, super()._речі(*назви))]

    def _факти(self, речі, носіння, *, вища=False):
        сказала = {"мета_важливо": Факт(("taller",), "форма")} if вища else {}
        день = replace(_день(), профіль=мірки.профіль_суду({"зріст": 168}), ситуація=Ситуація(1, сказала))
        return {код: (факти, іди) for код, факти, іди in силует.числа(речі, день, вдягнено=носіння)}

    def _поділ(self, верх, край, *, вища=True):
        речі = self._речі(верх, "розкльошений_низ")
        факти, іди = self._факти(речі, {речі[0].ід: {"hem_visible": край}}, вища=вища).get(силует.ПОДІЛ, ({}, ()))
        return факти.get("position"), len(іди)

    def test_поділ_навпіл_заправлений_і_туніка(self):
        """K-SIL-02: край на стегнах ділить фігуру навпіл, туніка — нижче, а в заправленого верху межею є пояс низу."""
        self.assertEqual(self._поділ("обʼємний_верх", "yes"), ("even", 1))
        self.assertEqual(self._поділ("туніка", "yes"), ("below", 1))
        self.assertEqual(self._поділ("обʼємний_верх", "no"), ("above", 2))
        self.assertEqual(self._поділ("обʼємний_верх", None), (None, 0))
        # Без мети «довша лінія» радити є що лише про рівний поділ: нерівний K-SIL-02 і так вважає живішим.
        self.assertEqual(self._поділ("обʼємний_верх", "yes", вища=False), ("even", 1))
        self.assertEqual(self._поділ("туніка", "yes", вища=False), (None, 0))
        self.assertEqual(self._поділ("обʼємний_верх", "no", вища=False), (None, 0))
        # Край під шаром сховано шаром, а не заправкою.
        верх, низ, шар = self._речі("обʼємний_верх", "розкльошений_низ", "короткий_шар")
        носіння = {верх.ід: {"hem_visible": "no", "visible_under_coat": "yes"}, низ.ід: {"visible_under_coat": "yes"}}
        self.assertNotIn(силует.ПОДІЛ, self._факти([верх, низ, шар], носіння))

    def test_вертикаль_дає_лише_довгий_відкритий_шар(self):
        """K-SIL-04: «open long layers»; відкритий жакет до талії вертикалі не дає."""
        for шар, є in (("довгий_шар", True), ("короткий_шар", False)):
            with self.subTest(шар):
                факти = self._факти(self._речі("обʼємний_верх", "розкльошений_низ", шар), {}, вища=True)
                self.assertEqual("outfit_open_layer_vertical_edges" in факти, є)

    def test_обсяг_без_названої_лінії_питання_стилістці(self):
        """K-SIL-03: вільний светр і широкі штани, а лінії в `worn` нема — код питає про неї, жінці не каже нічого."""
        крій = ("place top | kind sweater | fit top voluminous; waist loose",
                "place bottom | kind skirt | fit hips loose | toward hem flares")
        речі = [replace(р, запис=прочитати(рядки, РЕДАКЦІЯ))
                for р, рядки in zip(self._речі("обʼємний_верх", "розкльошений_низ"), крій)]
        день = під_день.день(Ситуація(1))
        вимір = обсяг_силуету.виміряти(речі, день)
        (код, факти, іди, _), = обсяг_силуету.причини(речі, день, вимір=вимір)[0]
        self.assertEqual((іди, факти["visible_line"]), (tuple(р.ід for р in речі), "not_stated"))
        self.assertIsNone(величини.слова(код, факти))
        названо = {речі[0].ід: {"visible_line": "defined_waist"}}
        self.assertEqual(обсяг_силуету.причини(речі, день, вдягнено=названо), ((), frozenset()))
        # На її фото носіння ніхто не задумував: незнане там лишається незнаним.
        self.assertEqual(обсяг_силуету.виміряти(речі, replace(день, лише_видиме=True)).адреси, ())

    def test_плече_на_місці_просить_глянути_на_шов(self):
        """K-FIT-01, K-OUT-41: шов має лежати на краю плеча там, де запис каже «на місці» чи «підкладене». Мовчимо про
        спущене плече й реглан, про плече між двома словами чи невідоме і про річ без рукавів."""
        верх, сукня = "place top | kind shirt | sleeve wrist | shoulder ", "place dress | kind dress | sleeve "
        for рядки, є in ((верх + "natural", True), (сукня + "elbow | shoulder natural", True),
                         ("place outer layer | kind blazer | sleeve wrist | shoulder padded", True),
                         (верх + "dropped", False), (верх + "raglan", False), (верх + "natural / dropped", False),
                         (верх + "?", False), (сукня + "sleeveless | shoulder natural", False),
                         ("place outer layer | kind vest | sleeve sleeveless | shoulder natural", False)):
            with self.subTest(рядки):
                self.assertEqual("плеч" in (примірка.речення(річ_запису(рядки), ()) or ""), є)

    def test_сукня_з_розрізом_чи_відкритою_спиною_каже_як_стати_на_фото(self):
        """Тема 6 §3.7b: найкращий ракурс — властивість речі. Шліца ззаду й розріз, видний лише зблизька, його не мають."""
        нога, спина = "вистав уперед ногу", "глянь через плече"
        for рядки, слова in (("d slit at side, at once: розріз", (нога,)), ("d slit at front, main: розріз", (нога,)),
                             ("d slit at back, at once: шліца", ()), ("d slit at side, up close: розріз", ()),
                             ("back open to waist", (спина,)), ("back closed", ()), ("back ?", ()),
                             ("d slit at side, main: розріз\nback below waist", (нога, спина))):
            with self.subTest(рядки):
                речення = примірка.речення(річ_запису("place dress | kind dress\n" + рядки), ()) or ""
                self.assertEqual(tuple(с for с in (нога, спина) if с in речення), слова)
        self.assertIsNone(примірка.речення(річ_запису("place top | kind shirt\nback open to waist"), ()))

    def test_сукня_зі_зборками_сама_просить_третьої_речі(self):
        """K-SIL-09: зборка — буденна будова, інтересу вона не несе; про драпірування код не знає."""
        день = replace(_день(), погода="mild")
        for назва, деталь, вердикт in (("сукня_зборки", "gathers", "так"),
                                       ("сукня_драпірування", "draping", "невідомо")):
            with self.subTest(назва):
                запис = прочитати(f"{рядок_деталі(деталь)}place dress | kind dress", РЕДАКЦІЯ)
                (код, стан, _), = третя_річ.виміряти([replace(self.записи[назва], запис=запис)], день).вердикти
                self.assertEqual((код, стан), ("outfit_dress_alone", вердикт))

    def test_кожен_убір_із_твердою_тулією_просить_глянути_на_чоло(self):
        """K-HAT-01: не лише капелюх — кепка й панама теж; в'язана шапка тягнеться."""
        for назва, вид, є in (("кепка", "cap", True), ("панама", "bucket hat", True), ("шапка", "knit hat", False)):
            with self.subTest(назва):
                убір = replace(self.записи[назва],
                               запис=прочитати(f"place headwear | kind {вид} | holds shape between", РЕДАКЦІЯ))
                self.assertEqual("не тисне на чоло" in (примірка.речення(убір, ()) or ""), є)
