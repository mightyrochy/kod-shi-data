"""Мовчання опису (наряд #6626, корінь `Річ-запис-речі`). Правило `запис.застосувати_мовчання` одне на всі поля: «none» з
підставою «silence» — «невідомо»; `умова` поля (`дані/мітки_речі.json`) не виконана — «не стосується»; «none» словами
опису й значення моделі лишаються. Моделей тест не кличе: відповіді моделі й описи — записаний текст."""
import copy
import json
import unittest

from ядро import запис, пошук_покупки, покриття_запису, річ
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, НЕ_СТОСУЄТЬСЯ


def _після(код, тиша=(), місце="верх", **решта):
    """Запис після правила; `тиша` — поля, на які модель відповіла підставою «silence»."""
    р = {"місце": місце, "код": dict(код), "слова": {"basis": dict.fromkeys(тиша, "silence")}, **решта}
    запис.застосувати_мовчання(р)
    return р


def _з_опису(код, підстави, місце="верх"):
    відповідь = json.dumps({"code": код, "basis": підстави})
    return запис.з_опису("A cream blouse with a band collar.", відповідь, місце)


class NoneЗМовчання(unittest.TestCase):
    def test_стає_невідомо_в_кожному_полі(self):
        поля = ("condition", "hood", "metal_tone", "waistline", "print", "shoe_straps", "settings", "brim",
                "uniform_status", "pockets", "fastening")
        р = _після(dict.fromkeys(поля, "none"), тиша=поля)
        self.assertEqual(р["код"], dict.fromkeys(поля, НЕВІДОМО))
        self.assertNotIn("basis", р["слова"])  # підстава є лише в відповіді-значенні

    def test_словами_опису_лишається(self):
        р = _після({"fastening": "none"}, слова={"basis": {"fastening": "no buttons or zips"}})
        self.assertEqual(р["код"]["fastening"], "none")

    def test_без_підстави_лишається(self):
        self.assertEqual(_після({"fastening": "none"})["код"]["fastening"], "none")

    def test_значення_моделі_лишається_навіть_з_підставою_silence(self):
        код = {"hood": "yes", "sleeve_shape": {НЕ_ПЕВНИЙ: ["slim", "straight"]}, "condition": "none noted"}
        self.assertEqual(_після(код, тиша=код)["код"], код)

    def test_відповідь_таблиці_не_потрібна_коли_модель_значення_не_дала(self):
        self.assertEqual(_після({"hood": НЕВІДОМО}, причини={"hood": "hidden"})["причини"], {"hood": "hidden"})


class УмоваПоля(unittest.TestCase):
    def test_умова_читає_наявне_поле_за_його_кодами(self):
        умовні = {п: о["умова"] for п, о in запис.ПОЛЯ.items() if "умова" in о}
        self.assertEqual(set(умовні), {"lapel_type", "knit_gauge", "closure_point", "lens_use", "frame_shape"})
        for поле, умова in умовні.items():
            with self.subTest(поле):
                сп = запис.ПОЛЯ[умова["поле"]]["значення"]
                коди = set(сп.get("коди", ())) | {к for з in (сп.get("за_місцем") or {}).values() for к in з["коди"]}
                self.assertTrue(set(умова["коди"]) <= коди)

    def test_лацкани(self):
        for комір, чекаємо in (("lapels", "none"), ({НЕ_ПЕВНИЙ: ["lapels", "shawl"]}, "none"), ("band", НЕ_СТОСУЄТЬСЯ),
                               ("none", НЕ_СТОСУЄТЬСЯ), (НЕВІДОМО, "none"), ({НЕ_ПЕВНИЙ: ["lapels", "band"]}, "none")):
            with self.subTest(комір=комір):
                self.assertEqual(_після({"collar": комір, "lapel_type": "none"})["код"]["lapel_type"], чекаємо)

    def test_комір_none_з_мовчання_умови_не_вирішує(self):
        р = _після({"collar": "none", "lapel_type": "none"}, тиша=("collar", "lapel_type"))
        self.assertEqual((р["код"]["collar"], р["код"]["lapel_type"]), (НЕВІДОМО, НЕВІДОМО))

    def test_в_язка_й_окуляри(self):
        for код, поле, чекаємо in (({"construction": "knit"}, "knit_gauge", НЕВІДОМО),
                                   ({"construction": "woven"}, "knit_gauge", НЕ_СТОСУЄТЬСЯ),
                                   ({"kind": "glasses"}, "lens_use", НЕВІДОМО),
                                   ({"kind": "swimsuit"}, "lens_use", НЕ_СТОСУЄТЬСЯ)):
            with self.subTest(код):
                р = _після({**код, поле: НЕВІДОМО}, причини={поле: "not_said"})
                self.assertEqual(р["код"][поле], чекаємо)
                self.assertEqual(поле in р.get("причини", {}), чекаємо == НЕВІДОМО)

    def test_значення_лишається_і_коли_умова_не_виконана(self):
        self.assertEqual(_після({"collar": "band", "lapel_type": "notch"})["код"]["lapel_type"], "notch")

    def test_повторний_прохід_нічого_не_міняє(self):
        один = _після({"collar": "band", "lapel_type": "none", "hood": "none", "fastening": "none"}, тиша=("hood",))
        два = copy.deepcopy(один)
        запис.застосувати_мовчання(два)
        self.assertEqual(один, два)


