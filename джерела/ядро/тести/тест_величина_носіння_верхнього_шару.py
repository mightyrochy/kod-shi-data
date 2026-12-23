"""Тема 11: як носять верхній шар, проходить від будови запису й слова стилістки до заяви."""

import unittest

from ядро import величини
from ядро.величини.носіння_верхнього_шару import стан_піл, є_пояс, має_пояс, поли_шару
from ядро.поняття import Ситуація
from ядро.правила_речі.основа import запис as запис_речі
from ядро.тести.величини_спільне import _одяг, _погода, _р


class НосінняВерхньогоШару(unittest.TestCase):
    def test_знімний_капюшон(self):
        """K-OUT-40: знімний капюшон дає два способи носити; пояс і відкрите двобортне зауваження не дістають."""
        жилет = _р("жилет", "місце верхній шар | вид жилет | застібка поли однобортна | знімається капюшон")
        куртка = _р("куртка", "місце верхній шар | вид куртка | застібка поли двобортна | свій пояс є пришитий")
        адреси = {жилет.ід: "1", куртка.ід: "2"}
        носіння = [{"item": н, "unbuttoned": "yes"} for н in адреси.values()]
        заяви = {код: н for _, код, н, _ in величини.заяви(адреси, Ситуація(1), [жилет, куртка], носіння=носіння)}
        self.assertEqual(заяви["detachable_hood_configuration_axis"], ("1",))
        self.assertFalse([код for код in заяви if "belt" in код])

    def test_пояс_і_поли_за_новим_записом(self):
        """Слово стилістки, далі мороз (K-OUT-01), далі будова застібки (K-OUT-09); без відповіді запису — невідомо."""
        for пояс, є in (("знімний", True), ("пришитий", True), ("нема", False), ("?", None)):
            with self.subTest(пояс=пояс):
                річ = _р("п", "місце верхній шар | вид пальто" + (f" | свій пояс є {пояс}" if пояс else ""))
                self.assertIs(має_пояс(запис_речі(річ)), є)
        for поли, смуга, слово, стан in (
                ("однобортна", "cool", None, "open"), ("однобортна", "frost", None, "closed"),
                ("однобортна", "frost", "yes", "open"), ("двобортна", "cool", None, "closed"),
                ("двобортна", "cool", "yes", "open"), ("на запах", "mild", None, "closed"),
                ("не сходиться", "frost", None, "open"), ("не розстібається", "cool", None, "closed"),
                ("", "cool", None, None), ("", "cold", None, None)):
            with self.subTest(поли=поли, смуга=смуга, слово=слово):
                річ = _р("п", "місце верхній шар | вид пальто" + (f" | застібка поли {поли}" if поли else ""))
                self.assertEqual(поли_шару(запис_речі(річ), {"unbuttoned": слово}, _погода(смуга)), стан)

    def test_пояс_за_всім_записом(self):
        """K-OUT-08, K-OUT-35: «незнімному» поясові самому не віримо — його має показати ще й талія чи запах."""
        def пояс(знімний):
            return [{"what": "belt", "detachable": знімний}]

        зав_язка, кишені = [{"means": "ties", "where": "waist"}], [{"means": "buckle", "where": "pockets"}]
        for назва, є, запис in (
                ("знімний", True, dict(extras=пояс("yes"))),
                ("«незнімний», а на талії зав'язка", True, dict(extras=пояс("no"), fastening=зав_язка)),
                ("«незнімний», а на талії пасок", True, dict(extras=пояс("no"), details=[{"what": "tab", "where": "waist"}])),
                ("«незнімний» на запаху", True, dict(extras=пояс("no"), front_closure="wrap")),
                ("«незнімний», і більше ніде", None, dict(extras=пояс("no"), fastening=кишені)),
                ("чи знімний, невідомо", None, dict(extras=пояс("невідомо"))),
                ("перелік повний, пояса нема", False, dict(extras="none")),
                ("є лише кишеня", False, dict(extras=[{"what": "pouch", "detachable": "no"}])),
                ("пояса нема, а на талії зав'язка", None, dict(extras="none", fastening=зав_язка)),
                ("про додатки запис мовчить", None, dict(extras="невідомо"))):
            with self.subTest(назва):
                річ = _одяг("п", "верхній_шар", kind="coat", **{"front_closure": "double_breasted", **запис})
                self.assertIs(є_пояс(річ), є)

    def test_стан_піл(self):
        """Слово стилістки, далі мороз (K-OUT-01), далі будова застібки (K-OUT-09); без запису — невідомо. Куртку, на фото
        розстебнуту, у мороз застібають, коли є чим (#7108)."""
        зіп, пояс = [{"means": "zip", "where": "front"}], [{"means": "ties", "where": "waist"}]
        поли = {"single_breasted": "однобортна", "double_breasted": "двобортна", "wrap": "на запах"}
        for застібка, смуга, слово, стан in (
                ("single_breasted", "cool", None, "open"), ("single_breasted", "frost", None, "closed"),
                ("single_breasted", "frost", "yes", "open"), ("double_breasted", "cool", None, "closed"),
                ("double_breasted", "cool", "yes", "open"), ("wrap", "mild", None, "closed"),
                (("open", "none"), "frost", None, "open"), (("open", зіп), "frost", None, "closed"),
                (("open", зіп), "cool", None, "open"), (("open", пояс), "frost", None, None),
                (("open", "невідомо"), "frost", None, None), (("open", "невідомо"), "frost", "yes", "open"),
                ("невідомо", "cool", None, None), ("невідомо", "cold", None, "closed")):
            with self.subTest(застібка=застібка, смуга=смуга, слово=слово):
                перед, чим = застібка if isinstance(застібка, tuple) else (застібка, "невідомо")
                як = поли.get(перед) or ("не сходиться" if чим == "none" else "однобортна" if чим is зіп else "?")
                річ = _одяг("п", "верхній_шар", kind="coat", front_closure=перед, fastening=чим,
                            рядки=f"застібка поли {як}")
                self.assertEqual(стан_піл(річ, {"unbuttoned": слово}, _погода(смуга)), стан)
