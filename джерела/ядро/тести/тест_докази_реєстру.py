"""Правила корпусу, чию дію запуск `прилади/правила_діють.py` показує лише під чужим кодом або не бачить зовсім (#6895), —
на справжніх записах каталогу 22.12 (`фікстури/речі_доказів_реєстру.json.gz`)."""
import copy
import gzip
import json
import tempfile
import unittest
from pathlib import Path

import фід_добір
import фід_розбір
from ядро import під_день, пул, річ, слова_правил
from ядро.величини import барви_образу, кольори
from ядро.величини.схема import Схема
from ядро.барви_складу import барви_запису
from ядро.поняття import НЕ_ПЕВНИЙ, Етап, Факт, Ситуація
from ядро.правила_речі import ошатність, призначення
from ядро.правила_речі.основа import НЕ, ТАК
from ядро.тести import ситуації
from ядро.тести.записи_проб import речі_проб
from ядро.тести.тест_величина_барви_образу import _день as _день_барв
from ядро.тести.тест_правила_реєстри import _день as _день_ошатний
from ядро.тести.тест_правила_погода import _нова
from ядро.тести.тест_слова_взуття import _день as _день_мети

with gzip.open(Path(__file__).with_name("фікстури") / "речі_доказів_реєстру.json.gz", "rt", encoding="utf-8") as _файл:
    РЯДКИ = {р["id"]: р for р in json.load(_файл)}
НАСИЧЕНИЙ_ВЕРХ = json.loads((Path(__file__).with_name("фікстури") / "барви_складених_7293.json").read_text("utf-8"))[
    "речі"]["ж-01917"]


def _речі(*іди):
    return [річ.читати(copy.deepcopy(РЯДКИ[ід])) for ід in іди]


class ТриОсіКольору(unittest.TestCase):
    """R-COL-03: тон, світлота й насиченість — три різні речі, і порада називає ту, яку міняти."""

    def _пара(self, *іди, схема=None):
        return {код for код, вердикт, _, _ in кольори.кольори(_речі(*іди), схема, False, 0).вердикти if вердикт == "так"}

    def test_кожна_вісь_має_свою_пораду(self):
        # блакитна сорочка й бордова спідниця за тональної схеми: розходиться тон, світлота має крок
        тон = self._пара("ж-02146@honchstudio.com", "ж-06029@dolcedonna.com.ua", схема=Схема("tonal", frozenset()))
        self.assertIn("outfit_tonal_hue_split", тон)
        self.assertNotIn("outfit_value_flat", тон)
        # оливкова футболка й сливові штани: тони різні, а світлота одна
        self.assertEqual(self._пара("ж-16376@wearme.ua", "ж-05889@fromus.ua"), {"outfit_value_flat"})

    def test_насиченість_окремо(self):
        # Чиста пастель не гучна, тож третій тон — насичений: помаранчевий верх, а не блідо-рожевий.
        яскраві = [річ.читати(copy.deepcopy(НАСИЧЕНИЙ_ВЕРХ)),
                   *_речі("ж53-6adc262ece2a728b0f65@wearme.ua",
                          "ж53-2070d12d59bb3c7d4615@favoriteshoes.com.ua")]
        заяви = {з[0] for з in барви_образу.виміряти(яскраві, _день_барв(), 0, None).заяви}
        self.assertIn(барви_образу.ГУЧНІ, заяви)
        приглушені = _речі("ж-02146@honchstudio.com", "ж-06029@dolcedonna.com.ua",
                           "ж53-2070d12d59bb3c7d4615@favoriteshoes.com.ua")
        заяви = {з[0] for з in барви_образу.виміряти(приглушені, _день_барв(), 0, None).заяви}
        self.assertNotIn(барви_образу.ГУЧНІ, заяви)


