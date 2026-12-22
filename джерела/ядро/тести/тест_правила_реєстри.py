"""Реєстри (K-REG-03, K-REG-10…22) і рельєф поверхні (R-TEX-01) у доборі: окремих смуг реєстрів у коді нема, правило про
реєстр проти нагоди лягає на ошатність (K-KOH-07, рішення власника #5652). Без мовної моделі."""
import re
import unittest
from pathlib import Path

from ядро import під_день, пул, правила_речі
from ядро.драбина import смуга_щабля
from ядро.поняття import Етап, Факт, Ситуація
from ядро.правила_речі import реєстри
from ядро.річ import читати
from ядро.тести import ситуації
from ядро.тести.тест_н2 import _запис

ТЕКА = Path(правила_речі.__file__).parent
ЯДРО = ТЕКА.parent


def _річ(ід="р", **код):
    return читати(_запис(ід, "сукня", мітки_речі={"місце": "сукня", "код": {"kind": "dress", **код}}))


def _реєстр(*пари):
    return [{"style": стиль, "confidence": довіра} for стиль, довіра in пари]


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

    def test_читаються_лише_коди_реєстрів_з_довірою_слова_моделі_ні(self):
        # Слово моделі поза переліком читач повного запису лишає без `style` (`запис._одне`): стилю в ньому нема.
        річ = читати(_запис("п", "сукня", мітки_речі={"місце": "сукня", "повний_запис": True, "код": {
            "kind": "dress", "register": _реєстр(("classic", "high"), ("casual", "high"), ("vintage", "medium"),
                                                 ("boho", "low"))}}))
        self.assertEqual(реєстри.реєстри_запису(річ), (("classic", "high"), ("boho", "low")))

    def test_реєстр_без_довіри_й_порожній_запис_нічого_не_дають(self):
        self.assertEqual(реєстри.реєстри_запису(_річ()), ())
        self.assertEqual(реєстри.реєстри_запису(_річ(register=[{"style": "classic"}])), ())


class Сміливість(unittest.TestCase):
    """K-REG-21: доза сміливого бере dramatic із довірою high — те саме, що пул рахував до винесення визначення."""

    def test_dramatic_з_довірою_high_смілива(self):
        self.assertTrue(реєстри.смілива_за_реєстром(_річ(register=_реєстр(("dramatic", "high")))))

    def test_нижча_довіра_й_інші_реєстри_не_смілива(self):
        for реєстр in (_реєстр(("dramatic", "medium")), _реєстр(("dramatic", "low")), _реєстр(("classic", "high"))):
            with self.subTest(реєстр=реєстр):
                self.assertFalse(реєстри.смілива_за_реєстром(_річ(register=реєстр)))

    def test_смілива_частина_комплекту_робить_сміливим_комплект(self):
        комплект = читати(_запис("к", "комплект", мітки_речі={"місце": "комплект", "код": {
            "kind": "set", "parts": [{"slot": "верх", "kind": "top", "register": _реєстр(("dramatic", "high"))},
                                     {"slot": "низ", "kind": "skirt"}]}}))
        self.assertTrue(реєстри.смілива_за_реєстром(комплект))

    def test_пул_бере_те_саме_визначення(self):
        self.assertTrue(пул._смілива(_річ(register=_реєстр(("dramatic", "high")))))
        self.assertFalse(пул._смілива(_річ(register=_реєстр(("dramatic", "medium")))))


