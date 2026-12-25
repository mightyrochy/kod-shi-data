"""Реєстри (K-REG-03, K-REG-10…22) і рельєф поверхні (R-TEX-01) у доборі: окремих смуг реєстрів у коді нема, правило про
реєстр проти нагоди лягає на ошатність (K-KOH-07, рішення власника #5652). Без мовної моделі."""
import json
import re
import unittest
from pathlib import Path
from types import SimpleNamespace

from ядро import запит, питання_речі, під_день, пул, правила_речі
from ядро.драбина import смуга_щабля
from ядро.поняття import Етап, Річ, Ситуація, Факт
from ядро.правила_речі import реєстри
from ядро.тести import ситуації
from ядро.тести.записи_проб import збережений, речі_проб, річ_запису
from ядро.тести.тест_н2 import _запис
from ядро.тести.тест_правила_погода import _нова

ТЕКА = Path(правила_речі.__file__).parent
ЯДРО = ТЕКА.parent


def _річ(стиль=None, **відповіді):
    """Сукня зі стилем («класика ясно / бохо трохи») і відповідями на інші питання."""
    решта = "".join(f" | {ключ} {слова}" for ключ, слова in відповіді.items())
    return річ_запису("place dress | kind dress" + решта + (f"\nstyle {стиль}" if стиль else ""))


def _новий(стиль=None):
    """Запис сукні новою таблицею зі стилем (чи без)."""
    слово = {"classic": "classic", "boho": "boho"}.get(стиль)
    return _нова("dress", *((f"style {слово} clearly",) if слово else ()))


def _день(щабель="formal"):
    """Вечір із ошатністю щабля драбини: смугу етапу Ситуація виводить із слів, тут її дано готовою (`смуги_етапів`)."""
    смуга = смуга_щабля(щабель)
    return під_день.день(Ситуація(
        1, {"етапи": (Етап(уривок="вона сказала", частина_дня="evening"),), "подія": Факт("formal_event", "форма")},
        {"смуги_етапів": Факт(((0, *смуга),), "код", з_чого=("етапи.ошатність",))}))


class Словник(unittest.TestCase):
    def test_тринадцять_реєстрів_запису_кожен_має_правило_корпусу(self):
        self.assertEqual(sorted(реєстри.РЕЄСТРИ.values()), [f"K-REG-{н}" for н in range(10, 23)])
        self.assertEqual(len(set(реєстри.РЕЄСТРИ)), 13)

    def test_кожне_слово_словника_й_сусідів_є_в_переліку_питання(self):
        стилі = set(питання_речі.слова("style"))
        self.assertLessEqual({*реєстри.РЕЄСТРИ, *(с for пара in реєстри.СУСІДИ for с in пара)}, стилі)
        self.assertEqual(стилі - set(реєстри.РЕЄСТРИ), {"vintage", "western", "nautical"})

    def test_читаються_лише_стилі_з_карткою_корпусу(self):
        річ = _річ("classic clearly / vintage clearly / other: випускний clearly / boho slightly")
        self.assertEqual(реєстри.реєстри_запису(річ), (("classic", "clearly"), ("boho", "slightly")))

    def test_стиль_без_сили_й_порожній_запис_нічого_не_дають(self):
        self.assertEqual(реєстри.реєстри_запису(_річ()), ())
        self.assertEqual(реєстри.реєстри_запису(_річ("classic")), ())
        self.assertEqual(реєстри.реєстри_запису(Річ("р", "сукня")), ())

    def test_чужі_стилі_без_картки_чужості_не_доводять(self):
        self.assertTrue(реєстри.чужі({"classic"}, {"streetwear"}))
        for а, б in (({"classic"}, {"minimalism"}), ({"classic", "rock"}, {"streetwear", "rock"}), (set(), {"rock"})):
            self.assertFalse(реєстри.чужі(а, б))

    def test_записи_проб_мають_стиль(self):
        """Стиль — у більшості записів проб; вирок без нього мовчав би там, де запис відповідь має."""
        речі = речі_проб().values()
        self.assertGreater(sum(bool(реєстри.реєстри_запису(р)) for р in речі), len(речі) * 0.9)


class Сміливість(unittest.TestCase):
    """K-REG-21: доза сміливого бере ясно драматичне."""

    def test_ясно_драматична_смілива(self):
        self.assertTrue(реєстри.смілива_за_реєстром(_річ("classic slightly / dramatic clearly")))

    def test_трохи_драматична_й_інші_стилі_не_смілива(self):
        for стиль in ("dramatic slightly", "dramatic", "classic clearly", None):
            with self.subTest(стиль=стиль):
                self.assertFalse(реєстри.смілива_за_реєстром(_річ(стиль)))

    def test_стиль_комплекту_спільний_для_його_речей(self):
        комплект = річ_запису("place set | kind matching set\nstyle dramatic clearly\n+\nplace top | kind cami or bandeau\n+\n"
                              "place bottom | kind skirt")
        self.assertTrue(реєстри.смілива_за_реєстром(комплект))
        self.assertTrue(all(ч.стилі == комплект.запис.стилі for ч in комплект.запис.речі))

    def test_пул_бере_те_саме_визначення(self):
        self.assertTrue(пул._смілива(_річ("dramatic clearly")))
        self.assertFalse(пул._смілива(_річ("dramatic slightly")))


