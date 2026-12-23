"""Параметр крамниці з назвою доходить до правила одним шляхом: фід → запис речі → Річ (Річ-запис-речі, п.8)."""
from os.path import join
from tempfile import TemporaryDirectory
from unittest import TestCase

import фід_каталог
from ядро import придатність, річ
from ядро.записи_речей import вкласти

ФІД = """<yml_catalog><shop><categories><category id="1">сукня</category><category id="2">взуття</category>
<category id="3">верхній одяг</category></categories><offers>
<offer id="чоботи"><name>Чоботи жіночі</name><price>100</price><categoryId>2</categoryId>
<param name="слот">взуття</param><param name="~Сезон">Зима</param><param name="~Матеріал підкладки">Байка</param>
<param name="~Матеріал підошви">Гума</param></offer>
<offer id="пальто"><name>Пальто жіноче</name><price>100</price><categoryId>3</categoryId>
<param name="слот">верхній_шар</param><param name="~Утеплювач">Без утеплювача</param>
<param name="~Комір">Стійка</param><param name="~Бортність">Двобортне</param></offer>
<offer id="мовчить"><name>Пальто жіноче двобортне</name><price>100</price><categoryId>3</categoryId>
<param name="слот">верхній_шар</param><param name="силует">прямий</param><param name="бортність">двобортне</param>
<param name="опис">Двобортне пальто на синтепоні, комір-стійка, пояс, рукав реглан, ґудзики. Сезон зима.</param></offer>
</offers></shop></yml_catalog>"""
ВИДИ = {"чоботи": ("взуття", "boots"), "пальто": ("верхній_шар", "coat"), "мовчить": ("верхній_шар", "coat")}


def _записи(**коди):
    """Записи трьох речей фіду; `коди` — що каже фото, крім виду."""
    return {ід: {"опис": "Річ", "місце": місце, "джерело_місця": "код", "крамниця": [],
                 "код": {"kind": вид, **коди.get(ід, {})}} for ід, (місце, вид) in ВИДИ.items()}


