"""Вигляд речі для моделі примірки: лише видне, англійською, край і колір окремо, комплект — за речами."""
import json
import re
import unittest

from ядро.вигляд_для_примірки import вигляд
from ядро.поняття import Річ
from ядро.тести.записи_проб import речі_проб, річ_запису


class ВиглядДляПримірки(unittest.TestCase):
    def test_кожна_річ_проб_має_вигляд_без_українських_слів(self):
        for ід, річ in речі_проб().items():
            вид = вигляд(річ)
            with self.subTest(ід):
                self.assertTrue(вид and вид["kind"])
                self.assertIsNone(re.search("[а-яіїєґ]", json.dumps(вид, ensure_ascii=False), re.IGNORECASE))

    def test_край_і_колір_стоять_окремо_від_вигляду(self):
        вид = вигляд(речі_проб()["ж-06288@cultboutique.com.ua"])
        self.assertEqual(вид["ends_at"], "floor / ankle")
        self.assertIn("mid-blue faded denim", вид["colors"])
        self.assertNotIn("mid-blue faded denim", вид["looks"])
        self.assertIn("hips fit straight", вид["looks"])

    def test_того_чого_не_намалюєш_і_дрібного_зблизька_нема(self):
        вид = вигляд(річ_запису("d pocket at side, up close: hidden pocket\nd bow at front, main: big bow\n"
                               "c base, main, red, red, dark, clear, warm: deep red\nc sole, small, black, black, dark: black sole\n"
                               "place shoes | kind pumps | dressiness smart | warms slightly | surface smooth\n"
                               "shoe heel stiletto; heel height 5–8; toe shape pointed; straps none"))
        self.assertEqual(вид["looks"], "heel stiletto, heel height, cm 5–8, toe pointed. details: big bow")
        self.assertEqual(вид["colors"], "deep red (base, main, dark)")
        self.assertNotIn("ends_at", вид)

    def test_тиснення_тон_у_тон_не_зветься_принтом(self):
        вид = вигляд(річ_запису("place headwear | kind beret\nsurface embossed\npattern animal skin; name tonal reptile scales; "
                               "size small; contrast quiet; where all over\nc base, main, dark green, green, dark: green"))
        self.assertIn("tone-on-tone texture, not a print: tonal reptile scales (all over)", вид["looks"])
        self.assertNotIn("pattern:", вид["looks"])

    def test_комплект_каже_про_кожну_річ(self):
        вид = вигляд(речі_проб()["ж-02732@sunwin-store.com"])
        self.assertEqual(вид["ends_at"], "hoodie: hip bones | trousers: ankle / foot")

    def test_річ_без_запису_вигляду_не_має(self):
        self.assertIsNone(вигляд(Річ(ід="р", слот="верх")))


if __name__ == "__main__":
    unittest.main()
