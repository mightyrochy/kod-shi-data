"""Слова й позначки частини «матеріали й рисунки»: де правило доречне, де мовчить і де входу нема."""
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import під_день, річ, слова_правил  # noqa: E402
from ядро.поняття import Факт  # noqa: E402
from ядро.річ_таблиці import Волокно, Крамниця  # noqa: E402
from ядро.тести.записи_проб import місце_слота, рядок_барви, річ_запису  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402
from ядро.тести.тест_палітра_рисунка import _з_портретом  # noqa: E402


def _коди(день, *речі, вид="складання"):
    return {с["id"] for с in слова_правил.для(вид, день, речі)}


def _слово(день, код, *речі):
    слово, = (с["rule"] for с in слова_правил.для("складання", день, речі) if с["id"] == код)
    return слово


def _позначки(день, річ_):
    return [п.текст for п in слова_правил.ПОЗНАЧКИ if п.код == "K-PAL-10" and п.коли(день, річ_)]


class СловаМатеріалів(unittest.TestCase):
    def setUp(self):
        self.мороз = під_день.день(ситуація("с8"))  # deep_frost, робота
        self.спека = replace(self.мороз, погода="hot")

    def test_тканина_чужої_пори(self):
        твід = річ_запису("place outer layer | material tweed; where outside")
        льон = річ_запису("place bottom | material linen; where outside")
        на_підкладці = річ_запису("place top | material linen; where outside\nmaterial woven cotton or viscose; where inside")
        суміш = річ_запису("place top | material linen; where outside\nmaterial woven cotton or viscose; where outside")
        self.assertIn("K-MAT-03", _коди(self.спека, твід))
        костюм = "place set | kind skirt suit" + "".join(
            f"\n+\nplace {місце_слота(місце)} | material tweed; where outside" for місце in ("outer layer", "bottom"))
        self.assertIn("K-MAT-03", _коди(self.спека, річ_запису(костюм)), "твідовий костюм")
        self.assertIn("K-MAT-03", _коди(self.мороз, льон))
        self.assertIn("K-MAT-03", _коди(self.мороз, на_підкладці))
        self.assertNotIn("K-MAT-03", _коди(self.мороз, твід))
        self.assertNotIn("K-MAT-03", _коди(self.спека, льон))
        self.assertNotIn("K-MAT-03", _коди(self.мороз, суміш), "суміш із льоном — не лляна річ")
        холодно = replace(self.мороз, погода="cold")
        self.assertIn("K-MAT-03", _коди(холодно, льон), "льон читається літом і в +5")
        self.assertNotIn("K-MAT-03", _коди(replace(self.мороз, погода="cool"), льон))
        груба = річ_запису("place top | material sweater knit; where outside | thickness thick | relief visible")
        self.assertIn("K-MAT-03", _коди(self.спека, груба))
        self.assertNotIn("K-MAT-03", _коди(холодно, груба))
        self.assertNotIn("K-MAT-03", _коди(self.спека, річ_запису(
            "place top | material sweater knit; where outside | thickness thin | surface openwork | relief visible")), "ажур літній")
        self.assertNotIn("K-MAT-03", _коди(replace(self.мороз, погода="невідомо"), льон))

    def test_два_вовняні_пальта_з_часткою(self):
        """K-OUT-18: більше вовни — причина для картки, а не те, що вирішує вибір до складання."""
        def пальто(ід, частка=80, вид="coat"):
            склад = (Волокно("shell", "wool", частка), Волокно("shell", "polyester", 20), Волокно("lining", "wool", 100))
            return річ_запису(f"place outer layer | kind {вид}", ід, дані_крамниці=Крамниця(склад=склад))

        self.assertIn("K-OUT-18", _коди(self.мороз, пальто("а"), вид="опис"))
        self.assertNotIn("K-OUT-18", _коди(self.мороз, пальто("а"), пальто("б", 50)))
        self.assertNotIn("K-OUT-18", _коди(self.мороз, пальто("б", 50), вид="опис"))
        self.assertNotIn("K-OUT-18", _коди(self.мороз, пальто("б", вид="blazer"), вид="опис"))
        self.assertNotIn("K-OUT-18", _коди(self.мороз, пальто("б", частка=None), вид="опис"), "частки не названо")

    def test_мало_вовни_і_вибір_між_пальтами(self):
        """K-OUT-18, другий бік порога: лише пальтова тканина з повним складом; мовчання крамниці — не «мало вовни»."""
        def пальто(*частки, тканина="wool coating"):
            склад = tuple(Волокно("shell", в, ч) for в, ч in частки)
            return річ_запису(f"place outer layer | kind coat | material {тканина}; where outside", дані_крамниці=Крамниця(склад=склад))

        for річ_, є in ((пальто(("wool", 30), ("polyester", 70)), True), (пальто(("polyester", 100)), True),
                        (пальто(("wool", 70), ("polyester", 30)), False), (пальто(("wool", 30)), False),
                        (пальто(("wool", None), ("polyester", None)), False), (пальто(), False),
                        (пальто(("cotton", 100), тканина="denim"), False)):
            with self.subTest(склад=річ_.запис.крамниця.склад):
                self.assertEqual("K-OUT-18.low" in _коди(self.мороз, річ_, вид="опис"), є)
        self.assertIn("wool of 60-70%", " ".join(с["rule"] for с in слова_правил.для(слова_правил.РОЗМОВА, self.мороз, ())))

    def test_льон_складу_й_двох_слів(self):
        """K-MAT-03: лляну річ називає й крамниця, і два сусідні слова запису."""
        def верх(тканина, *частки):
            склад = tuple(Волокно("shell", в, ч) for в, ч in частки)
            return річ_запису(f"place top | material {тканина}; where outside", дані_крамниці=Крамниця(склад=склад))

        for річ_, є in ((верх("linen / woven cotton or viscose"), True), (верх("woven cotton or viscose", ("linen", 55), ("cotton", 45)), True),
                        (верх("woven cotton or viscose", ("linen", 20), ("cotton", 80)), False), (верх("woven cotton or viscose"), False)):
            with self.subTest(річ_.запис.рядки, склад=річ_.запис.крамниця.склад):
                self.assertEqual("K-MAT-03" in _коди(self.мороз, річ_), є)

    def test_усі_вовняні_волокна_разом(self):
        """K-OUT-18: кашемір, альпака й мохер — теж вовна; частки вовняних волокон складаються."""
        def пальто(*волокна):
            склад = tuple(Волокно("shell", в, ч) for в, ч in волокна)
            return річ_запису("place outer layer | kind coat", дані_крамниці=Крамниця(склад=склад))

        for волокна, є in (((("cashmere", 100),), True), ((("alpaca", 75), ("wool", 25)), True),
                           ((("wool", 50), ("cashmere", 50)), True), ((("mohair", 40), ("alpaca", 30)), True),
                           ((("cashmere", 30), ("polyamide", 70)), False), ((("angora", 100),), False),
                           # дві тканини в одному записі: вовни 80 зі 200 названих — пальто не переважно вовняне
                           ((("wool", 40), ("polyester", 60), ("wool", 40), ("cotton", 60)), False),
                           ((("alpaca", 70), ("wool", 30), ("wool", 50), ("polyamide", 50)), True)):
            with self.subTest(волокна):
                self.assertEqual("K-OUT-18" in _коди(self.мороз, пальто(*волокна), вид="опис"), є)

    def test_чиста_обробка_на_робочий_чи_ошатний_день(self):
        self.assertIn("T3-17", _коди(self.мороз))
        буденний = replace(_буденний(), нагода=(3, 4), нагоди=())
        self.assertNotIn("T3-17", _коди(буденний))
        self.assertIn("T3-17", _коди(replace(буденний, нагода=(7, 8))))
        self.assertNotIn("T3-17", _коди(replace(буденний, нагода=None)), "нагоди не названо")

    def test_свідомий_колірний_хід_не_приглушують(self):
        """т3 §17.4: «Виняток — свідомий колірний statement»."""
        матове = "a matte or deep surface and a complex shade"
        self.assertIn(матове, _слово(self.мороз, "T3-17"))
        сміливий = replace(self.мороз, ситуація=replace(self.мороз.ситуація, сказала={
            **self.мороз.ситуація.сказала, "намір": (Факт("statement", "форма"),)}))
        насичений = під_день.день(ситуація("с8"))
        план = {"дані": {"scheme": "контрастна"}, "кольори": {"гама": "насичені"},
                "вибір_схеми": {"обрала": {"saturation": "her"}}}
        object.__setattr__(насичений.ситуація, "план_палітри", план)
        for день in (сміливий, насичений):
            self.assertNotIn(матове, _слово(день, "T3-17"))
        план["вибір_схеми"]["обрала"]["saturation"] = "stylist"
        self.assertIn(матове, _слово(насичений, "T3-17"), "гаму обрала не вона")

    def test_її_слова_поза_полями_дня(self):
        """Т3-17: «хочу виглядати дорого» поля дня не має — лежить у її описі; ошатний день каже своє слово і без того."""
        буденний = replace(_буденний(), нагода=(3, 4), нагоди=())
        def зі_словами(день, про):
            опис = Факт(({"текст": "She wants to look expensive.", "про": про, "уривок": "хочу виглядати дорого"},), "вивела",
                         ("хочу виглядати дорого",))
            return replace(день, ситуація=replace(день.ситуація, сказала={**день.ситуація.сказала, "опис_дня": опис}))

        self.assertIn("T3-17.asked", _коди(зі_словами(буденний, "other")))
        self.assertNotIn("T3-17.asked", _коди(зі_словами(буденний, "weather")))
        self.assertNotIn("T3-17.asked", _коди(буденний))
        self.assertNotIn("T3-17.asked", _коди(зі_словами(self.мороз, "other")), "робочий день має T3-17")
        # пряме прохання дістає не менше порад, ніж день без нього, і ремонт теж
        прохання = _слово(зі_словами(буденний, "other"), "T3-17.asked")
        for порада in ("a matte or deep surface and a complex shade", "simple construction", "fit at the shoulder"):
            self.assertIn(порада, прохання)
        self.assertIn("T3-17.asked", _коди(зі_словами(буденний, "other"), вид="ремонт"))

    def test_хитка_відповідь_картки(self):
        """т9 §1.5: на футболці, світшоті, светрі й пальті силу голосу й рельєф прочитано найменш певно."""
        for вид, є in (("sweatshirt", True), ("coat", True), ("dress", False), ("sandals", False)):
            with self.subTest(вид):
                self.assertEqual("T9-5" in _коди(self.мороз, річ_запису(f"place top | kind {вид}"), вид="опис"), є)
        self.assertNotIn("T9-5", _коди(self.мороз, річ_запису("place top | kind sweatshirt")), "лише картці")

    def test_просить_рисунка(self):
        """т6 §3.4: перша сходинка — дрібне одним шаром; лише тій, що сама просить рисунка."""
        for запис, є in (({"pattern.what": ["floral"]}, True), ({"pattern": ["any"]}, True), ({"pattern": ["none"]}, False),
                         ({"pattern.what": ["melange"]}, False), ({"kind": ["skirt"]}, False)):
            with self.subTest(запис):
                день = replace(self.мороз, бажання=({"source": "wishes", "her_wish": запис},))
                self.assertEqual("T6-3.4a.first" in _коди(день), є)

    def test_відмова_від_рисунка(self):
        без_квітки = replace(self.мороз, відмови={"речі": [{"pattern.what": ["floral"]}]})
        self.assertIn("T6-3.4a", _коди(без_квітки))
        self.assertNotIn("T6-3.4a", _коди(self.мороз))
        квіткові_черевики = replace(self.мороз, відмови={"речі": [{"pattern.what": ["floral"], "kind": ["flat ankle boots"]}]})
        self.assertNotIn("T6-3.4a", _коди(квіткові_черевики), "відмова від однієї речі — не від рисунка")


def _буденний():
    return під_день.день(ситуація("ж3"))


class ПозначкаРисунка(unittest.TestCase):
    def _день(self, шкіра="very_light", волосся="very_light"):
        return replace(під_день.день(ситуація("с8")), ситуація=_з_портретом(шкіра, волосся), раз_на_день={})

    def _верх(self, барва, контраст="sharp", слот="верх"):
        return річ.читати(рядок_барви("а", слот, барва, f"pattern what floral; contrast {контраст}; where all over"))

    def test_чужий_колір_і_різкий_рисунок(self):
        м_яка = self._день()
        self.assertIn("print contrast above hers", _позначки(м_яка, self._верх("vivid_red")))
        self.assertNotIn("print contrast above hers", _позначки(м_яка, self._верх("vivid_red", "quiet")))
        кольори = [_позначки(м_яка, self._верх(б, "quiet")) for б in ("vivid_red", "light_pink")]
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
