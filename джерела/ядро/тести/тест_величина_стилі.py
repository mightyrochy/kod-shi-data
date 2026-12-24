"""K-REG-05 (`величини/стилі.py`): два стилі, що сперечаються, по дві видимі речі кожен; одна — цитата."""
import unittest
from dataclasses import replace
from types import SimpleNamespace

from внутрішня_мова import ЗАЯВИ, МЕТАДАНІ_ЗАЯВ
from ядро import під_день, вимоги
from ядро.величини import стилі
from ядро.поняття import Факт, Ситуація
from ядро.річ_таблиці import Крамниця
from ядро.тести.записи_проб import речі_проб, річ_запису

# Місце ядра → (місце запису, вид, коли тест його не називає).
_МІСЦЯ = {"верх": ("top", "t-shirt"), "низ": ("bottom", "trousers"), "взуття": ("shoes", "sneakers"),
          "сумка": ("bag", "bag"), "головний_убір": ("headwear", "knit hat"), "верхній_шар": ("outer layer", "jacket"),
          "сукня": ("dress", "dress"), "сережки": ("earrings", "studs"), "рукавички": ("gloves", "gloves")}


def _р(ід, слот, *стилів, сила="clearly", вид=None, ще=(), крамниця=Крамниця()):
    місце, звичний = _МІСЦЯ[слот]
    рядки = [f"place {місце}", f"kind {вид or звичний}", *ще]
    if стилів:
        рядки.append("style " + " / ".join(f"{с} {сила}" for с in стилів))
    return річ_запису("\n".join(рядки), ід, дані_крамниці=крамниця)


def _день(стиль=None, намір=None, погода="mild", опади="none"):
    бажання = ({"source": "wishes", "her_wish": {"style": [стиль]}},) if стиль else ()
    сказала = {"намір": (Факт(намір, "форма"),)} if намір else {}
    return під_день.День(погода=погода, опади=опади, бажання=бажання, ситуація=Ситуація(1, сказала))


ДВА_НА_ДВА = (_р("в", "верх", "classic"), _р("н", "низ", "classic"), _р("т", "взуття", "outdoor"),
              _р("с", "сумка", "outdoor"))


