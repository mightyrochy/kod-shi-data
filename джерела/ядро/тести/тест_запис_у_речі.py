"""Новий запис у `Річ`: місце ядра з місця запису, читання для правил, річ без запису мовчить."""
import unittest
from collections import Counter

from ядро import питання_речі as таблиця
from ядро.місце_речі import СЛОТИ_ЗАПИСУ, за_записом
from ядро.поняття import НЕВІДОМО, Річ
from ядро.правила_речі import основа
from ядро.річ_таблиці import НЕ_ПИТАЛИ
from ядро.тести.записи_проб import речі_проб, річ_запису


class Місце(unittest.TestCase):
    def test_кожне_місце_таблиці_має_місце_ядра_або_інше(self):
        слоти = {м: річ_запису(f"place {м}").слот for м in таблиця.слова("place")}
        self.assertLessEqual(set(слоти.values()), {*СЛОТИ_ЗАПИСУ, "інше"})
        self.assertEqual({м for м, слот in слоти.items() if слот == "інше"},
                         {"hosiery", "glasses", "watch", "swimwear", "underwear and sleepwear"})
        self.assertEqual([слоти[м] for м in ("jumpsuit", "headwear", "scarf", "outer layer")],
                         ["сукня", "головний_убір", "шарф", "верхній_шар"])

    def test_кілька_місць_і_вид_для_сну(self):
        for рядки, слот in (("place underwear and sleepwear / bottom | kind trousers", "bottom"), ("place top / outer layer", "top"),
                            ("place underwear and sleepwear | kind pyjamas", "комплект"),
                            ("place underwear and sleepwear | kind briefs", "інше"), ("kind dress", НЕВІДОМО)):
            with self.subTest(рядки):
                self.assertEqual(річ_запису(рядки).слот, слот)


class Читання(unittest.TestCase):
    def test_без_запису_жодне_питання_не_дає_ні_відповіді_ні_звичного(self):
        порожня = основа.запис(Річ("р", "верх"))
        for ключ in таблиця.ВІДПОВІДІ:
            self.assertEqual((порожня[ключ].стан, порожня[ключ].слова), (НЕ_ПИТАЛИ, ()), ключ)
        self.assertEqual((порожня.деталі, порожня.кольори, порожня.матеріали, порожня.рисунки, порожня.стилі,
                          порожня.вади), ((),) * 6)
        self.assertEqual(основа.носії(Річ("р", "верх")), (порожня,))

    def test_носії_комплекту_його_речі(self):
        комплект = річ_запису("place set | kind matching set\n+\nplace top | kind cami or bandeau\n+\nplace bottom | kind shorts")
        self.assertEqual([н["kind"].слова for н in основа.носії(комплект)], [("cami or bandeau",), ("shorts",)])
        топ = річ_запису("place top | kind cami or bandeau")
        self.assertEqual(основа.носії(топ), (топ.запис,))

    def test_речі_проб(self):
        речі = речі_проб()
        self.assertEqual(len(речі), 338)
        слоти = Counter(р.слот for р in речі.values())
        self.assertNotIn(НЕВІДОМО, слоти)
        self.assertTrue(all(р.слот == за_записом(р.запис) and р.крамниця != НЕВІДОМО for р in речі.values()))


if __name__ == "__main__":
    unittest.main()
