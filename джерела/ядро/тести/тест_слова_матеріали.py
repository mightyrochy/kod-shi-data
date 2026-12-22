"""Слова й позначки частини «матеріали й рисунки»: де правило доречне, де мовчить і де входу нема."""
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import під_день, річ, слова_правил  # noqa: E402
from ядро.поняття import Факт  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402
from ядро.тести.тест_палітра_рисунка import _з_портретом  # noqa: E402


def _річ(слот, ід="а", **код):
    return річ.читати({"id": ід, "слот": слот, "мітки_речі": {"місце": слот, "код": код}})


def _коди(день, *речі):
    return {с["id"] for с in слова_правил.для("складання", день, речі)}


def _позначки(день, річ_):
    return [п.текст for п in слова_правил.ПОЗНАЧКИ if п.код == "K-PAL-10" and п.коли(день, річ_)]


class СловаМатеріалів(unittest.TestCase):
    def setUp(self):
        self.мороз = під_день.день(ситуація("с8"))  # deep_frost, робота
        self.спека = replace(self.мороз, погода="hot")
        записи = json.loads(Path(__file__).with_name("фікстури").joinpath("правила_на_записах_v1.json").read_text("utf-8"))
        self.записи = {н: річ.читати(з) for н, з in записи["речі"].items()}

    def test_тканина_чужої_пори(self):
        твід = _річ("верхній_шар", fabric_type="tweed")
        льон = _річ("низ", fabric_type="linen")
        сам_льон = _річ("верх", fiber=[{"fiber": "linen", "share": 100, "part": "shell"}])
        суміш = _річ("верх", fiber=[{"fiber": "linen", "share": 55, "part": "shell"},
                                    {"fiber": "cotton", "share": 45, "part": "shell"}])
        self.assertIn("K-MAT-03", _коди(self.спека, твід))
        self.assertIn("K-MAT-03", _коди(self.мороз, льон))
        self.assertIn("K-MAT-03", _коди(self.мороз, сам_льон))
        self.assertNotIn("K-MAT-03", _коди(self.мороз, твід))
        self.assertNotIn("K-MAT-03", _коди(self.спека, льон))
        self.assertNotIn("K-MAT-03", _коди(self.мороз, суміш), "суміш із льоном — не лляна річ")
        холодно = replace(self.мороз, погода="cold")
        self.assertIn("K-MAT-03", _коди(холодно, льон), "льон читається літом і в +5")
        self.assertNotIn("K-MAT-03", _коди(replace(self.мороз, погода="cool"), льон))
        груба = self.записи["груба_вʼязка"]
        self.assertIn("K-MAT-03", _коди(self.спека, груба), "коду chunky_knit каталог не має — є товщина й петлі")
        self.assertNotIn("K-MAT-03", _коди(холодно, груба))
        self.assertNotIn("K-MAT-03", _коди(self.спека, _річ("верх", construction="knit", thickness="thin",
                                                            knit_gauge="coarse")), "ажур літній")
        self.assertNotIn("K-MAT-03", _коди(replace(self.мороз, погода="невідомо"), льон))

    def test_два_вовняні_пальта_з_часткою(self):
        def пальто(ід, частка=80, вид="coat"):
            волокно = {"fiber": "wool", "part": "shell", **({"share": частка} if частка else {})}
            return _річ("верхній_шар", ід, kind=вид, fiber=[волокно, {"fiber": "polyester", "share": 20,
                                                                      "part": "shell"}])

        self.assertIn("K-OUT-18", _коди(self.мороз, пальто("а"), пальто("б", 50)))
        self.assertNotIn("K-OUT-18", _коди(self.мороз, пальто("а")), "порівнювати нема з чим")
        self.assertNotIn("K-OUT-18", _коди(self.мороз, пальто("а"), пальто("б", вид="jacket")))
        self.assertNotIn("K-OUT-18", _коди(self.мороз, пальто("а"), пальто("б", частка=None)), "частки не названо")
        self.assertNotIn("K-OUT-18", _коди(self.спека, пальто("а"), пальто("б")), "у спеку пальта не обирають")

    def test_чиста_обробка_на_робочий_чи_ошатний_день(self):
        self.assertIn("T3-17", _коди(self.мороз))
        буденний = replace(_буденний(), нагода=(3, 4), нагоди=())
        self.assertNotIn("T3-17", _коди(буденний))
        self.assertIn("T3-17", _коди(replace(буденний, нагода=(7, 8))))
        self.assertNotIn("T3-17", _коди(replace(буденний, нагода=None)), "нагоди не названо")

    def test_свідомий_колірний_хід_не_приглушують(self):
        """т3 §17.4: «Виняток — свідомий колірний statement»."""
        self.assertIn("T3-17.4", _коди(self.мороз))
        сміливий = replace(self.мороз, ситуація=replace(self.мороз.ситуація, сказала={
            **self.мороз.ситуація.сказала, "намір": (Факт("statement", "форма"),)}))
        насичений = під_день.день(ситуація("с8"))
        план = {"дані": {"scheme": "контрастна"}, "кольори": {"гама": "насичені"},
                "вибір_схеми": {"обрала": {"saturation": "her"}}}
        object.__setattr__(насичений.ситуація, "план_палітри", план)
        for день in (сміливий, насичений):
            коди = _коди(день)
            self.assertIn("T3-17", коди)
            self.assertNotIn("T3-17.4", коди)
        план["вибір_схеми"]["обрала"]["saturation"] = "stylist"
        self.assertIn("T3-17.4", _коди(насичений), "гаму обрала не вона")

    def test_фактура_в_тихій_схемі(self):
        гладке = _річ("верх", surface="smooth", surface_prominence="none")
        рельєфне = _річ("низ", surface="ribbed", surface_prominence="distinct")

        def день(схема):
            буденний = _буденний()
            object.__setattr__(буденний.ситуація, "план_палітри", {"дані": {"scheme": схема}})
            return буденний
        слово, = (с for с in слова_правил.СЛОВА if с.код == "K-COMP-06")
        self.assertTrue(слово.коли(день("тональна"), (гладке, рельєфне)))
        self.assertFalse(слово.коли(день("нейтрали+акцент"), (гладке, рельєфне)))
        self.assertFalse(слово.коли(день("тональна"), (гладке,)), "контрасту фактур нема з чого взяти")
        self.assertFalse(слово.коли(день(None), (гладке, рельєфне)), "схеми дня нема")
        self.assertTrue(слово.коли(self.мороз, (гладке, рельєфне)), "робочий день стриманий за будь-якої схеми")

    def test_масштаб_рисунка_аксесуара_й_фактури(self):
        """K-SIL-06, K-SYS-08 п.16: груба фактура чи великий рисунок — без прикрас у пулі теж."""
        тонкий = _річ("верх", surface="ribbed", surface_prominence="subtle")
        грубий = _річ("верх", surface="ribbed", surface_prominence="dominant")
        квітка = _річ("сукня", print=[{"motif": "floral", "scale": "large"}])
        дрібний = _річ("сукня", print=[{"motif": "floral", "scale": "small"}])
        self.assertIn("K-SIL-06", _коди(self.мороз, грубий))
        self.assertIn("K-SIL-06", _коди(self.мороз, квітка))
        self.assertNotIn("K-SIL-06", _коди(self.мороз, тонкий, дрібний))
        self.assertNotIn("K-SIL-06", _коди(self.мороз, _річ("верх", surface="ribbed")), "рельєфу не названо")

    def test_відмова_від_рисунка(self):
        без_квітки = replace(self.мороз, відмови={"речі": [{"print": ("floral",)}]})
        self.assertIn("T6-3.4a", _коди(без_квітки))
        self.assertNotIn("T6-3.4a", _коди(self.мороз))
        квіткові_черевики = replace(self.мороз, відмови={"речі": [{"print": ("floral",), "kind": ("boots",)}]})
        self.assertNotIn("T6-3.4a", _коди(квіткові_черевики), "відмова від однієї речі — не від рисунка")


