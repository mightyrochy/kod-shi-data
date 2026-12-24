"""Перевірка входу для порівняння принтів на записах пари та контрольних змінах окремих полів."""
from dataclasses import replace
from unittest import TestCase

from ядро import поверхні, рисунок, річ
from ядро.поняття import НЕ_ПЕВНИЙ, Факт
from ядро.порівняння_рисунків import вхід, зіставити
from ядро.тести.записи_проб import місце_слота, річ_запису
from ядро.тести.тест_пара_рисунків import _записи


def _зміна(запис, **поля):
    """Змінює ознаки одного мотиву для контролю, залишаючи решту фікстури як є."""
    факт = запис.код["print"]
    мотив, = факт.значення
    return replace(запис, код=dict(запис.код, print=replace(факт, значення=(dict(мотив, **поля),))))


class ПорівнянняРисунків(TestCase):
    """Видимість, виміри та роль рисунка в готовому образі."""

    def setUp(self):
        """Читає ті самі записи, що й наскрізна перевірка суду."""
        self.сукня, self.жилет, self.комплект, self.шапка = map(річ.читати, _записи())
        self.видно = {self.сукня.ід: {"visible_under_coat": "yes"}}

    def test_невідомо_чи_видно_і_сховано(self):
        """Закритий мотив не утворює пари, брак відомостей про носіння залишає питання відкритим."""
        пара = [self.сукня, self.жилет]
        self.assertEqual(вхід(пара), (None, ("видимість рисунка",)))
        сховано = {self.сукня.ід: {"visible_under_coat": "no"}, self.жилет.ід: {"unbuttoned": "yes"}}
        self.assertEqual(вхід(пара, сховано), (False, ()))
        розстебнуто = {self.жилет.ід: {"unbuttoned": "yes"}}
        self.assertEqual(вхід(пара, розстебнуто), вхід(пара, self.видно))
        локальний = _зміна(self.сукня, placement="placed")
        self.assertEqual(вхід([локальний, self.жилет], розстебнуто), (None, ("видимість рисунка",)))

    def test_клітинка_на_різних_фактурах(self):
        """Два класи small: масштаб один, тож не вистачає лише ролей."""
        очікуване = None, ("домінанта рисунків",)
        self.assertEqual(вхід([self.сукня, self.жилет], self.видно), очікуване)
        self.assertEqual(вхід([self.жилет, self.сукня], self.видно), очікуване)

    def test_зіставні_класи(self):
        """Споріднені мотиви: один клас чи рознесені — вхід є; сусідні, непевний і невідомий «≥ ×2» не доводять."""
        for клас, досить in (("small", True), ("large", True), ("medium", False), ("невідомо", False),
                             ({НЕ_ПЕВНИЙ: ["small", "large"]}, False)):
            with self.subTest(клас=клас):
                брак = вхід([self.сукня, _зміна(self.жилет, scale=клас)], self.видно)[1]
                self.assertEqual("масштаб рисунка" in брак, not досить)

    def test_роль_у_готовому_образі(self):
        """Барви й класи двох різних мотивів записані, домінанта та роль можливого тла не засвідчені."""
        # Два списки кольорів без збігу ще не засвідчують зв'язку барв.
        self.assertEqual(вхід([self.сукня, self.шапка]),
                         (None, ("домінанта рисунків", "спільна барва рисунків")))
        тло = ("домінанта рисунків", "роль рисунка в образі")
        # Зведений колір комплекту не є барвою окремого мотиву.
        self.assertEqual(вхід([self.комплект, self.шапка]), (None, (тло[0], "колір рисунка", тло[1])))
        self.assertEqual(вхід([_зміна(self.сукня, scale="micro"), self.шапка]),
                         (None, (*тло, "спільна барва рисунків")))

    def test_можливий_другий_принт(self):
        """Річ без запису може мати принт. Непевне спостереження не переважує стару колонку певністю."""
        self.assertEqual(вхід([self.шапка]), (False, ()))
        self.assertEqual(вхід([], поза_каталогом=1), (False, ()))
        self.assertEqual(вхід([self.шапка], поза_каталогом=1), (None, ("візерунок",)))
        дані = self.комплект.код
        варіанти = Факт(НЕ_ПЕВНИЙ, "фото", межі=("none", дані["print"].значення))
        непевний = replace(self.комплект, код=dict(дані, print=варіанти))
        self.assertEqual(вхід([непевний, self.шапка]), (None, ("візерунок",)))
        однотонний = replace(self.комплект, код=dict(дані, print=Факт("none", "фото")))
        self.assertEqual(вхід([однотонний, self.шапка]), (False, ()))

    def _суд(self, а, б, ролі=("lead", "support"), невідомих=0):
        from ядро import суд
        from ядро.поняття import Ситуація, Вирок

        носіння = tuple({"item": н, "print_role": роль, "print_visible": "yes"}
                        for н, роль in zip(("a", "b"), ролі))
        вирок = суд.судити_фото({"a": а, "b": б}, Ситуація(1), {}, носіння=носіння, невідомих=невідомих)
        self.assertIsInstance(вирок, Вирок)
        return вирок.чекліст["excess.print_budget"], {
            з.код: з for з in вирок.заяви if з.код.startswith("print_")
        }

    def test_порівнює_мірки_навіть_коли_інший_вхід_відсутній(self):
        """Ті самі два записи з контролем тільки класу масштабу, ролі й невідомої третьої речі."""
        а, б = self.сукня, _зміна(self.жилет, scale="large")
        пункт, заяви = self._суд(а, б)
        self.assertEqual(пункт, {"стан": "суджено", "результат": 0})
        for код in ("print_family_separated", "print_colour_echo"):
            self.assertTrue(заяви[код].значення["опора"])
            self.assertEqual(set(заяви[код].речі), {"a", "b"})
        self.assertEqual(заяви["print_colour_echo"].значення["факти"]["shades"], ["white"])
        self.assertEqual(заяви["print_family_separated"].значення["факти"]["difference"], "texture")
        пункт, заяви = self._суд(а, self.жилет, ролі=(None, None), невідомих=1)
        self.assertIn("домінанта рисунків", пункт["поле"])
        self.assertIn("візерунок", пункт["поле"])
        self.assertIn("print_family_close", заяви)
        self.assertNotIn("print_family_separated", заяви)
        self.assertIn("print_colour_echo", заяви)

    def test_відіграє_роль_фактура_й_масштаб_разом(self):
        а = _зміна(self.сукня, scale="small")
        б = _зміна(self.жилет, scale="large")
        self.assertIn("print_family_separated", self._суд(а, б)[1])
        б = replace(б, код=а.код | {"print": б.код["print"]}, поля=а.поля)
        self.assertNotIn("print_family_separated", self._суд(а, б)[1])
        суміжний = _зміна(self.жилет, scale="medium")
        self.assertNotIn("print_family_separated", self._суд(а, суміжний)[1])
        непевний = _зміна(self.жилет, scale={НЕ_ПЕВНИЙ: ["small", "large"]})
        self.assertNotIn("print_family_separated", self._суд(а, непевний)[1])

    def test_задум_не_підміняє_властивості_й_колір_ділянки(self):
        а = _зміна(self.сукня, scale="micro")
        б = _зміна(self.жилет, placement="border")
        пункт, заяви = self._суд(а, б, ("lead", "lead"))
        self.assertIn("колір рисунка", пункт["поле"])
        self.assertNotIn("print_colour_echo", заяви)
        self.assertIn("print_several_leads", заяви)
        self.assertNotIn("print_several_leads", self._суд(а, б)[1])
        пункт, заяви = self._суд(а, б, ("background", "lead"))
        self.assertEqual(пункт["стан"], "нема_чого")
        self.assertEqual(заяви["print_quiet_background"].речі, ("a",))
        self.assertNotIn("print_quiet_background", self._суд(self.сукня, б, ("background", "lead"))[1])


