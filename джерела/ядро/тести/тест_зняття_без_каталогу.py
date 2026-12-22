"""Образ стилістки без каталогу має й речі, місця яких пул не знає: колготки, шкарпетки, окуляри, годинник. З такого
образу річ прибирають і міняють, як з будь-якого. ДО: одна пара колготок у складі — і `KeyError` на кожному знятті."""
import json
import unittest

from ядро import зміна_образу, розбір, ситуація
from ядро.поняття import Збій

ПОЗА_ПУЛОМ = ("tights", "socks", "glasses", "watch")


def образ(*види):
    речі = [{"name": f"Річ {вид}", "slot": вид, "own": None, "worn": True} for вид in види]
    return розбір.перелік({"текст": json.dumps({"version": "1", "is_outfit": "yes", "items": речі})}, 3, 1)


class ЗняттяБезКаталогу(unittest.TestCase):
    def test_сумку_й_саму_річ_поза_пулом_прибрано(self):
        for вид in ПОЗА_ПУЛОМ:
            for номер, лишилось in (("о3", ["о1", "о2", "о4"]), ("о4", ["о1", "о2", "о3"])):
                with self.subTest(вид=вид, прибрано=номер):
                    після = розбір.замінити_без_коду(образ("dress", "shoes", "bag", вид), номер, None)
                    self.assertNotIsInstance(після, Збій)
                    self.assertEqual([р["н"] for р in після.речі], лишилось)

    def test_без_взуття_й_без_сукні_образ_далі_неповний(self):
        for номер in ("о1", "о2"):
            with self.subTest(прибрано=номер):
                self.assertIsInstance(розбір.замінити_без_коду(образ("dress", "shoes", "tights"), номер, None), Збій)

    def test_заміна_називає_вид_речі_поза_пулом(self):
        for вид in ПОЗА_ПУЛОМ:
            with self.subTest(вид=вид):
                склад = образ("dress", "shoes", вид)
                запит = зміна_образу.вигадана(склад, 1, ситуація.порожня("2026-12-22"), {}, None, "о3",
                                              склад.речі[2]["слот"], None, 1, None)
                тіло = json.loads(запит.модель["messages"][0]["content"])
                self.assertEqual(тіло["replacement"]["kind"], вид)


if __name__ == "__main__":
    unittest.main()
