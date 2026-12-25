"""Рядок кандидата за новою таблицею: запис моделі стисло, але відновно до знака, без окремих колонок тепла, рівня й
стилю."""
import unittest
from dataclasses import replace

from стислий_запис import розгорнути, стиснути
from читання_запису import прочитати

from ядро import запит, пул, рядок_запису
from ядро.поняття import НЕВІДОМО
from ядро.річ_таблиці import Волокно, Крамниця
from ядро.тести.записи_проб import речі_проб, річ_запису

_КАНДИДАТ = {"за": None}


class РядокЗапису(unittest.TestCase):
    def test_кожен_запис_проб_відновлюється_з_рядка_до_знака(self):
        речі = речі_проб()
        # Білизна й інше поза місцями добору рядком кандидата не стають.
        кандидати = {ід: р for ід, р in речі.items() if р.слот in пул.СЛОТИ}
        інші, повні, було, стало = [], [], 0, 0
        for ід, р in кандидати.items():
            рядок = запит._рядок(1, р, _КАНДИДАТ)
            if розгорнути(рядок["record"], рядок["kind"]) != рядок_запису.опис(р.запис):
                інші.append(ід)
            if рядок["record"].startswith("\n"):
                повні.append(ід)
            було += len(рядок_запису.опис(р.запис))
            стало += len(рядок["record"])
        self.assertEqual(інші, [])
        self.assertEqual(повні, [])
        self.assertGreater(len(кандидати), 300)
        self.assertLess(стало, було * 0.95)

    def test_стислий_рядок_не_повторює_місця_й_пише_коротко(self):
        запис = ("d pocket at bust, at once: two pockets | see more\nc base, main, black, black, very dark, -, warm: jet"
                 "\nplace outer layer | kind coat | hem knee\nwarms slightly")
        стисле = стиснути(запис, "outerwear")
        self.assertEqual(стисле, "d pocket@bust,2:two pockets | see more¦c base, main, black, =, very dark, -, warm: jet"
                                 "¦|kind coat|hem knee¦warms slightly")
        self.assertEqual(розгорнути(стисле, "outerwear"), запис)
        for запис, вид in (("place dress", "dress"), ("place top | kind shirt\nplace bottom | kind jeans", "set")):
            self.assertEqual(розгорнути(стиснути(запис, вид), вид), запис)

    def test_знаки_стиснення_в_самому_записі_не_ламають_відновлення(self):
        for запис in ("more: a ¦ sign", "d logo at back, main: a @ sign\nkind top", "d logo@back, main: a logo",
                      "d other: a@b at front, main: a tag", "place top|kind top", "|kind top",
                      "c base, main, black, =, dark, -, warm: black", "d x at y, main: ends ,2: here"):
            with self.subTest(запис=запис):
                self.assertEqual(розгорнути(стиснути(запис, "top"), "top"), запис)

    def test_невідоме_в_колонках_порожньою_клітинкою(self):
        річ = replace(річ_запису("place dress | kind dress"), запис=None, ціна=НЕВІДОМО)
        рядок = запит._рядок(1, річ, _КАНДИДАТ)
        колонки = ("price", "record", "scheme_colour", "palette_colour", "shop")
        self.assertEqual({к: рядок[к] for к in колонки}, dict.fromkeys(колонки, ""))
        self.assertEqual(запит._рядок(1, replace(річ, ціна=1850.0), _КАНДИДАТ)["price"], 1850)
        ключі = запит._ключі_пулу(запит._КОЛОНКИ)
        for колонка in (*колонки, "notes"):
            self.assertIn("empty", ключі[колонка], колонка)

    def test_відповідь_на_повторне_питання_теж_видно(self):
        річ = replace(річ_запису("place dress | kind dress"),
                      запис=прочитати("place dress | kind dress", 1, доповнення="warms slightly"))
        self.assertEqual(запит._рядок(7, річ, _КАНДИДАТ)["record"], "|kind dress¦warms slightly")

    def test_слова_крамниці_з_точних_даних(self):
        крамниця = Крамниця(склад=(Волокно("shell", "wool", 80), Волокно("shell", "polyester", 20),
                                   Волокно("lining", "viscose")),
                            наповнювач="none", підкладка="full", сезон=("winter",), водостійкість="not_protected",
                            підбор_до_см=4, підошва=("rubber",), ден=40)
        річ = річ_запису("place dress | kind dress", дані_крамниці=крамниця)
        self.assertEqual(запит._рядок(1, річ, _КАНДИДАТ)["shop"],
                         "80% wool, 20% polyester; lining: viscose; fully lined; rubber sole; season winter; "
                         "no insulation; not protected from water; heel up to 4 cm; 40 den")

    def test_другу_тканину_верху_названо_окремо(self):
        склад = (Волокно("shell", "cotton", 100), Волокно("shell", "polyester", 100))
        self.assertEqual(рядок_запису.слова_крамниці(Крамниця(склад=склад)),
                         ["100% cotton", "other fabric: 100% polyester"])
        self.assertEqual(рядок_запису.слова_крамниці(Крамниця()), [])

    def test_ключ_пояснює_шкали_й_звичне(self):
        ключ = запит._ключі_пулу(запит._КОЛОНКИ)["record"]
        self.assertIn("dressiness: home < everyday < neat < smart < formal < evening < ceremonial", ключ)
        self.assertIn("see-through — no", ключ)
        self.assertIn("collar type — none", ключ)
        self.assertNotIn("shoulder — ", ключ)  # у нинішній редакції пропуск уже не звичне


if __name__ == "__main__":
    unittest.main()