class НагодаЇїСловом(unittest.TestCase):
    """т5 Т5-2: нагоду каже вона, а річ лише для спорту не йде першою не на свій день."""

    def _вирок(self, ід, **сказала):
        день = під_день.день(Ситуація(1, сказала))
        return dict(призначення.ПРАВИЛА)["K-PUR-01"](речі_проб()[ід], день)

    def test_спортивний_комбінезон_в_офіс_і_в_зал(self):
        офіс = (Етап(уривок="в офісі", частина_дня="day", місце="office", подія="work"),)
        self.assertEqual(self._вирок("ж53-0dedca7fe0653d4196f9@pitaya.ua", етапи=офіс)[:2], (НЕ, "narrow_purpose_off_the_occasion"))
        self.assertEqual(self._вирок("ж53-0dedca7fe0653d4196f9@pitaya.ua", подія=Факт("sport", "форма")), (ТАК, None))

    def test_без_її_слова_нагоди_з_речі_не_вгадують(self):
        self.assertIsNone(self._вирок("ж53-0dedca7fe0653d4196f9@pitaya.ua"))
        self.assertIsNone(self._вирок("ж-12132@theoriginals.com.ua", подія=Факт("sport", "форма")))  # жакет не вузька річ


class ГострийНосок(unittest.TestCase):
    """т6 §3.2a: гострий носок здається продовженням ноги — натяк, коли вона хоче довшої лінії."""

    ГОСТРІ, КРУГЛІ = "ж-10705@jecomestudio.com", "ж-09933@emmeliedelage.com"

    def _слова(self, вид, ід, **сказала):
        return {с["id"]: с["rule"] for с in слова_правил.для(вид, _день_мети(**сказала), [речі_проб()[ід]])}

    def test_складання_й_картка(self):
        self.assertIn("pointed toe", self._слова("складання", self.ГОСТРІ, мета_важливо=("taller",))["K-SIL-04"])
        self.assertIn("toe carries it on", self._слова("опис", self.ГОСТРІ, мета_важливо=("taller",))["K-SHO-12-CARD"])

    def test_без_мети_чи_з_круглим_носком_картка_мовчить(self):
        self.assertNotIn("K-SHO-12-CARD", self._слова("опис", self.КРУГЛІ, мета_важливо=("taller",)))
        self.assertNotIn("K-SHO-12-CARD", self._слова("опис", self.ГОСТРІ))


class СтильОкремоВідОшатності(unittest.TestCase):
    """K-REG-00: дві сукні одного щабля ошатності, бохо й класична; стиль вона називає окремо, і він міняє лише чергу."""

    БОХО, КЛАСИКА = "ж-15107@wearme.ua", "ж-00354@dolcedonna.com.ua"

    def _день(self, *бажання):
        відповідь = ситуації._в({"occasion": ситуації._ф("walk", "гуляти"),
                                 "month": ситуації._ф("july", "в липні")}, wishes=list(бажання))
        день, збій, _ = ситуації.прогнати([{"хто": "вона", "текст": "йду гуляти в липні, хочу бохо чи класику"}],
                                          [{"текст": відповідь}])
        self.assertIsNone(збій)
        return день

    def _перша(self, ситуація):
        каталог = [dict(copy.deepcopy(РЯДКИ[ід]), запис=_нова("dress", f"style {стиль} clearly"))
                   for ід, стиль in ((self.БОХО, "boho"), (self.КЛАСИКА, "classic"))]
        п = пул.зібрати(ситуація, 1, 6730, каталог)
        кандидати = {к["н"]: к for к in п.речі}
        self.assertEqual(len(кандидати), 2)
        return п.записи[пул.черга_слота(кандидати, list(кандидати), п.сід)[0]].ід

    def test_її_слово_про_стиль_міняє_чергу(self):
        for стиль, перша in (("boho", self.БОХО), ("classic", self.КЛАСИКА)):
            бажання = {"record": {"style": [стиль]}, "quote": "хочу бохо чи класику"}
            self.assertEqual(self._перша(self._день(бажання)), перша, стиль)

    def test_ошатність_стилю_не_читає(self):
        день = під_день.день(self._день({"record": {"style": ["boho"]}, "quote": "хочу бохо чи класику"}))
        вироки = [dict(ошатність.ПРАВИЛА)["K-KOH-07"](р, день) for р in _речі(self.БОХО, self.КЛАСИКА)]
        self.assertEqual(вироки[0], вироки[1])


