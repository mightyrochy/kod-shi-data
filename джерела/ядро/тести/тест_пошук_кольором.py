"""Пошук у каталозі за кольором (`пошук_покупки.py`): модель шукає тими самими звичними назвами, якими колір записано."""
import unittest

from ядро import картка_речі, пошук_покупки as П
from ядро.договір_розмови import ЧАСТИНИ_ЗАПИСУ
from ядро.річ import читати


def річ(ід, *кольори):
    return {"id": ід, "слот": "верх", "мітки_речі": {"місце": "верх", "повний_запис": True, "код": {
        "kind": "blouse", "colour": [{"role": "ground", "share": 1 / len(кольори), **к} for к in кольори]}}}


def новий(назва):
    return {"name": назва, "shade": картка_речі.КОЛЬОРИ[назва]["shade"]}


class ПошукКольором(unittest.TestCase):
    def знайти(self, колір, *речі):
        точні, ближчі, _ = П.знайти(речі, {"record": {"kind": ["blouse"]}, "colour": колір})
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


def взуття(ід, вид, підбор, тепло):
    return {"id": ід, "слот": "взуття", "мітки_речі": {"місце": "взуття", "повний_запис": True, "код": {
        "kind": вид, "heel_shape": підбор, "insulation": тепло, "material": "leather"}}}


class ПошукЇїСловами(unittest.TestCase):
    """#7060: шукана річ — той самий частковий запис, що й названа в розмові. «Теплі чобітки без підборів» пошук доти
    брав за всі чоботи: ні тепла, ні підборів його власний словник не мав."""

    def знайти(self, речі, **запис):
        точні, ближчі, _ = П.знайти(речі, {"record": запис})
        return [з.рядок["id"] for з in точні], {з.рядок["id"]: (з.інше, з.не_сказано) for з in ближчі}

    def test_теплі_чобітки_без_підборів(self):
        речі = [взуття("теплі", "boots", "none", {"degree": "warm", "material": "fur"}),
                взуття("черевики", "ankle_boots", "none", {"degree": "warm", "material": "fur"}),
                взуття("підбор", "boots", "block", {"degree": "warm", "material": "fur"}),
                взуття("голі", "boots", "none", "none")]
        точні, ближчі = self.знайти(речі, kind=["boots", "ankle_boots"], warmth=["warm"], heel_shape=["none"])
        self.assertEqual(точні, ["теплі", "черевики"], "коди одного поля — варіанти: підходить кожен")
        self.assertEqual(ближчі, {"підбор": (("heel_shape",), ()), "голі": (("warmth",), ())})

    def test_рисунок_хоч_який(self):
        def блуза(ід, рисунок):
            р = річ(ід, новий("navy"))
            р["мітки_речі"]["код"]["print"] = рисунок
            return р
        речі = [блуза("горох", [{"motif": "polka_dot"}]), блуза("гладка", "none")]
        self.assertEqual(self.знайти(речі, kind=["blouse"], print=["any"]), (["горох"], {"гладка": (("print",), ())}))
        self.assertEqual(self.знайти(речі, kind=["blouse"], print=["none"])[0], ["гладка"])

    def test_поля_спільні_з_розмовою(self):
        запис = П.ПАРАМЕТРИ["record"]["properties"]
        self.assertEqual({п for п, с in запис.items() if "$ref" in с}, set(ЧАСТИНИ_ЗАПИСУ) - {"print"})

    def test_код_поза_словником_не_шукається(self):
        with self.assertRaises(ValueError):
            self.знайти([], kind=["boots"], warmth=["тепла"])


if __name__ == "__main__":
    unittest.main()
