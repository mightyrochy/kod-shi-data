"""Барви речі за новим записом (#6704, крок 3б): слова запису й придатний вимір із фото. Без моделі: вхід — рядки
записів проб і слова переліків."""
import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from ядро import барви_складу as б
from ядро import видимі_частини, кольори_каталогу, кольори_схеми, палітра_рисунка, світлота
from ядро.величини import кольори, обіцянка_схеми, палітра
from ядро.її_барви import її_риси
from ядро.відтінки import ВІДТІНКИ
from ядро.клітинка_кольору import клітинка
from ядро.кольори_схеми import нейтраль_барви, нейтраль_коду
from ядро.поняття import НЕ_ПЕВНИЙ, Факт, Річ
from читання_запису import прочитати

ПРОБА = Path(__file__).parent / "фікстури"


def річ(рядки="", *, вимір=None):
    """Поля `Річ`, які читає `барви_запису`: новий запис і колір каталогу."""
    поля = {} if вимір is None else {"колір": Факт({"lab": вимір, "family": "blue", "color": "blue"}, "фото")}
    return SimpleNamespace(запис=прочитати(рядки, 3) if рядки else None, поля=поля)


СУКНЯ = ("c base, main, burgundy, бордовий, dark, muted, warm: бордо\n"
         "c collar, small, off-white, white, very light, , warm: комір\n"
         "place dress | kind dress")


class Слова(unittest.TestCase):
    def test_рядок_стає_барвою_з_блоками_своїх_слів(self):
        основа, комір = б.барви_запису(річ(СУКНЯ))
        self.assertEqual((основа.де, основа.скільки, основа.родина), (("base",), ("main",), ()))
        # «бордовий» — не слово переліку родин: кольору цієї частини не знаємо.
        self.assertEqual(основа.коди, ())
        self.assertEqual((комір.родина, комір.тепло), (("white",), ("warm",)))
        self.assertTrue(комір.коди)

    def test_барву_пункту_складають_раз_на_пункт(self):
        сукня = річ(СУКНЯ)
        перші = б.барви_запису(сукня)
        self.assertTrue(all(а is друга for а, друга in zip(перші, б.барви_запису(сукня))))

    def test_два_сусідні_слова_обидва_правдиві(self):
        барва, = б.барви_запису(річ("c base, main, grey, blue / grey, medium, greyish, cool: x\n"
                                    "place top"))
        self.assertEqual(барва.родина, ("blue", "grey"))
        self.assertEqual({ВІДТІНКИ[к]["родина"] for к in барва.коди} - {"blue", "achromatic"}, set())

    def test_ні_запису_ні_виміру_не_знаємо(self):
        self.assertEqual(б.барви_запису(річ()), ())
        self.assertEqual(б.коди_барв(б.барви_запису(річ("place top"))), ())

    def test_комплект_несе_барви_кожної_речі(self):
        рядки = ("place set | kind костюм\n"
                 "+1\nc base, main, blue, blue, dark, muted, cool: x\nplace outer layer\n"
                 "+2\nc base, main, white, white, very light, , neutral: y\nplace top")
        self.assertEqual([x.родина for x in б.барви_запису(річ(рядки))], [("blue",), ("white",)])

    def test_біля_шиї_комір_інакше_основа(self):
        основа, комір = б.барви_запису(річ(СУКНЯ))
        self.assertEqual(б.барви_біля_шиї((основа, комір)), (комір,))
        self.assertEqual(б.барви_біля_шиї((основа,)), (основа,))

    def test_невідома_барва_лишає_колір_невідомим(self):
        основа, комір = б.барви_запису(річ(СУКНЯ))
        self.assertEqual(б.коди_барв((основа, комір)), ())
        self.assertEqual(б.коди_барв((комір,)), комір.коди)


