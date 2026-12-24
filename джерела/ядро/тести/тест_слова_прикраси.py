"""Слова прикрас (`слова_правил/прикраси.py`) доходять того дня й до тих речей, яких стосуються, і мовчать без входу."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import під_день, слова_правил  # noqa: E402
from ядро.поняття import Факт  # noqa: E402
from ядро.тести.записи_проб import річ_запису  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402

_ЧАСТИНА = {с.код for с in слова_правил.ЧАСТИНИ["прикраси"].СЛОВА}


def _річ(рядки):
    return річ_запису(f"place {рядки}", рядки)


def _день(ключ="ж3", план=None, **сказала):
    с = ситуація(ключ)
    с = replace(с, сказала={**с.сказала, **{п: в if isinstance(в, tuple) else Факт(в, "форма")
                                             for п, в in сказала.items()}})
    if план is not None:
        object.__setattr__(с, "план_палітри", план)
    return під_день.день(с)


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
        self.assertIn("gold for her undertone", _слово(_день(план=теплий), "K-CRA-07", КОЛЬЄ, СЕРЕЖКИ))
        сама = {"особа": {"metal": ["silver"]}, "самозвіт": {"метал": "срібло"}}
        self.assertIn("Metal: silver by her own word; ", _слово(_день(план=сама), "K-CRA-07", КОЛЬЄ, СЕРЕЖКИ))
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
        for тема in ("size_fit", "her_colours"):
            слово, = (п["rule"] for п in слова_правил.для_тем((тема,), _день()) if п["id"] == "K-EYE-02")
            self.assertIn("never advice by face shape", слово)
        self.assertNotIn("K-EYE-02", {п["id"] for п in слова_правил.для_тем(("buying",), _день())})

    def test_запит_звичайного_дня_в_межах(self):
        """Звичайний день з усіма видами прикрас у пулі: частина додає щонайбільше ~800 знаків."""
        пул = (КОЛЬЄ, СЕРЕЖКИ, ВЕРХ, _річ("scarf | kind square scarf"), _річ("brooch | kind brooch | material metal; where outside"),
               _річ("headwear | kind brimmed hat | accessory brim wide"), _річ("belt | metal silver"))
        слова = [п for п in слова_правил.для("складання", _день(подія="work", смуга_погоди="cool"), пул)
                 if п["id"] in _ЧАСТИНА]
        self.assertLessEqual(sum(len(п["rule"]) + len(п["id"]) + 16 for п in слова), 800)


class МеталПротиПідтону(unittest.TestCase):
    def _позначки(self, день, річ):
        return слова_правил.позначки(день, річ)

    def test_метал_проти_підтону(self):
        теплий = _день(план={"особа": {"metal": ["gold"]}})
        self.assertEqual(self._позначки(теплий, СЕРЕЖКИ), ["metal against her undertone"])
        self.assertEqual(self._позначки(теплий, КОЛЬЄ), [])
        self.assertEqual(self._позначки(теплий, _річ("earrings | metal rose gold")), [])
        self.assertEqual(self._позначки(теплий, _річ("earrings | metal gold, silver")), [], "один із двох її")
        self.assertEqual(self._позначки(теплий, _річ("earrings | metal ?")), [], "тон невідомий")
        self.assertEqual(self._позначки(теплий, _річ("top | metal silver")), [], "лише прикраси")

    def test_не_той_метал_що_вона_назвала(self):
        """K-PAL-11: «self-report gold/silver overrides the photo» — її слово в профілі веде, а не глушить."""
        срібло = _день(план={"особа": {"metal": ["silver"]}, "самозвіт": {"метал": "срібло"}})
        self.assertEqual(self._позначки(срібло, КОЛЬЄ), ["not the metal she named"])
        self.assertEqual(self._позначки(срібло, СЕРЕЖКИ), [])

    def test_мовчить_без_підтону_і_за_металу_дня(self):
        self.assertEqual(self._позначки(_день(), СЕРЕЖКИ), [], "портрета нема")
        self.assertEqual(self._позначки(_день(план={"особа": {"metal": ["gold", "silver"]}}), СЕРЕЖКИ), [])
        день = _день(план={"особа": {"metal": ["gold"]}, "самозвіт": {"метал": "золото"}}, прикраси="gold")
        self.assertEqual(self._позначки(день, СЕРЕЖКИ), [], "метал дня веде добір")


if __name__ == "__main__":
    unittest.main()
