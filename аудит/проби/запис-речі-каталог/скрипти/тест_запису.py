"""Записаний вхід проходу каталогу. Команда: python3 аудит/проби/запис-речі-каталог/скрипти/тест_запису.py."""
import gzip
import json
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import прохід_каталог as прохід


ОПИС = "A plain item described from its photos and the shop's words, in a few sentences of prose for the table."


def двома_кроками(таблиця, виклики=None):
    """Модель запису двома кроками (паспорт Річ-запис-речі, п.1): на запит опису — проза, на запит таблиці — код."""
    def модель(системний, текст, фото, *_облік):
        if виклики is not None:
            виклики.append((системний, текст, tuple(фото)))
        return ОПИС if системний == прохід.З.ОПИС_СИСТЕМНИЙ else таблиця
    return модель


class ЗапитЗапису(unittest.TestCase):
    def test_першими_йдуть_ознаки_групи_а_без_оцінок(self):
        """Картка таблиці починається з властивостей добору й записує їх без втрати; оцінок (`ОЦІНКИ`) другий крок не
        пише — вони лишаються з чинного файлу."""
        початкові = ("water_resistance", "shop_occasion", "shoe_height", "tread", "tread_direction", "tread_depth",
                     "sole_stiffness", "material", "pile_height_mm", "construction", "knit_gauge", "exposure", "fabric_type")
        код = {"kind": "boots", "water_resistance": "unknown", "shoe_height": "below_knee", "tread": "lug",
               "tread_direction": "crosswise grooves", "tread_depth": "deep grooves", "sole_stiffness": "flexible forefoot",
               "material": "suede", "pile_height_mm": 1.5, "construction": "knit", "knit_gauge": "coarse",
               "exposure": {"cutout_where": "outer ankle"}, "fabric_type": "canvas"}
        виклики = []
        запис = прохід.З.записати("взуття", "Чоботи", (b"jpeg",), двома_кроками(json.dumps({"code": код}), виклики))
        (с1, _, ф1), (св, _, фв), (с2, _, ф2) = виклики
        self.assertEqual((с1, ф1, св, фв, ф2), (прохід.З.ОПИС_СИСТЕМНИЙ, (b"jpeg",), прохід.З.підказка_виду(), (), ()))
        поля = re.findall(r"^### ([a-z_]+) \(", с2, re.M)
        self.assertEqual(поля[:len(початкові)], list(початкові))
        self.assertIn("where the top edge of the shaft sits on the leg", с2)
        self.assertIn("~1–3 cm", с2)
        self.assertEqual({п: запис["код"][п] for п in код}, {**код, "water_resistance": прохід.З.НЕВІДОМО})
        self.assertEqual(запис["збої"], [])

    def test_одна_повна_картка_попри_розділ_каталогу(self):
        """Запит і місце запису для одного офера за різних місць каталогу."""
        корінь = Path(прохід.П.КОРІНЬ)
        фікстура = корінь / "джерела/ядро/тести/фікстури/запис_два_проходи.json"
        відповідь = json.loads(фікстура.read_text(encoding="utf-8"))["відповіді"][0]
        офер = {"ід": "ж-00047", "назва": "Жакет", "параметри": [], "кадри": ["https://example.com/кадр.jpg"]}
        виклики, записи = [], []
        with (patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
              patch.object(прохід, "виклик_моста", side_effect=двома_кроками(відповідь, виклики))):
            for місце in ("низ", "взуття", "верхній_шар"):
                картка, відбиток = прохід.П.картка(офер, місце)
                записи.append(прохід.обробити({"ід": офер["ід"], "слот": місце}, картка, відбиток))
        self.assertEqual(len(виклики), 9)  # опис, вид і частини, решта таблиці — на кожне з трьох місць
        self.assertEqual(len(set(виклики)), 3)
        системний = виклики[2][0]
        self.assertEqual(системний, прохід.З.підказка_таблиці())
        поля = set(re.findall(r"^### ([a-z_]+) \(", системний + виклики[1][0], re.M))
        self.assertEqual(поля, set(прохід.З.поля_таблиці()))
        self.assertIn("other_observations", поля)
        self.assertIn("use your own words", системний)
        self.assertEqual([р["таблиця"] for р in записи], [прохід.П.відбиток_таблиці()] * 3)
        self.assertEqual([р["запис"]["місце"] for р in записи][2], "верхній_шар")

    def test_групи_в_і_г_дають_частини_полів_і_підказки(self):
        """Ознаки крою, рисунка й мірок у картці таблиці."""
        підказка = прохід.З.підказка_таблиці()
        for вказівка in ("shell and lining in fiber", "model_height and model_size", "measurement with its reference points",
                         "heel_back, vamp and shoe_straps", "belt_width and", "with brim for headwear", "fastening.means",
                         "repeat_cm"):
            with self.subTest(вказівка=вказівка):
                self.assertIn(вказівка, підказка)


