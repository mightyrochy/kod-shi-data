"""Пошук у каталозі за кольором (`пошук_покупки.py`): модель шукає тими самими звичними назвами, якими колір записано."""
import unittest

from ядро import картка_речі, пошук_покупки as П
from ядро.річ import читати


def річ(ід, *кольори):
    return {"id": ід, "слот": "верх", "мітки_речі": {"місце": "верх", "повний_запис": True, "код": {
        "kind": "blouse", "colour": [{"role": "ground", "share": 1 / len(кольори), **к} for к in кольори]}}}


def новий(назва):
    return {"name": назва, "shade": картка_речі.КОЛЬОРИ[назва]["shade"]}


class ПошукКольором(unittest.TestCase):
    def знайти(self, колір, *речі):
        точні, ближчі, _ = П.знайти(речі, {"item_type": "blouse", "colour": колір})
        return [з.рядок["id"] for з in точні], [з.рядок["id"] for з in sorted(ближчі, key=lambda з: з.близькість)]

    def test_модель_має_лише_звичні_назви(self):
        коди = П.ПАРАМЕТРИ["colour"]["enum"]
        self.assertEqual(set(коди) - картка_речі.КОЛЬОРИ.keys(), {"red", "violet"})
        self.assertEqual(len(коди), len(set(коди)))

    def test_нову_річ_знаходить_її_назва_а_сусідня_стоїть_ближче_за_далеку(self):
        # dark denim і navy лежать в одному науковому блоці: доти код їх не розрізняв
        речі = [річ("жовта", новий("lemon")), річ("джинсова", новий("dark denim")), річ("синя", новий("navy"))]
        self.assertEqual(self.знайти("navy", *речі), (["синя"], ["джинсова", "жовта"]))

    def test_давню_річ_знаходить_кожна_назва_її_відтінка(self):
        речі = [річ("давня", {"shade": "dark_blue"})]
        for назва in ("navy", "dark denim"):
            self.assertEqual(self.знайти(назва, *речі), (["давня"], []))
        self.assertEqual(self.знайти("black", *речі), ([], ["давня"]))

    def test_родина_бере_кожен_свій_відтінок(self):
        речі = [річ("бордо", новий("burgundy")), річ("червона", {"shade": "vivid_red"}), річ("синя", новий("navy"))]
        self.assertEqual(self.знайти("red", *речі), (["бордо", "червона"], ["синя"]))
        self.assertEqual(self.знайти("blue", *речі)[0], ["синя"])

    def test_рядок_найближчої_речі_каже_колір_звичною_назвою(self):
        for кольори, назви in (((новий("cream"), новий("navy")), ["cream", "navy"]), (({"shade": "dark_blue"},), ["dark denim"])):
            self.assertEqual(П.коди_вигляду(читати(річ("т", *кольори)).код)["colour"], назви)


if __name__ == "__main__":
    unittest.main()
