"""Білизна, шкарпетки й колготки, які стилістка лише назвала, не лишають без висновку весь образ (#5652)."""
import unittest

from ядро import величини, річ
from ядро.тести.величини_спільне import _день, _одяг, _погода


def _назване(вид, **ознаки):
    return річ.названа({"ід": "a1", "назва": вид, "слот": "інше", "коди_виду": (вид,), "ознаки": ознаки})


class НазванеНатільне(unittest.TestCase):
    РЕЧІ = (_одяг("сукня", "сукня", kind="dress", рядки="dressiness everyday\nmetal none"),
            _одяг("сережки", "сережки", kind="studs", рядки="dressiness everyday\nmetal silver"),
            _одяг("сумка", "сумка", kind="bag",
                   рядки="dressiness everyday\nmetal gold\nd buckle at closure, at once: пряжка"))

    @staticmethod
    def _суд(*речі):
        рахунок = величини.виміри(речі, _день())
        return величини.стани(рахунок), величини._причини(речі, _день(), рахунок=рахунок).рядки

    def test_висновок_про_решту_той_самий(self):
        стани, причини = self._суд(*self.РЕЧІ)
        self.assertEqual(стани["K-KOH-02"], {"стан": "суджено"})
        self.assertIn("outfit_metal_tone_unrepeated", причини)
        for вид in ("socks", "underwear", "tights"):
            with self.subTest(вид=вид):
                з_ним, його_причини = self._суд(*self.РЕЧІ, _назване(вид))
                self.assertEqual(з_ним["K-KOH-02"], {"стан": "суджено"})
                self.assertEqual(з_ним["K-MAT-04"], стани["K-MAT-04"])
                self.assertEqual(його_причини["outfit_metal_tone_unrepeated"], причини["outfit_metal_tone_unrepeated"])

    def test_решта_названого_лишається_невідомою(self):
        """Годинник має і метал, і ошатність, а шапка з крамниці без запису — річ, про яку справді не знаємо."""
        for річ_ in (_назване("watch"), _одяг("шапка", "головний_убір", kind="beanie")):
            with self.subTest(річ=річ_.ід):
                стани, причини = self._суд(*self.РЕЧІ, річ_)
                self.assertEqual(стани["K-KOH-02"], {"стан": "немає_входу", "поле": "ошатність"})
                self.assertNotIn("outfit_metal_tone_unrepeated", причини)

    def test_тепло_бачить_назване(self):
        """Теплі колготки величина тепла рахує, як і рахувала."""
        день = _погода("cold")
        без, з_ними = (величини.виміри(речі, день)[величини.ВЕЛИЧИНИ["тепло"]]
                       for речі in (self.РЕЧІ, (*self.РЕЧІ, _назване("tights", warmth="warm"))))
        self.assertNotEqual(без, з_ними)


if __name__ == "__main__":
    unittest.main()