class КолірЗНазвиСлабший(unittest.TestCase):
    """R-FEED-08: комбінезон Haikure крамниця зве блакитним, а на фото він кремовий."""

    ІД = "ж-00002@cultboutique.com.ua"

    def test_колір_дає_фото_а_слово_лишається_поруч(self):
        річ_, = _речі(self.ІД)
        колір = річ_.поля["колір"]
        self.assertEqual((колір.джерело, барви_запису(річ_)[0].коди), ("фото", ("yellowish_white",)))
        self.assertEqual(колір.значення["слово_крамниці"], "блакитний")

    def test_саме_слово_без_фото_певного_кольору_не_дає(self):
        рядок = copy.deepcopy(РЯДКИ[self.ІД])
        for поле in ("колір_вимір", "lab", "колір_тип"):
            del рядок[поле]
        self.assertIn(річ.читати(рядок).поля["колір"].значення, (НЕ_ПЕВНИЙ, "невідомо"))


class КрійРазомІзТканиною(unittest.TestCase):
    """K-MAT-01: два жакети. Твідовий із бахромою сягає ошатної нагоди, простий класичний без підкладки — ні."""

    def test_жакет_не_стає_ошатним_від_крою(self):
        простий, твід = (речі_проб()[ід] for ід in ("ж53-b25ce2aa6d45281c8d27@bella-bicchi.com",
                                                    "ж-12132@theoriginals.com.ua"))
        for річ_ in (простий, твід):
            self.assertTrue(річ_.запис["kind"].є("blazer"))
        день, правило = _день_ошатний("smart"), dict(ошатність.ПРАВИЛА)["K-KOH-07"]
        self.assertEqual(правило(простий, день)[:2], (НЕ, "below_event_level"))
        self.assertEqual(правило(твід, день), (ТАК, None))


class ОдинДизайнОдинГолос(unittest.TestCase):
    """R-FEED-06: дві пропозиції одного чорного дизайну дають словникові кольорів один голос, а не два."""

    ДВІЧІ = ("ж-00262@25union.com.ua", "ж-00268@25union.com.ua")
    ІНШІ = ("ж-00302@ricamare.com.ua", "ж-00344@vovk.com")

    def test_розміри_голосу_не_множать(self):
        рядки = [РЯДКИ[ід] for ід in (*self.ДВІЧІ, *self.ІНШІ)]
        self.assertEqual(len({р["group_id"] for р in рядки}), 3)
        self.assertEqual(фід_добір.лексикон(рядки)["чорний"]["n"], 3)
        self.assertEqual(фід_добір.лексикон(рядки[:3]), {}, "двох дизайнів для слова замало")


class СловникиКрамницьВідкриті(unittest.TestCase):
    """R-ONT-12: слово кольору чи розміру, якого словник не знає, лишається таким, як його дала крамниця."""

    def test_незнайоме_слово_не_губиться(self):
        параметри = {"колір": "пильна троянда", "розмір": "42-44 oversize"}
        поля = "".join(f'<param name="{назва}">{слово}</param>' for назва, слово in параметри.items())
        with tempfile.TemporaryDirectory() as тека:
            шлях = Path(тека) / "фід.xml"
            шлях.write_text('<yml_catalog><shop><categories><category id="2">Сукні</category></categories><offers>'
                            f'<offer id="1" available="true"><name>Сукня</name><categoryId>2</categoryId>{поля}'
                            '</offer></offers></shop></yml_catalog>', encoding="utf-8")
            (оферта,), _ = фід_розбір.читати_yml(str(шлях), показ=False)
        self.assertEqual((оферта["колір_назва"], оферта["параметри"]), ("пильна троянда", параметри))


if __name__ == "__main__":
    unittest.main()
