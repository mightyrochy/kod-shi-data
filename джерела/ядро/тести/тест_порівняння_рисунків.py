"""Перевірка входу для порівняння принтів на записах пари та контрольних змінах окремих полів."""
from unittest import TestCase

from ядро import поверхні, рисунок
from ядро.порівняння_рисунків import вхід, зіставити
from ядро.тести.записи_проб import барва, місце_слота, річ_запису

_БАРВИ_СУКНІ = барва("black") + барва("white", "pattern", "noticeable") + барва("medium_gray", "pattern", "small")
_БАРВИ_ЖИЛЕТА = (барва("moderate_brown") + барва("light_grayish_brown", "pattern", "noticeable")
                  + барва("dark_grayish_red", "pattern", "small") + барва("white", "pattern", "small"))


def _сукня(розмір="small", де="all over"):
    """Твідова сукня в дрібну різку клітинку."""
    return річ_запису(f"place dress | kind sundress | material tweed; where outside | surface looped\n"
                      f"pattern what check; size {розмір}; contrast sharp; lines straight; where {де}\n{_БАРВИ_СУКНІ}", "сукня")


def _жилет(розмір="small", де="all over", поверхня="smooth", барви=_БАРВИ_ЖИЛЕТА):
    """Гладкий жилет у дрібну клітинку."""
    return річ_запису(f"place outer layer | kind vest | surface {поверхня}\n"
                      f"pattern what check; size {розмір}; contrast medium; lines straight; where {де}\n{барви}", "жилет")


def _комплект(*рисунки):
    """Комплект зі зведеним кольором і пунктами рисунка `рисунки`."""
    return річ_запису("\n".join(("place set | kind matching set", *рисунки, барва("dark_grayish_green"))), "комплект")


_СМУЖКА = "pattern what stripe; size barely visible; contrast medium; lines straight; direction lengthwise; where all over"


def _шапка():
    return річ_запису("place headwear | kind knit hat\n"
                      "pattern what animal skin; size medium; contrast sharp; lines round; density dense; where all over\n"
                      + барва("moderate_olive_green") + барва("dark_olive_green", "pattern", "noticeable")
                      + барва("olive_black", "pattern", "small"), "шапка")


class ПорівнянняРисунків(TestCase):
    """Видимість, виміри та роль рисунка в готовому образі."""

    def setUp(self):
        self.сукня, self.жилет, self.комплект, self.шапка = _сукня(), _жилет(), _комплект(_СМУЖКА), _шапка()
        self.видно = {self.сукня.ід: {"visible_under_coat": "yes"}}

    def test_невідомо_чи_видно_і_сховано(self):
        """Закритий мотив не утворює пари, брак відомостей про носіння залишає питання відкритим."""
        пара = [self.сукня, self.жилет]
        self.assertEqual(вхід(пара), (None, ("видимість рисунка",)))
        сховано = {self.сукня.ід: {"visible_under_coat": "no"}, self.жилет.ід: {"unbuttoned": "yes"}}
        self.assertEqual(вхід(пара, сховано), (False, ()))
        розстебнуто = {self.жилет.ід: {"unbuttoned": "yes"}}
        self.assertEqual(вхід(пара, розстебнуто), вхід(пара, self.видно))
        локальний = _сукня(де="one spot")
        self.assertEqual(вхід([локальний, self.жилет], розстебнуто), (None, ("видимість рисунка",)))

    def test_клітинка_на_різних_фактурах(self):
        """Два класи small: масштаб один, тож не вистачає лише ролей."""
        очікуване = None, ("домінанта рисунків",)
        self.assertEqual(вхід([self.сукня, self.жилет], self.видно), очікуване)
        self.assertEqual(вхід([self.жилет, self.сукня], self.видно), очікуване)

    def test_зіставні_класи(self):
        """Споріднені мотиви: один клас чи рознесені — вхід є; сусідні, непевний і невідомий «≥ ×2» не доводять."""
        for клас, досить in (("small", True), ("large", True), ("medium", False), ("?", False),
                             ("small / large", False)):
            with self.subTest(клас=клас):
                брак = вхід([self.сукня, _жилет(розмір=клас)], self.видно)[1]
                self.assertEqual("масштаб рисунка" in брак, not досить)

    def test_роль_у_готовому_образі(self):
        """Барви й класи двох різних мотивів записані, домінанта та роль можливого тла не засвідчені."""
        # Два списки кольорів без збігу ще не засвідчують зв'язку барв.
        self.assertEqual(вхід([self.сукня, self.шапка]),
                         (None, ("домінанта рисунків", "спільна барва рисунків")))
        тло = ("домінанта рисунків", "роль рисунка в образі")
        # Зведений колір комплекту не є барвою окремого мотиву.
        self.assertEqual(вхід([self.комплект, self.шапка]), (None, (тло[0], "колір рисунка", тло[1])))
        self.assertEqual(вхід([_сукня("barely visible"), self.шапка]),
                         (None, (*тло, "спільна барва рисунків")))

    def test_можливий_другий_принт(self):
        """Річ без запису може мати принт. Непевне спостереження не переважує стару колонку певністю."""
        self.assertEqual(вхід([self.шапка]), (False, ()))
        self.assertEqual(вхід([], поза_каталогом=1), (False, ()))
        self.assertEqual(вхід([self.шапка], поза_каталогом=1), (None, ("візерунок",)))
        self.assertEqual(вхід([_комплект(), self.шапка]), (None, ("візерунок",)))
        self.assertEqual(вхід([_комплект("pattern none"), self.шапка]), (False, ()))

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
        а, б = self.сукня, _жилет("large")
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
        а, б = self.сукня, _жилет("large")
        self.assertIn("print_family_separated", self._суд(а, б)[1])
        б = _жилет("large", поверхня="looped", барви=_БАРВИ_СУКНІ)
        self.assertNotIn("print_family_separated", self._суд(а, б)[1])
        суміжний = _жилет("medium")
        self.assertNotIn("print_family_separated", self._суд(а, суміжний)[1])
        непевний = _жилет("small / large")
        self.assertNotIn("print_family_separated", self._суд(а, непевний)[1])

    def test_задум_не_підміняє_властивості_й_колір_ділянки(self):
        а = _сукня("barely visible")
        б = _жилет(де="edge")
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
