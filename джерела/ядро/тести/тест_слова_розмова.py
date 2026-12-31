"""Правила корпусу на її питання (`слова_правил/розмова.py`): стоять у кожному запиті розмови (#7295), факти — за питанням."""
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import готові_палітри, запит, під_день, ситуація as ситуація_м, слова_правил, її_барви  # noqa: E402
from ядро.відтінки import ВІДТІНКИ  # noqa: E402
from ядро.поняття import Факт  # noqa: E402
from ядро.слова_правил import картка, розмова  # noqa: E402
from ядро.стать import ЖІНКА, ЧОЛОВІК  # noqa: E402
from ядро.тести.записи_проб import збережений
from ядро.тести import тест_готові_палітри as готові  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402
from ядро.тести.тест_одне_вікно import ПРОФІЛЬ_ГЛИБОКИЙ, Модель, _виклик, _профіль_ж3, _хід  # noqa: E402

ДЕНЬ = під_день.день(ситуація("ж3"))
# Положення задачі #6864 й #7295, які жінка чує у відповіді на своє питання.
ПОЛОЖЕННЯ = {
    "K-OUT-42", "K-SHO-13", "K-SHO-14", "K-SIZ-01", "K-END-02", "T6-3.6b", "T6-3.6f", "T6-3.6e", "T6-8", "R-USE-05", "R-USE-06",
    "R-USE-09", "T6-3.6d", "R-USE-01", "R-USE-02", "R-USE-08", "T6-3.6a", "K-PAL-17", "K-PAL-17.face", "K-PAL-01",
    "K-PAL-14", "R-CHEV-08.face", "R-CHEV-02", "R-CHEV-18", "K-REG-04", "T8-A.1", "T6-4.6", "T6-5", "R-ONB-06"}
# Їх пишуть частини про верхній шар, матеріали й прикраси, а чує жінка теж у розмові.
СУСІДНІ = {"K-OUT-43", "K-OUT-18.buying", "K-EYE-02"}

# Читають `her_wardrobe`, `her_palette_in_wardrobe`, `suiting_palettes` і `furthest_colours` — факти `tool_result`.
З_ФАКТІВ = {"T6-3.6a", "K-PAL-17", "K-PAL-17.face", "K-PAL-01", "K-PAL-14"}


def _найдальші(профіль):
    портрет = її_барви.прочитати(профіль, ситуація_м.порожня("2026-12-22"))
    return портрет, готові_палітри.найдальші(портрет.риси, портрет.самозвіт)


class СловаРозмови(unittest.TestCase):
    def test_усі_положення_є_і_лише_в_розмові(self):
        """Було: слово йшло лише за темою, яку модель мала назвати, а вона не назвала жодної (0 з 26 запитів прогонів)."""
        розмовні, з_фактів = ([с["id"] for с in слова_правил.для(вид, ДЕНЬ, ())]
                              for вид in (слова_правил.РОЗМОВА, слова_правил.РОЗМОВА_З_ФАКТАМИ))
        self.assertEqual(set(з_фактів), З_ФАКТІВ)
        розмовні += з_фактів
        self.assertEqual({с.код for с in розмова.СЛОВА if с.кому in (None, ЖІНКА)}, ПОЛОЖЕННЯ)
        self.assertEqual(set(розмовні), ПОЛОЖЕННЯ | СУСІДНІ | {с.код for с in картка.СЛОВА})
        self.assertEqual(len(розмовні), len(set(розмовні)))
        for вид in ("складання", "ремонт", "вибір", "опис", "відбір"):
            self.assertFalse(ПОЛОЖЕННЯ & {с["id"] for с in слова_правил.для(вид, ДЕНЬ, ())}, вид)

    def test_устілка_без_розміру_і_в_чому_міряти(self):
        слово = next(с.текст for с in розмова.СЛОВА if с.код == "K-SHO-13")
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


УСІ = ПОЛОЖЕННЯ | СУСІДНІ | {с.код for с in картка.СЛОВА}


def _слова(задача):
    """Коди слів корпусу, що стоять у запиті."""
    код = {с.текст: с.код for с in слова_правил.СЛОВА}
    return {код[п] for п in задача.get("stylist_words", ())}


def _питання(арг, текст="Вовняне пальто мені брати?", **екран):
    """Хід із викликом `judge_item` → (задача другого запиту, результат, який бачить модель, усі запити)."""
    модель = Модель(_виклик("judge_item", арг))
    _, збій, _ = _хід({"репліки": [{"хто": "вона", "текст": текст}], "дата": "2026-12-22",
                       "профіль": ПРОФІЛЬ_ГЛИБОКИЙ}, модель, екран)
    assert збій is None, збій
    return модель.тіла[1]["task"], модель.результат, модель


