"""Каталог чоловіка: у ньому лише чоловічі та унісекс речі з фіду й файла чоловічих записів."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "zhnyvarka"))

import жниварка  # noqa: E402
import складальник  # noqa: E402
import річ_каталогу  # noqa: E402
import чоловічі_записи  # noqa: E402
import чоловічий_каталог  # noqa: E402

ШАПКА = {"схема": "v1",
         "початок": '<yml_catalog><shop><categories><category id="2">верх</category></categories><offers>',
         "кінець": "</offers></shop></yml_catalog>"}


def _річ(слаг, назва, розділ, ід):
    факти = {"url": "https://x.com.ua/%s/" % слаг, "назва": назва, "крихти": [розділ, "Футболки"], "ціна": 500.0,
             "валюта": "UAH", "фото": ["https://x.com.ua/%s.jpg" % слаг], "available": True}
    return річ_каталогу.нова_річ(жниварка.канонічний_запис(факти, {"домен": "x.com.ua"}, "картка"), ід, "2", "2026-12-27")


class КаталогЧоловіка(unittest.TestCase):
    def test_лише_чоловічі_та_унісекс_з_обох_файлів(self):
        основні = [_річ("zh", "Футболка Lady біла", "Жінкам", "ж-1"), _річ("ch", "Футболка Basic біла", "Чоловікам", "ж-2"),
                   _річ("u", "Футболка Unisex біла", "Унісекс", "ж-3"), _річ("n", "Футболка Plain біла", "Новинки", "ж-4")]
        # «n2» є в обох файлах: її дописали жнива вже після того, як вона лягла в чоловічий файл
        свої = [_річ("nova", "Футболка Sport чорна", "Чоловікам", "ч-1"), _річ("u", "Футболка Unisex біла", "Чоловікам", "ч-2")]
        основний = складальник.скласти(ШАПКА, основні).encode("utf-8")
        with tempfile.TemporaryDirectory() as тека:
            файл = str(Path(тека) / "чоловічі.jsonl.gz")

            def ід(xml):
                return re.findall(r'<offer id="([^"@]+)', xml.decode("utf-8"))

            self.assertEqual(ід(чоловічий_каталог.фід(основний, файл)), ["ж-2", "ж-3"])
            складальник.писати_записи(ШАПКА, свої, файл)
            self.assertEqual(чоловічі_записи.читати(файл), свої)
            self.assertEqual(ід(чоловічий_каталог.фід(основний, файл)), ["ж-2", "ж-3", "ч-1"])


if __name__ == "__main__":
    unittest.main()
