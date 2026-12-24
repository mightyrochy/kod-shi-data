"""Параметр крамниці з назвою доходить до правила одним шляхом: фід → запис речі → Річ (Річ-запис-речі, п.8)."""
from os.path import join
from tempfile import TemporaryDirectory
from unittest import TestCase

import фід_каталог
from ядро import придатність, річ
from ядро.записи_речей import вкласти
from ядро.річ_таблиці import Крамниця
from ядро.тести.записи_проб import вкладений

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
ВИДИ = {"чоботи": "place shoes | kind tall boots", "пальто": "place outer layer | kind coat | collar lapels",
        "мовчить": "place outer layer | kind coat"}


class ФактКрамниці(TestCase):
    @classmethod
    def setUpClass(cls):
        with TemporaryDirectory() as тека:
            шлях = join(тека, "фід.xml")
            with open(шлях, "w", encoding="utf-8") as файл:
                файл.write(ФІД)
            cls.рядки = фід_каталог.прогін(шлях, [], ліміт_фото=0, кеш=join(тека, "кеш.json"))["каталог"]

    def _річ(self, ід, рядки=None):
        """Річ рядка фіду, що дістав запис так, як його кладе збирач."""
        рядок = next(р for р in self.рядки if р["id"] == ід)
        return річ.читати(вкладений(рядок, рядки or ВИДИ[ід]))

    def test_невидиме_й_невідоме_дає_крамниця(self):
        чоботи = self._річ("чоботи")
        крамниця = чоботи.запис.крамниця
        self.assertEqual((крамниця.наповнювач, крамниця.сезон, крамниця.підошва), ("fleece", ("winter",), ("rubber",)))
        self.assertIs(придатність.утеплена(чоботи), True)

    def test_сказане_без_утеплювача_доходить_до_правила_тепла(self):
        self.assertIs(придатність.утеплена(self._річ("пальто", "place outer layer | kind coat | warms ?")), False)

    def test_видиме_каже_запис_а_не_параметр(self):
        """Комір і бортність крамниця назвала параметрами: їх читає модель поруч із фото."""
        запис = self._річ("пальто").запис
        self.assertEqual(запис["collar.type"].слова, ("lapels",))
        self.assertFalse(запис["closure.front"].знаємо)

    def test_слова_опису_назви_й_здогад_збирача_не_факт(self):
        рядок = next(р for р in self.рядки if р["id"] == "мовчить")
        річ_ = self._річ("мовчить")
        self.assertEqual(річ_.запис.крамниця, Крамниця())
        self.assertEqual((річ_.запис.рядки, річ_.запис.доповнення), (ВИДИ["мовчить"], ""))  # нічого з опису не дописано
        self.assertEqual({к for к in рядок if к in ("бортність", "комір", "наповнювач", "пояс", "рукав", "застібка")}, set())

    def test_слово_збирача_з_опису_не_факт(self):
        from параметри_крамниці import факти
        self.assertEqual(факти({"утеплювач": "синтепон", "утеплювач_джерело": "опис"}, "верхній_шар"), {})
        self.assertEqual(set(факти({"утеплювач": "синтепон"}, "верхній_шар")), {"insulation"})
        for видиме in ({"силует": "прямий"}, {"бортність": "двобортне"}, {"комір": "стійка"}):
            for параметри in (видиме, {"~" + к: з for к, з in видиме.items()}):
                self.assertEqual(факти(параметри, "верхній_шар"), {}, параметри)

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
        for рядок in вкласти(self.рядки, {}):
            self.assertNotIn("факти_крамниці", рядок)
