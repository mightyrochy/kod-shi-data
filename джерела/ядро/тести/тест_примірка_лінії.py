"""K-MAT-02 від явного задуму до картки та примірки заміни."""
import json
from unittest import TestCase

from ядро import запит, картка, пул, розбір, суд
from ядро.поняття import Вирок, Ситуація
from ядро.тести.тест_н2 import _відповідь, _запис, _облік


def _сукня(ід, тримкість, складки):
    мітки = {"місце": "сукня", "повний_запис": True,
             "код": dict(kind="dress", silhouette="a_line", structure=тримкість, drape=складки)}
    return _запис(ід, "сукня", мітки_речі=мітки)


class ПриміркаЛінії(TestCase):
    def setUp(self):
        self.день = Ситуація(1)
        речі = [_сукня("а", "soft", "fluid"), _сукня("б", "rigid", "crisp"),
                _сукня("в", "soft", "medium"), _сукня("г", "soft", "fluid")]
        self.пул = пул.зібрати(self.день, 1, 37, речі)
        self.адреси = _облік(self.пул)

    def _склад(self, роль, старий=None):
        вид = "ремонт" if старий else "складання"
        образи = (старий,) if старий else ()
        вироки = {старий.ід: self._суд(старий)} if старий else {}
        з = запит.запит(вид, self.пул, self.день, {}, образи=образи, вироки=вироки)
        тіло = json.loads(з.модель["messages"][0]["content"])
        схема = тіло["answer_schema"]["properties"]["outfits"]["items"]["properties"]
        self.assertIn(роль, схема["worn"]["items"]["properties"]["material_role"]["enum"])
        н = self.адреси["а"]
        як = {"item": н, "material_role": роль, "hem_visible": "yes"}
        відповідь = _відповідь(outfits=[{"id": "o1", "items": [н], "worn": [як]}])
        образ, = розбір.прочитати(відповідь, вид, self.пул, образи=образи)
        return образ

    def _суд(self, образ):
        вирок = суд.судити(образ, self.день, self.пул, {})
        self.assertIsInstance(вирок, Вирок, вирок)
        return вирок

    def test_зміна_задуму_на_незмінному_виробі(self):
        образ = self._склад("hold_shape")
        до = self._суд(образ)
        self.assertEqual(до.чекліст["K-MAT-02"], {"стан": "суджено", "результат": 1})
        self.assertEqual(до.чекліст["excess.fabric_cut_formality"]["стан"], "немає_входу")
        self.assertEqual(до.чекліст["excess.fabric_cut_formality"]["поле"], "окрема ошатність тканини й крою")
        показ = картка.зібрати(образ, до, None, self.пул, (), ситуація=self.день)
        заява, = [з for з in показ.заяви_картки if з["правило"] == "K-MAT-02"]
        self.assertNotIn("для_неї", заява)  # задум стилістки (#6778)
        self.assertEqual(заява["речі"], ("а",))
        інший = self._склад("flow", образ)
        після = self._суд(інший)
        self.assertTrue(суд.зберігає_свідчення(до, після))
        self.assertEqual(після.чекліст["K-MAT-02"], {"стан": "суджено", "результат": 0})

    def test_заміна_успадковує_задум_без_чужого_носіння(self):
        образ = self._склад("flow")
        до = self._суд(образ)
        for ід in ("б", "в", "г"):
            н = self.адреси[ід]
            новий = розбір.замінити(образ, self.пул, self.адреси["а"], н, "примірка")
            self.assertEqual(новий.носіння, ({"item": н, "material_role": "flow"},))
            після = self._суд(новий)
            self.assertEqual(суд.зберігає_свідчення(до, після), ід == "г")