def _з_рисунком(ід, місце, колір, що, розмір="medium", контраст="medium / sharp", лінії="straight"):
    """Річ за новим записом із суцільним рисунком на основі кольору `колір`."""
    return річ_запису("\n".join((
        f"place {місце_слота(місце)} | kind {місце_слота(місце)}", f"c base, main, {колір}, {колір}, medium, clear, warm: {колір}",
        f"pattern what {що}; size {розмір}; contrast {контраст}; lines {лінії}; where all over",
        "surface smooth | relief flat")), ід)


class ПорівнянняЗаНовимЗаписом(TestCase):
    """Пункти `рисунок` і пункти кольору нового запису читають ті самі правила пари."""

    def test_пункт_рисунка_стає_спостереженням(self):
        п, = рисунок.спостереження(_з_рисунком("а", "верх", "blue", "stripe", лінії="straight, round"))
        self.assertEqual((п["motif"], п["scale"], п["placement"], п["geometry"]),
                         ("stripes", "medium", "all_over", "mixed"))
        self.assertEqual(рисунок.кандидати_ознаки(п, "contrast"), {"moderate", "high"})

    def test_меланж_не_рисунок_а_нема_відповіді_не_знаємо(self):
        self.assertEqual(рисунок.спостереження(річ_запису("place top | kind верх\npattern what melange", "а")), ())
        self.assertEqual(рисунок.спостереження(річ_запису("place top | kind верх\npattern none", "а")), ())
        self.assertIsNone(рисунок.спостереження(річ_запису("place top | kind верх", "а")))

    def test_пара_без_спільного_кольору_й_близького_розміру_зіткнення(self):
        речі = [_з_рисунком("а", "верх", "blue", "stripe"), _з_рисунком("б", "низ", "yellow", "floral")]
        вимір = зіставити(поверхні.прочитати(речі))
        self.assertEqual([код for код, _, _ in вимір.зауваження if код.startswith("print_")][-1:],
                         ["print_power_clash"])

    def test_спільна_родина_слова_не_розсипає_мікс(self):
        речі = [_з_рисунком("а", "верх", "blue", "stripe", розмір="large"),
                _з_рисунком("б", "низ", "blue", "floral", розмір="small")]
        коди = [код for код, _, _ in зіставити(поверхні.прочитати(речі)).зауваження]
        self.assertNotIn("print_mix_no_shared_colour", коди)
        речі[1] = _з_рисунком("б", "низ", "yellow", "floral", розмір="small")
        коди = [код for код, _, _ in зіставити(поверхні.прочитати(речі)).зауваження]
        self.assertIn("print_mix_no_shared_colour", коди)

    def test_два_сусідні_розміри_не_стверджують_однакового(self):
        речі = [_з_рисунком("а", "верх", "blue", "stripe", розмір="small / medium"),
                _з_рисунком("б", "низ", "blue", "stripe", розмір="medium")]
        вимір = зіставити(поверхні.прочитати(речі))
        self.assertNotIn("print_family_close", [код for код, _, _ in вимір.зауваження])
        self.assertIn("масштаб рисунка", вимір.вхід[1])
