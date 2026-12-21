"""Черга, приймання й архів записів речей (`прилади/черга_запису.py`, `ядро/прийом_запису.py`; корінь `Річ-запис-речі`).

Моделі тест не кличе: крок «запис» — заглушка, що віддає справжні записи чинного архіву."""
import copy
import gzip
import json
import sys
import tempfile
import unittest
import unittest.mock
from dataclasses import replace
from itertools import islice
from pathlib import Path

from ядро import записи_речей
from ядро.прийом_запису import Вхід, КрокСпинився, НеЗаписано, вади, записати

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "прилади"))
import черга_запису as Ч  # noqa: E402


def справжні(скільки, умова=lambda запис: True):
    """Перші записи чинного архіву, які проходять приймання: [(ід, запис)]."""
    усі = ((ід, запис) for ід, запис, _, чому in записи_речей.рядки_архіву(записи_речей.ФАЙЛ) if not чому)
    return list(islice(((і, з) for і, з in усі if not з.get("без_показу") and not вади(з, Вхід(і)) and умова(з)), скільки))


def річ(ід, *кадри, колір=None, чому_ні=None, є=True):
    адреси = tuple(f"https://shop.example/{к}.jpg" for к in кадри or (f"{ід}-1", f"{ід}-2"))
    return Ч.РічКаталогу(Вхід(ід, f"Річ {ід}", колір, адреси[:Ч.КАДРІВ]), адреси, чому_ні, є)