class РічІЧитачі(unittest.TestCase):
    """Читач не дістає ні «не стосується», ні «none» з мовчання як факт."""

    КОД = {"kind": "blouse", "collar": "band", "lapel_type": "none", "print": "none", "hood": "none", "fastening": "none"}
    ПІДСТАВИ = {"collar": "a band collar", "print": "silence", "hood": "silence", "fastening": "no buttons"}

    def setUp(self):
        self.запис = _з_опису(self.КОД, self.ПІДСТАВИ)
        self.рядок = {"id": "т", "ід": "т", "слот": "верх", "мітки_речі": self.запис}

    def test_запис_за_описом(self):
        код = self.запис["код"]
        self.assertEqual((код["lapel_type"], код["print"], код["hood"], код["fastening"]),
                         (НЕ_СТОСУЄТЬСЯ, НЕВІДОМО, НЕВІДОМО, "none"))
        self.assertEqual(self.запис["слова"]["basis"], {"collar": "a band collar", "fastening": "no buttons"})
        self.assertEqual(self.запис["збої"], [])

    def test_річ(self):
        р = річ.читати(self.рядок)
        self.assertEqual({"lapel_type", "print", "hood"} & set(р.код), set())
        self.assertNotEqual(р.поля["візерунок"].значення, "solid")

    def test_стилістці_й_судді(self):
        код = річ.запис_фото(self.рядок)["код"]
        self.assertNotIn(НЕ_СТОСУЄТЬСЯ, код.values())
        self.assertEqual(код["hood"], НЕВІДОМО)
        self.assertEqual(self.запис["код"]["lapel_type"], НЕ_СТОСУЄТЬСЯ)  # збережене не міняється

    def test_пошук_покупки(self):
        вид = self.рядок["мітки_речі"]["код"]["kind"]
        точні, (знахідка,), лічба = пошук_покупки.знайти([self.рядок], {"item_type": вид, "pattern": "none"})
        self.assertEqual((точні, знахідка.інше, знахідка.не_сказано), ([], (), ("pattern",)))
        self.assertEqual(лічба["без_коду"], {"pattern": 1})

    def test_покриття_запису(self):
        стани = [покриття_запису.стан_поля(self.запис, п) for п in ("lapel_type", "hood", "fastening")]
        self.assertEqual(стани, [покриття_запису.НЕВІДОМЕ, покриття_запису.НЕВІДОМЕ, покриття_запису.ВІДСУТНЄ])

    def test_частина_комплекту(self):
        перша = json.dumps({"code": {"kind": "set", "parts": [{"kind": "jacket", "slot": "верх"},
                                                             {"kind": "trousers", "slot": "низ"}]}})
        частини = [json.dumps({"code": {"kind": "jacket", "collar": "band", "lapel_type": "none", "hood": "none"},
                               "basis": {"collar": "a band collar", "hood": "silence"}}),
                   json.dumps({"code": {"kind": "trousers", "print": "none"}, "basis": {"print": "solid black"}})]
        р, чекає = запис.record_description("A jacket and trousers.", перша, "комплект", part_answers=частини)
        self.assertEqual(чекає, ())
        жакет, штани = р["код"]["parts"]
        self.assertEqual((жакет["lapel_type"], жакет["hood"], штани["print"]), (НЕ_СТОСУЄТЬСЯ, НЕВІДОМО, "none"))
        рядок = {"id": "т", "ід": "т", "слот": "комплект", "мітки_речі": р}
        перша_річ = річ.частини(річ.читати(рядок))[0]
        self.assertEqual({"lapel_type", "hood"} & set(перша_річ.код), set())
        self.assertNotIn("lapel_type", річ.запис_фото(рядок)["код"]["parts"][0])


if __name__ == "__main__":
    unittest.main()