class Вимір(unittest.TestCase):
    ЛАБ = tuple(ВІДТІНКИ["dark_blue"]["lab"])

    def test_вимір_дає_відтінок_основної_частини_а_комірові_ні(self):
        основа, комір = б.барви_запису(річ(СУКНЯ, вимір=self.ЛАБ))
        self.assertEqual((основа.lab, основа.коди), (self.ЛАБ, ("dark_blue",)))
        self.assertEqual(основа.родина, клітинка("dark_blue").родина)
        self.assertIsNone(комір.lab)

    def test_вимір_поза_словом_запису_не_заступає(self):
        """Інша родина, світлота чи чистота, ніж каже запис, — фото підвело світлом чи тлом."""
        for родина, яскравість, чистота in (("red", "dark", ""), ("blue", "very light", ""),
                                          ("blue", "dark", "clear")):
            with self.subTest(родина=родина, яскравість=яскравість, чистота=чистота):
                рядки = f"c base, main, {родина}, {родина}, {яскравість}, {чистота}, : x\nplace top"
                барва, = б.барви_запису(річ(рядки, вимір=self.ЛАБ))
                self.assertEqual((барва.lab, барва.родина, барва.світлота), (None, (родина,), (яскравість,)))

    def test_без_запису_досить_виміру(self):
        барва, = б.барви_запису(річ(вимір=self.ЛАБ))
        self.assertEqual((барва.коди, барва.основна), (("dark_blue",), True))

    def test_дві_основні_частини_одна_точка_не_заступає(self):
        рядки = ("c top part, main, white, white, very light, , neutral: x\n"
                 "c bottom part, main, blue, blue, dark, muted, cool: y\nplace dress")
        self.assertEqual([x.lab for x in б.барви_запису(річ(рядки, вимір=self.ЛАБ))], [None, None])