class Відповідь(unittest.TestCase):
    """#6864, #7295: на її питання модель має слова корпусу в кожній відповіді, а факти до них — коли питання їх просить."""

    def test_слова_в_першій_відповіді_й_після_кожного_інструмента(self):
        """Перше слово й відповідь після пошуку — теж відповіді на її питання; запис дня й довідка про застосунок — ні.
        Слова про шафу й барви з `tool_result` стоять лише там, де він є."""
        голос = запит.запит_голосу(ситуація_м.порожня("2026-12-22"), [{"хто": "вона", "текст": "Вовняне пальто мені брати?"}])
        self.assertEqual(_слова(json.loads(голос.модель["messages"][0]["content"])["task"]), УСІ - З_ФАКТІВ)
        for інструмент, арг, є in (("judge_item", {"item": ПАЛЬТО}, УСІ), ("judge_item", {"topics": ["her_colours"]}, УСІ),
                                   ("find_item", {"record": {"kind": ["coat"]}}, УСІ), ("app_help", {}, set())):
            with self.subTest(інструмент, арг=арг):
                модель = Модель(_виклик(інструмент, арг))
                _, збій, _ = _хід({"репліки": [{"хто": "вона", "текст": "Вовняне пальто мені брати?"}], "дата": "2026-12-22",
                                   "профіль": ПРОФІЛЬ_ГЛИБОКИЙ}, модель, {})
                assert збій is None, збій
                self.assertEqual([_слова(т["task"]) for т in модель.тіла], [set(), є])

    def test_сама_тема_без_речі(self):
        задача, результат, модель = _питання({"topics": ["her_colours"]})
        self.assertEqual((результат["done"], результат["topics"]), (True, ["her_colours"]))
        self.assertEqual(результат["furthest_colours"]["furthest"], {"depth": "light", "clarity": "clear"})
        self.assertNotIn("items", результат)
        self.assertTrue(any("tool_result has no items" in п for п in задача["rules"]))
        self.assertEqual(len(модель.запити), 2)

    def test_які_барви_личать(self):
        """Було: на «який колір мені йде?» факти називали лише найдальші від неї, і жодного свого вона не чула."""
        результат = _питання({"topics": ["her_colours"]})[1]
        екран = готові_палітри.для_неї(ПРОФІЛЬ_ГЛИБОКИЙ, ситуація_м.порожня("2026-12-22"))["готові"]
        self.assertTrue(екран)
        self.assertEqual([list(п["colours"].values()) for п in результат["suiting_palettes"]],
                         [[к["назва"] for к in п["кольори"]] for п in екран], "ті самі, що на екрані «Барви»")
        підстави = [з for п in результат["suiting_palettes"] for з in п["why"]]
        self.assertLessEqual({з["code"] for з in підстави}, set(результат["statement_codes"]), "код без означення — здогад")
        self.assertIn({"code": "palette_dark_from_face", "role": "dark", "feature": "eyes"}, підстави)

    def test_акцент_далі_від_обличчя_названо(self):
        """Акцент, якому місце не біля обличчя, приходить із цією підставою, і слово на неї зважає (зауваження до #7423)."""
        ясна = готові.профіль(готові.СВІТЛА, {"метал": "золото"}, skin_depth="very_light", hair_depth="light",
                              hair_tone="neutral", eye_family="brown", eye_depth="light", clarity="clear")
        профіль = {**ясна, "палітра": {"схема": "muted_complementary"}}
        палітри = готові_палітри.для_розмови(профіль, ситуація_м.порожня("2026-12-22"))
        self.assertIn({"code": "palette_accent_away_from_face", "role": "accent"}, [з for п in палітри for з in п["why"]])
        self.assertIn("farther from the face", next(с.текст for с in розмова.СЛОВА if с.код == "K-PAL-01"))

    def test_мода_датованим_рядком_корпусу(self):
        """K-REG-04: на «що зараз носять?» відповідь має чинний датований рядок корпусу (M-09) — із сезоном і джерелом."""
        рядок = next(р for р in (Path(__file__).resolve().parents[2] / "тема-13_стилі-реєстри.md").read_text("utf-8").split("\n")
                     if р.startswith("| M-09 |"))
        for частина in ("штучне хутро", "білий денім", "підгорнуті рукави", "FW26/27", "Vogue UA", "| 2027 |"):
            self.assertIn(частина, рядок)
        мода = next(с.текст for с in розмова.СЛОВА if с.код == "K-REG-04")
        for слово in ("Vogue UA", "autumn-winter 2026/27", "faux fur", "white denim", "rolled-up sleeves"):
            self.assertIn(слово, мода)
        # «Чи модні балетки?» — рядок про хутро не відповідь, а в розмові стояв щоразу.
        self.assertIn("another thing, name none of these", мода)

    def test_суд_речі_несе_її_шафу_без_теми(self):
        """R-USE-06: «чи брати» каже, що з її речей із нею носитиме, — шафа йде із судом речі, темою її не просять."""
        задача, результат, _ = _питання({"item": ПАЛЬТО}, гардероб=ШАФА)
        self.assertEqual(len(результат["items"]), 1)
        self.assertEqual([р["name"] for р in результат["her_wardrobe"]], ["Моя сорочка", "Спідниця"])
        self.assertFalse({"topics", "furthest_colours", "her_palette_in_wardrobe"} & set(результат))
        self.assertFalse(any("tool_result has no items" in п for п in задача["rules"]))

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
        задача, *_ = _питання({"item": ПАЛЬТО})
        self.assertTrue(any("needs a try-on unless she asks about size or fit" in п for п in задача["rules"]))

    def test_шафа_проти_її_палітри(self):
        """K-PAL-17: ролі, яких у записах нема, і місце кольору — фактом; купівля цього факту не несе."""
        факт = _питання({"topics": ["wardrobe"]}, гардероб=ШАФА)[1]["her_palette_in_wardrobe"]
        self.assertEqual(факт["not_known"], ["palette_white"], "підтону фото не каже")
        self.assertEqual(факт["colour_not_known"], ["Спідниця"])
        self.assertEqual(_питання({"topics": ["wardrobe"]})[1]["her_palette_in_wardrobe"], {"not_known": ["her_clothes"]})
        self.assertNotIn("her_palette_in_wardrobe", _питання({"item": ПАЛЬТО}, гардероб=ШАФА)[1])

    def test_чужої_теми_договір_не_приймає(self):
        from conversation_tools import ІНСТРУМЕНТИ

        теми = ІНСТРУМЕНТИ["judge_item"]["вхід"]["properties"]["topics"]
        self.assertEqual(теми["items"]["enum"], list(розмова.ТЕМИ))


