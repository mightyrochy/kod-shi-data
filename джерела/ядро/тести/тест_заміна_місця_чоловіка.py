"""«Додай краватку», «заміни краватку на метелик»: розмова ставить річ на його місця образу (#7493, крок 2).
Жінці перелік місць той самий."""
import json
import unittest
from unittest import mock

import bridge
import conversation_tools
from ядро import договір_розмови, картка, протокол, пул, розбір, руки
from ядро.місце_речі import ЙОГО_СЛОТИ, місця_зміни
from ядро.поняття import Ситуація, Факт
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести.тест_зміна_образу_розмовою import МОДЕЛЬ
from ядро.тести.тест_місця_чоловіка import КАТАЛОГ as РЕЧІ, _рядок

КАТАЛОГ = [*РЕЧІ, _рядок("метелик", "place neckwear | kind bow tie")]
ПРОФІЛЬ = {"sex": ЧОЛОВІК}
ЕКРАН = {"на_екрані": [{"ід": "0·к", "образ": 1, "слот": "краватка_метелик", "назва": "краватка", "річ": "к"}]}


def _місця(інструменти):
    вхід = next(в["properties"]["args"]["properties"] for в in інструменти["схема"]["oneOf"]
                if в["properties"]["name"]["const"] == "change_look")
    return [де["slot"]["enum"] for де in (вхід, вхід["also"]["items"]["properties"])]


class Договір(unittest.TestCase):
    def test_місця_за_статтю(self):
        його = [*місця_зміни(ЧОЛОВІК)]
        self.assertLessEqual(set(ЙОГО_СЛОТИ.values()), set(його))
        self.assertNotIn("dress", його)
        self.assertEqual(_місця(conversation_tools.для_ядра(ЕКРАН, ЧОЛОВІК)), [його] * 2)
        self.assertEqual(_місця(conversation_tools.для_ядра(ЕКРАН)), [місця_зміни(ЖІНКА)] * 2)
        self.assertTrue(set(місця_зміни(ЖІНКА)).isdisjoint(ЙОГО_СЛОТИ.values()))
        for код in його:
            self.assertIn(протокол._одна_зміна({"прибрати": "а", "слот_нової": код})["слот_нової"], пул.СЛОТИ)

    def test_міст_бере_стать_із_профілю_а_річ_екрана_має_код_місця(self):
        вхід = {"дія": "розмова", "вхід": {"екран": ЕКРАН, "профіль": ПРОФІЛЬ}}
        інструменти = bridge._вхід_ядра(вхід)["вхід"]["інструменти"]
        self.assertIn("neckwear", _місця(інструменти)[0])
        self.assertEqual(інструменти["переліки"]["looks_on_screen"][0]["kind"], "neckwear")
        self.assertIn("neckwear", json.dumps(договір_розмови.схема(інструменти, ЧОЛОВІК)["properties"]["app_action"]))


class Заміна(unittest.TestCase):
    ОСНОВА = ("сорочка", "штани", "дербі")

    def _змінити(self, речі, прибрати, **ключі):
        """Склад образу після зміни; модель бере першого кандидата."""
        # весілля: буденний день краватки в доборі не має
        день = Ситуація(1, {"подія": Факт("wedding_guest", "форма")})
        добір = пул.зібрати(день, 1, 37, КАТАЛОГ, профіль=ПРОФІЛЬ)
        номери = {р["ід"]: р["н"] for р in добір.речі}
        образ, = розбір.прочитати({"текст": json.dumps({"version": "1", "outfits": [
            {"id": "o1", "items": [номери[ід] for ід in речі]}]})}, "складання", добір)
        стало = []
        with mock.patch.object(картка, "зібрати", side_effect=lambda образ, *а, **к: стало.append(образ) or self.fail()):
            хід = руки.заміна(образ, день, 37, КАТАЛОГ, {}, МОДЕЛЬ, [], прибрати, (), слова="його слова",
                              профіль_сирий=ПРОФІЛЬ, **ключі)
            відп = None
            try:
                while (запит := хід.send(відп)).вид == "заміна":
                    відп = {"текст": json.dumps({"item": запит.номери[0]})}
            except StopIteration as кінець:
                return кінець.value.збій
            except AssertionError:
                pass
        return {р["ід"] for р in стало[-1].речі}

    def test_додає_краватку_на_її_місце(self):
        for ключі in ({"слот_нової": "краватка_метелик"}, {"нове": {"record": {"kind": ["necktie"], "place": ["neckwear"]}}}):
            with self.subTest(ключі=ключі):
                стало = self._змінити(self.ОСНОВА, "сорочка", до_решти=True, **ключі)
                self.assertLessEqual({*self.ОСНОВА}, стало)
                self.assertEqual(len(стало & {"краватка", "метелик"}), 1)

    def test_краватку_міняє_на_метелик(self):
        стало = self._змінити((*self.ОСНОВА, "краватка"), "краватка",
                              нове={"record": {"kind": ["bow tie"], "place": ["neckwear"]}})
        self.assertEqual(стало, {*self.ОСНОВА, "метелик"})


if __name__ == "__main__":
    unittest.main()
