"""`own` у переліку рук 3–4 — ід її речі з `her_items` або null (рішення менеджера 18.12, #5652, коментар 7833326305;
перелік розмови #6476, рядок 26). ДО: будь-який непорожній рядок («no», «false») робив річ її власною, і заміна
«взуття без підбора» двічі падала з «expected a different item of the requested kind»."""
import json
import unittest

from ядро import розбір
from ядро.поняття import Збій


def _відповідь(own):
    речі = [{"name": "Сірий светр", "slot": "top", "own": None, "worn": True},
            {"name": "Чорні штани", "slot": "bottom", "own": None, "worn": True},
            {"name": "Лофери", "slot": "shoes", "own": own, "worn": True}]
    return {"текст": json.dumps({"version": "1", "is_outfit": "yes", "items": речі}, ensure_ascii=False)}


class OwnРукБезКоду(unittest.TestCase):
    def test_не_ід_її_речі_не_робить_річ_її(self):
        for own in ("no", "false", "вигадане", ""):
            with self.subTest(own=own):
                образ = розбір.перелік(_відповідь(own), 3, 1)
                self.assertNotIsInstance(образ, Збій)
                self.assertFalse(any(р.get("її") for р in образ.речі))

    def test_ід_з_her_items_лишається_її(self):
        образ = розбір.перелік(_відповідь("ф1"), 3, 1, її_ід=frozenset({"ф1"}))
        self.assertEqual([р.get("її") for р in образ.речі], [None, None, "ф1"])

    def test_заміна_вигаданою_річчю_з_own_no_проходить(self):
        образ = розбір.перелік(_відповідь(None), 3, 1)
        нова, = розбір.перелік({"текст": json.dumps({"version": "1", "is_outfit": "yes", "items": [
            {"name": "Кеди", "slot": "shoes", "own": "no", "worn": True}]})}, 3, 1).речі
        замінено = розбір.замінити_без_коду(образ, "о3", dict(нова, id="о3:заміна"), "взуття")
        self.assertNotIsInstance(замінено, Збій)
        self.assertIn("Кеди", [р["назва"] for р in замінено.речі])


if __name__ == "__main__":
    unittest.main()
