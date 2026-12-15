"""Той самий видимий принт у суді образу й однієї речі, запиті та картці."""
import json
from unittest import TestCase
from unittest.mock import patch

from ядро import величини, запит, картка, розбір, суд
from ядро.поняття import Збій
from ядро.тести.тест_величина_обіцянка_схеми import _ситуація, одяг, скласти
from ядро.тести.тест_палітра_рисунка import _БАРВА, _ПРИНТ


def _склад(типовий=False):
    день = _ситуація(типовий=типовий)
    верх = одяг("а", "верх")
    верх["мітки_речі"]["код"].update(print=[_ПРИНТ], colour=[
        {"shade": "vivid_red", "share": 0.6}, {"shade": "white", "share": 0.4}])
    пул, образ = скласти(день, (верх, одяг("б", "низ", "black")), "а", "б")
    return день, пул, образ


class ВідПалітриДоКартки(TestCase):
    def test_домінанта_рисунка_один_вимір(self):
        день, пул, образ = _склад()
        with patch.object(величини.палітра, "виміряти", wraps=величини.палітра.виміряти) as вимір:
            вирок = суд.судити(образ, день, пул, {})
            self.assertNotIsInstance(вирок, Збій)
            вимір.assert_called_once()
            адреса = next(н for н, р in пул.записи.items() if р.ід == "а")
            окремо = суд.судити_річ(пул.записи[адреса], день, {})
            self.assertNotIsInstance(окремо, Збій)
            self.assertEqual(вимір.call_count, 2)
        for судження, місце in ((вирок, адреса), (окремо, "а")):
            self.assertCountEqual([(з.код, з.речі) for з in судження.заяви if з.правило == "K-PAL-10"],
                                  [(_БАРВА, (місце,))])
            self.assertEqual(судження.чекліст["palette.print_dominant_hers"], {"стан": "суджено", "результат": 1})
        ремонт = запит.запит("ремонт", пул, день, {}, образи=(образ,), вироки={образ.ід: вирок}, без_фото=True)
        self.assertNotIsInstance(ремонт, Збій)
        вхід = json.loads(ремонт.модель["messages"][0]["content"])
        показ = картка.зібрати(образ, вирок, None, пул, (), ситуація=день)
        межа = запит.межа_картки(показ, день, записи=пул.записи)
        опис = розбір.текст_картки({"текст": "{}"}, межа, показ, 1)
        self.assertNotIsInstance(опис, Збій)
        self.assertIn(_БАРВА, [з["code"] for з in вхід["verdict"][0]["findings"]])
        self.assertIn(_БАРВА, [з["код"] for з in показ.заяви_картки])
        self.assertTrue(any(_БАРВА in р["about"].values() for р in опис.речення["fallback"]))

    def test_палітру_й_контраст_не_вгадуємо(self):
        день, пул, образ = _склад(типовий=True)
        вирок = суд.судити(образ, день, пул, {})
        self.assertNotIsInstance(вирок, Збій)
        self.assertFalse(any(з.правило == "K-PAL-10" for з in вирок.заяви))
        self.assertEqual(вирок.чекліст["palette.print_dominant_hers"]["стан"], "немає_входу")

    def test_колір_очей_додаткова_можливість_для_акценту(self):
        день = _ситуація(місце_акценту="clothing")
        пул, образ = скласти(день, (одяг("а", "верх", "vivid_yellow"), одяг("б", "низ", "black")), "а", "б")
        до = суд.судити(образ, день, пул, {})
        день.план_палітри["особа"] = {"eyes": {"families": ["blue"]}}
        після = суд.судити(образ, день, пул, {})
        self.assertNotIsInstance(після, Збій)
        self.assertEqual({з.код for з in після.заяви} - {з.код for з in до.заяви}, {"accent_not_from_eyes"})
        self.assertNotIn("loud_accent_on_low_contrast", {з.код for з in після.заяви})
        self.assertFalse(величини.порівняти(до, після)[2])
        self.assertFalse(величини.порівняти(після, до)[0])
        день.план_палітри["особа"]["eyes"]["families"].append("yellow")
        збіг = суд.судити(образ, день, пул, {})
        self.assertNotIn("accent_not_from_eyes", {з.код for з in збіг.заяви})
