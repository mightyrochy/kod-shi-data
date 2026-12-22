"""K-REG-05 (`величини/стилі.py`): два стилі, що сперечаються, по дві видимі речі кожен; одна — цитата."""
import unittest

from внутрішня_мова import ЗАЯВИ, МЕТАДАНІ_ЗАЯВ
from ядро import під_день, річ as запис_речі
from ядро.величини import стилі
from ядро.поняття import Факт, Ситуація
from ядро.тести.тест_слова_нагода import _з_каталогу


def _р(ід, слот, *реєстри, довіра="high", **код):
    код = {**код, **({"register": [{"style": с, "confidence": довіра} for с in реєстри]} if реєстри else {})}
    return запис_речі.читати({"id": ід, "слот": слот, "назва": ід, "ціна": 100,
                              "мітки_речі": {"місце": слот, "повний_запис": True, "код": код}})


def _день(стиль=None, намір=None, погода="mild", опади="none"):
    бажання = ({"source": "wishes", "her_wish": {"register": (стиль,)}},) if стиль else ()
    сказала = {"намір": (Факт(намір, "форма"),)} if намір else {}
    return під_день.День(погода=погода, опади=опади, бажання=бажання, ситуація=Ситуація(1, сказала))


ДВА_НА_ДВА = (_р("в", "верх", "classic"), _р("н", "низ", "classic"), _р("т", "взуття", "gorpcore"),
              _р("с", "сумка", "gorpcore"))