class ЧерезОшатність(unittest.TestCase):
    """Реєстр проти нагоди — рівень ошатності. Реєстр речі вирок не міняє; рельєф поверхні — теж."""

    def _вирок(self, річ, день):
        return під_день.судити(річ, день)

    def test_реєстр_з_тією_самою_ошатністю_судиться_однаково(self):
        день = _день()
        вироки = []
        for стиль in (None, "classic", "sporty", "streetwear", "quiet luxury", "dramatic"):
            в = self._вирок(_річ(стиль and f"{стиль} clearly", dressiness="neat"), день)
            вироки.append((в.вирок, в.правило, в.причина, в.щаблів))
        self.assertEqual(len(set(вироки)), 1, вироки)
        self.assertEqual(вироки[0][1:3], ("K-KOH-07", "below_event_level"))

    def test_ошатність_а_не_реєстр_каже_що_річ_під_день(self):
        день = _день()
        спорт = self._вирок(_річ("sporty clearly", dressiness="formal"), день)
        класика = self._вирок(_річ("classic clearly", dressiness="home"), день)
        self.assertEqual((спорт.вирок, класика.вирок), ("так", "не"))

    def test_рельєф_поверхні_ошатність_не_міняє(self):
        день = _день()
        вироки = {рельєф: self._вирок(_річ(dressiness="formal", relief=рельєф), день).вирок
                  for рельєф in ("faint", "visible", "strong")}
        self.assertEqual(set(вироки.values()), {"так"})
        низька = {рельєф: self._вирок(_річ(dressiness="home", relief=рельєф), день).вирок
                  for рельєф in ("faint", "visible", "strong")}
        self.assertEqual(set(низька.values()), {"не"})

    def test_правила_про_одну_річ_реєстру_й_рельєфу_за_назвою_не_читають(self):
        """Стиль, якого вона не називала, добору не міняє (#5652): відповідь «стиль» читає лише `реєстри.py` (доза сміливого
        й названий нею стиль — її бажання за відповіддю запису, K-REG-02), «рельєф» — ніхто."""
        for файл in sorted(ТЕКА.glob("*.py")):
            текст = файл.read_text(encoding="utf-8")
            with self.subTest(файл=файл.name):
                self.assertNotRegex(текст, r"""surface_prominence|["'](рельєф|relief)["']""")
                if файл.name != "реєстри.py":
                    self.assertNotRegex(текст, r"""["'](register|стиль|style)["']|\.стилі\b""")
        for файл in (ЯДРО / "під_день.py", ЯДРО / "пул.py"):
            with self.subTest(файл=файл.name):
                self.assertIsNone(re.search(r"surface_prominence|[\"'](register|рельєф|relief|стиль|style)[\"']|\.стилі\b", файл.read_text(encoding="utf-8")))