class ПовнийЗапис(unittest.TestCase):
    def test_журнал_і_частина_зберігають_усі_відповіді(self):
        """Хибна й наступна коректна відповідь запиту виду, відповідь таблиці та опис відновлюються цілком із файлів
        проходу."""
        код = {"kind": "shirt", "material": "seersucker", "details": [{"what": "laser-cut perforations"}],
               "collar": "point", "fit": "regular", "lining": "none"}
        слова = {"material": "embossed cotton"}
        відповідь = json.dumps({"code": код, "shop_says": слова}, ensure_ascii=False)
        сирі = [ОПИС, "  Не JSON\n", f"  ```json\n{відповідь}\n```\nХвіст відповіді\n  ", відповідь]
        офер = {"ід": "ж-запис", "назва": "Сорочка", "параметри": [], "кадри": ["https://example.com/кадр.jpg"]}
        позиція = {"ід": офер["ід"], "ід_v1": офер["ід"], "слот": "верх", "фото_рядка": офер["кадри"]}

        with tempfile.TemporaryDirectory(prefix="запис-речі-") as тека:
            стан = Path(тека)
            гілка = стан / "гілка"
            (гілка / "частини").mkdir(parents=True)
            арг = ["прохід_каталог.py", "--стан", тека, "--гілка-стану", "тест", "--паралельно", "1"]
            with (patch.object(sys, "argv", арг),
                  patch.multiple(прохід.П, рядки_каталогу=lambda: [], v1=lambda: {офер["ід"]: офер},
                                 пул=lambda *_: ([позиція], {})),
                  patch.object(прохід, "гілка_стану", return_value=(str(гілка), True)),
                  patch.object(прохід, "git", return_value=SimpleNamespace(returncode=0)),
                  patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
                  patch.object(прохід, "виклик_моста", side_effect=сирі)):
                self.assertEqual(прохід.головна(), 0)

            рядок = json.loads((стан / "журнал.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(list(прохід.прочитати_частини(str(гілка))), [рядок])
        self.assertEqual(рядок["сирі_відповіді"], сирі)
        self.assertEqual(рядок["статус"], "ok")
        self.assertEqual(рядок["запис"]["опис"], ОПИС)
        self.assertEqual(рядок["запис"]["код"]["material"], код["material"])
        self.assertEqual(рядок["запис"]["код"]["details"], код["details"])
        self.assertEqual(рядок["запис"]["крамниця_каже"], слова)

    def test_змінилась_лише_таблиця_кадрів_моделі_не_дають(self):
        """Фото читають раз: з описом готового запису прохід кличе лише другий крок."""
        код = {"kind": "shirt", "collar": "point", "fit": "regular", "lining": "none", "exposure": "none"}
        картка = {"назва": "Сорочка", "місце": None, "слова": "Сорочка", "таблиця": None, "кадри": ["https://example.com/кадр.jpg"]}
        виклики = []
        with (patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
              patch.object(прохід, "виклик_моста", side_effect=двома_кроками(json.dumps({"code": код}), виклики))):
            перший = прохід.обробити({"ід": "ж-1", "слот": "верх"}, картка, "відбиток")
            виклики.clear()
            другий = прохід.обробити({"ід": "ж-1", "слот": "верх"}, картка, "відбиток",
                                     прохід.З.описи_запису(перший["запис"]))
        self.assertEqual([(в[0], в[2]) for в in виклики],
                         [(прохід.З.підказка_виду(), ()), (прохід.З.підказка_таблиці(), ())])
        self.assertEqual((другий["запис"]["опис"], другий["описи_з"]), (ОПИС, "готового запису"))

    def test_рядок_несе_знайдене_словника_і_повторює_лише_змінене(self):
        """Зміна словника повторює другий крок лише там, де в описі речі він знаходить інше."""
        код = {"kind": "shirt", "collar": "point", "fit": "regular", "lining": "none", "exposure": "none"}
        картка = {"назва": "Сорочка", "місце": "верх", "слова": "Сорочка", "таблиця": None,
                  "кадри": ["https://example.com/кадр.jpg"]}
        словник = {"fit": ["regular"]}
        with (patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
              patch.object(прохід, "виклик_моста", side_effect=двома_кроками(json.dumps({"code": код}))),
              patch.dict(прохід.СЛОВНИК, {"знайти": lambda опис, місце=None: dict(словник)})):
            рядок = прохід.обробити({"ід": "ж-2", "слот": "верх"}, картка, "відбиток")
            self.assertEqual(рядок["знайдене"]["місця"], [("", "верх")])
            рядок = json.loads(json.dumps(рядок, ensure_ascii=False))  # як після журналу
            self.assertTrue(прохід.знайдене_те_саме(рядок))
            словник["fit"] = ["regular", "relaxed"]
            self.assertFalse(прохід.знайдене_те_саме(рядок))
        self.assertFalse(прохід.знайдене_те_саме(рядок))  # без словника рядок зі словником — не той самий

    def test_відтворення_складає_рядок_чинним_кодом_із_записаних_відповідей_без_виклику(self):
        """Змінився лише код запису: рядок другого кроку складається наново з його записаних відповідей; моделі й
        кадрів не кличуть, дата — відповіді моделі. Бракує відповіді — рядок «збій» із причиною, старий лишається."""
        код = {"kind": "shirt", "collar": "point", "fit": "regular", "lining": "none", "exposure": "none",
               "details": [{"what": "pleats", "where": "front"}, {"what": "unknown", "where": "unknown"}]}
        картка = {"назва": "Сорочка", "місце": None, "слова": "Сорочка", "таблиця": None, "кадри": ["https://example.com/кадр.jpg"]}
        with (patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
              patch.object(прохід, "виклик_моста", side_effect=двома_кроками(json.dumps({"code": код})))):
            перший = прохід.обробити({"ід": "ж-3", "слот": "верх"}, картка, "відбиток")
            описи = прохід.З.описи_запису(перший["запис"])
            другий = json.loads(json.dumps(прохід.обробити({"ід": "ж-3", "слот": "верх"}, картка, "відбиток", описи),
                                           ensure_ascii=False))
        with (patch.object(прохід, "взяти_кадр", side_effect=AssertionError("кадр")),
              patch.object(прохід, "виклик_моста", side_effect=AssertionError("модель"))):
            знову = прохід.обробити({"ід": "ж-3", "слот": "верх"}, картка, "відбиток", описи, були=другий)
            бракує = прохід.обробити({"ід": "ж-3", "слот": "верх"}, картка, "відбиток", описи,
                                     були={**другий, "сирі_відповіді": другий["сирі_відповіді"][:1]})
        self.assertEqual((знову["статус"], знову["запис"], знову["дата"], знову["сирі_відповіді"], знову["токени"]["викликів"]),
                         ("ok", другий["запис"], другий["дата"], другий["сирі_відповіді"], 0))
        self.assertEqual(знову["запис"]["код"]["details"], [{"what": "pleats", "where": "front"}])
        self.assertIn("відтворено", знову)
        self.assertEqual((бракує["статус"], бракує["причина"]),
                         ("збій", "чинний код просить більше відповідей, ніж записано"))

    def test_другий_процес_на_тій_самій_теці_нічого_не_робить(self):
        """Теку стану тримає перший процес: другий не читає, не пише й моделі не кличе; інша тека — іде."""
        import fcntl
        with tempfile.TemporaryDirectory(prefix="запис-речі-") as тека:
            перший = open(Path(тека) / ".замок", "w")
            fcntl.flock(перший, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with (patch.object(sys, "argv", ["прохід_каталог.py", "--стан", тека]),
                  patch.object(прохід.П, "рядки_каталогу", side_effect=AssertionError("читає каталог")),
                  patch.object(прохід, "обробити", side_effect=AssertionError("обробляє"))):
                self.assertEqual(прохід.головна(), 9)
            self.assertEqual(sorted(п.name for п in Path(тека).iterdir()), [".замок"])
            перший.close()
        with tempfile.TemporaryDirectory(prefix="запис-речі-") as тека, \
                patch.object(sys, "argv", ["прохід_каталог.py", "--стан", тека]), \
                patch.multiple(прохід.П, рядки_каталогу=lambda: [], v1=lambda: {}, пул=lambda *_: ([], {})):
            self.assertEqual(прохід.головна(), 0)

    def test_відповідь_до_зупинки_лишається_в_рядку_журналу(self):
        """До причини зупинки додається відповідь, яку вже встиг одержати прохід."""
        офер = {"ід": "ж-стоп", "слот": "верх"}
        картка = {"назва": "Сорочка", "місце": None, "слова": "Сорочка", "таблиця": None, "кадри": ["https://example.com/кадр.jpg"]}
        сире = "  Не JSON\n"
        with (patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
              patch.object(прохід, "виклик_моста", side_effect=[сире, прохід.Зупинка(4, "тестова зупинка")])):
            рядок = прохід.обробити(офер, картка, "відбиток")
        self.assertEqual(рядок["статус"], "збій")
        self.assertEqual(рядок["стоп"], {"код": 4, "текст": "тестова зупинка"})
        self.assertEqual(рядок["сирі_відповіді"], [сире])


if __name__ == "__main__":
    unittest.main()