class Стилі(unittest.TestCase):
    def _вирок(self, речі, день=None, поза=0, вдягнено=None):
        заяви, невідомі = стилі.причини(речі, день or _день(), поза, вдягнено)
        пара = [з for з in заяви if з[0] == стилі.КОД]
        return (пара[0][1]["registers"], set(пара[0][2])) if пара else None, стилі.КОД in невідомі

    def _без_ведучого(self, речі, день=None, поза=0):
        заяви, невідомі = стилі.причини(речі, день or _день(), поза)
        return [set(з[2]) for з in заяви if з[0] == стилі.БЕЗ_ВЕДУЧОГО], стилі.БЕЗ_ВЕДУЧОГО in невідомі

    def _стан(self, речі, день=None):
        return стилі.стани(стилі.виміряти(речі, день or _день()))["K-REG-05"]["стан"]

    def test_дві_на_дві_сперечаються(self):
        self.assertEqual(self._вирок(ДВА_НА_ДВА), ((["classic", "outdoor"], {"в", "н", "т", "с"}), False))
        self.assertEqual(self._стан(ДВА_НА_ДВА), "суджено")

    def test_одна_річ_другого_стилю_цитата(self):
        self.assertEqual(self._вирок((*ДВА_НА_ДВА[:3], _р("с", "сумка", "classic"))), (None, False))

    def test_романтичне_й_одна_річ_воркера_вже_сперечаються(self):
        """Записи проб: дві романтичні речі й воркер одною річчю — «сатин + робочі черевики»."""
        верх, туфлі, воркер = (речі_проб()[ід] for ід in (
            "ж53-b1059e8cb28fe2f3ce60@likeangel.com.ua", "ж-09242@cultboutique.com.ua", "ж-09168@emmeliedelage.com"))
        self.assertEqual(self._вирок((верх, туфлі, воркер)),
                         ((["romantic", "workwear"], {верх.ід, туфлі.ід, воркер.ід}), False))
        self.assertEqual(self._вирок((верх, туфлі, воркер), _день(намір="statement")), (None, False))
        self.assertEqual(self._вирок((верх, воркер)), (None, False))

    def test_прикраса_стилю_не_веде_а_сукня_лічиться_за_верх_і_низ(self):
        """K-REG-05: сережки й рукавички «романтичного боку» не дають, а романтична сукня з робочими черевиками — приклад корпусу."""
        класика, воркер = (_р("в", "верх", "classic"), _р("н", "низ", "classic")), _р("т", "взуття", "workwear")
        дрібне = tuple(_р(м, м, "romantic") for м in ("сережки", "рукавички", "головний_убір"))
        self.assertEqual(self._вирок((*класика, *дрібне, воркер)), (None, False))
        self.assertEqual(self._вирок((_р("с", "сукня", "romantic"), воркер)), ((["romantic", "workwear"], {"с", "т"}), False))
        self.assertEqual(self._вирок((_р("с", "сукня", "classic"), _р("т", "взуття", "outdoor"))), (None, False), "цитата")

    def test_три_стилі_без_ведучого(self):
        """K-REG-01, приклад корпусу на записах проб: романтична блуза, класичні штани, спортивні кросівки."""
        речі = tuple(речі_проб()[ід] for ід in (
            "ж53-b1059e8cb28fe2f3ce60@likeangel.com.ua", "ж53-b9a690ce5c03e74fdb07@gepur.com",
            "ж53-5f5cdfc228b84e4c013a@welfare.ua"))
        іди = {р.ід for р in речі}
        self.assertEqual(self._без_ведучого(речі), ([іди], False))
        # Ще одна річ того самого чи сусіднього стилю — і стиль веде.
        self.assertEqual(self._без_ведучого((*речі, _р("с", "сумка", "minimalism"))), ([], False))
        self.assertEqual(self._без_ведучого(речі[:2]), ([], False))
        # Вести міг би стиль, якого запис не каже чи каже «трохи», або доповнення без запису.
        self.assertEqual(self._без_ведучого((*речі, _р("с", "сумка"))), ([], True))
        self.assertEqual(self._без_ведучого((*речі, _р("с", "сумка", "romantic", сила="slightly"))), ([], True))
        self.assertEqual(self._без_ведучого(речі, поза=1), ([], True))
        # Веде стиль, який назвала вона; сміливий намір і заявлена еклектика — теж не вада.
        for день in (_день(стиль="boho"), _день(намір="statement")):
            self.assertEqual(self._без_ведучого(речі, день), ([], False))
        self.assertEqual(self._без_ведучого((*речі, _р("с", "сумка", "dramatic"))), ([], False))

    def test_згідні_стилі_мовчать_і_річ_обох_стилів_не_лічиться(self):
        згідні = [_р("в", "верх", "boho"), _р("н", "низ", "boho"), _р("т", "взуття", "romantic"),
                  _р("с", "сумка", "romantic")]
        self.assertEqual(self._вирок(згідні), (None, False))
        self.assertEqual(self._вирок((*ДВА_НА_ДВА[:3], _р("с", "сумка", "outdoor", "classic"))), (None, False))

    def test_стиль_який_вона_назвала_і_помітний_намір_знімають_питання(self):
        self.assertEqual(self._вирок(ДВА_НА_ДВА, _день(стиль="outdoor")), (None, False))
        self.assertEqual(self._вирок(ДВА_НА_ДВА, _день(намір="statement")), (None, False))
        self.assertIsNotNone(self._вирок(ДВА_НА_ДВА, _день(стиль="boho"))[0])

    def test_захист_від_холоду_й_дощу_не_стиль(self):
        речі = (_р("т", "взуття", "classic"), _р("н", "низ", "classic"), _р("с", "сумка", "outdoor"),
                _р("п", "верхній_шар", "outdoor"))
        видно = {"н": {"visible_under_coat": "yes"}}
        self.assertIsNotNone(self._вирок(речі, вдягнено=видно)[0])
        # Сумку захистом не робить ніщо з її запису, тож у негоду похідною лишається вона одна — цитата.
        self.assertEqual(self._вирок(речі, _день(погода="frost"), вдягнено=видно), (None, False))
        self.assertEqual(self._вирок(речі, _день(опади="rain"), вдягнено=видно), (None, False))
        for вид, сварка in (("flat ankle boots", False), ("sneakers", True)):
            взуті = (*речі[1:3], _р("в", "верх", "classic"), _р("т", "взуття", "outdoor", вид=вид))
            self.assertEqual(self._вирок(взуті, _день(погода="cold"))[0] is not None, сварка, вид)

    def test_технічна_тканина_фліс_і_водозахист_теж_захист(self):
        класика = (_р("в", "верх", "classic"), _р("н", "низ", "classic"))
        сухі = _р("т", "взуття", "outdoor")
        for захист in (_р("ш", "сумка", "outdoor", ще=("material fleece; where outside",)),
                       _р("ш", "сумка", "outdoor", ще=("material technical sports; where outside",)),
                       _р("ш", "сумка", "outdoor", крамниця=Крамниця(водостійкість="water_repellent"))):
            речі = (*класика, сухі, захист)
            self.assertIsNotNone(self._вирок(речі)[0])
            self.assertEqual(self._вирок(речі, _день(погода="cold")), (None, False))
        # Фліс лише на оздобі чи всередині не робить річ захистом.
        оздоба = _р("ш", "сумка", "outdoor", ще=("material fleece; where inside",))
        self.assertIsNotNone(self._вирок((*класика, сухі, оздоба), _день(погода="cold"))[0])

    def test_не_знає_коли_другу_річ_дав_би_лише_непевний_запис(self):
        for річ in (_р("с", "сумка"), _р("с", "сумка", "outdoor", сила="slightly")):
            self.assertEqual(self._вирок((*ДВА_НА_ДВА[:3], річ)), (None, True))
            self.assertEqual(self._стан((*ДВА_НА_ДВА[:3], річ)), "немає_входу")
        self.assertEqual(self._вирок(ДВА_НА_ДВА[:3], поза=1), (None, True))
        self.assertEqual(self._стан([_р("в", "верх")]), "нема_чого")

    def test_схованого_під_шаром_не_стверджує(self):
        речі = (*ДВА_НА_ДВА, _р("п", "верхній_шар", "minimalism"))
        self.assertEqual(self._вирок(речі), (None, True))

    def test_стритвер_сперечається_лише_графікою(self):
        тихі = (_р("в", "верх", "quiet luxury"), _р("н", "низ", "quiet luxury"))
        гладкі = (_р("т", "взуття", "streetwear"), _р("с", "сумка", "streetwear"))
        графіка = tuple(_р(і, м, "streetwear", ще=("pattern what lettering; size medium",))
                        for і, м in (("т", "взуття"), ("с", "сумка")))
        self.assertEqual(self._вирок(тихі + гладкі), (None, False))
        self.assertIsNotNone(self._вирок(тихі + графіка)[0])
        self.assertEqual(self._вирок((*тихі, графіка[0], гладкі[1])),
                         ((["quiet luxury", "streetwear"], {"в", "н", "т", "с"}), False), "графіки досить на одній")
        self.assertEqual(self._вирок((*тихі, графіка[0], _р("с", "сумка", "quiet luxury"))), (None, False), "цитата")

    def test_її_стиль_про_весь_образ_позначає_речі_іншого_стилю(self):
        """K-REG-02 (`вимоги.Прохання.чужий_стиль`): чужий — лише стиль, який запис каже «ясно»."""
        бажання = ({"source": "wishes", "her_wish": {}},)
        звірка = SimpleNamespace(бажання=бажання, збіги=lambda р: (0,) if "classic" in dict(р.запис.стилі) else ())
        прохання = вимоги.Прохання(replace(_день(), бажання=бажання, звірка=звірка), frozenset())
        # Форму самого бажання веде розмова; тут вона вже сказала стиль про весь образ.
        прохання.стиль_образу = frozenset((0,))
        self.assertTrue(прохання.чужий_стиль(_р("в", "верх", "sporty")))
        for річ in (_р("в", "верх", "classic"), _р("в", "верх", "sporty", сила="slightly"), _р("в", "верх")):
            self.assertFalse(прохання.чужий_стиль(річ))

    def test_підказка_стилістці_без_ремонту(self):
        self.assertIn(стилі.КОД, ЗАЯВИ)
        self.assertEqual(МЕТАДАНІ_ЗАЯВ[стилі.КОД]["recipient"], "stylist")
        self.assertIn(стилі.КОД, стилі.ПІДКАЗКИ)


if __name__ == "__main__":
    unittest.main()
