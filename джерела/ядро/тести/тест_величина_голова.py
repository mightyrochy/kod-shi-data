"""Вуха в мороз (K-WEA-01, K-MEN-52, K-MEN-63): шапка в образі або один рядок картки."""
from unittest import TestCase

from сценарій import МОРОЗНІ_СМУГИ
from ядро import величини, запит, картка, своє_з_дому, суд
from ядро.величини import голова
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести.записи_проб import річ_запису
from ядро.тести.тест_чоловічі_правила import _день, _його

КОД = голова.ВІДКРИТІ
_ПАЛЬТО = "place outer layer | kind coat | warms well"
_СКЛАД = (_ПАЛЬТО, "place bottom | kind trousers | warms moderately", "place shoes | kind flat ankle boots",
          "place scarf | kind long scarf", "place gloves | kind gloves")
_СТАТІ = ((ЖІНКА, річ_запису), (ЧОЛОВІК, _його))


def _каже(хто, читати, *рядки, поза=0, **сказала):
    """Дія рядка картки чи None — про вуха промовчано."""
    речі = tuple(читати(р, f"р{н}") for н, р in enumerate(рядки))
    факти, _ = величини._причини(речі, _день(хто, **{"смуга_погоди": "frost", **сказала}), поза, {}).рядки.get(КОД, (None, ()))
    return факти and картка.слова_знахідки(КОД, факти)["дія"]


class ВухаВМороз(TestCase):
    def test_шарфа_й_рукавичок_мало_обом(self):
        for хто, читати in _СТАТІ:
            for смуга in МОРОЗНІ_СМУГИ:
                with self.subTest(хто=хто, смуга=смуга):
                    self.assertEqual(_каже(хто, читати, *_СКЛАД, смуга_погоди=смуга), "теплої шапки в образі нема, візьми свою, що закриває вуха")
            for смуга in ("cold", "cool", "hot"):
                with self.subTest(хто=хто, смуга=смуга):
                    self.assertIsNone(_каже(хто, читати, *_СКЛАД, смуга_погоди=смуга))

    def test_який_убір_закриває_вуха(self):
        закриває = ("knit hat | warms well", "knit hat | warms slightly / moderately", "beret | warms moderately", "balaclava", "ear warmer")
        ні = ("cap | warms not at all", "cap | warms slightly", "brimmed hat | warms moderately", "knit hat | warms not at all")
        # хутряна панама чи кепка на хутрі: чи має вуха, запис не каже
        невідомо = ("bucket hat | warms strongly", "cap | warms well", "brimmed hat")
        for хто, читати in _СТАТІ:
            for убори, мовчить in ((закриває, True), (ні, False), (невідомо, True)):
                for убір in убори:
                    with self.subTest(хто=хто, убір=убір):
                        self.assertEqual(_каже(хто, читати, *_СКЛАД, f"place headwear | kind {убір}") is None, мовчить)
        self.assertIsNotNone(_каже(ЧОЛОВІК, _його, *_СКЛАД, "place headwear | kind flat cap | warms well"))
        self.assertIn("не зігріє", картка.слова_знахідки(КОД, {"cold_hat": True})["причина"])

    def test_каптур_друга_дорога(self):
        парка = "place outer layer | kind parka | warms strongly | collar type hood"
        self.assertIn("або накинь каптур", _каже(ЖІНКА, річ_запису, парка, *_СКЛАД[1:]))

    def test_у_церкві_знімає_він(self):
        for подія, слово in (("mourning", "під час прощання і в церкві шапку зніми"), ("church", "у церкві шапку зніми")):
            with self.subTest(подія=подія):
                self.assertTrue(_каже(ЧОЛОВІК, _його, *_СКЛАД, подія=подія).endswith(f"; {слово}"))
                self.assertNotIn("зніми", _каже(ЖІНКА, річ_запису, *_СКЛАД, подія=подія))

    def test_коли_мовчить(self):
        """Від шапки відмовилась, ідеться про одну річ і коли частини складу не знаємо."""
        for речі in ([{"place": ["headwear"]}], [{"kind": ["knit hat"]}]):
            self.assertIsNone(_каже(ЖІНКА, річ_запису, *_СКЛАД, відмови={"речі": речі}))
        self.assertIsNotNone(_каже(ЖІНКА, річ_запису, *_СКЛАД, відмови={"речі": [{"kind": ["beret"]}]}))
        self.assertIsNone(_каже(ЖІНКА, річ_запису, _ПАЛЬТО))
        self.assertIsNone(_каже(ЖІНКА, річ_запису, *_СКЛАД, поза=1))

    def test_образу_не_вада_а_рядок_картки(self):
        """Замін, берета в складі й повтору вона не просить: стилістці в ремонті тут нема на що відповідати."""
        self.assertIn(КОД, величини.ПІДКАЗКИ)
        self.assertNotIn(КОД, величини.З_РЕМОНТОМ | запит.МУСИТЬ_ЗНАТИ)
        self.assertIn(КОД, суд._ПОРАДА_НОСІННЯ)


class ОднеРечення(TestCase):
    """Відкриті вуха й крій, крізь який дме, — дві причини й одна дія на картку: що взяти своє, бо в образі його нема."""

    def _слова(self, *знахідки):
        заяви = [{"ід": str(н), "код": код, "значення": факти, "для_неї": картка.слова_знахідки(код, факти)}
                 for н, (код, факти) in enumerate(знахідки)]
        return своє_з_дому.слова(заяви)

    def test_разом_одна_дія(self):
        for де, дія in (("neck", "теплої шапки й шарфа в образі нема, візьми свої: шапка має закривати вуха"),
                        ("sleeves", "теплої шапки й рукавичок в образі нема, візьми свої: шапка має закривати вуха, "
                                    "рукавички — зап'ястки"),
                        ("sleeves_and_neck", "теплої шапки, шарфа й рукавичок в образі нема, візьми свої: шапка має "
                                             "закривати вуха, рукавички — зап'ястки")):
            with self.subTest(де=де):
                вуха, дме = self._слова((своє_з_дому.ВУХА, {"no_hat": True}), (своє_з_дому.ДМЕ, {"open": де})).values()
                self.assertEqual(вуха["дія"], дія)
                self.assertIsInstance(дме, str, "друга знахідка каже лише причину")
                self.assertNotIn("візьми", дме)

    def test_сама_знахідка_каже_за_себе(self):
        self.assertEqual(self._слова((своє_з_дому.ВУХА, {"no_hat": True})), {})
        self.assertEqual(self._слова((своє_з_дому.ДМЕ, {"open": "neck"})), {})
        self.assertEqual(картка.слова_знахідки(своє_з_дому.ДМЕ, {"open": "neck"})["дія"], "шарфа в образі нема, візьми свій")
