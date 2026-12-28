"""Слова прикрас (`слова_правил/прикраси.py`) доходять того дня й до тих речей, яких стосуються, і мовчать без входу."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import під_день, слова_правил  # noqa: E402
from ядро.поняття import Факт  # noqa: E402
from ядро.стать import ЧОЛОВІК  # noqa: E402
from ядро.тести.записи_проб import річ_запису  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402

_ЧАСТИНА = {с.код for с in слова_правил.ЧАСТИНИ["прикраси"].СЛОВА}


def _річ(рядки):
    return річ_запису(f"place {рядки}", рядки)


def _день(ключ="ж3", план=None, стать=None, **сказала):
    с = ситуація(ключ)
    с = replace(с, сказала={**с.сказала, **{п: в if isinstance(в, tuple) else Факт(в, "форма")
                                             for п, в in сказала.items()}})
    if план is not None:
        object.__setattr__(с, "план_палітри", план)
    return під_день.день(с, стать=стать)


def _коди(день, *речі, вид="складання"):
    return {п["id"] for п in слова_правил.для(вид, день, речі)} & _ЧАСТИНА


def _слово(день, код, *речі):
    слово, = (п["rule"] for п in слова_правил.для("складання", день, речі) if п["id"] == код)
    return слово


КОЛЬЄ = _річ("necklace | kind chain | metal gold")
СЕРЕЖКИ = _річ("earrings | kind studs | metal silver")
ВЕРХ = _річ("top | kind blouse | thickness thin")


class СловаПрикрас(unittest.TestCase):
    def test_навіщо_аксесуар(self):
        self.assertIn("K-ACC-01", _коди(_день(), КОЛЬЄ))
        self.assertIn("K-ACC-01", _коди(_день(), _річ("scarf | kind long scarf")))
        self.assertNotIn("K-ACC-01", _коди(_день(), ВЕРХ, _річ("bag | metal silver")))

    def test_передумова_пояса_ще_до_вибору(self):
        """K-ACC-02: «Before choosing belt width and placement» — тулуб і талія; K-ACC-01: масу низу врівноважує сумка."""
        слово, = (с["rule"] for с in слова_правил.для("складання", _день(), (_річ("belt"),)) if с["id"] == "K-ACC-01")
        self.assertIn("short torso with no waist", слово)
        self.assertIn("bag balances a full hem", слово)

    def test_два_тони_металу(self):
        self.assertIn("K-CRA-07", _коди(_день(), КОЛЬЄ, СЕРЕЖКИ))
        self.assertNotIn("K-CRA-07", _коди(_день(), КОЛЬЄ, _річ("earrings | metal gold")))
        self.assertIn("K-CRA-07", _коди(_день(), КОЛЬЄ, _річ("bag | metal rose gold")))
        self.assertNotIn("K-CRA-07", _коди(_день(), КОЛЬЄ, _річ("earrings | metal none")))
        self.assertNotIn("K-CRA-07", _коди(_день(), КОЛЬЄ, _річ("top | metal silver")), "ґудзики блузи тону не ведуть")
        self.assertNotIn("K-CRA-07", _коди(_день(), КОЛЬЄ, _річ("earrings | metal ?")), "тон невідомий")

    def test_метал_її_підтону_названо(self):
        """K-CRA-07 з K-PAL-11: її метал — за словом у профілі, без нього за підтоном; метал дня веде добір."""
        теплий = {"особа": {"metal": ["gold"]}}
        self.assertIn("Metal: gold for her undertone, as advice; ", _слово(_день(план=теплий), "K-CRA-07", КОЛЬЄ, СЕРЕЖКИ))
        сама = {"особа": {"metal": ["silver"]}, "самозвіт": {"метал": "срібло"}}
        self.assertIn("Metal: silver by her own word, as advice; ", _слово(_день(план=сама), "K-CRA-07", КОЛЬЄ, СЕРЕЖКИ))
        for день in (_день(), _день(план=теплий, прикраси="silver")):
            self.assertIn("Metal: one or two tones", _слово(день, "K-CRA-07", КОЛЬЄ, СЕРЕЖКИ))

    def test_кольє_й_виріз(self):
        """K-JEW-01: збіг країв видно на складеному — там його й бачить суд, тож слово йде в ремонт."""
        self.assertIn("K-JEW-01", _коди(_день(), КОЛЬЄ, ВЕРХ, вид="ремонт"))
        self.assertNotIn("K-JEW-01", _коди(_день(), СЕРЕЖКИ, ВЕРХ, вид="ремонт"))
        self.assertNotIn("K-JEW-01", _коди(_день(), КОЛЬЄ, _річ("bottom"), вид="ремонт"))
        self.assertNotIn("K-JEW-01", _коди(_день(), КОЛЬЄ, ВЕРХ))

    def test_хустка_й_брошка(self):
        хустка = _річ("scarf | kind square scarf")
        брошка = _річ("brooch | kind brooch | material metal; where outside")
        self.assertIn("one-sided accent", _слово(_день(), "K-ACC-01", хустка), "K-ACC-12 складання")
        self.assertIn("K-ACC-12", _коди(_день(), хустка, вид="ремонт"))
        self.assertIn("K-ACC-12", _коди(_день(), брошка, вид="ремонт"))
        self.assertNotIn("K-ACC-12", _коди(_день(), КОЛЬЄ, вид="ремонт"))
        def де(*речі):
            слово, = (п["rule"] for п in слова_правил.для("ремонт", _день(), речі) if п["id"] == "K-ACC-12")
            return слово

        self.assertIn("scarf or ribbon at neck, hair", де(хустка))
        self.assertIn("scarf or ribbon at neck, hair", де(_річ("scarf | kind long scarf | accessory size ribbon")))
        for довгий in ("long scarf", "stole / long scarf"):
            self.assertEqual(де(_річ(f"scarf | kind {довгий} | accessory size large")),
                             "One-sided enlivens: long scarf over one shoulder; one bold earring.")
        self.assertIn("brooch on one side", де(брошка))
        self.assertNotIn("scarf", де(брошка))
        for інше in ("necktie | accessory size ribbon", "detachable collar", "snood"):
            self.assertNotIn("K-ACC-12", _коди(_день(), _річ(f"scarf | kind {інше}"), вид="ремонт"), "місця не міняє")
        # Розмір хустки й кріплення брошки — про складений образ, не про весь пул.
        self.assertIn("K-CRA-12", _коди(_день(), хустка, вид="ремонт"))
        self.assertIn("K-CRA-12", _коди(_день(), _річ("scarf | kind stole / square scarf"), вид="ремонт"), "хустка чи шаль")
        self.assertNotIn("K-CRA-12", _коди(_день(), хустка))
        self.assertNotIn("K-CRA-12", _коди(_день(), _річ("scarf | kind long scarf"), вид="ремонт"))
        for вид in ("ремонт", "опис"):
            self.assertIn("K-ACC-09", _коди(_день(), брошка, ВЕРХ, вид=вид))
        self.assertIn("K-ACC-09", _коди(_день(), брошка, _річ("top | thickness medium / thin"), вид="ремонт"))
        self.assertNotIn("K-ACC-09", _коди(_день(), брошка, _річ("top | thickness thick"), вид="ремонт"))
        self.assertNotIn("K-ACC-09", _коди(_день(), _річ("brooch | material woven cotton or viscose; where outside"), ВЕРХ, вид="ремонт"))
        self.assertNotIn("K-ACC-09", _коди(_день(), брошка, _річ("top"), вид="ремонт"), "товщина невідома")
        self.assertNotIn("K-ACC-09", _коди(_день(), брошка, ВЕРХ))

    def test_легший_камінь_коли_він_є(self):
        """K-JEW-03: прозорість і опора каменя — коли серед речей є прикраса з каменем, за будь-якого дня."""
        for камінь in ("clear", "opaque / clear"):
            self.assertIn("K-JEW-03", _коди(_день(), _річ(f"necklace | kind pendant | jewellery stone {камінь}")))
        for без in (СЕРЕЖКИ, _річ("ring | kind ring | jewellery stone none"), ВЕРХ):
            self.assertNotIn("K-JEW-03", _коди(_день(подія="work"), без))

    def test_шарф_у_холод_не_останній(self):
        """K-ACC-01 «Scarf last» — про прикрасу; у холод шарф — тепло, і веде K-WEA-02."""
        self.assertIn("Scarf last", _слово(_день(смуга_погоди="mild"), "K-ACC-01", КОЛЬЄ))
        for смуга in ("cold", "frost", "deep_frost"):
            self.assertNotIn("carf last", _слово(_день(смуга_погоди=смуга), "K-ACC-01", КОЛЬЄ))

    def test_зайвий_аксесуар_чи_шар_у_ремонті(self):
        """K-CRA-04 лічби не називає: зайвим буває і єдиний аксесуар, і шар, за будь-якого наміру."""
        for зайве in (КОЛЬЄ, _річ("belt"), _річ("outer layer | kind blazer")):
            self.assertIn("K-CRA-04", _коди(_день(), зайве, ВЕРХ, вид="ремонт"))
            self.assertIn("K-CRA-04", _коди(_день(намір=(Факт("statement", "форма"),)), зайве, вид="ремонт"))
            self.assertNotIn("K-CRA-04", _коди(_день(), зайве))
        self.assertNotIn("K-CRA-04", _коди(_день(), ВЕРХ, вид="ремонт"))

    def test_сильний_акцент_на_її_прохання(self):
        """K-ACC-13: котра річ сперечається з акцентом, видно на складеному."""
        self.assertIn("K-ACC-13", _коди(_день(намір=(Факт("statement", "форма"),)), вид="ремонт"))
        for намір in ("comfort_first", "fashion_forward", "editorial"):
            self.assertNotIn("K-ACC-13", _коди(_день(намір=(Факт(намір, "форма"),)), вид="ремонт"),
                             "сміливість — не прохання про акцент")
        self.assertNotIn("K-ACC-13", _коди(_день(), вид="ремонт"))
        for автор, є in (("her", True), ("conversation", True), ("stylist", False)):
            план = {"поля_дроту": {"accent_colour": {"colour": "red #c0202a", "chosen_by": автор}}}
            self.assertEqual("K-ACC-13" in _коди(_день(план=план), вид="ремонт"), є, автор)

    def test_широкі_криси(self):
        """K-HAT-02: горизонталь біля обличчя є за будь-якої погоди; про примірку — коли капелюх уже в образі."""
        капелюх = _річ("headwear | kind brimmed hat | accessory brim wide")
        for день in (_день(смуга_погоди="hot"), _день(смуга_погоди="cold", подія="walk")):
            self.assertIn("K-HAT-02", _коди(день, капелюх, вид="ремонт"))
            self.assertNotIn("K-HAT-02", _коди(день, капелюх))
            self.assertIn("K-HAT-02", _коди(день, _річ("headwear | kind bucket hat | accessory brim medium / wide"), вид="ремонт"))
            for криси in (" | accessory brim narrow / medium", ""):
                self.assertNotIn("K-HAT-02", _коди(день, _річ("headwear | kind brimmed hat" + криси), вид="ремонт"))

    def test_діловий_день(self):
        """K-MEN-19: до складання — в K-ACC-01, на складеному — своїм словом."""
        self.assertIn("Work: few", _слово(_день(подія="work"), "K-ACC-01", СЕРЕЖКИ))
        self.assertNotIn("Work: few", _слово(_день(подія="walk"), "K-ACC-01", СЕРЕЖКИ))
        код = _день(письмовий_код="business_formal", подія="walk")
        self.assertIn("K-MEN-19", _коди(_день(подія="work"), СЕРЕЖКИ, вид="ремонт"))
        self.assertIn("K-MEN-19", _коди(код, _річ("watch"), вид="ремонт"))
        self.assertNotIn("K-MEN-19", _коди(_день(подія="walk"), СЕРЕЖКИ, вид="ремонт"))
        self.assertNotIn("K-MEN-19", _коди(_день(подія="work"), ВЕРХ, вид="ремонт"))

    def test_окуляри_й_годинник_лише_коли_вони_тут(self):
        окуляри, годинник = _річ("glasses"), _річ("watch")
        # Що звірити на собі, каже картка; ремінець під фактуру — складання, а доповненню — ремонт: воно вже в складі.
        self.assertIn("K-WCH-02", _коди(_день(), годинник, вид="ремонт"))
        self.assertIn("K-EYE-01", _коди(_день(), окуляри, вид="опис"))
        self.assertIn("K-WCH-01", _коди(_день(), годинник, вид="опис"))
        self.assertFalse(_коди(_день(), _річ("hosiery | kind tights"), вид="опис") & {"K-EYE-01", "K-WCH-01"})
        self.assertEqual(_коди(_день(), окуляри, годинник), {"K-WCH-02"})

    def test_оправа_в_розмові_її_смак(self):
        """K-EYE-02: «яка оправа мені личить» питають у розмові, а не картку."""
        слово, = (п["rule"] for п in слова_правил.для(слова_правил.РОЗМОВА, _день(), ()) if п["id"] == "K-EYE-02")
        self.assertIn("never advice by face shape", слово)

    def test_запит_звичайного_дня_в_межах(self):
        """Звичайний день з усіма видами прикрас у пулі: частина додає щонайбільше ~800 знаків."""
        пул = (КОЛЬЄ, СЕРЕЖКИ, ВЕРХ, _річ("scarf | kind square scarf"), _річ("brooch | kind brooch | material metal; where outside"),
               _річ("headwear | kind brimmed hat | accessory brim wide"), _річ("belt | metal silver"))
        слова = [п for п in слова_правил.для("складання", _день(подія="work", смуга_погоди="cool"), пул)
                 if п["id"] in _ЧАСТИНА]
        self.assertLessEqual(sum(len(п["rule"]) + len(п["id"]) + 16 for п in слова), 800)


class ЇїМеталПорада(unittest.TestCase):
    def test_речі_не_позначено(self):
        """K-PAL-11: її метал — порада словом про метал; прикраса іншого тону позначки не дістає."""
        for план in ({"особа": {"metal": ["gold"]}},
                     {"особа": {"metal": ["gold"]}, "самозвіт": {"метал": "золото"}}):
            день = _день(план=план)
            for річ in (СЕРЕЖКИ, КОЛЬЄ):
                self.assertEqual(слова_правил.позначки(день, річ), [])

    def test_без_портрета_металу_не_вигадано(self):
        self.assertIn("Metal: one or two tones", _слово(_день(), "K-CRA-07", КОЛЬЄ, СЕРЕЖКИ))


class СловаЧоловіка(unittest.TestCase):
    """#7493: пояс, хустка й шапка чоловікові кажуть інше, ніж жінці, а своїх слів (сумка, краватка) жінка не чує."""

    def test_аксесуар_каже_лише_про_речі_які_є(self):
        """K-ACC-01 з K-MEN-14, 17, 64: пояс — у родину взуття; про шапку — лише в холод."""
        пояс, шапка, шарф = _річ("belt"), _річ("headwear | kind knit hat"), _річ("scarf | kind long scarf")
        тепло, холод = (_день(смуга_погоди=смуга, стать=ЧОЛОВІК) for смуга in ("mild", "frost"))
        self.assertEqual(_слово(тепло, "K-ACC-01", пояс), "Belt in his shoes' colour family.")
        self.assertEqual(_слово(тепло, "K-ACC-01", пояс, _річ("bottom | kind jeans")),
                         "Belt in his shoes' colour family, any with jeans.")
        self.assertNotIn("K-ACC-01", _коди(тепло, шапка))
        self.assertIn("puffer", _слово(холод, "K-ACC-01", шапка))
        self.assertIn("near his face", _слово(тепло, "K-ACC-01", шарф).lower())
        self.assertNotIn("waist", _слово(тепло, "K-ACC-01", пояс, шарф))

    def test_хустка_під_комір(self):
        """K-ACC-12 і K-CRA-12: ні топа, ні пояса, ні однієї великої сережки чоловікові не радять."""
        день, хустка = _день(стать=ЧОЛОВІК), _річ("scarf | kind square scarf")
        слова = {п["id"]: п["rule"] for п in слова_правил.для("ремонт", день, (хустка,))}
        self.assertIn("under the collar", слова["K-ACC-12"])
        self.assertNotIn("earring", слова["K-ACC-12"])
        self.assertIn("only if he asks", слова["K-CRA-12"])
        self.assertNotIn("K-ACC-12", _коди(день, СЕРЕЖКИ, вид="ремонт"))

    def test_шапка_в_приміщенні(self):
        """K-HAT-02 з K-MEN-63: чоловікові — про кожен головний убір; жінці — лише про широкі криси."""
        шапка = _річ("headwear | kind knit hat")
        self.assertIn("K-HAT-02", _коди(_день(стать=ЧОЛОВІК), шапка, вид="ремонт"))
        self.assertNotIn("K-HAT-02", _коди(_день(), шапка, вид="ремонт"))

    def test_краватка_й_костюм_без_неї(self):
        """K-MEN-17 — коли краватка є; K-MEN-17.absent — коли темний вовняний костюм без неї."""
        краватка = _річ("scarf | kind necktie")
        темний, лляний, світлий = (
            _річ(f"set | kind trouser suit\nmaterial {тканина}; where outside\nc base, main, grey, grey, {світлота}, ?, neutral: grey")
            for тканина, світлота in (("wool suiting", "dark"), ("linen", "dark"), ("wool suiting", "light")))
        for речі, є in (((темний, краватка), {"K-MEN-17"}), ((темний,), {"K-MEN-17.absent"}), ((лляний,), set()), ((світлий,), set())):
            with self.subTest(речі=[р.ід for р in речі]):
                self.assertEqual(_коди(_день(стать=ЧОЛОВІК), *речі, вид="ремонт") & {"K-MEN-17", "K-MEN-17.absent"}, є)
                self.assertFalse(_коди(_день(), *речі, вид="ремонт") & {"K-MEN-17", "K-MEN-17.absent"})
        self.assertIn("K-MEN-17", _коди(_день(стать=ЧОЛОВІК), краватка, вид="опис"))

    def test_рюкзак_до_костюма(self):
        """K-MEN-62: слово є лише там, де рюкзак зустрівся з піджаком чи пальтом."""
        рюкзак, портфель = _річ("bag | kind backpack"), _річ("bag | kind satchel")
        піджак, куртка = _річ("outer layer | kind blazer"), _річ("outer layer | kind puffer")
        for речі, є in (((рюкзак, піджак), True), ((портфель, піджак), False), ((рюкзак, куртка), False)):
            self.assertEqual("K-MEN-62" in _коди(_день(стать=ЧОЛОВІК), *речі, вид="ремонт"), є)
        self.assertNotIn("K-MEN-62", _коди(_день(), рюкзак, піджак, вид="ремонт"))

    def test_міра_прикрас_з_костюмом(self):
        """K-MEN-19: у буденний день без піджака мовчить."""
        піджак, верх = _річ("outer layer | kind blazer"), _річ("top | kind T-shirt")
        буденний = _день(подія="everyday", стать=ЧОЛОВІК)
        self.assertIn("K-MEN-19", _коди(буденний, КОЛЬЄ, піджак, вид="ремонт"))
        self.assertNotIn("K-MEN-19", _коди(буденний, КОЛЬЄ, верх, вид="ремонт"))
        self.assertNotIn("K-MEN-19", _коди(_день(подія="everyday"), КОЛЬЄ, піджак, вид="ремонт"))


if __name__ == "__main__":
    unittest.main()