class ВимірУточнюєСлово(unittest.TestCase):
    """#7264: слово запису тримає світлоту, нейтраль і чистоту, вимір уточнює відтінок. Точки — виміри речей каталогу."""

    def міряна(self, слова, lab, слот="верх"):
        """(барва зі словом і виміром, уся річ)"""
        річ_ = справжня(f"c base, main, {слова}: x\nplace top", слот=слот, колір=Факт({"lab": lab}, "фото"))
        барва, = б.барви_запису(річ_)
        self.assertEqual(барва.lab, lab)
        return барва, річ_

    def test_нейтраль_і_тепло_тримає_слово(self):
        """Точка твіду — рожевувата, бурих черевиків — червонувата, теплого білого — холодна: слово каже інакше."""
        for річ_, слова, lab in (
                ("твідовий жакет ж-12132", "beige, beige, light, muted, warm", (69.4, 5.1, 8.2)),
                ("бурі черевики ж-08888", "brown, brown, dark, muted, warm", (29.0, 13.5, 12.9)),
                ("біла сукня ж-01015", "white, white, very light, , warm", (91.0, -0.7, -4.1))):
            with self.subTest(річ=річ_):
                барва, _ = self.міряна(слова, lab)
                нейтраль = нейтраль_барви(барва)
                self.assertEqual((нейтраль.роль, нейтраль.родина), ("так", "тепла"))
                self.assertEqual({нейтраль_коду(код) for код in барва.коди}, {нейтраль})
                точка = кольори_схеми.нейтраль_точки(lab)
                self.assertNotEqual((точка.роль, точка.родина), ("так", "тепла"))

    def test_тепло_каже_вимір_коли_слово_по_обидва_боки(self):
        слово, = б.барви_слів(прочитати("c base, main, white, white, very light, , warm / neutral: x\nplace top", 3))
        self.assertIsNone(нейтраль_барви(слово).родина)
        барва, _ = self.міряна("white, white, very light, , warm / neutral", (91.3, 0.0, 1.1))
        self.assertEqual(нейтраль_барви(барва).родина, "холодна")

    def test_гаму_каже_слово_чистоти_а_вимір_лише_де_слово_мовчить(self):
        сині = (32.0, -2.0, -29.0)
        for чистота, гама in (("muted", "середні"), ("clear / muted", "середні"), ("", "середні")):
            with self.subTest(чистота=чистота):
                барва, _ = self.міряна(f"blue, blue, medium, {чистота}, cool", сині)
                self.assertEqual(кольори_схеми.гама_барви_запису(барва), гама)

    def test_чистота_блоку_точки_гами_не_міняє(self):
        """Рожева жилетка ж-01693: точка — в «блідому» блоці, а пастель приглушеною не буває."""
        барва, _ = self.міряна("pink, pink, light, muted, cool", (83.0, 14.0, -3.0))
        self.assertEqual(кольори_схеми.гама_барви_запису(барва), "середні")

    def test_вікно_світлоти_слова_а_типова_виміряна(self):
        """Кемелове пальто ж-04958: межі ті самі, що в речі без виміру, а середина — виміряні 60, не 46."""
        слова = "brown, brown, medium, muted, warm"
        _, міряна = self.міряна(слова, (60.3, 7.6, 14.1), "верхній_шар")
        словом = справжня(f"c base, main, {слова}: x\nplace top", слот="верхній_шар")
        а, с = кольори.барва(міряна), кольори.барва(словом)
        self.assertEqual(світлота.межі(а.межі), світлота.межі(с.межі))
        self.assertEqual(а.світлоти[0][1], 60.3)
        self.assertLess(с.світлоти[0][1], 50)

    def test_слово_без_родини_бере_її_з_виміру(self):
        основа, _ = б.барви_запису(річ(СУКНЯ, вимір=Вимір.ЛАБ))
        self.assertEqual((основа.світлота, основа.чистота, основа.тепло), (("dark",), ("muted",), ("warm",)))
        self.assertEqual(основа.родина, клітинка("dark_blue").родина)

    def test_вікно_барви_рисунка_несе_світлоту_слова(self):
        барва, _ = self.міряна("brown, brown, medium, muted, warm", (60.3, 7.6, 14.1))
        словом = палітра_рисунка.вікно_барви(барва.слово)
        self.assertEqual(світлота.межі(палітра_рисунка.вікно_барви(барва)), світлота.межі(словом))

    def test_лічба_каталогу_рахує_барву_тим_самим_визначенням(self):
        """Готова палітра й суд згодні, котрі блоки несе міряна річ."""
        барва, річ_ = self.міряна("beige, beige, light, muted, warm", (69.4, 5.1, 8.2))
        наявність = кольори_каталогу.звести(кольори_каталогу.барви_речей([річ_]))
        лічені = {код for код, н in наявність.items() if н.речей}
        self.assertTrue(лічені)
        self.assertEqual(лічені, {код for код in ВІДТІНКИ if кольори_схеми.барва_несе(код, барва) is True})


class НазваБарви(unittest.TestCase):
    @staticmethod
    def запис(назва, родина="green", чистота="muted"):
        return f"c base, main, {назва}, {родина}, medium / dark, {чистота}, ?: колір\nplace top | kind t-shirt"

    def test_нейтраль_незалежно_від_двох_записів_родини(self):
        for назва in ("khaki", "olive"):
            for родина in ("green", "olive"):
                for чистота, роль, бік in (("muted", "так", "тепла"), ("vivid", "невідомо", None)):
                    with self.subTest(назва=назва, родина=родина, чистота=чистота):
                        барва, = б.барви_запису(річ(self.запис(назва, родина, чистота)))
                        self.assertEqual(нейтраль_барви(барва), кольори_схеми.Нейтраль(роль, бік))

    def test_назва_звужує_лише_певне_так_слів(self):
        for назва, стан in (("khaki", None), ("olive", None), ("mint", True), ("green", True), ("?", True)):
            with self.subTest(назва=назва):
                барва, = б.барви_запису(річ(self.запис(назва)))
                self.assertIs(кольори_схеми.барва_несе("light_green", барва), стан)
                self.assertIs(кольори_схеми.несе_відтінок("light_green", барва.рядок), стан)
        вимір = tuple(ВІДТІНКИ["dark_olive_green"]["lab"])
        міряна, = б.барви_запису(річ(self.запис("khaki"), вимір=вимір))
        self.assertIsNotNone(міряна.lab)
        self.assertIs(кольори_схеми.барва_несе("dark_olive_green", міряна), True)

    def test_відтінку_без_назви_в_словнику_назва_не_заперечує(self):
        барва, = б.барви_запису(річ("c base, main, grey, grey, light, muted, cool: колір\nplace top | kind t-shirt"))
        self.assertIs(кольори_схеми.барва_несе("light_bluish_gray", барва), True)

    def test_лічба_розрізняє_назви_за_тих_самих_решти_слів(self):
        речі = [Річ(н, "верх", запис=прочитати(self.запис(н), 3)) for н in ("khaki", "mint")]
        for порядок in (речі, reversed(речі)):
            лічба = кольори_каталогу.звести(кольори_каталогу.барви_речей(порядок))
            self.assertEqual(лічба["light_green"].речей, 1)
            self.assertEqual(лічба["moderate_olive_green"].речей, 1)


