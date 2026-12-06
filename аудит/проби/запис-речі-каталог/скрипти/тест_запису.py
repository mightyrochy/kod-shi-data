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


class ЗапитЗапису(unittest.TestCase):
    def test_одна_повна_картка_попри_розділ_каталогу(self):
        """Запит і місце запису для одного офера за різних місць каталогу."""
        корінь = Path(прохід.П.КОРІНЬ)
        фікстура = корінь / "джерела/ядро/тести/фікстури/запис_два_проходи.json"
        відповідь = json.loads(фікстура.read_text(encoding="utf-8"))["відповіді"][0]
        with gzip.open(корінь / "каталог_записи_v1.jsonl.gz", "rt", encoding="utf-8") as файл:
            офер = next(р for л in файл if (р := json.loads(л)).get("ід") == "ж-00047")

        виклики = []
        записи = []

        def модель(системний, текст, фото, _облік):
            виклики.append((системний, текст, tuple(фото)))
            return відповідь

        with (patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
              patch.object(прохід, "виклик_моста", side_effect=модель)):
            for місце in ("низ", "взуття", "верхній_шар"):
                картка, відбиток = прохід.П.картка(офер, місце)
                записи.append(прохід.обробити({"ід": офер["ід"], "слот": місце}, картка, відбиток))

        self.assertEqual(len(виклики), 3)
        self.assertEqual(len(set(виклики)), 1)
        системний, текст, _ = виклики[0]
        self.assertNotIn("розділ крамниці:", текст)
        self.assertNotIn("Категорії:", текст)
        поля = set(re.findall(r"^### ([a-z_]+) \(", системний, re.M))
        self.assertEqual(поля, set(прохід.З.ПОЛЯ) - set(прохід.З.ВИВЕДЕНІ))
        self.assertLessEqual({"warmth", "water_protection", "purpose", "other_observations"}, поля)
        self.assertIn("use your own words", системний)
        self.assertNotIn("Only for:", системний)
        self.assertEqual([р["запис"]["місце"] for р in записи], ["верх", "верх", "верхній_шар"])


class ПовнийЗапис(unittest.TestCase):
    def test_частини_комплекту_зберігають_поля_й_відсутність(self):
        """Дві частини комплекту лишаються в записі, коли деякі поля до них не застосовуються."""
        частини = [{"kind": "shirt", "heel_cm": "none", "warmth": "light", "length": "hip",
                    "fit": "very_baggy", "fiber": [{"fiber": "metallic yarn", "share": 12}]},
                   {"kind": "trousers", "sleeve_length": "none", "warmth": "medium", "length": "ankle"}]
        відповідь = json.dumps({"code": {"kind": "set", "parts": частини}})
        р = прохід.З.записати(None, "Сорочка і штани", (b"jpeg",), lambda *_: відповідь)
        self.assertEqual(р["місце"], "комплект")
        self.assertEqual(р["код"]["parts"], [{"slot": "верх", **частини[0]}, {"slot": "низ", **частини[1]}])
        self.assertEqual(р["збої"], [])

    def test_журнал_і_частина_зберігають_усі_відповіді(self):
        """Перша хибна й наступна коректна відповідь відновлюються цілком із файлів проходу."""
        код = {"kind": "shirt", "material": "seersucker", "details": [{"what": "laser-cut perforations"}]}
        слова = {"material": "embossed cotton"}
        відповідь = json.dumps({"code": код, "shop_says": слова}, ensure_ascii=False)
        сирі = ["  Не JSON\n", f"  ```json\n{відповідь}\n```\nХвіст відповіді\n  "]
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
        self.assertEqual(рядок["запис"]["код"]["material"], код["material"])
        self.assertEqual(рядок["запис"]["код"]["details"], код["details"])
        self.assertEqual(рядок["запис"]["крамниця_каже"], слова)

    def test_відповідь_до_зупинки_лишається_в_рядку_журналу(self):
        """До причини зупинки додається відповідь, яку вже встиг одержати прохід."""
        офер = {"ід": "ж-стоп", "слот": "верх"}
        картка = {"місце": None, "слова": "Сорочка", "таблиця": None, "кадри": ["https://example.com/кадр.jpg"]}
        сире = "  Не JSON\n"
        with (patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
              patch.object(прохід, "виклик_моста", side_effect=[сире, прохід.Зупинка(4, "тестова зупинка")])):
            рядок = прохід.обробити(офер, картка, "відбиток")
        self.assertEqual(рядок["статус"], "збій")
        self.assertEqual(рядок["стоп"], {"код": 4, "текст": "тестова зупинка"})
        self.assertEqual(рядок["сирі_відповіді"], [сире])


if __name__ == "__main__":
    unittest.main()
