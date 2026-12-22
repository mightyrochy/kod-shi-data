"""Порада без повтору (#6479): тема, яку код уже дав моделі в цій розмові, їй більше не йде.

ПРОДУКТ, «Розмова й паспорт нагоди»: входи сценарію — лише поради, «без повторів після ігнорування». Код пам'ятає
подані теми (`Ситуація.запропоновано`) і відкидає їх із `still_unknown`; слова моделі не читає й не обмежує."""
import json
from unittest import TestCase

from ядро import ситуація, теми_поради
from ядро.поняття import Факт, Ситуація
from ядро.тести.ситуації import повна_відповідь


def _хід(день, репліки, відповідь):
    """Один хід розмови з записаною відповіддю моделі: (запит розмови, нова Ситуація)."""
    ген = ситуація.хід({"репліки": репліки, "ситуація": день.в_json(), "дата": "2026-12-18"})
    з = next(ген)
    from ядро.тести.номери_слів import за_номерами
    текст = json.dumps(за_номерами(відповідь, репліки), ensure_ascii=False)
    try:
        ген.send({"текст": текст})
    except StopIteration as кінець:
        нова, збій, _ = кінець.value
        return з, нова, збій
    raise AssertionError("хід не скінчився одним запитом")


def _відповідь(**ще):
    return повна_відповідь({"reply": "Записала.", "need": "case", **ще})


class ПорадаРаз(TestCase):
    def test_тема_дається_раз_а_нагоду_питають_поки_нема(self):
        день = ситуація.порожня("2026-12-18")
        самі = lambda с: [т for т in теми_поради.теми(с) if isinstance(т, str)]  # noqa: E731
        self.assertEqual(самі(день), ["occasion", "weather", "what_she_will_not_wear", "movement", "goal"])
        # нагоду питають, поки її нема, і запропонованою вона не стає
        вдома = ситуація.правка(день, "подія", "home", "2026-12-18")
        self.assertEqual(теми_поради.подані(день, день), ())
        self.assertEqual(теми_поради.подані(день, вдома), ("weather", "what_she_will_not_wear", "movement", "goal"))
        вже = Ситуація(1, {}, {}, запропоновано=("weather", "what_she_will_not_wear", "movement", "goal"))
        self.assertEqual(самі(вже), ["occasion"])

    def test_хід_без_нового_не_повторює_раніше_дане(self):
        день = ситуація.порожня("2026-12-18")
        репліки = [{"хто": "вона", "текст": "Хочу образ на вечір удома."}]
        вістка = _відповідь(facts={"occasion": {"value": "home", "quote": "вечір удома"}})
        з1, день1, збій = _хід(день, репліки, вістка)
        self.assertIsNone(збій)
        self.assertEqual(json.loads(з1.модель["messages"][0]["content"])["still_unknown"][0], "occasion")
        self.assertEqual(set(день1.запропоновано), {"weather", "what_she_will_not_wear", "movement", "goal"})
        репліки2 = [*репліки, {"хто": "ші", "текст": "Записала."}, {"хто": "вона", "текст": "Яка сукня краща?"}]
        з2, день2, _ = _хід(день1, репліки2, вістка)
        тіло2 = json.loads(з2.модель["messages"][0]["content"])
        подані = [т if isinstance(т, str) else т["topic"] for т in тіло2["still_unknown"]]
        self.assertFalse({"weather", "what_she_will_not_wear", "movement", "goal"} & set(подані))

    def test_названа_потім_тема_записується_як_завжди(self):
        день = Ситуація(1, {}, {}, запропоновано=("weather", "what_she_will_not_wear", "movement", "goal"))
        self.assertEqual(день.в_json()["запропоновано"], ["weather", "what_she_will_not_wear", "movement", "goal"])
        вона = Ситуація(1, {"пішки_хв": Факт(30, "її_слова", "піших пів години")}, {},
                        запропоновано=("movement",))
        self.assertNotIn("movement", теми_поради.теми(вона))

    def test_пам_ять_переживає_json_і_ручні_правки(self):
        день = Ситуація(2, {}, {}, запропоновано=("goal", "goal", "weather"))
        self.assertEqual(день.запропоновано, ("goal", "weather"))
        назад = ситуація.з_json(день.в_json())
        self.assertEqual(назад.запропоновано, ("goal", "weather"))
        self.assertEqual(ситуація.з_профілем(назад, None, None).запропоновано, ("goal", "weather"))
        self.assertIsNone(Ситуація(1).запропоновано)
