"""Перевірка входу для порівняння принтів на записах пари та контрольних змінах окремих полів."""
from dataclasses import replace
from unittest import TestCase

from ядро import річ
from ядро.поняття import НЕ_ПЕВНИЙ, Факт
from ядро.порівняння_рисунків import вхід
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
        """Два класи small та дві відомі поверхні не дають розмірів обох клітинок."""
        очікуване = None, ("домінанта рисунків", "розмір мотиву або період повтору")
        self.assertEqual(вхід([self.сукня, self.жилет], self.видно), очікуване)
        self.assertEqual(вхід([self.жилет, self.сукня], self.видно), очікуване)

    def test_зіставні_виміри(self):
        """Контрольні числа лише позначають наявність виміру в копіях, це не виміри каталожних речей."""
        for ключ in ("motif_size_cm", "repeat_cm"):
            with self.subTest(ключ=ключ):
                сукня = _зміна(self.сукня, **{ключ: 1.5})
                жилет = _зміна(self.жилет, **{ключ: 2})
                self.assertEqual(вхід([сукня, жилет], self.видно), (None, ("домінанта рисунків",)))
                self.assertIn("розмір мотиву або період повтору", вхід([сукня, self.жилет], self.видно)[1])
        сукня = _зміна(self.сукня, motif_size_cm=1.5)
        жилет = _зміна(self.жилет, repeat_cm=2, motif_size_cm={НЕ_ПЕВНИЙ: [1, 2]})
        self.assertIn("розмір мотиву або період повтору", вхід([сукня, жилет], self.видно)[1])

    def test_роль_у_готовому_образі(self):
        """Барви й класи двох різних мотивів записані, домінанта та роль можливого тла не засвідчені."""
        # Два списки кольорів без збігу ще не засвідчують зв'язку барв.
        self.assertEqual(вхід([self.сукня, self.шапка]),
                         (None, ("домінанта рисунків", "спільна барва рисунків")))
        тло = ("домінанта рисунків", "роль рисунка в образі")
        # Зведений колір комплекту не є барвою окремого мотиву.
        self.assertEqual(вхід([self.комплект, self.шапка]), (None, (тло[0], "колір рисунка", тло[1])))
        self.assertEqual(вхід([_зміна(self.сукня, contrast="tonal"), self.шапка]),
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
        """Ті самі два записи з контролем тільки розміру повтору, ролі й невідомої третьої речі."""
        а = _зміна(self.сукня, repeat_cm=1.5)
        б = _зміна(self.жилет, repeat_cm=3)
        пункт, заяви = self._суд(а, б)
        self.assertEqual(пункт, {"стан": "суджено", "результат": 0})
        for код in ("print_family_separated", "print_colour_echo"):
            self.assertTrue(заяви[код].значення["опора"])
            self.assertEqual(set(заяви[код].речі), {"a", "b"})
        self.assertEqual(заяви["print_colour_echo"].значення["факти"]["shades"], ["white"])
        self.assertEqual(заяви["print_family_separated"].значення["факти"]["difference"], "texture")
        пункт, заяви = self._суд(а, _зміна(б, repeat_cm=2), ролі=(None, None), невідомих=1)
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
        а = _зміна(self.сукня, contrast="tonal")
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