def _буденний():
    return під_день.день(ситуація("ж3"))


class ПозначкаРисунка(unittest.TestCase):
    def _день(self, шкіра="very_light", волосся="very_light"):
        return replace(під_день.день(ситуація("с8")), ситуація=_з_портретом(шкіра, волосся), раз_на_день={})

    def _верх(self, барва, контраст="high", слот="верх"):
        return _річ(слот, colour=[{"shade": барва, "share": 1.0}],
                    print=[{"motif": "floral", "contrast": контраст, "placement": "all_over"}])

    def test_чужий_колір_і_різкий_рисунок(self):
        м_яка = self._день()
        self.assertIn("print contrast above hers", _позначки(м_яка, self._верх("vivid_red")))
        self.assertNotIn("print contrast above hers", _позначки(м_яка, self._верх("vivid_red", "tonal")))
        кольори = [_позначки(м_яка, self._верх(б, "tonal")) for б in ("vivid_red", "light_pink")]
        self.assertIn(["off-palette print"], кольори)
        self.assertIn([], кольори, "колір з її палітри позначки не має")

    def test_тихий_рисунок_за_високого_її_контрасту(self):
        """K-PAL-10: «internal contrast ≈ the person's contrast» — друга крайність; запис каталогу, а не вигадані поля."""
        записи = json.loads(Path(__file__).with_name("фікстури").joinpath("правила_на_записах_v1.json").read_text("utf-8"))
        тихий, різкий = (річ.читати(записи["речі"][н]) for н in ("горох_тихий", "зебра_різка"))
        позначка = "print softer than her contrast"
        контрастна = self._день("very_light", "deep")
        self.assertIn(позначка, _позначки(контрастна, тихий))
        self.assertNotIn(позначка, _позначки(контрастна, різкий))
        self.assertNotIn(позначка, _позначки(self._день(), тихий))

    def test_мовчить(self):
        м_яка = self._день()
        self.assertEqual(_позначки(м_яка, self._верх("vivid_red", слот="взуття")), [])
        без_портрета = replace(під_день.день(ситуація("с8")), раз_на_день={})
        self.assertEqual(_позначки(без_портрета, self._верх("vivid_red")), [])


if __name__ == "__main__":
    unittest.main()
