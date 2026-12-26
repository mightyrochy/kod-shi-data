"""Картка дня показує намір її словами (#6927): кожне чинне слово — свій рядок, «Прибрати» і зняте словом забирають
його і з картки, і з запиту складання."""
from unittest import TestCase

from ядро import запит, ситуація
from ядро.тести.ситуації import _в, _ф, прогнати

УВАГА = "Увечері вечірка, хочу привертати увагу"
СМІЛИВЕ = "і щоб було модно й сміливо"
СКРОМНІШЕ = "та ні, скромніше"


def вона(*тексти):
    return [{"хто": "вона", "текст": т} for т in тексти]


def хід(відповідь, репліки, попередня=None):
    с, збій, _ = прогнати(репліки, [{"текст": відповідь}], попередня)
    assert збій is None, збій
    return с


def день():
    return хід(_в({"intent": _ф("statement", "хочу привертати увагу")},
                  story=[{"text": "She wants to draw attention.", "about": "intent",
                          "quote": "хочу привертати увагу"}]), вона(УВАГА))


def два():
    return хід(_в({"intent": _ф("fashion_forward", "модно й сміливо")}), вона(УВАГА, СМІЛИВЕ), день())


def рядки(с):
    return [(р["поле"], р["значення"], р["уривок"]) for р in ситуація.картка_сценарію(с, [])["рядки"]
            if р["поле"].startswith("намір")]


def у_складанні(с):
    """Що про намір і її слова про нього дістає запит складання."""
    випадок = запит._випадок(с)
    return [ф["value"] for ф in випадок["intent"]], випадок.get("attention"), випадок.get("her_day_in_words")


class НамірНаКартці(TestCase):
    def test_кожне_слово_своїм_рядком(self):
        self.assertEqual(рядки(день()), [("намір.0", "statement", "хочу привертати увагу")])
        self.assertEqual(рядки(два()), [("намір.0", "statement", "хочу привертати увагу"),
                                        ("намір.1", "fashion_forward", "модно й сміливо")])
        self.assertEqual(у_складанні(два()), (["statement", "fashion_forward"], "noticeable",
                                              "She wants to draw attention."))

    def test_зміна_наміру_дістається_розмові_й_складанню_так_само_як_картці(self):
        """Бракує story_ended. Стилістка й наступний хід дістають чинне, у Ситуації лишається історія."""
        с = хід(_в({"intent": _ф("conventional", СКРОМНІШЕ)}), вона(УВАГА, СМІЛИВЕ, СКРОМНІШЕ), два())
        self.assertEqual([ф.значення for ф in с.сказала["намір"]], ["statement", "fashion_forward", "conventional"])
        self.assertEqual(рядки(с), [("намір.0", "conventional", СКРОМНІШЕ)])
        self.assertEqual(у_складанні(с), (["conventional"], "quiet", None))
        self.assertEqual(запит._записано(с)["facts"]["intent"],
                         [{"value": "conventional", "source": "her_words", "quote": СКРОМНІШЕ}])

    def test_прибрати_знімає_намір_і_зі_складання(self):
        с = ситуація.правка(день(), "намір.0", None, "2026-12-22")
        self.assertEqual(рядки(с), [])
        self.assertEqual(у_складанні(с), ([], None, None))
        self.assertEqual(ситуація.картка_сценарію(с, вона(УВАГА))["не_записано"], [])
        # давня репліка прибраного назад не пише
        далі = хід(_в({"intent": _ф("statement", "хочу привертати увагу")}), вона(УВАГА, "дякую"), с)
        self.assertEqual(рядки(далі), [])

    def test_прибрати_один_з_двох(self):
        с = ситуація.правка(два(), "намір.0", None, "2026-12-22")
        self.assertEqual(рядки(с), [("намір.0", "fashion_forward", "модно й сміливо")])
        self.assertEqual(у_складанні(с)[0], ["fashion_forward"])

    def test_знятий_іншим_наміром_не_оживає_коли_новий_прибрано(self):
        с = хід(_в({"intent": _ф("conventional", СКРОМНІШЕ)}), вона(УВАГА, СКРОМНІШЕ), день())
        self.assertEqual(рядки(с), [("намір.0", "conventional", СКРОМНІШЕ)])
        с = ситуація.правка(с, "намір.0", None, "2026-12-22")
        self.assertEqual((рядки(с), у_складанні(с)[:2]), ([], ([], None)))

    def test_зняте_словом(self):
        с = хід(_в(facts_ended=[{"fact": "intent", "quote": СКРОМНІШЕ}], story_ended=[1]),
                вона(УВАГА, СКРОМНІШЕ), день())
        self.assertEqual(рядки(с), [])
        self.assertEqual(у_складанні(с), ([], None, None))