class ЗАрхівом(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.зразки = [запис for _, запис in справжні(5)]

    def setUp(self):
        тека = tempfile.TemporaryDirectory()
        self.addCleanup(тека.cleanup)
        self.файл = Path(тека.name) / "записи.jsonl.gz"
        self.покласти({ід: self.зразки[н] for н, ід in enumerate("вбаг")})

    def покласти(self, записи):
        рядки = "".join(json.dumps([ід, з], ensure_ascii=False, separators=(",", ":")) + "\n" for ід, з in записи.items())
        self.файл.write_bytes(gzip.compress(рядки.encode(), mtime=0))

    def рядки(self):
        return gzip.decompress(self.файл.read_bytes()).decode().splitlines()

    def запуск(self, речі, крок=None, **решта):
        """(підсумок, ід, які бачив крок)."""
        бачив = []

        def заглушка(вхід):
            бачив.append(вхід.ід)
            return (крок or (lambda _: copy.deepcopy(self.зразки[4])))(вхід)
        return Ч.провести(речі, Ч.Архів(self.файл), заглушка, **решта), бачив


class Стани(ЗАрхівом):
    def чому(self, була, стала, вміст=None):
        архів = Ч.Архів(self.файл)
        архів.запамʼятати_входи([була], вміст)
        return Ч.стани([стала], архів.записи, архів.входи, вміст)[стала.вхід.ід]

    def test_ціна_наявність_назва_і_запис_без_входу_не_старять(self):
        стала = річ("а", є=False)
        self.assertEqual(self.чому(річ("а"), replace(стала, вхід=replace(стала.вхід, назва="Інша назва")))[0], Ч.ЗАПИСАНА)
        self.assertEqual(Ч.стани([річ("а")], Ч.Архів(self.файл).записи, {})["а"][0], Ч.ЗАПИСАНА)

    def test_вхід_узятий_пізніше_за_запис_названо_невідомим(self):
        речі = [річ("а")]
        self.запуск(речі)
        архів = Ч.Архів(self.файл)
        self.assertTrue(архів.входи["а"]["невідомий"])
        self.assertIn("    1 — вхід запису невідомий", "\n".join(Ч.звіт(речі, архів, Ч.стани(речі, архів.записи, архів.входи))))
        self.запуск([річ("а", 8, 9)])
        self.assertNotIn("невідомий", Ч.Архів(self.файл).входи["а"])

    def test_старить_заміна_кадру_а_не_додавання_зникнення_чи_перестановка(self):
        була = річ("а", 1, 2, 3, 4, 5)
        for кадри, стан in (((1, 2, 3, 4, 9), Ч.ЗАСТАРІЛА), ((7, 8), Ч.ЗАСТАРІЛА), ((9, 1, 2, 3, 4, 5), Ч.ЗАПИСАНА),
                            ((1, 2), Ч.ЗАПИСАНА), ((5, 4, 3, 2, 1), Ч.ЗАПИСАНА)):
            with self.subTest(кадри=кадри):
                self.assertEqual(self.чому(була, річ("а", *кадри))[0], стан)

    def test_той_самий_знімок_за_новою_адресою_не_старить(self):
        вміст = {"https://shop.example/1.jpg": "а" * 64, "https://shop.example/нова.jpg": "а" * 64}
        self.assertEqual(self.чому(річ("а", 1), річ("а", "нова"), вміст)[0], Ч.ЗАПИСАНА)

    def test_знімок_названий_у_запиті_адреси(self):
        адреси = [(f"https://s.example/_next/image?url={к}.jpg&w=640",) for к in "12"]
        була, стала = (replace(річ("а"), вхід=replace(річ("а").вхід, кадри=а), кадри=а) for а in адреси)
        self.assertEqual(self.чому(була, стала)[0], Ч.ЗАСТАРІЛА)

    def test_колір_варіанта_старить_лише_коли_слово_змінилось(self):
        for був, став, стан in (("синій", "чорний", Ч.ЗАСТАРІЛА), ("синій", " Синій ", Ч.ЗАПИСАНА),
                                (None, "чорний", Ч.ЗАПИСАНА), ("синій", None, Ч.ЗАПИСАНА)):
            with self.subTest(був=був, став=став):
                self.assertEqual(self.чому(річ("а", колір=був), річ("а", колір=став))[0], стан)

    def test_запис_показати_нема_чим_старіє_з_першим_новим_кадром(self):
        self.покласти({"а": {**self.зразки[0], "без_показу": "На кадрах інша річ."}})
        self.assertEqual(self.чому(річ("а", 1), річ("а", 1, 2))[0], Ч.ЗАСТАРІЛА)

    def test_річ_яку_нема_чим_показати_у_чергу_не_йде(self):
        підсумок, бачив = self.запуск([річ("нова", чому_ні=Ч.НЕМА_КАДРУ), річ("а", чому_ні=Ч.ПОВТОР)])
        self.assertEqual((підсумок.записано, бачив), ([], []))

    def test_з_рядка_каталогу(self):
        рядок = {"id": "1", "фото": ["https://s.example/1.jpg"], "слот": "сукня", "колір_назва": "синій"}
        офер = {"id": "1", "назва": "Сукня", "available": False, "опис": "Льон", "параметри": {"склад": "льон"}}
        перша, без_рядка, повтор = Ч.речі_каталогу(
            [рядок], [офер, {"id": "2", "фото": ["https://s.example/2.jpg"]}, {"id": "3"}], {"3": Ч.ПОВТОР})
        self.assertEqual(перша.вхід, Вхід("1", "Сукня", "синій", ("https://s.example/1.jpg",), None,
                                          {"опис": "Льон", "параметри": {"склад": "льон"}}))
        self.assertEqual((перша.чому_ні, перша.є), (None, False))
        self.assertEqual((без_рядка.чому_ні, повтор.чому_ні), (Ч.НЕ_ЗНАЄ_МІСЦЯ, Ч.ПОВТОР))
        self.assertIsNone(Ч.колір_варіанта({**рядок, "колір_назва_джерело": "фото"}))


class АрхівЗаписів(ЗАрхівом):
    def test_незмінені_рядки_лишаються_на_місці_а_нові_йдуть_у_кінець(self):
        до = self.рядки()
        self.запуск([річ("я"), річ("д"), *map(річ, "абвг")])
        self.assertEqual(self.рядки()[:4], до)
        self.assertEqual([json.loads(р)[0] for р in self.рядки()[4:]], ["д", "я"])

    def test_обрив_нічого_не_губить_і_записаного_вдруге_не_пишуть(self):
        def обривається(вхід):
            if вхід.ід == "е":
                raise KeyboardInterrupt
            return copy.deepcopy(self.зразки[4])
        речі = [річ("д"), річ("е")]
        with self.assertRaises(KeyboardInterrupt):
            self.запуск(речі, обривається)
        журнал = Ч.Архів(self.файл).журнал
        with open(журнал, "a", encoding="utf-8") as ф:
            ф.write('{"ід":"е","запис":{"код"')  # недописаний рядок
        _, бачив = self.запуск(речі)
        self.assertEqual(бачив, ["е"])
        self.assertFalse(журнал.exists())
        self.assertEqual([json.loads(р)[0] for р in self.рядки()], list("вбагде"))

    def test_крок_що_спинився_лишає_записане_й_не_позначає_решту_збоєм(self):
        def ліміт(вхід):
            if вхід.ід == "е":
                raise КрокСпинився("ліміт вичерпано")
            return copy.deepcopy(self.зразки[4])
        підсумок, бачив = self.запуск([річ("д"), річ("е"), річ("є")], ліміт)
        self.assertEqual((підсумок.записано, підсумок.збої, підсумок.спинився, бачив),
                         (["д"], {}, "ліміт вичерпано", ["д", "е"]))

    def test_зіпсований_рядок_збій_однієї_речі(self):
        рядки = self.рядки()
        рядки[1] = рядки[1][:200]
        self.файл.write_bytes(gzip.compress(("\n".join(рядки) + "\n").encode()))
        архів = Ч.Архів(self.файл)
        self.assertEqual((set(архів.записи), list(архів.зіпсовані)), (set("ваг"), ["б"]))
        речі = [*map(річ, "абвг")]
        звіт = Ч.звіт(речі, архів, Ч.стани(речі, архів.записи, архів.входи))
        self.assertTrue([р for р in звіт if "зіпсований рядок архіву: б" in р])
        _, бачив = self.запуск(речі)
        self.assertEqual(бачив, ["б"])
        self.assertEqual([json.loads(р)[0] for р in self.рядки()], list("вбаг"))

    def test_каталог_читає_решту_архіву_повз_зіпсований_рядок(self):
        for збитий in ('["б",{"код"', '["б",{"код":[]}]', '["б",{"код":{"parts":["сукня"]}}]', '["б"]', "7"):
            with self.subTest(збитий=збитий), unittest.mock.patch.multiple(
                    записи_речей, ФАЙЛ=self.файл, _ЗАПИСИ=None):
                рядки = self.рядки()
                рядки[1] = збитий
                self.файл.write_bytes(gzip.compress("\n".join(рядки).encode()))
                self.assertEqual(set(записи_речей.записи()), set("ваг"))


class Приймання(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.ід, cls.запис), = справжні(1, lambda з: isinstance(з["код"].get("colour"), list)
                                        and isinstance(з["код"].get("material"), str))

    def причини(self, вхід=None, **код):
        return вади({**self.запис, "код": {**self.запис["код"], **код}}, вхід or Вхід(self.ід))

    def test_звідки_річ_приймання_не_знає(self):
        каталог = Вхід(self.ід, "Річ", None, ("https://shop.example/1.jpg",), None, {"опис": "Льон"})
        гардероб = Вхід("моя-1", "", None, ("data:image/jpeg;base64,AA==",))
        for вхід in (каталог, гардероб):
            self.assertEqual(записати(lambda _: self.запис, вхід), (self.запис, ()))

    def test_збій_однієї_речі_має_причину(self):
        def не_вийшло(_):
            raise НеЗаписано("фото не відкрилось")

        def зламався(_):
            raise ValueError("не JSON")
        self.assertEqual(записати(не_вийшло, Вхід("1")), (None, ("фото не відкрилось",)))
        self.assertEqual(записати(зламався, Вхід("1")), (None, ("ValueError: не JSON",)))

    def test_форма(self):
        for запис in (None, {}, {"код": []}, {**self.запис, "опис": " "}, {**self.запис, "код": {}}):
            with self.subTest(запис=str(запис)[:40]):
                self.assertRegex(вади(запис, Вхід(self.ід))[0], "^форма: ")
        self.assertRegex(self.причини(heel_cm=-2)[0], "^форма: heel_cm")
        self.assertRegex(self.причини(блиск="matte")[0], "^форма: блиск")

    def test_місце_і_повнота(self):
        self.assertRegex(вади({**self.запис, "місце": "невідомо", "код": {**self.запис["код"], "kind": "невідомо"}},
                              Вхід(self.ід))[0], "^(місце|форма): ")
        код = {п: з for п, з in self.запис["код"].items() if п != "material"}
        self.assertEqual(вади({**self.запис, "код": код}, Вхід(self.ід)), ("повнота: без відповіді material",))

    def test_колір_проти_проданого_варіанта(self):
        вхід = Вхід(self.ід, колір="червоний")
        чорний = [{"shade": "black", "share": 1}]
        self.assertRegex(self.причини(вхід, colour=чорний)[0], "^колір: .*«червоний»")
        self.assertEqual(self.причини(вхід, colour=[{"shade": "vivid_red", "share": 1}]), ())
        свій = {**self.запис, "код": {**self.запис["код"], "colour": чорний}, "крамниця_каже": {"colour": "червоний"}}
        self.assertEqual(вади(свій, вхід), ())


if __name__ == "__main__":
    unittest.main()
