"""Її речі в розмові (#7033): модель бачить «Мої речі» й називає річ номером, а код бере її готовий запис."""
import json
import unittest

import conversation_tools

from ядро import знання, ситуація
from ядро.поняття import НЕВІДОМО
from ядро.тести.ситуації import ДАТА
from ядро.тести.тест_одне_вікно import Модель, _виклик, _профіль_ж3, _хід
from ядро.тести.тест_річ_гардероба import _запис

ШТАНИ = {"id": "own-1", "name": "Баклажанові штани", "slot": "bottom", "photo": True,
         "record": _запис(("bottom", "trousers"))}
СОРОЧКА = {"id": "own-2", "name": "Жовта сорочка", "slot": "top", "hue": "жовта", "photo": True,
           "record": _запис(("top", "shirt"))}


def _шафа(*рядки):
    return [{"ід": f"h{н}", "name": р["name"], "kind": р["slot"], "hue": р.get("hue"), "запис": р}
            for н, р in enumerate(рядки, 1)]


def _вхід(слова, **решта):
    return {"репліки": [{"хто": "вона", "текст": слова}], "ситуація": ситуація.порожня(ДАТА).в_json(), "дата": ДАТА,
            "профіль": _профіль_ж3(), **решта}


def _названа(**поля):
    відповідь = json.loads(_виклик("judge_item", {}))
    відповідь.update(need="case", app_action={"intent": "not_requested"},
                     named_items=[{"record": {"kind": ["trousers"]}, "hers": "yes", "words": [1, 2], **поля}])
    return json.dumps(відповідь, ensure_ascii=False)


class ЇїРечіВРозмові(unittest.TestCase):
    def test_названа_річ_стоїть_в_образах_своїм_записом_назвою_й_фото(self):
        модель = Модель(_названа(item="h1"))
        день, збій, _ = _хід(_вхід("Мої штани хочу вдягти"), модель, {"гардероб": _шафа(ШТАНИ, СОРОЧКА)})
        self.assertIsNone(збій)
        self.assertEqual([(р["id"], р["name"]) for р in модель.тіла[0]["her_things"]],
                         [("h1", "Баклажанові штани"), ("h2", "Жовта сорочка")])
        річ, = знання.закріплені_речі(ситуація.з_json(день.в_json()))
        self.assertEqual((річ.ід, річ.фото_ід, річ.назва, річ.слот, річ.чия),
                         ("own-1", "own-1", "Баклажанові штани", "низ", "моя"))
        self.assertEqual(річ.код["kind"].значення, "trousers")
        рядки = {р["поле"]: р["значення"] for р in ситуація.картка_сценарію(день, [])["записано"]}
        self.assertEqual(рядки["названі_речі.0"]["з_гардероба"], "Баклажанові штани")

    def test_річ_каталогу_яку_вона_має_теж_її(self):
        from ядро.тести.тест_н2 import _запис as каталожна

        рядок = каталожна("k1", "низ", фото=["https://example.com/k1"], тип="спідниця")
        шафа = {"id": "k1", "name": "Спідниця", "slot": "bottom", "catalog": True}
        день, збій, _ = _хід(_вхід("Мою спідницю хочу вдягти", каталог=[рядок]),
                             Модель(_названа(item="h1", record={"kind": ["skirt"]})), {"гардероб": _шафа(шафа)})
        self.assertIsNone(збій)
        річ, = знання.закріплені_речі(день)
        self.assertEqual((річ.ід, річ.чия, річ.ціна), ("k1", "моя", НЕВІДОМО))

    def test_чи_личить_її_річ_судять_без_нового_фото(self):
        модель = Модель(_виклик("judge_item", {"her_things": ["h2"], "for_day": False}))
        _, збій, частини = _хід(_вхід("Чи личить мені моя жовта сорочка"), модель, {"гардероб": _шафа(ШТАНИ, СОРОЧКА)})
        self.assertIsNone(збій)
        self.assertEqual([з.вид for з in модель.запити], ["розмова", "розмова"], "фото не читають")
        річ, = модель.результат["items"]
        self.assertEqual((річ["name"], річ["hers"], річ["record"]["kind"]), ("Жовта сорочка", True, "shirt"))
        self.assertFalse(частини["результат"].get("названі"), "своя річ не показується товаром")

    def test_наступного_ранку_річ_вибраного_образу_судять_за_записом(self):
        from ядро.тести.тест_н2 import _запис as каталожна

        чоботи = каталожна("ч1", "взуття", фото=["https://example.com/ч1"], url="https://example.com/ч1")
        екран = {"останні_образи": [{"ід": "0·ч1", "річ": "ч1", "образ": 1, "слот": "взуття", "назва": "Чорні чоботи",
                                     "url": чоботи["url"], "image": чоботи["фото"][0]}]}
        модель = Модель(_виклик("judge_item", {"look_items": ["0·ч1"], "for_day": True}))
        _, збій, _ = _хід(_вхід("Ті чорні чоботи дощ витримають?", каталог=[чоботи]), модель, екран)
        self.assertIsNone(збій)
        self.assertEqual((модель.результат["done"], len(модель.результат["items"])), (True, 1))
        self.assertEqual([р["look"] for р in модель.тіла[0]["last_looks"]], [1])
        self.assertTrue(any(п.startswith("last_looks are") for п in модель.тіла[0]["task"]["rules"]))


class АргументБезПереліку(unittest.TestCase):
    """Аргумент, що посилається на перелік, модель бачить лише тоді, коли в переліку щось є (#7033)."""

    def _аргументи(self, екран, ім):
        дані = conversation_tools.для_ядра(екран)
        форма = next(ф["properties"] for ф in дані["схема"]["oneOf"] if ф["properties"]["name"]["const"] == ім)
        рядок = next(р for р in дані["перелік"] if р.startswith(f"- {ім}: "))
        return set(форма["args"]["properties"]), рядок

    def test_без_її_речей_і_образів_аргументів_про_них_нема(self):
        є, рядок = self._аргументи({}, "judge_item")
        self.assertFalse({"screen_items", "look_items", "found_items", "her_things"} & є)
        self.assertNotIn("her_things", рядок)
        self.assertIn("for_day", є)

    def test_з_її_річчю_аргумент_стоїть(self):
        є, рядок = self._аргументи({"гардероб": [{"ід": "h1", "name": "жовта сорочка", "kind": "shirt"}]}, "judge_item")
        self.assertIn("her_things", є)
        self.assertNotIn("screen_items", є)
        self.assertIn("ids from her_things", рядок)

    def test_обов_язковий_аргумент_лишається(self):
        self.assertIn("item", self._аргументи({}, "change_look")[0])


if __name__ == "__main__":
    unittest.main()