class Нейтраль(unittest.TestCase):
    def test_слова_не_суперечать_нейтралям_блоків(self):
        """K-COL-06: слова клітинки кожного з 267 блоків дають ту саму роль, що й блок, або «не знаю». Виняток —
        сім рудо-бурих і один синьо-пурпуровий блок: словом «коричневий» і «темний синій» корпус зве нейтраль."""
        проти = set()
        for код in ВІДТІНКИ:
            к = клітинка(код)
            роль = нейтраль_барви(б.Барва(родина=к.родина, світлота=к.світлота, чистота=к.чистота, тепло=к.тепло)).роль
            if роль in ("так", "ні") and роль != нейтраль_коду(код).роль:
                проти.add((код, роль))
        self.assertEqual({роль for _, роль in проти}, {"так"})
        self.assertLessEqual({код for код, _ in проти} - {"brownish_pink", "deep_purplish_blue"},
                             {код for код in ВІДТІНКИ if код.endswith("reddish_brown")})


    def test_чорне_біле_сіре_без_відтінку_поки_його_не_названо(self):
        """«Нейтральний» і несказане тепло — чисті блоки; відтінені — лише за «теплий» чи «холодний»."""
        def коди(родина, яскравість, тепло):
            барва, = б.барви_слів(прочитати(f"c base, main, {родина}, {родина}, {яскравість}, , {тепло}: x\n"
                                            "place top", 3))
            return set(барва.коди)

        for родина, яскравість, чисті, відтінені in (
                ("black", "very dark", {"black"}, "black"), ("white", "very light", {"white"}, "white"),
                ("grey", "light", {"light_gray"}, "gray"), ("grey", "dark", {"medium_gray", "dark_gray"}, "gray")):
            for тепло in ("neutral", ""):
                with self.subTest(родина=родина, яскравість=яскравість, тепло=тепло):
                    self.assertEqual(коди(родина, яскравість, тепло), чисті)
            with self.subTest(родина=родина, яскравість=яскравість, тепло="теплий"):
                self.assertTrue(all(відтінені in код and код not in чисті for код in коди(родина, яскравість, "warm")))

    def test_насиченість_каже_слово_чистоти(self):
        """K-COL-02 і K-COMP-04: «кричущий» гучний завжди, «чистий» — середній чи темний; чиста пастель, руда шкіра й золото
        — ні, а коньяк — ще й нейтраль. «Приглушений / чистий» без виміру гучним не є: око бачить і стриману барву. Гучній перечить лише
        «сіруватий»."""
        for чистота, гама in (("clear", "насичені"), ("vivid", "насичені"), ("clear / vivid", "насичені"),
                              ("greyish", "приглушені"), ("muted", "середні"),
                              ("greyish / muted", "середні"),
                              ("muted / clear", "середні"), ("", None)):
            with self.subTest(чистота=чистота):
                барва, = б.барви_слів(прочитати(f"c base, main, red, red, medium, {чистота}, "
                                                "warm: x\nplace top", 3))
                self.assertEqual(кольори_схеми.гама_барви_запису(барва), гама)
        for барва, гама in (("pale baby pink, pink, very light, clear, cool", "середні"),
                            ("light blue, blue, light, clear, cool", "середні"),
                            ("fuchsia, pink, light, vivid, cool", "насичені"),
                            ("emerald, green, dark, clear, cool", "насичені"),
                            ("cognac, brown, medium, clear, warm", "нейтраль"),
                            ("rust, brown, medium, clear, warm", "середні"),
                            ("gold, gold, medium, clear, warm", "середні")):
            with self.subTest(барва=барва):
                пункт, = б.барви_слів(прочитати(f"c base, main, {барва}: x\nplace bag", 3))
                self.assertEqual(кольори_схеми.гама_барви_запису(пункт), гама)
        нейтраль, = б.барви_слів(прочитати(СИНЯ, 3))
        self.assertEqual(кольори_схеми.гама_барви_запису(нейтраль), "нейтраль")

    def test_гучна_частина_за_словом_а_не_за_всіма_блоками(self):
        частина = видимі_частини.Частина("р", справжня(
            "c base, main, red, red, medium, clear, warm: x\nplace top"), "так")
        self.assertIs(частина.гучна(), True)
        self.assertEqual(частина.гама(), "насичені")

    def test_давня_непевна_барва_рису_не_повторює(self):
        карі = її_риси({"eyes": {"family": "brown", "families": ["brown"]}})["eyes"]
        річ_ = Річ("р", "верх", поля={"колір": Факт(НЕ_ПЕВНИЙ, "фото", межі={"відтінки": ("dark_brown",)})})
        self.assertFalse(палітра.повторює(річ_, карі))


