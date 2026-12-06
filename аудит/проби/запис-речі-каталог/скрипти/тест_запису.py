"""Записаний вхід проходу каталогу. Команда: python3 аудит/проби/запис-речі-каталог/скрипти/тест_запису.py."""
import gzip
import json
from pathlib import Path
import re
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
                записи.append(прохід.обробити({"ід": офер["ід"], "слот": місце}, офер, картка, відбиток, None))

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


if __name__ == "__main__":
    unittest.main()