class ЧерезОшатність(unittest.TestCase):
    """Реєстр проти нагоди — рівень ошатності. Реєстр речі вирок не міняє; рельєф поверхні — теж."""

    def _вирок(self, річ, день):
        return під_день.судити(річ, день)

    def test_реєстр_з_тією_самою_ошатністю_судиться_однаково(self):
        день = _день()
        вироки = []
        for реєстр in (None, "classic", "athleisure", "streetwear", "quiet_luxury", "dramatic"):
            код = {"dressiness": "neat"}
            if реєстр:
                код["register"] = _реєстр((реєстр, "high"))
            в = self._вирок(_річ(**код), день)
            вироки.append((в.вирок, в.правило, в.причина, в.щаблів))
        self.assertEqual(len(set(вироки)), 1, вироки)
        self.assertEqual(вироки[0][1:3], ("K-KOH-07", "below_event_level"))

    def test_ошатність_а_не_реєстр_каже_що_річ_під_день(self):
        день = _день()
        спорт = self._вирок(_річ(dressiness="formal", register=_реєстр(("athleisure", "high"))), день)
        класика = self._вирок(_річ(dressiness="home", register=_реєстр(("classic", "high"))), день)
        self.assertEqual((спорт.вирок, класика.вирок), ("так", "не"))

    def test_рельєф_поверхні_ошатність_не_міняє(self):
        день = _день()
        вироки = {рельєф: self._вирок(_річ(dressiness="formal", surface_prominence=рельєф), день).вирок
                  for рельєф in ("subtle", "distinct", "dominant")}
        self.assertEqual(set(вироки.values()), {"так"})
        низька = {рельєф: self._вирок(_річ(dressiness="home", surface_prominence=рельєф), день).вирок
                  for рельєф in ("subtle", "distinct", "dominant")}
        self.assertEqual(set(низька.values()), {"не"})

    def test_правила_про_одну_річ_реєстру_й_рельєфу_за_назвою_не_читають(self):
        """Стиль, якого вона не називала, добору не міняє (#5652): поле `register` читає лише `реєстри.py` (доза сміливого
        й названий нею стиль — її бажання за полем запису, K-REG-02), `surface_prominence` — ніхто."""
        for файл in sorted(ТЕКА.glob("*.py")):
            текст = файл.read_text(encoding="utf-8")
            with self.subTest(файл=файл.name):
                self.assertNotIn("surface_prominence", текст)
                if файл.name != "реєстри.py":
                    self.assertNotRegex(текст, r"""["']register["']""")
        for файл in (ЯДРО / "під_день.py", ЯДРО / "пул.py"):
            with self.subTest(файл=файл.name):
                self.assertIsNone(re.search(r"surface_prominence|[\"']register[\"']", файл.read_text(encoding="utf-8")))


class НазванийСтиль(unittest.TestCase):
    """K-REG-02: «хочу бохо» — бажання за полем запису: речі стилю перші у своєму ярусі, решта лишається."""

    def _ситуація(self, *бажання):
        відповідь = ситуації._в({"occasion": ситуації._ф("walk", "гуляти")}, wishes=list(бажання))
        день, збій, _ = ситуації.прогнати([{"хто": "вона", "текст": "йду гуляти, хочу бохо"}], [{"текст": відповідь}])
        self.assertIsNone(збій)
        return день

    def _черга(self, ситуація):
        каталог = [_запис(ід, "сукня", мітки_речі={"місце": "сукня", "повний_запис": True, "код": {
            "kind": "dress", "dressiness": "everyday", **({"register": реєстр} if реєстр else {})}})
            for ід, реєстр in (("класика", _реєстр(("classic", "high"))), ("бохо", _реєстр(("boho", "medium"))),
                               ("може", _реєстр(("boho", "low"))), ("німа", None))]
        п = пул.зібрати(ситуація, 1, 6730, каталог)
        кандидати = {к["н"]: к for к in п.речі}
        return [п.записи[н].ід for н in пул.черга_слота(кандидати, list(кандидати), п.сід)], під_день.день(ситуація)

    def test_названий_стиль_перший_а_решта_лишається(self):
        черга, день = self._черга(self._ситуація({"record": {"register": ["boho"]}, "quote": "хочу бохо"}))
        self.assertEqual(реєстри.названі_стилі(день), {"boho"})
        self.assertEqual(черга[0], "бохо")
        self.assertEqual(set(черга), {"класика", "бохо", "може", "німа"})

    def test_без_її_слова_стилю_нема(self):
        черга, день = self._черга(self._ситуація())
        self.assertEqual(реєстри.названі_стилі(день), frozenset())
        self.assertEqual(len(черга), 4)


class ПростішеГіршеЗаОшатніше(unittest.TestCase):
    """K-KOH-07: господині, кандидатці, промовиці й під письмовий код простіша річ стоїть далі за ошатнішу."""

    def _щаблі(self, **сказала):
        смуга = смуга_щабля("smart")
        день = під_день.день(Ситуація(
            1, {"етапи": (Етап(уривок="вона сказала", частина_дня="day"),), **сказала},
            {"смуги_етапів": Факт(((0, *смуга),), "код", з_чого=("етапи.ошатність",))}))
        return {щабель: під_день.судити(_річ(dressiness=щабель), день).щаблів for щабель in ("neat", "formal")}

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