class РозмоваЗЧоловіком(unittest.TestCase):
    """#7493: перший хід каже йому, чого не дивуватись, як пояснити пораду й підібрати піджак;
    з фактами шафи — з чого почати гардероб."""

    @staticmethod
    def _слова(вид, **поля):
        день = під_день.день(ситуація("ж3"), стать=ЧОЛОВІК)
        с = replace(день.ситуація, сказала={**день.ситуація.сказала, **поля})
        return {п["id"]: п["rule"] for п in слова_правил.для(вид, replace(день, ситуація=с), ())}

    def test_слова_першого_ходу(self):
        слова = self._слова(слова_правил.РОЗМОВА)
        self.assertEqual({код for код in слова if код.startswith("K-MEN")},
                         {"K-MEN-72", "K-MEN-22", "K-MEN-09", "K-MEN-16.colour", "K-MEN-01", "K-MEN-28", "K-MEN-34"})
        self.assertIn("all chromatic colours.family", слова["K-MEN-16.colour"])
        self.assertIn("no surprise or refusal", слова["K-MEN-72"])
        self.assertIn("only for a goal he named", слова["K-MEN-09"])
        self.assertIn("K-MEN-68.wardrobe", self._слова(слова_правил.РОЗМОВА_З_ФАКТАМИ))

    def test_про_бороду_лише_якщо_спитав(self):
        слова = self._слова(слова_правил.РОЗМОВА)
        self.assertIn("A beard fills an open neckline", слова["K-MEN-22"])
        self.assertIn("unless asked", слова["K-MEN-72"])
        self.assertIn("Never suggest shaving, growing or dyeing", слова["K-MEN-72"])

    def test_сукні_й_помада_лише_на_його_слово(self):
        слова = self._слова(слова_правил.РОЗМОВА)
        self.assertNotIn("dresses", слова["R-USE-09"])
        self.assertNotIn("R-CHEV-18", слова)
        self.assertIn("R-CHEV-18", self._слова(слова_правил.РОЗМОВА, макіяж=Факт({"рівень": "bold"}, "форма")))

    def test_решту_чує_ту_саму(self):
        його = set(self._слова(слова_правил.РОЗМОВА)) | set(self._слова(слова_правил.РОЗМОВА_З_ФАКТАМИ))
        self.assertLessEqual(ПОЛОЖЕННЯ - {"R-CHEV-18"}, його)


if __name__ == "__main__":
    unittest.main()
