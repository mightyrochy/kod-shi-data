"""Ядро-час-палітра (17601): таблиця одягу вантажу дає ті самі лічби, що й `одяг_у_вікні` на льоту."""
import os
import shutil
import tempfile
from unittest import TestCase

import міст_основи as МО
import таблиця_збирання as ТЗ
import таблиця_каталогу as ТК

_ТЕКА_ДЖЕРЕЛ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_ФІД = "каталог_brief.xml"


def _речі():
    """Великі речі двох видів кольору — точки Lab і вікна слова (з частковим перетином вікон основ) — і дрібниці,
    що в таблицю не йдуть (малий слот, без кольору)."""
    речі = []
    for н, (L, a, b) in enumerate((L, a, b) for L in (25, 45, 65, 85) for a in (-30, 0, 30, 60) for b in (-40, 0, 30, 60)):
        речі.append({"id": "т%d" % н, "слот": ("верх", "низ", "сукня", "верхній_шар")[н % 4], "lab": [L, a, b]})
    for н, вікно in enumerate(([40, 70, 20, 60, [0, 60]], [60, 95, 5, 30, [60, 140]], [10, 40, 0, 20, None],
                                [45, 55, 30, 80, [200, 260]])):
        речі.append({"id": "в%d" % н, "слот": "верх", "колір_не_вимір": {"свідок": "shop_word", "вікно": вікно}})
    речі.append({"id": "дрібниця", "слот": "сумка", "lab": [50, 40, 20]})
    речі.append({"id": "безколірна", "слот": "верх"})
    return речі


class ТаблицяОдягу(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.тека = tempfile.mkdtemp()
        for м in МО.МОДУЛІ_ОДЯГУ:
            shutil.copy(os.path.join(_ТЕКА_ДЖЕРЕЛ, м + ".py"), cls.тека)
        cls.речі = _речі()
        т = ТЗ.зібрати_одяг(cls.речі, _ФІД, "відбиток0000", тека=cls.тека)
        ТЗ.записати_одяг(т, os.path.join(cls.тека, МО.ТАБЛИЦЯ_ОДЯГУ))
        cls.таблиця = т
        осн, _ = МО.ґратка_основ()
        cls.hex = sorted({hx for к, (hx, _ім) in осн.items() if к.split("·")[1:2] != ["нейтраль"]})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.тека)

    def setUp(self):
        МО._ОДЯГ_ТАБЛИЦЯ.clear()
        self.addCleanup(МО._ОДЯГ_ТАБЛИЦЯ.clear)
        self._стан = dict(ТК.СТАН)
        ТК.СТАН.clear()
        ТК.СТАН.update(стан="вжито", фід="відбиток0000")
        self.addCleanup(lambda: (ТК.СТАН.clear(), ТК.СТАН.update(self._стан)))
        МО.таблиця_одягу(self.тека)

    def _жива(self, речі):
        return {hx: МО.одяг_у_вікні(речі, МО.вікно_основи(hx)) for hx in self.hex}

    def test_таблиця_дає_ті_самі_лічби_для_всіх_клітинок_і_нагод(self):
        """Нагода зрізає речі (і береться підмножина, і порядок інший): лічба — перетин мас, не весь каталог."""
        self.assertEqual(МО.СТАН_ТАБЛИЦІ_ОДЯГУ["стан"], "вжито")
        self.assertTrue(any(v["так"] or v["невідомо"] for v in self._жива(self.речі).values()))
        for назва, речі in (("усі", self.речі), ("половина", self.речі[::2]), ("навпаки", self.речі[::-1]), ("нічого", [])):
            with self.subTest(нагода=назва):
                self.assertEqual(МО.лічба_одягу(речі, self.hex, "/де/завгодно/" + _ФІД), self._жива(речі))
                self.assertEqual(МО.СТАН_ТАБЛИЦІ_ОДЯГУ["на_льоту"], 0)

    def test_основи_нема_в_таблиці_лічить_на_льоту_а_решту_з_таблиці(self):
        """Hex не з ґратки (основа з її речі) — повільний шлях лише для нього, лічба та сама."""
        чужий = "#3a7f5b"
        self.assertNotIn(чужий, self.таблиця["клітинки"])
        вих = МО.лічба_одягу(self.речі, [чужий, self.hex[0], чужий], "x/" + _ФІД)
        self.assertEqual(МО.СТАН_ТАБЛИЦІ_ОДЯГУ["на_льоту"], 1)
        self.assertEqual(вих[чужий], МО.одяг_у_вікні(self.речі, МО.вікно_основи(чужий)))
        self.assertEqual(вих[self.hex[0]], self._жива(self.речі)[self.hex[0]])

    def test_таблиця_не_годиться_лічба_та_сама_на_льоту(self):
        """Інший фід каталогу, не вжита таблиця каталогу, інше ім'я фіду — усе рахується на льоту, вихід той самий."""
        очікувано = {hx: v for hx, v in self._жива(self.речі).items()}
        випадки = (("інший фід", {"фід": "інший"}, "x/" + _ФІД), ("каталог не вжито", {"стан": "застаріла"}, "x/" + _ФІД),
                   ("інше ім'я фіду", {}, "x/каталог_інший.xml"))
        for назва, зміна, шлях in випадки:
            with self.subTest(назва):
                ТК.СТАН.update(стан="вжито", фід="відбиток0000")
                ТК.СТАН.update(зміна)
                self.assertEqual(МО.лічба_одягу(self.речі, self.hex, шлях), очікувано)
                self.assertEqual(МО.СТАН_ТАБЛИЦІ_ОДЯГУ["на_льоту"], len(self.hex))

    def test_змінений_модуль_робить_таблицю_застарілою(self):
        тека = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, тека)
        for м in МО.МОДУЛІ_ОДЯГУ:
            shutil.copy(os.path.join(self.тека, м + ".py"), тека)
        shutil.copy(os.path.join(self.тека, МО.ТАБЛИЦЯ_ОДЯГУ), тека)
        with open(os.path.join(тека, "колір_відношення.py"), "a", encoding="utf-8") as f:
            f.write("\n# змінено\n")
        МО._ОДЯГ_ТАБЛИЦЯ.clear()
        self.assertIsNone(МО.таблиця_одягу(тека))
        self.assertEqual(МО.СТАН_ТАБЛИЦІ_ОДЯГУ["стан"], "застаріла")
        self.assertIn("колір_відношення", МО.СТАН_ТАБЛИЦІ_ОДЯГУ["чому"])

    def test_нема_таблиці_чи_зіпсована_лічить_на_льоту(self):
        порожня = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, порожня)
        МО._ОДЯГ_ТАБЛИЦЯ.clear()
        self.assertIsNone(МО.таблиця_одягу(порожня))
        self.assertEqual(МО.СТАН_ТАБЛИЦІ_ОДЯГУ["стан"], "нема")
        with open(os.path.join(порожня, МО.ТАБЛИЦЯ_ОДЯГУ), "wb") as f:
            f.write("не gzip".encode("utf-8"))
        МО._ОДЯГ_ТАБЛИЦЯ.clear()
        self.assertIsNone(МО.таблиця_одягу(порожня))
        self.assertEqual(МО.СТАН_ТАБЛИЦІ_ОДЯГУ["стан"], "зіпсована")
        вих = МО.лічба_одягу(self.речі, self.hex[:3], "x/" + _ФІД)
        self.assertEqual(вих, {hx: v for hx, v in self._жива(self.речі).items() if hx in self.hex[:3]})
