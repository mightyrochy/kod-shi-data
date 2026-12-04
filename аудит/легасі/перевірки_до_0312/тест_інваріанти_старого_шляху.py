"""Записані перевірки старого паспорта й пакетів запиту. Запускати з кореня репозиторію."""
import json
from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "джерела"))
from тест_інваріанти import ЇЇ_БАЖАННЯ, ЇЇ_СЛОВА, _Стенд


def рядки_з_шляхами(о, шлях=""):
    """Усі рядки й ключі об'єкта з їхнім шляхом — щоб сказати, ДЕ саме в запиті стоїть слово."""
    if isinstance(о, dict):
        for к, в in о.items():
            yield шлях + "/" + str(к), str(к)
            yield from рядки_з_шляхами(в, шлях + "/" + str(к))
    elif isinstance(о, list):
        for і, в in enumerate(о):
            yield from рядки_з_шляхами(в, "%s[%d]" % (шлях, і))
    elif isinstance(о, str):
        yield шлях, о


class Е2_ВтратаСлова(unittest.TestCase):
    """Корінь Е2-втрата-слова: її слово доходить до стилістки, а не взяте кодом видно як не взяте."""

    def test_слово_з_розмови_дійшло_до_запиту_стилістці(self):
        с = _Стенд.дати()
        self.assertEqual(sorted(с["руки"]), ["1", "2", "3", "4"])
        for рука, п in с["руки"].items():
            with self.subTest(рука=рука):
                self.assertIn(ЇЇ_БАЖАННЯ, п["case"].get("wishes") or [], "її бажання не дійшло до руки %s" % рука)
                self.assertIn("yellow", (п["case"].get("refusals") or {}).get("colors") or [],
                              "її «не жовтий» не дійшло до руки %s" % рука)
                self.assertEqual(п["case"].get("her_words"), ЇЇ_СЛОВА, "її слова не дійшли до руки %s" % рука)

    def test_відмова_яку_код_не_взяв_видна_як_не_взята(self):
        с = _Стенд.дати()
        не_взято = json.dumps(с["паспорт"].get("не_взято_кодом") or [], ensure_ascii=False)
        for слово in ("пайєтки", "спина"):
            for рука, п in с["руки"].items():
                with self.subTest(слово=слово, рука=рука):
                    дійшло = слово in json.dumps(п["case"].get("refusals") or {}, ensure_ascii=False)
                    self.assertTrue(дійшло or слово in не_взято,
                                    "її «%s» загубилось мовчки: нема ні у відмовах руки %s, ні в не взятому" % (слово, рука))


class Е2_СмугаПогодиЙЧастинаДня(unittest.TestCase):
    """Корені Е2-смуга-погоди й Е2-частина-дня: коду — смуга погоди й частина дня, а не градуси й година."""

    ЇЇ_ТЕКСТ = ("/her_words", "/слова", "/вимоги")  # її власні слова — цитата цілком, не поле коду

    def test_стилістка_дістає_смугу_й_частину_дня(self):
        с = _Стенд.дати()
        for рука, п in с["руки"].items():
            with self.subTest(рука=рука):
                день = п.get("day") or п["case"]  # руки 3–4 несуть день у `case`
                self.assertEqual(день.get("weather_band"), "cold", "смуга погоди не дійшла до руки %s" % рука)
                self.assertEqual(день.get("part_of_day"), "evening", "частина дня не дійшла до руки %s" % рука)

    def test_градуси_й_година_не_доходять_полем(self):
        с = _Стенд.дати()
        ключ_числа = re.compile(r"temperat|temp_c|\bhour|wind(?!ow)|градус|годин|темп_|вітер", re.IGNORECASE)
        число = re.compile(r"°|\b19:00\b|м/с|\bm/s\b")
        for де, о in [("паспорт", с["паспорт"])] + [("рука " + р, п) for р, п in с["руки"].items()]:
            for шлях, рядок in рядки_з_шляхами(о):
                if шлях.endswith(self.ЇЇ_ТЕКСТ):
                    continue
                with self.subTest(де=де, шлях=шлях):
                    if шлях.rsplit("/", 1)[-1] == рядок:
                        self.assertIsNone(ключ_числа.search(рядок), "поле градусів чи години в %s: %s" % (де, шлях))
                    else:
                        self.assertIsNone(число.search(рядок), "градуси чи година в %s: %s = %r" % (де, шлях, рядок[:120]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
