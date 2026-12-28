"""Назва з рисунком і назва доповнення із запису (#6777). Тест без моделі."""
from types import SimpleNamespace
from unittest import TestCase

from ядро import додатки, запит, назва_речі, ситуація
from ядро.тести.записи_проб import річ_запису, рядок_запису


class НазваЗМалюнком(TestCase):
    def test_суцільний_малюнок_один_перший_за_порядком_запису(self):
        річ = річ_запису("place dress | kind dress\npattern what hearts; where edge\npattern what check; where all over\n"
                         "pattern what stripe; where all over\nc base, main, black, black: black")
        self.assertEqual(назва_речі.назва(річ.запис)["н"], "чорна сукня в клітинку")

    def test_рисунок_тон_у_тон_назви_не_дає(self):
        """Берет ж-07689: тиснення під крокодила звалось «анімалістичним принтом», і примірка малювала тигра."""
        берет = ("place headwear | kind beret\nmaterial leather; where outside\nsurface embossed | shine amount shiny\n"
                 "pattern animal skin; name tonal dark green embossed reptile scales; size small; contrast quiet; where all over\n"
                 "c base, main, dark green, green, dark, muted, cool: bottle green")
        self.assertEqual(назва_речі.назва(річ_запису(берет).запис)["н"], "темно-зелений глянцевий берет")
        сукня = ("place dress | kind dress\npattern floral; size small; contrast quiet; where all over\n"
                 "c base, main, white, white, very light: white")
        for рядок, назва in (("", "біла сукня"),
                             ("\nc pattern, noticeable, white, white, light: cream", "біла сукня"),
                             ("\nc pattern, noticeable, pink, pink, light: blush", "біла сукня з квітковим візерунком")):
            with self.subTest(рядок):
                self.assertEqual(назва_речі.назва(річ_запису(сукня + рядок).запис)["н"], назва)
        крапка = сукня.replace("small; contrast quiet", "barely visible; contrast sharp")
        self.assertEqual(назва_речі.назва(річ_запису(крапка).запис)["н"], "біла сукня")

    def test_двоколірна_річ_каже_другий_колір(self):
        """Чорний пуховик із великими жовтими вставками на картці був просто «чорний» (перевірка чоловіків, #7567)."""
        річ = "place {} | kind {}\nc {}, main, black, black: black\nc {}: other"
        жовтий, хакі = "yellow, yellow, medium", "khaki, olive, medium"
        for місце, вид, перший, другий, назва in (
                ("outer layer", "puffer", "base", f"top part, noticeable, {жовтий}", "чорний пуховик із жовтим"),
                ("headwear", "cap", "base", f"second base, main, {жовтий}", "чорна кепка з жовтим"),
                ("bottom", "joggers", "top part", f"bottom part, main, {хакі}", "чорні джогери з кольором хакі"),
                ("headwear", "cap", "base", "second base, main, silver, grey, light", "чорна кепка зі сріблястим"),
                ("headwear", "cap", "base", "second base, main, charcoal, black, dark", "чорна кепка"),
                ("headwear", "cap", "base", f"second base, small, {жовтий}", "чорна кепка"),
                ("headwear", "cap", "base", f"sleeves, noticeable, {жовтий}", "чорна кепка"),
                ("headwear", "cap", "base", f"trim, noticeable, {жовтий}", "чорна кепка")):
            with self.subTest(назва, другий=другий):
                self.assertEqual(назва_речі.назва(річ_запису(річ.format(місце, вид, перший, другий)).запис)["н"], назва)
        пуховик = річ_запису(річ.format("outer layer", "puffer", "base", f"top part, noticeable, {жовтий}")).запис
        self.assertEqual(назва_речі.назва(пуховик)["о"], "чорним пуховиком із жовтим")
        self.assertEqual(назва_речі.колір(пуховик), "чорний")

    def test_коли_є_рисунок_другого_кольору_назва_не_каже(self):
        річ = річ_запису("place dress | kind dress\npattern what check; where all over\nc base, main, black, black: black\n"
                         "c second base, main, white, white: white")
        self.assertEqual(назва_речі.назва(річ.запис)["н"], "чорна сукня в клітинку")

    def test_доповнення_з_каталогу_зветься_з_запису_з_відмінками(self):
        шкарпетки = рядок_запису("ш", "place hosiery | kind socks\nc base, main, black, black: black",
                                 url="https://example.org/1")
        група = додатки.Група("a1", {"name": "шкарпетки", "kind": "socks"}, frozenset({"socks"}), "offered",
                              (("o1.a1-1", шкарпетки),))
        товар, = додатки.вибрати((група,), {"a1": "o1.a1-1"})
        self.assertEqual((товар["назва"], товар["форми"]["о"]), ("чорні шкарпетки", "чорними шкарпетками"))
        склад = SimpleNamespace(речі=[{**товар, "н": "a1", "вид_доповнення": товар["слот"]}], заяви_картки=(),
                                дія_для_вибору=None, свідомі=(), невідоме=(), рука=1)
        межа = запит.межа_картки(склад, ситуація.порожня("2026-12-22"))
        факт, = [ф for ф in межа.факти.values() if "forms" in ф]
        self.assertEqual((факт["label"], факт["forms"]["о"]), ("чорні шкарпетки", "чорними шкарпетками"))
