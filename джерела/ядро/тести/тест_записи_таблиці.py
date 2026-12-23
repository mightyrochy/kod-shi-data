"""Каталог зберігає записи за новою таблицею й дає їх правилам разом із даними крамниці (#6704, крок 2)."""
import gzip
import json
import pickle
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ядро import готовий_каталог, записи_речей, записи_таблиці
from ядро.річ_таблиці import Волокно

ФІКСТУРИ = Path(__file__).with_name("фікстури")


def _записи():
    for файл, редакція in (("записи_300.json", 1), ("записи_40.json", 2)):
        for з in json.loads((ФІКСТУРИ / файл).read_text(encoding="utf-8")).values():
            yield з["ід"], {"редакція": редакція, "рядки": з["запис"], "доповнення": "", "кадри": з["фото"]}


class ЗаписиТаблиці(unittest.TestCase):
    def _файл(self, рядки):
        тека = tempfile.TemporaryDirectory()
        self.addCleanup(тека.cleanup)
        файл = Path(тека.name) / "записи.jsonl.gz"
        файл.write_bytes(gzip.compress("".join(р + "\n" for р in рядки).encode("utf-8")))
        записи_таблиці.записи.cache_clear()
        self.addCleanup(записи_таблиці.записи.cache_clear)
        підміна = patch.object(записи_таблиці, "ФАЙЛ", файл)
        підміна.start()
        self.addCleanup(підміна.stop)

    def test_рядок_каталогу_несе_запис_і_читається_як_річ(self):
        усі = dict(_записи())
        self._файл([json.dumps([ід, з], ensure_ascii=False) for ід, з in усі.items()])
        рядки = записи_речей.вкласти([{"id": ід, "слот": "сукня"} for ід in усі])
        речі = [записи_таблиці.прочитана(json.loads(json.dumps(р, ensure_ascii=False))) for р in рядки]
        self.assertEqual([р.рядки for р in речі], [з["рядки"] for з in усі.values()])
        self.assertTrue(all(р.місця for р in речі))
        self.assertNotIn("кадри", рядки[0][записи_таблиці.ЗАПИС])

    def test_зіпсований_рядок_лишає_без_запису_одну_річ(self):
        (ід, запис), (інший, _), *_ = _записи()
        self._файл([json.dumps([ід, запис], ensure_ascii=False), '["обірвано', json.dumps([інший, {"рядки": "вид сукня"}])])
        self.assertEqual(list(записи_таблиці.записи()), [ід])
        self.assertIsNone(записи_таблиці.прочитана(записи_речей.вкласти([{"id": інший, "слот": "сукня"}])[0]))

    def test_файла_нема_каталог_як_був(self):
        self._файл([])
        записи_таблиці.ФАЙЛ.unlink()
        рядок, = записи_речей.вкласти([{"id": "ж-1@крамниця", "слот": "сукня"}])
        self.assertNotIn(записи_таблиці.ЗАПИС, рядок)

    def test_дані_крамниці_лежать_поруч_із_записом(self):
        (ід, запис), *_ = _записи()
        self._файл([json.dumps([ід, запис], ensure_ascii=False)])
        факти = {"fiber": [{"fiber": "wool", "part": "shell", "share": 70}, {"fiber": "viscose", "part": "lining", "share": "невідомо"}],
                 "insulation": {"filling": "down", "degree": "warm"}, "lining": "none", "shop_season": ["winter"],
                 "sole_material": {"не_певний": ["rubber", "eva"]}, "sleeve_length": "wrist"}
        рядок, = записи_речей.вкласти([{
            "id": ід, "слот": "сукня", "den": 40, "факти_крамниці": {п: {"значення": з, "параметри": []} for п, з in факти.items()},
            "мірки_крамниці": {"каблук": {"value": [5, 6], "unit": "cm", "source": "крамниця"},
                               "таблиця_мірок": {"columns": [["Розмір", "size"]], "rows": [["S"]], "source": "крамниця"}}}])
        к = записи_таблиці.прочитана(json.loads(json.dumps(рядок, ensure_ascii=False))).крамниця
        self.assertEqual(к.склад, (Волокно("shell", "wool", 70), Волокно("lining", "viscose", None)))
        self.assertEqual((к.наповнювач, к.підкладка, к.сезон, к.підошва, к.ден), ("down", "none", ("winter",), ("rubber", "eva"), 40))
        self.assertEqual((к.підбор_см, к.підбор_до_см, list(к.мірки)), (None, 6, ["каблук"]))

    def test_готовий_каталог_несе_запис_тим_самим(self):
        записи = [з for _, з in _записи()]
        речі = [записи_таблиці.прочитана({записи_таблиці.ЗАПИС: з}) for з in записи]
        копія = готовий_каталог._спільні()
        взяті = pickle.loads(pickle.dumps([копія(р) for р in речі]))
        self.assertEqual(взяті, речі)
        ключі = ("край", "виріз.форма", "гріє", "рівень")
        self.assertEqual([[р[к] for к in ключі] for р in взяті], [[р[к] for к in ключі] for р in речі])

    def test_підбор_точний_межею_чи_не_названий(self):
        каблук = {"мірки_крамниці": {"каблук": {"value": 7.5, "unit": "cm"}}}
        межа = {записи_таблиці.ФАКТИ: {"heel_max_cm": 4}}
        for рядок, висота in (({}, (None, None)), (каблук, (7.5, None)), (межа, (None, 4)), ({**каблук, **межа}, (7.5, None))):
            к = записи_таблиці.крамниця(рядок)
            self.assertEqual((к.підбор_см, к.підбор_до_см), висота)


if __name__ == "__main__":
    unittest.main()