def справжня(рядки, слот="верх", **поля):
    return Річ("р", слот, поля=поля, запис=прочитати(рядки, 3))


СИНЯ = "c base, main, blue, blue, dark, muted, cool: x\nplace top"
# Старе поле каже інше: річ із новим записом читають лише з нього.
ЧЕРВОНИЙ = Факт({"color": "vivid_red"}, "крамниця")


class КольориОбразу(unittest.TestCase):
    """Величини кольору образу читають новий запис так само, як спільні читачі."""

    def річ(self, *пункти):
        return справжня("\n".join((*пункти, "place top")))

    def test_повторення_риси_за_словом(self):
        карі = її_риси({"eyes": {"family": "brown", "families": ["brown"]}})["eyes"]
        блакитні = її_риси({"eyes": {"family": "blue", "families": ["blue"]}})["eyes"]
        коричнева = self.річ("c base, main, brown, brown, dark, muted, warm: x")
        синя = self.річ("c base, main, blue, blue, medium, muted, cool: x")
        self.assertIs(палітра._повторення(коричнева, карі), True)
        # Котрийсь із блоків «синього» — синьо-зелений: не знаємо, тож і підказки про колір очей нема.
        self.assertIsNone(палітра._повторення(синя, блакитні))
        self.assertIs(палітра._повторення(синя, карі), False)
        self.assertFalse(палітра.повторює(синя, блакитні))

    def test_нейтраль_каже_саме_слово(self):
        """Інакше «чорний» ніс би й чорнувато-червоний блок, і правило про нейтраль казало б «не знаю»."""
        чорна = self.річ("c base, main, black, black, very dark, muted, neutral: x")
        self.assertEqual({кольори_схеми.нейтраль_коду(к).роль for к in б.коди_основних(чорна)}, {"так"})

    def test_свій_крок_світлоти(self):
        біла = "c base, main, white, white, light, clear, neutral: x"
        чорна = "c pattern, noticeable, black, black, dark, muted, neutral: x"
        світла = "c pattern, noticeable, off-white, white, light, muted, warm: x"
        self.assertTrue(кольори._свій_крок(self.річ(біла, чорна)))
        self.assertFalse(кольори._свій_крок(self.річ(біла, світла)))
        self.assertFalse(кольори._свій_крок(self.річ(біла)))

    def test_без_кольору_за_записом(self):
        self.assertTrue(обіцянка_схеми._без_запису(справжня("kind blouse\nplace top")))
        self.assertFalse(обіцянка_схеми._без_запису(self.річ("c base, main, blue, blue, dark: x")))


