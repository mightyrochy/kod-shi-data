"""Правила корпусу на її питання (`слова_правил/розмова.py`): приходять словами названої теми — і лише тоді."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import готові_палітри, під_день, ситуація as ситуація_м, слова_правил, її_барви  # noqa: E402
from ядро.відтінки import ВІДТІНКИ  # noqa: E402
from ядро.слова_правил import картка, розмова  # noqa: E402
from ядро.тести.записи_проб import збережений
from ядро.тести import тест_готові_палітри as готові  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402
from ядро.тести.тест_одне_вікно import ПРОФІЛЬ_ГЛИБОКИЙ, Модель, _виклик, _профіль_ж3, _хід  # noqa: E402

ДЕНЬ = під_день.день(ситуація("ж3"))
ТОН = {"T8-A.1"}
# Положення задачі #6864 за темою, з якою жінка їх чує.
ПОЛОЖЕННЯ = {
    "size_fit": {"K-OUT-42", "K-OUT-43", "K-SHO-13", "K-SHO-14", "K-SIZ-01", "K-END-02", "K-EYE-02", "T6-3.6b", "T6-3.6f",
                 "T6-3.6e", "T6-8"},
    "buying": {"K-OUT-18.buying", "R-USE-05", "R-USE-06", "R-USE-09", "T6-3.6d", "T6-3.6e"},
    "wardrobe": {"R-USE-01", "R-USE-02", "R-USE-08", "T6-3.6a", "K-PAL-17", "K-PAL-17.face"},
    "her_colours": {"K-PAL-14", "K-EYE-02", "R-CHEV-08.face", "R-CHEV-02", "R-CHEV-18", "T6-8"},
    "fashion": {"K-REG-04"}}
# «Ні» з кращим варіантом і «скажи, що взяти» — на будь-яке питання про річ.
БЕЗ_ТЕМИ = {"T6-4.6", "T6-5"}


def _коди(*теми):
    return [с["id"] for с in слова_правил.для_тем(теми, ДЕНЬ)]


def _найдальші(профіль):
    портрет = її_барви.прочитати(профіль, ситуація_м.порожня("2026-12-22"))
    return портрет, готові_палітри.найдальші(портрет.риси, портрет.самозвіт)


class СловаТем(unittest.TestCase):
    def test_кожна_тема_несе_свої_положення_і_тон(self):
        self.assertEqual(set(розмова.ТЕМИ), set(ПОЛОЖЕННЯ))
        for тема, коди in ПОЛОЖЕННЯ.items():
            with self.subTest(тема):
                self.assertEqual(set(_коди(тема)), коди | ТОН)

    def test_без_теми_слів_нема_ні_тут_ні_в_інших_запитах(self):
        self.assertEqual(_коди(), [])
        свої = {с.код for с in розмова.СЛОВА}
        for вид in ("складання", "ремонт", "вибір", "опис", "відбір"):
            self.assertFalse(свої & {с["id"] for с in слова_правил.для(вид, ДЕНЬ, ())}, вид)

    def test_спільне_двох_тем_раз(self):
        коди = _коди("buying", "size_fit")
        self.assertEqual(len(коди), len(set(коди)))


    def test_устілка_без_розміру_і_в_чому_міряти(self):
        слово = next(с["rule"] for с in слова_правил.для_тем(("size_fit",), ДЕНЬ) if с["id"] == "K-SHO-13")
        self.assertIn("socks or tights", слово)
        self.assertIn("names no size for it", слово)


class ЧогоУникати(unittest.TestCase):
    """K-PAL-14: найдальше від неї — протилежний бік її осей, і лише те, що й палітра зве не її."""

    def test_м_яка_глибока(self):
        портрет, далекі = _найдальші(ПРОФІЛЬ_ГЛИБОКИЙ)
        self.assertEqual(далекі["hers"], {"depth": "deep", "clarity": "soft"})
        self.assertEqual(далекі["furthest"], {"depth": "light", "clarity": "clear"})
        self.assertEqual(далекі["not_known"], ["undertone"], "підтону фото не каже")
        чужі = {ВІДТІНКИ[к]["uk"] for к in готові_палітри._Вона(портрет.риси, портрет.самозвіт).чужі}
        self.assertTrue(далекі["colours"])
        self.assertLessEqual(set(далекі["colours"]), чужі)

    def test_підтон_з_її_слів(self):
        _, далекі = _найдальші({**ПРОФІЛЬ_ГЛИБОКИЙ, "драп": {"метал": "золото"}})
        self.assertEqual((далекі["hers"]["undertone"], далекі["furthest"]["undertone"]), ("warm", "cool"))
        self.assertNotIn("not_known", далекі)

    def test_світла_шкіра_й_темне_волосся_обидва_кінці_її(self):
        _, далекі = _найдальші(_профіль_ж3())
        self.assertEqual(далекі["furthest"], {"clarity": "soft"})

    def test_спільної_з_нею_риси_нема_в_жодного(self):
        """Світлій, мʼякій і теплій не найдальші ні темний каштан (теплий), ні фуксія без холоду: осі не складаються в суму."""
        for профіль in (ПРОФІЛЬ_ГЛИБОКИЙ, _профіль_ж3(), *(готові.профіль(п) for п in (готові.СВІТЛА, готові.ТЕМНА))):
            for метал in ("золото", "срібло"):
                _, далекі = _найдальші({**профіль, "драп": {"метал": метал}})
                self.assertTrue(далекі["colours"])
                for назва in далекі["colours"]:
                    осі = готові_палітри._на_осях(next(к for к, в in ВІДТІНКИ.items() if в["uk"] == назва))
                    for вісь, (імʼя, мінус, плюс) in готові_палітри._ОСІ.items():
                        бік = {мінус: -1, плюс: 1}.get(далекі["hers"].get(імʼя), 0)
                        self.assertLessEqual(бік * осі[вісь], 0, (назва, імʼя, далекі["hers"]))

    def test_вісь_без_вираженого_боку_названо(self):
        """Прочитано, а боку нема — це не «не знаємо»: далекого від неї на цій осі просто нема."""
        _, далекі = _найдальші(_профіль_ж3())
        self.assertEqual((далекі["no_clear_side"], далекі["not_known"]), (["depth"], ["undertone"]))

    def test_без_портрета_не_знаємо(self):
        self.assertEqual(_найдальші({})[1], {"not_known": ["depth", "clarity", "undertone"]})


ШАФА = [{"name": "Моя сорочка", "slot": "top", "hue": "синій",
         "запис": {"record": збережений("place top | kind shirt | surface ?\npattern none")}},
        {"name": "Спідниця", "slot": "bottom", "hue": None}]
ПАЛЬТО = {"record": {"kind": ["coat"]}, "words": [1, 2]}


ЧЕСНІ = {с.код for с in картка.СЛОВА}


def _чесні(задача):
    return {с.код for с in картка.СЛОВА if с.текст in задача["rules"]}


def _питання(арг, текст="Вовняне пальто мені брати?", **екран):
    """Хід із викликом `judge_item` → (задача другого запиту, результат, який бачить модель, усі запити)."""
    модель = Модель(_виклик("judge_item", арг))
    _, збій, _ = _хід({"репліки": [{"хто": "вона", "текст": текст}], "дата": "2026-12-22",
                       "профіль": ПРОФІЛЬ_ГЛИБОКИЙ}, модель, екран)
    assert збій is None, збій
    return модель.тіла[1]["task"], модель.результат, модель


class ВідповідьЗаТемою(unittest.TestCase):
    """#6864: на її питання модель дістає слова корпусу з фактами до них; не питала — запит той самий, що був."""

    def _слова(self, задача):
        свої = {с.текст: с.код for с in слова_правил.СЛОВА if с.теми or с in розмова.СЛОВА}
        return {свої[п] for п in задача["rules"] if п in свої}

    def test_сама_тема_без_речі(self):
        задача, результат, модель = _питання({"topics": ["her_colours"]})
        self.assertEqual(self._слова(задача), ПОЛОЖЕННЯ["her_colours"] | ТОН | БЕЗ_ТЕМИ)
        self.assertEqual((результат["done"], результат["topics"]), (True, ["her_colours"]))
        self.assertEqual(результат["furthest_colours"]["furthest"], {"depth": "light", "clarity": "clear"})
        self.assertNotIn("items", результат)
        self.assertEqual(self._слова(модель.тіла[0]["task"]), set(), "перший запит слів не несе")
        self.assertEqual(len(модель.запити), 2)

    def test_мода_без_речі(self):
        """K-REG-04: на «що зараз носять?» друга відповідь має чинний датований рядок корпусу (M-09) — із сезоном і джерелом."""
        рядок = next(р for р in (Path(__file__).resolve().parents[2] / "тема-13_стилі-реєстри.md").read_text("utf-8").split("\n")
                     if р.startswith("| M-09 |"))
        for частина in ("штучне хутро", "білий денім", "підгорнуті рукави", "FW26/27", "Vogue UA", "| 2027 |"):
            self.assertIn(частина, рядок)
        for питання in ("Що зараз модно?", "Що носять цієї зими?", "Скіні ще в моді?"):
            with self.subTest(питання):
                задача, результат, _ = _питання({"topics": ["fashion"]}, питання)
                self.assertEqual(self._слова(задача), {"K-REG-04"} | ТОН | БЕЗ_ТЕМИ)
                self.assertEqual(результат, {"tool": "judge_item", "done": True, "topics": ["fashion"]})
                правила = " ".join(задача["rules"])
                for слово in ("Vogue UA", "autumn-winter 2026/27", "faux fur", "white denim", "rolled-up sleeves"):
                    self.assertIn(слово, правила)
                self.assertNotIn("no fresh word on fashion", правила)
        задача, *_ = _питання({"item": ПАЛЬТО, "topics": ["buying"]})
        self.assertNotIn("Vogue UA", " ".join(задача["rules"]), "про моду вона не питала")

    def test_річ_і_тема_разом(self):
        задача, результат, _ = _питання({"item": ПАЛЬТО, "topics": ["buying"]}, гардероб=ШАФА)
        self.assertEqual(self._слова(задача), ПОЛОЖЕННЯ["buying"] | ТОН | БЕЗ_ТЕМИ)
        self.assertEqual(len(результат["items"]), 1)
        self.assertEqual([р["name"] for р in результат["her_wardrobe"]], ["Моя сорочка", "Спідниця"])

    def test_без_теми_лише_спільні_слова(self):
        задача, результат, _ = _питання({"item": ПАЛЬТО}, гардероб=ШАФА)
        self.assertEqual(self._слова(задача), БЕЗ_ТЕМИ)
        self.assertFalse(any("tool_result.topics" in п for п in задача["rules"]))
        self.assertFalse({"topics", "her_wardrobe", "furthest_colours"} & set(результат))

    def test_шафа_несе_лише_відоме(self):
        _, результат, _ = _питання({"topics": ["wardrobe"]}, гардероб=ШАФА)
        сорочка, спідниця = ({к: в for к, в in р.items() if к != "f"} for р in результат["her_wardrobe"])
        self.assertEqual(сорочка, {"name": "Моя сорочка", "place": "top", "kind": "сорочка", "print": "none", "colour": "синій"})
        self.assertEqual(спідниця, {"name": "Спідниця", "place": "bottom"})
        _, результат, _ = _питання({"topics": ["wardrobe"]}, гардероб=[{**ШАФА[0], "fit": "no", "wear": ["pilling"]}])
        річ, = результат["her_wardrobe"]
        self.assertEqual((річ["does_not_fit_her"], річ["wear_she_confirmed"]), (True, ["pilling"]))
        self.assertNotIn("her_wardrobe", _питання({"topics": ["wardrobe"]})[1], "не прочитано — не порожня шафа")

    def test_мірки_її_тіла_лише_до_одягу(self):
        """K-SIZ-01: посадку сумки, взуття й прикраси вони не кажуть — ні в суді речі, ні в профілі тієї ж відповіді."""
        for вид, є in (("coat", True), ("bag", False), ("loafers", False), ("ring", False)):
            with self.subTest(вид):
                _, результат, модель = _питання({"item": {**ПАЛЬТО, "record": {"kind": [вид]}}})
                self.assertEqual("body" in результат["person"], є)
                self.assertEqual("body" in модель.тіла[1]["her_profile"], є)
                self.assertIn("body", модель.тіла[0]["her_profile"])

    def test_розмір_не_забороняє_згадки_про_примірку(self):
        """K-SHO-15: загальне правило суду речі не сперечається зі словом про розмір пари."""
        задача, *_ = _питання({"item": ПАЛЬТО, "topics": ["size_fit"]})
        self.assertTrue(any("needs a try-on unless she asks about size or fit" in п for п in задача["rules"]))

    def test_шафа_проти_її_палітри(self):
        """K-PAL-17: ролі, яких у записах нема, і місце кольору — фактом; купівля цього факту не несе."""
        факт = _питання({"topics": ["wardrobe"]}, гардероб=ШАФА)[1]["her_palette_in_wardrobe"]
        self.assertEqual(факт["not_known"], ["palette_white"], "підтону фото не каже")
        self.assertEqual(факт["colour_not_known"], ["Спідниця"])
        self.assertEqual(_питання({"topics": ["wardrobe"]})[1]["her_palette_in_wardrobe"], {"not_known": ["her_clothes"]})
        self.assertNotIn("her_palette_in_wardrobe", _питання({"topics": ["buying"]}, гардероб=ШАФА)[1])

    def test_відповідь_про_річ_чи_тему_чесна_тими_самими_словами_що_й_картка(self):
        """#6914: причина — ознакою речі, без обіцянок. Другий запит `judge_item`; перший не міняється."""
        self.assertEqual(ЧЕСНІ, {"T6-4", "K-SIG-01", "R-PP-01"})
        for назва, арг in (("річ", {"item": ПАЛЬТО}), ("тема", {"topics": ["her_colours"]}),
                           ("річ і тема", {"item": ПАЛЬТО, "topics": ["buying"]})):
            with self.subTest(назва):
                задача, _, модель = _питання(арг)
                self.assertEqual(_чесні(задача), ЧЕСНІ)
                self.assertEqual(_чесні(модель.тіла[0]["task"]), set())
                правила = задача["rules"]
                межа = [н for н, п in enumerate(правила) if "tool_result.topics" in п]
                self.assertTrue(all(правила.index(с.текст) < н for с in картка.СЛОВА for н in межа),
                                "це не слова теми: «use only those that fit» їх не стосується")

    def test_без_речі_й_теми_чесних_слів_нема(self):
        задача, результат, _ = _питання({})
        self.assertNotIn("items", результат)
        self.assertEqual(_чесні(задача), set())

    def test_пошук_і_довідка_їх_не_несуть(self):
        for інструмент, арг in (("find_item", {"record": {"kind": ["coat"]}}), ("app_help", {})):
            with self.subTest(інструмент):
                модель = Модель(_виклик(інструмент, арг))
                _, збій, _ = _хід({"репліки": [{"хто": "вона", "текст": "Знайди пальто"}], "дата": "2026-12-22",
                                   "профіль": ПРОФІЛЬ_ГЛИБОКИЙ}, модель, {})
                assert збій is None, збій
                self.assertEqual(_чесні(модель.тіла[-1]["task"]), set())

    def test_чужої_теми_договір_не_приймає(self):
        from conversation_tools import ІНСТРУМЕНТИ

        теми = ІНСТРУМЕНТИ["judge_item"]["вхід"]["properties"]["topics"]
        self.assertEqual(теми["items"]["enum"], list(розмова.ТЕМИ))


if __name__ == "__main__":
    unittest.main()