class Стилі(unittest.TestCase):
    def _вирок(self, речі, день=None, поза=0):
        заяви, невідомі = стилі.причини(речі, день or _день(), поза)
        пара = [з for з in заяви if з[0] == стилі.КОД]
        return (пара[0][1]["registers"], set(пара[0][2])) if пара else None, стилі.КОД in невідомі

    def _без_ведучого(self, речі, день=None, поза=0):
        заяви, невідомі = стилі.причини(речі, день or _день(), поза)
        return [set(з[2]) for з in заяви if з[0] == стилі.БЕЗ_ВЕДУЧОГО], стилі.БЕЗ_ВЕДУЧОГО in невідомі

    def _стан(self, речі, день=None):
        return стилі.стани(стилі.виміряти(речі, день or _день()))["K-REG-05"]["стан"]

    def test_дві_на_дві_сперечаються(self):
        self.assertEqual(self._вирок(ДВА_НА_ДВА), ((["classic", "gorpcore"], {"в", "н", "т", "с"}), False))
        self.assertEqual(self._стан(ДВА_НА_ДВА), "суджено")

    def test_одна_річ_другого_стилю_цитата(self):
        self.assertEqual(self._вирок((*ДВА_НА_ДВА[:3], _р("с", "сумка", "classic"))), (None, False))

    def test_романтичне_й_одна_річ_воркера_вже_сперечаються(self):
        """Записи каталогу: дві романтичні речі й воркер одною річчю — «сатин + робочі черевики»."""
        верх, туфлі, воркер = map(_з_каталогу, ("ж-01620@sarahberlin.com", "ж-08236@miraton.ua", "ж-00864@maxa.ua"))
        self.assertEqual(self._вирок((верх, туфлі, воркер)), ((["romantic", "workwear"], {верх.ід, туфлі.ід, воркер.ід}), False))
        self.assertEqual(self._вирок((верх, туфлі, воркер), _день(намір="statement")), (None, False))
        self.assertEqual(self._вирок((верх, воркер)), (None, False))

    def test_три_стилі_без_ведучого(self):
        """K-REG-01, приклад корпусу на записах каталогу: романтична блуза, класичні штани, спортивні кросівки."""
        речі = tuple(map(_з_каталогу, ("ж-01620@sarahberlin.com", "ж-00866@maxa.ua", "ж-08688@kasandra.ua")))
        іди = {р.ід for р in речі}
        self.assertEqual(self._без_ведучого(речі), ([іди], False))
        # Ще одна річ того самого чи сусіднього стилю — і стиль веде.
        self.assertEqual(self._без_ведучого((*речі, _р("с", "сумка", "minimalism"))), ([], False))
        self.assertEqual(self._без_ведучого(речі[:2]), ([], False))
        # Вести міг би стиль, якого запис не каже чи лише припускає, або доповнення без запису.
        self.assertEqual(self._без_ведучого((*речі, _р("с", "сумка"))), ([], True))
        self.assertEqual(self._без_ведучого((*речі, _р("с", "сумка", "romantic", довіра="low"))), ([], True))
        self.assertEqual(self._без_ведучого(речі, поза=1), ([], True))
        # Веде стиль, який назвала вона; сміливий намір і заявлена еклектика — теж не вада.
        for день in (_день(стиль="boho"), _день(намір="statement")):
            self.assertEqual(self._без_ведучого(речі, день), ([], False))
        self.assertEqual(self._без_ведучого((*речі, _р("с", "сумка", "dramatic"))), ([], False))

    def test_згідні_стилі_мовчать_і_річ_обох_стилів_не_лічиться(self):
        згідні = [_р("в", "верх", "boho"), _р("н", "низ", "boho"), _р("т", "взуття", "romantic"),
                  _р("с", "сумка", "romantic")]
        self.assertEqual(self._вирок(згідні), (None, False))
        self.assertEqual(self._вирок((*ДВА_НА_ДВА[:3], _р("с", "сумка", "gorpcore", "classic"))), (None, False))

    def test_стиль_який_вона_назвала_і_помітний_намір_знімають_питання(self):
        self.assertEqual(self._вирок(ДВА_НА_ДВА, _день(стиль="gorpcore")), (None, False))
        self.assertEqual(self._вирок(ДВА_НА_ДВА, _день(намір="statement")), (None, False))
        self.assertIsNotNone(self._вирок(ДВА_НА_ДВА, _день(стиль="boho"))[0])

    def test_захист_від_холоду_й_дощу_не_стиль(self):
        речі = (_р("т", "взуття", "classic"), _р("с", "сумка", "classic"), _р("ш", "головний_убір", "gorpcore"),
                _р("п", "верхній_шар", "gorpcore"))
        self.assertIsNotNone(self._вирок(речі)[0])
        self.assertEqual(self._вирок(речі, _день(погода="frost")), (None, False))
        self.assertEqual(self._вирок(речі, _день(опади="rain")), (None, False))
        for вид, сварка in (("ankle_boots", False), ("sneakers", True)):
            взуті = (*речі[1:3], _р("в", "верх", "classic"), _р("т", "взуття", "gorpcore", kind=вид))
            self.assertEqual(self._вирок(взуті, _день(погода="cold"))[0] is not None, сварка, вид)

    def test_не_знає_коли_другу_річ_дав_би_лише_непевний_запис(self):
        for річ in (_р("с", "сумка"), _р("с", "сумка", "gorpcore", довіра="low")):
            self.assertEqual(self._вирок((*ДВА_НА_ДВА[:3], річ)), (None, True))
            self.assertEqual(self._стан((*ДВА_НА_ДВА[:3], річ)), "немає_входу")
        self.assertEqual(self._вирок(ДВА_НА_ДВА[:3], поза=1), (None, True))
        self.assertEqual(self._стан([_р("в", "верх")]), "нема_чого")

    def test_схованого_під_шаром_не_стверджує(self):
        речі = (*ДВА_НА_ДВА, _р("п", "верхній_шар", "minimalism"))
        self.assertEqual(self._вирок(речі), (None, True))

    def test_стритвер_сперечається_лише_графікою(self):
        тихі = (_р("в", "верх", "quiet_luxury"), _р("н", "низ", "quiet_luxury"))
        гладкі = (_р("т", "взуття", "streetwear"), _р("с", "сумка", "streetwear"))
        графіка = tuple(_р(і, м, "streetwear", print={"motif": "lettering"}) for і, м in (("т", "взуття"), ("с", "сумка")))
        self.assertEqual(self._вирок(тихі + гладкі), (None, False))
        self.assertIsNotNone(self._вирок(тихі + графіка)[0])

    def test_підказка_стилістці_без_ремонту(self):
        self.assertIn(стилі.КОД, ЗАЯВИ)
        self.assertEqual(МЕТАДАНІ_ЗАЯВ[стилі.КОД]["recipient"], "stylist")
        self.assertIn(стилі.КОД, стилі.ПІДКАЗКИ)


if __name__ == "__main__":
    unittest.main()