class НазванийСтиль(unittest.TestCase):
    """K-REG-02: «хочу бохо» — бажання за полем запису: речі стилю перші у своєму ярусі, решта лишається.

    Чергу пулу тут міряно за кодом бажання: її слова розбирає й звіряє із записом розмова (#5651);
    чужий стиль цитати — вже відповідь «стиль»."""

    def test_названі_стилі_це_слова_її_бажань(self):
        день = SimpleNamespace(бажання=({"her_wish": {"style": ["boho", "vintage"]}}, {"her_wish": {"kind": ["dress"]}}))
        self.assertEqual(реєстри.названі_стилі(день), {"boho", "vintage"}, "веде й названий нею стиль без картки")
        self.assertEqual(реєстри.названі_стилі(SimpleNamespace(бажання=())), frozenset())

    def _ситуація(self, *бажання):
        відповідь = ситуації._в({"occasion": ситуації._ф("walk", "гуляти")}, wishes=list(бажання))
        день, збій, _ = ситуації.прогнати([{"хто": "вона", "текст": "йду гуляти, хочу бохо"}], [{"текст": відповідь}])
        self.assertIsNone(збій)
        return день

    def _черга(self, ситуація):
        # «може» несе «бохо» непевно — у записі це сукня без стилю, як і «німа».
        каталог = [_запис(ід, "сукня", запис=_новий(стиль))
                   for ід, стиль in (("класика", "classic"), ("бохо", "boho"), ("може", None), ("німа", None))]
        п = пул.зібрати(ситуація, 1, 6730, каталог)
        кандидати = {к["н"]: к for к in п.речі}
        return [п.записи[н].ід for н in пул.черга_слота(кандидати, list(кандидати), п.сід)]

    def test_названий_стиль_перший_а_решта_лишається(self):
        черга = self._черга(self._ситуація({"record": {"style": ["boho"]}, "quote": "хочу бохо"}))
        self.assertEqual(черга[0], "бохо")
        self.assertEqual(set(черга), {"класика", "бохо", "може", "німа"})

    def test_ясно_перед_трохи_а_трохи_при_чужому_стилі_останнє(self):
        """K-REG-02: «трохи бохо» не важить як «ясно бохо», а ясно спортивна «трохи бохо» йде після них; місць не меншає."""
        стилі = {"ясно": "boho clearly", "трохи": "boho slightly", "сусід": "workwear clearly / boho slightly",
                 "чуже": "sporty clearly / boho slightly", "інше": "sporty clearly"}
        каталог = [_запис(ід, "сукня", запис=збережений(f"place dress | kind dress\nstyle {слова}")) for ід, слова in стилі.items()]
        for прохання in ({"style": ["boho"]}, {"style": ["boho"], "kind": ["dress"]}):
            for сід in range(6730, 6740):
                п = пул.зібрати(self._ситуація({"record": прохання, "quote": "хочу бохо"}), 1, сід, каталог)
                кандидати = {к["н"]: к for к in п.речі}
                черга = [п.записи[н].ід for н in пул.черга_слота(кандидати, list(кандидати), п.сід)]
                with self.subTest(прохання=прохання, сід=сід):
                    self.assertEqual((черга[0], set(черга[1:3]), черга[3:]), ("ясно", {"трохи", "сусід"}, ["чуже", "інше"]))

    def test_у_зрізі_лишається_з_чого_взяти_цитату(self):
        """Каталог: 40 класичних суконь і 20 бохо. «Хочу класику» про весь образ — у зрізі 18 і 2, а не 20 і 0;
        «хочу класичну сукню» — про саму річ, тож усі 20 класичні."""
        def каталог():
            речі = [{"id": f"{слово}-{н}", "слот": "сукня", "назва": f"{слово}-{н}", "ціна": 1000,
                     "запис": збережений(f"place dress | kind dress\nstyle {слово} clearly")}
                    for слово, скільки in (("classic", 40), ("boho", 20)) for н in range(скільки)]
            return речі, {р["id"] for р in речі if р["id"].startswith("boho")}

        def зріз(*бажання):
            ситуація = self._ситуація(*бажання)
            п = пул.зібрати(ситуація, 1, 6918, речі)
            тіло = json.loads(запит.запит("складання", п, ситуація, {}).модель["messages"][0]["content"])
            надіслано = [п.записи[р[0]].ід for р in тіло["pool"]["rows"]]
            return len(надіслано), len(бохо.intersection(надіслано))

        речі, бохо = каталог()
        self.assertEqual(зріз({"record": {"style": ["classic"]}, "quote": "хочу бохо"}), (20, 2))
        self.assertEqual(зріз({"record": {"kind": ["dress"], "style": ["classic"]}, "quote": "хочу бохо"}), (20, 0))

    def test_цитата_не_витісняє_ні_названого_ні_дози_ні_чужого_ярусу(self):
        стиль = {"_без_місця": 1, "за": {"code": "her_wish", "from": ("wishes", "register")}}
        кандидати = {"а": стиль, "б": стиль, "названа": {**стиль, "за": {"from": ("named_items", "kind")}},
                     "доза": {**стиль, "_доза": True}, "закріплена": стиль, "чужа1": {"_чужий_стиль": True},
                     "чужа_смілива": {"_чужий_стиль": True, "_доза": True}, "чужа_нижча": {"_чужий_стиль": True, "_ярус": 1}}
        лишити = {"а", "б", "названа", "доза", "закріплена"}
        запит._додати_цитати(лишити, list(кандидати), кандидати, {"закріплена"})
        self.assertEqual(лишити, {"а", "чужа1", "названа", "доза", "закріплена"})

    def test_без_її_слова_стилю_нема(self):
        self.assertEqual(len(self._черга(self._ситуація())), 4)


class ПростішеГіршеЗаОшатніше(unittest.TestCase):
    """K-KOH-07: господині, кандидатці, промовиці й під письмовий код простіша річ стоїть далі за ошатнішу."""

    def _щаблі(self, **сказала):
        смуга = смуга_щабля("smart")
        день = під_день.день(Ситуація(
            1, {"етапи": (Етап(уривок="вона сказала", частина_дня="day"),), **сказала},
            {"смуги_етапів": Факт(((0, *смуга),), "код", з_чого=("етапи.ошатність",))}))
        return {рівень: під_день.судити(_річ(dressiness=рівень), день).щаблів for рівень in ("neat", "formal")}

    def test_роль_і_код_роблять_нерівно(self):
        звичайно = self._щаблі()
        self.assertEqual(звичайно["neat"], звичайно["formal"])
        for сказала in ({"роль": Факт("candidate", "форма")}, {"письмовий_код": Факт("business_casual", "форма")}):
            with self.subTest(**сказала):
                щаблі = self._щаблі(**сказала)
                self.assertEqual(щаблі["formal"], звичайно["formal"])
                self.assertEqual(щаблі["neat"], звичайно["neat"] + 1)

    def test_гостя_як_усі(self):
        self.assertEqual(self._щаблі(роль=Факт("guest", "форма")), self._щаблі())


if __name__ == "__main__":
    unittest.main()