class ФактКрамниці(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as тека:
            шлях = join(тека, "фід.xml")
            with open(шлях, "w", encoding="utf-8") as файл:
                файл.write(ФІД)
            cls.рядки = фід_каталог.прогін(шлях, [], ліміт_фото=0, кеш=join(тека, "кеш.json"))["каталог"]

    def _речі(self, **коди):
        return {р["id"]: р for р in вкласти(self.рядки, _записи(**коди))}

    def test_невидиме_й_невідоме_дає_крамниця_з_назвою_параметра(self):
        рядок = self._речі()["чоботи"]
        код = річ.читати(рядок).код
        self.assertEqual(код["insulation"].значення, {"filling": "fleece", "degree": "warm"})
        self.assertEqual((код["shop_season"].значення, код["sole_material"].значення), (("winter",), "rubber"))
        for поле in ("insulation", "shop_season", "sole_material"):
            self.assertEqual(код[поле].джерело, "крамниця", поле)
        self.assertEqual(рядок["мітки_речі"]["підстави_крамниці"]["insulation"], ["parameters[матеріал підкладки]"])
        self.assertEqual(річ.читати(рядок).поля["підошва"].значення, ("rubber",))

    def test_сказане_без_утеплювача_доходить_до_правила_тепла(self):
        self.assertEqual(придатність.ступені_утеплення(річ.читати(self._речі()["пальто"])), ("none",))

    def test_крамниця_й_фото_суперечать_видно_обидва_джерела(self):
        мітки = self._речі(пальто={"collar": "lapels"})["пальто"]["мітки_речі"]
        self.assertEqual((мітки["код"]["collar"], мітки["крамниця_каже"]["collar"]), ("lapels", "band"))
        self.assertNotIn("collar", мітки["крамниця"])
        самі = self._речі(пальто={"collar": "band"})["пальто"]["мітки_речі"]
        self.assertNotIn("collar", самі.get("крамниця_каже", {}))

    def test_вагання_фото_розв_язує_крамниця(self):
        мітки = self._речі(пальто={"front_closure": {"не_певний": ["single_breasted", "double_breasted"]}})
        мітки = мітки["пальто"]["мітки_речі"]
        self.assertEqual(мітки["код"]["front_closure"], "double_breasted")
        self.assertIn("front_closure", мітки["крамниця"])

    def test_слова_опису_назви_й_здогад_збирача_не_факт(self):
        рядок = self._речі()["мовчить"]
        self.assertEqual(рядок["мітки_речі"]["код"], {"kind": "coat"})
        self.assertEqual({к for к in рядок if к in ("бортність", "комір", "наповнювач", "пояс", "рукав", "застібка")}, set())

    def test_слово_збирача_з_опису_не_факт(self):
        from параметри_крамниці import факти
        self.assertEqual(факти({"утеплювач": "синтепон", "утеплювач_джерело": "опис"}, "верхній_шар"), {})
        self.assertEqual(set(факти({"утеплювач": "синтепон"}, "верхній_шар")), {"insulation"})
        for видиме in ({"силует": "прямий"}, {"бортність": "двобортне"}, {"комір": "стійка"}):
            self.assertEqual(факти(видиме, "верхній_шар"), {}, видиме)
            self.assertTrue(факти({"~" + к: з for к, з in видиме.items()}, "верхній_шар"), видиме)

    def test_наповнювач_названо_всередині_складу(self):
        """K-OUT-27: «екопух» і «біопух» у складі крамниці — синтетика, хоч запис назвав їх пухом."""
        from параметри_крамниці import факти
        for склад, код in (("100% нейлон, наповнювач - 100% екопух", "synthetic"), ("Наповнювач: Біопух 230 100%", "synthetic"),
                           ("Поліестер 100%; наповнювач-пух 90%, пір'я 10%", "down"), ("утеплювач slimtex. Підкладка: 50% віскоза", "synthetic")):
            with self.subTest(склад):
                self.assertEqual(факти({"~склад": склад}, "верхній_шар")["insulation"]["значення"]["filling"], код)
        for склад in ("100% нейлон", "нейлон, наповнювач", "нейлон, наповнювач - 100% диво", "куртка з пухом"):
            self.assertNotIn("insulation", факти({"~склад": склад}, "верхній_шар"), склад)

    def test_ступінь_утеплення_каже_один_сезон_або_матеріал(self):
        from параметри_крамниці import факти
        непевно = {"не_певний": ["light", "warm"]}
        for підкладка, сезон, ступінь in (
                ("натуральне хутро", "осінь, зима", "warm"), ("байка", "осінь, зима", "light"),
                ("натуральне хутро", "", "warm"), ("натуральне хутро", "демісезон", "light"),
                ("вовна", "осінь, зима", непевно), ("вовна", "", непевно), ("вовна", "зима", "warm")):
            факт = факти({"~підкладка": підкладка, "~сезон": сезон}, "взуття")["insulation"]["значення"]
            self.assertEqual(факт["degree"], ступінь, (підкладка, сезон))
        for не_тепло in ("текстиль", "натуральна шкіра", "без підкладки"):
            self.assertNotIn("insulation", факти({"~підкладка": не_тепло}, "взуття"), не_тепло)

    def test_певний_ступінь_параметра_переважає_запис_а_непевний_ні(self):
        from ядро.записи_речей import _утеплення
        запис = {"filling": "wool", "degree": "warm"}
        self.assertEqual(_утеплення(запис, {"filling": "fleece", "degree": "light"}), {"filling": "fleece", "degree": "light"})
        непевно = {"filling": "wool", "degree": {"не_певний": ["light", "warm"]}}
        self.assertEqual(_утеплення(запис, непевно), запис)

    def test_факти_окремою_колонкою_далі_не_йдуть(self):
        for рядок in self._речі().values():
            self.assertNotIn("факти_крамниці", рядок)
