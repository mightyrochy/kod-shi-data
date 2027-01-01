"""#7888. У зрізі лишається місце близьким барвам, а картка бачить лише вдягнуті речі."""
import unittest

from ядро import готові_палітри as гп, кольори_схеми as кс
from ядро.тести import тест_взята_палітра as добір, тест_названі_ролі as ролі
from ядро.тести.тест_сказане_дійшло import _показане, _речення


class НазванаБарва(unittest.TestCase):
    def test_межа(self):
        for її, так, ні in (("light_yellow_green", "brilliant_yellow_green", "grayish_yellow_green"),
                            ("vivid_yellow", "light_yellow", "pale_greenish_yellow"),
                            ("strong_pink", "light_pink", "dark_pink"), ("deep_blue", "dark_blue", "strong_blue")):
            with self.subTest(її=її):
                self.assertTrue(гп.як_названа(її, так))
                self.assertFalse(гп.як_названа(її, ні))

    def test_без_точного_кольору(self):
        каталог = [р for код, н in (("black", 90), ("light_pink", 3), ("dark_blue", 3))
                   for р in добір.ВзятаПалітраВДоборі.клони(добір.ВЕРХ, код, н)]
        for стать, хто in (("woman", "her"), ("man", "conversation")):
            п = ролі.КольориДня.людина(стать, "deep_blue", "strong_pink", хто)
            _, рядки, _ = добір.ВзятаПалітраВДоборі.зріз(self, п, каталог)
            self.assertEqual({к for к, _ in рядки}, {"dark_blue", "light_pink", "black"})

    def test_близькі_до_названого_лишаються_кольором_схеми(self):
        """Гаму яскравого підшукав код: світліше й спокійніше рожеве — теж її рожеве. Гаму назвала вона — діє її гама."""
        for стать in ("woman", "man"):
            for автор, гама_її, клас in (("conversation", False, кс.АКЦЕНТ), ("her", False, кс.АКЦЕНТ),
                                         ("conversation", True, кс.РЕШТА), ("stylist", False, кс.РЕШТА)):
                with self.subTest(стать=стать, автор=автор, гама_її=гама_її):
                    п = ролі.КольориДня.людина(стать, "black", "strong_pink", автор, "нейтрали+акцент")
                    п["палітра"]["сім_я_акценту"] = "red"
                    п["палітра"]["вибір_кольору"]["обрала"] = {"base": "stylist",
                                                                "saturation": "her" if гама_її else "stylist"}
                    кольори = добір.день(п).план_палітри["кольори"]
                    self.assertEqual(кс.клас_коду(кольори, "strong_pink"), кс.АКЦЕНТ)
                    self.assertEqual(кс.клас_коду(кольори, "light_pink"), клас)
                    self.assertEqual(кс.клас_коду(кольори, "dark_pink"), кс.РЕШТА)

    def test_картка(self):
        for автор, код, бракує in (("conversation", "dark_pink", True), ("her", "light_pink", False),
                                   ("her", "strong_pink", False), ("stylist", "dark_pink", False)):
            п = ролі.КольориДня.людина("woman", "dark_green", "strong_pink", автор)
            каталог = [добір.точної_барви("верх", добір.ВЕРХ, код), добір.точної_барви("низ", добір.НИЗ, "black")]
            межа = _показане(добір.день(п), каталог, п)[-1]
            self.assertEqual(_речення(межа), "Кольору «полуничний рожевий» у цьому образі немає." if бракує else "")
            if бракує:
                self.assertTrue(any(ф.get("missing_accent") == "полуничний рожевий" for ф in межа.факти.values()))

    def test_помітна_смужка_на_білому(self):
        п = ролі.КольориДня.людина("woman", "dark_green", "strong_pink")
        верх = добір.рядок_запису("верх", f"place {добір.місце_слота(добір.ВЕРХ[0])} | kind sweater | hem стегно | sleeve wrist | warms well\n"
                                 + добір.барва("white") + добір.барва("strong_pink", "pattern", "noticeable"))
        каталог = [верх, добір.точної_барви("низ", добір.НИЗ, "black")]
        межа = _показане(добір.день(п), каталог, п)[-1]
        self.assertEqual(_речення(межа), "")

    def test_черга_і_рідший_ряд(self):
        from ядро import пул

        названі = {"синє": {"base": 0}, "два": {"base": 0, "accent": 0}, "ближче": {"base": 2},
                   "далі": {"base": 7}, "чорне": {"нейтралі": 0}}
        дані = {н: {"ряди": р} for н, р in названі.items()}
        черга = {н: (0, True, 0) for н in дані}
        вихід = пул._порядок_палітри(дані, черга, дані, lambda н: н != "далі")
        self.assertEqual(вихід, ["синє", "два", "чорне", "ближче", "далі"])

    def test_одна_названа_роль_не_прибирає_решти_палітри(self):
        for роль in ("base", "accent"):
            п = ролі.КольориДня.людина("woman", "black", "strong_reddish_brown", схема="нейтрали+акцент")
            в = п["палітра"]
            в.update(сім_я_акценту="orange", світле="light_brown")
            в["автори"]["світле"] = "stylist"
            if роль == "base":
                в["автори"]["акцент"] = "stylist"
            else:
                в["вибір_кольору"]["обрала"]["base"] = "stylist"
            каталог = [р for код in ("black", "strong_reddish_brown", "light_brown", "white")
                       for р in добір.ВзятаПалітраВДоборі.клони(добір.ВЕРХ, код, 50)]
            _, рядки, _ = добір.ВзятаПалітраВДоборі.зріз(self, п, каталог)
            for колір in ("base", "accent", "light", ""):
                self.assertGreaterEqual(sum(р.get("palette_colour", "") == колір for _, р in рядки), 3, (роль, колір))

    def test_коричневий_за_словами_несе_акцент_у_доборі_й_на_картці(self):
        п = ролі.КольориДня.людина("man", "dark_blue", "grayish_reddish_brown", схема="нейтрали+акцент")
        п["палітра"]["сім_я_акценту"] = "orange"
        верх = добір.рядок_запису("верх", f"place {добір.місце_слота(добір.ВЕРХ[0])} | kind sweater | hem стегно | sleeve wrist | warms well\n"
                                 "c base, main, brown, brown, ?, ?, ?: x")
        каталог = добір.ВзятаПалітраВДоборі.клони(добір.ВЕРХ, "black", 100)
        каталог += [dict(верх, id=f"какао/{і}") for і in range(6)]
        for автор in ("stylist", "conversation"):
            with self.subTest(основа=автор):
                п["палітра"]["вибір_кольору"]["обрала"]["base"] = автор
                _, рядки, _ = добір.ВзятаПалітраВДоборі.зріз(self, п, каталог)
                self.assertEqual(sum(р.get("palette_colour") == "accent" for _, р in рядки), 6)
                межа = _показане(добір.день(п), [верх, добір.точної_барви("низ", добір.НИЗ, "black")], п)[-1]
                self.assertEqual(_речення(межа), "")