class ЧитачіРечі(unittest.TestCase):
    """Спільні читачі кольору (їх кличуть суд, добір і слова правил) беруть його з `Річ.запис`."""

    def test_колір_з_запису_а_не_зі_старого_поля(self):
        р = справжня(СИНЯ, колір=ЧЕРВОНИЙ)
        коди = б.відтінки(р)
        # Темний синій — нейві: з блоків слова лишаються нейтральні сині; червоного старого поля тут нема.
        self.assertEqual({ВІДТІНКИ[к]["родина"] for к in коди}, {"blue"})
        self.assertEqual(кольори_схеми.коди_кольору(кольори_схеми.колір_для_схеми(р)), коди)
        self.assertEqual(tuple(х["колір_не_вимір"]["блок"] for х in б.кольори(р)), коди)
        self.assertEqual(б.підстава_кольору(р), "model_word")

    def test_схема_судить_за_словом_родини(self):
        яскрава = "c base, main, blue, blue, medium, clear, cool: x\nplace top"
        колір = кольори_схеми.колір_для_схеми(справжня(яскрава))
        синя = кольори_схеми.кольори_схеми("тональна", 270.0)
        червона = кольори_схеми.кольори_схеми("тональна", 30.0)
        # Кілька блоків слова зеленкуваті, та річ стилістка назвала синьою: у синій схемі вона своя.
        висновок = lambda схема: кольори_схеми.висновок_збігів(кольори_схеми.збіги_речі(схема, колір))
        self.assertEqual((висновок(синя), висновок(червона)), ("так", "ні"))

    def test_взяте_палітрою_тим_самим_визначенням_що_несе_відтінок(self):
        р = справжня(СИНЯ)
        взятий = б.відтінки(р)[0]
        взяте = кольори_схеми.взяте_речі({"взяті": {"base": взятий, "accent": "vivid_red"}},
                                         кольори_схеми.колір_для_схеми(р))
        self.assertEqual(взяте, ("base",))

    def test_металева_прикраса_без_пунктів_кольору_не_має_кольорової_поверхні(self):
        сережки = справжня("place earrings | kind сережки\nmetal gold", слот="сережки")
        self.assertIsNone(кольори_схеми.колір_для_схеми(сережки))

    def test_біля_шиї_читає_комір(self):
        рядки = ("c base, main, blue, blue, dark, muted, cool: x\n"
                 "c collar, small, off-white, white, very light, , warm: y\nplace top")
        ближня = б.біля_обличчя(справжня(рядки))
        self.assertEqual({х.родина for х in б.барви_запису(ближня)}, {("white",)})

    def test_видимі_частини_відповідають_за_кожною_барвою_запису(self):
        рядки = ("c top part, main, white, white, very light, , neutral: x\n"
                 "c bottom part, main, blue, blue, dark, muted, cool: y\nplace dress")
        покупка, = видимі_частини.прочитати((справжня(рядки, слот="сукня"),))
        частина, = покупка.частини
        синя = lambda код: ВІДТІНКИ[код]["родина"] in ("blue", "blue_green")
        self.assertEqual((частина.несе(синя), частина.має(синя), частина.чи_несе(синя)), ("так", True, None))


class ЗаписиПроб(unittest.TestCase):
    def test_на_записах_проб_кожен_названий_колір_має_блоки(self):
        записи = json.loads((ПРОБА / "записи_300.json").read_text("utf-8"))
        барв = без = 0
        for з in записи.values():
            for x in б.барви_запису(SimpleNamespace(запис=прочитати(з["запис"], 1), поля={})):
                барв += 1
                без += not x.коди
                self.assertEqual(bool(x.коди), bool(x.родина))
        self.assertGreater(барв, 300)
        self.assertLess(без, барв / 50)


if __name__ == "__main__":
    unittest.main()
