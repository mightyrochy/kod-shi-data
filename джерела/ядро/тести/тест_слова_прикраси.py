"""Слова прикрас (`слова_правил/прикраси.py`) доходять того дня й до тих речей, яких стосуються, і мовчать без входу."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import під_день, слова_правил  # noqa: E402
from ядро.поняття import НЕ_ПЕВНИЙ, Річ, Факт  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402

_ЧАСТИНА = {с.код for с in слова_правил.ЧАСТИНИ["прикраси"].СЛОВА}


def _річ(слот, **код):
    """Кілька можливих кодів — кортеж: так їх читає `річ.читати` («не певний» з межами)."""
    return Річ(ід=f"{слот}-{sorted(код.items())}", слот=слот, код={
        п: Факт(НЕ_ПЕВНИЙ, "крамниця", межі=в) if isinstance(в, tuple) else Факт(в, "крамниця") for п, в in код.items()})


def _день(ключ="ж3", план=None, **сказала):
    с = ситуація(ключ)
    с = replace(с, сказала={**с.сказала, **{п: в if isinstance(в, tuple) else Факт(в, "форма")
                                             for п, в in сказала.items()}})
    if план is not None:
        object.__setattr__(с, "план_палітри", план)
    return під_день.день(с)


def _коди(день, *речі, вид="складання"):
    return {п["id"] for п in слова_правил.для(вид, день, речі)} & _ЧАСТИНА


КОЛЬЄ = _річ("кольє", kind="chain", metal_tone="yellow", drop="neck")
СЕРЕЖКИ = _річ("сережки", kind="studs", metal_tone="white")
ВЕРХ = _річ("верх", kind="blouse", thickness="thin")


class СловаПрикрас(unittest.TestCase):
    def test_навіщо_аксесуар(self):
        self.assertIn("K-ACC-01", _коди(_день(), КОЛЬЄ))
        self.assertIn("K-ACC-01", _коди(_день(), _річ("шарф", kind="scarf")))
        self.assertNotIn("K-ACC-01", _коди(_день(), ВЕРХ, _річ("сумка", kind="bag")))

    def test_передумова_пояса_ще_до_вибору(self):
        """K-ACC-02: «Before choosing belt width and placement» — тулуб і талія; K-ACC-01: масу низу врівноважує сумка."""
        слово, = (с["rule"] for с in слова_правил.для("складання", _день(), (_річ("пояс"),)) if с["id"] == "K-ACC-01")
        self.assertIn("short torso with no waist", слово)
        self.assertIn("bag balances a full hem", слово)

    def test_два_тони_металу(self):
        self.assertIn("K-CRA-07", _коди(_день(), КОЛЬЄ, СЕРЕЖКИ))
        self.assertNotIn("K-CRA-07", _коди(_день(), КОЛЬЄ, _річ("сережки", metal_tone="yellow")))
        self.assertNotIn("K-CRA-07", _коди(_день(), КОЛЬЄ, _річ("сережки", metal_tone=("white", "rose"))))
        self.assertNotIn("K-CRA-07", _коди(_день(), КОЛЬЄ, _річ("сережки")), "тон невідомий")

    def test_кольє_й_виріз(self):
        self.assertIn("K-JEW-01", _коди(_день(), КОЛЬЄ, ВЕРХ))
        self.assertNotIn("K-JEW-01", _коди(_день(), СЕРЕЖКИ, ВЕРХ))
        self.assertNotIn("K-JEW-01", _коди(_день(), КОЛЬЄ, _річ("низ")))

    def test_хустка_й_брошка(self):
        хустка = _річ("шарф", kind="kerchief")
        брошка = _річ("брошка", kind="brooch", material="metal")
        self.assertIn("K-ACC-12", _коди(_день(), хустка))
        self.assertIn("K-ACC-12", _коди(_день(), брошка))
        self.assertNotIn("K-ACC-12", _коди(_день(), КОЛЬЄ))
        # Розмір хустки й кріплення брошки — про складений образ, не про весь пул.
        self.assertIn("K-CRA-12", _коди(_день(), хустка, вид="ремонт"))
        self.assertNotIn("K-CRA-12", _коди(_день(), хустка))
        self.assertNotIn("K-CRA-12", _коди(_день(), _річ("шарф", kind="scarf"), вид="ремонт"))
        for вид in ("вибір", "опис"):
            self.assertIn("K-ACC-09", _коди(_день(), брошка, ВЕРХ, вид=вид))
        self.assertNotIn("K-ACC-09", _коди(_день(), брошка, _річ("верх", thickness="thick"), вид="вибір"))
        self.assertNotIn("K-ACC-09", _коди(_день(), _річ("брошка", material="textile"), ВЕРХ, вид="вибір"))
        self.assertNotIn("K-ACC-09", _коди(_день(), брошка, _річ("верх"), вид="вибір"), "товщина невідома")
        self.assertNotIn("K-ACC-09", _коди(_день(), брошка, ВЕРХ))

    def test_легший_камінь_коли_є_з_чого_обрати(self):
        прозорий, непрозорий = (_річ("сережки", kind="studs", settings=[{"what": "clear_stone", "transparency": т}])
                                for т in ("transparent", "opaque"))
        self.assertIn("K-JEW-03", _коди(_день(), прозорий, непрозорий))
        self.assertNotIn("K-JEW-03", _коди(_день(), прозорий))
        self.assertNotIn("K-JEW-03", _коди(_день(), непрозорий, СЕРЕЖКИ), "прозорість не записано")

    def test_зайвий_аксесуар_чи_шар_у_ремонті(self):
        """K-CRA-04 лічби не називає: зайвим буває і єдиний аксесуар, і шар, за будь-якого наміру."""
        for зайве in (КОЛЬЄ, _річ("пояс"), _річ("верхній_шар", kind="jacket")):
            self.assertIn("K-CRA-04", _коди(_день(), зайве, ВЕРХ, вид="ремонт"))
            self.assertIn("K-CRA-04", _коди(_день(намір=(Факт("statement", "форма"),)), зайве, вид="ремонт"))
            self.assertNotIn("K-CRA-04", _коди(_день(), зайве))
        self.assertNotIn("K-CRA-04", _коди(_день(), ВЕРХ, вид="ремонт"))

    def test_сильний_акцент_на_її_прохання(self):
        self.assertIn("K-ACC-13", _коди(_день(намір=(Факт("statement", "форма"),))))
        for намір in ("comfort_first", "fashion_forward", "editorial"):
            self.assertNotIn("K-ACC-13", _коди(_день(намір=(Факт(намір, "форма"),))), "сміливість — не прохання про акцент")
        self.assertNotIn("K-ACC-13", _коди(_день()))

    def test_широкі_криси(self):
        """K-HAT-02: горизонталь біля обличчя є за будь-якої погоди; про примірку — коли капелюх уже в образі."""
        капелюх = _річ("головний_убір", kind="hat", brim="wide")
        for день in (_день(смуга_погоди="hot"), _день(смуга_погоди="cold", подія="walk")):
            self.assertIn("K-HAT-02", _коди(день, капелюх, вид="вибір"))
            self.assertNotIn("K-HAT-02", _коди(день, капелюх))
            for криси in ({"brim": "narrow"}, {}):
                self.assertNotIn("K-HAT-02", _коди(день, _річ("головний_убір", kind="hat", **криси), вид="вибір"))

    def test_діловий_день(self):
        self.assertIn("K-MEN-19", _коди(_день(подія="work"), СЕРЕЖКИ))
        self.assertIn("K-MEN-19", _коди(_день(письмовий_код="business_formal", подія="walk"), _річ("інше", kind="watch")))
        self.assertNotIn("K-MEN-19", _коди(_день(подія="walk"), СЕРЕЖКИ))
        self.assertNotIn("K-MEN-19", _коди(_день(подія="work"), ВЕРХ))

    def test_окуляри_й_годинник_лише_коли_вони_тут(self):
        окуляри, годинник = _річ("інше", kind="glasses"), _річ("інше", kind="watch")
        self.assertIn("K-EYE-01", _коди(_день(), окуляри))
        self.assertIn("K-WCH-01", _коди(_день(), годинник))
        self.assertFalse(_коди(_день(), _річ("інше", kind="tights")) & {"K-EYE-01", "K-WCH-01"})

    def test_запит_звичайного_дня_в_межах(self):
        """Звичайний день з усіма видами прикрас у пулі: частина додає щонайбільше ~800 знаків."""
        пул = (КОЛЬЄ, СЕРЕЖКИ, ВЕРХ, _річ("шарф", kind="kerchief"), _річ("брошка", kind="brooch", material="metal"),
               _річ("головний_убір", kind="hat", brim="wide"), _річ("пояс", metal_tone="white"))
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
        self.assertEqual(self._позначки(теплий, _річ("сережки", metal_tone="rose")), [])
        self.assertEqual(self._позначки(теплий, _річ("сережки")), [], "тон невідомий")
        self.assertEqual(self._позначки(теплий, _річ("верх", metal_tone="white")), [], "лише прикраси")

    def test_мовчить_без_підтону_і_за_її_слова(self):
        self.assertEqual(self._позначки(_день(), СЕРЕЖКИ), [], "портрета нема")
        self.assertEqual(self._позначки(_день(план={"особа": {"metal": ["gold", "silver"]}}), СЕРЕЖКИ), [])
        for слова in ({"план": {"особа": {"metal": ["gold"]}, "самозвіт": {"метал": "золото"}}},
                      {"план": {"особа": {"metal": ["gold"]}}, "прикраси": "gold"}):
            with self.subTest(слова):
                self.assertEqual(self._позначки(_день(**слова), СЕРЕЖКИ), [], "її слово веде K-PAL-11 добору")


if __name__ == "__main__":
    unittest.main()
