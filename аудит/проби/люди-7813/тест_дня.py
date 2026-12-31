"""Без запитів до моделі та без завантаження фото крамниць."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import день

sys.path.insert(0, str(день.ТУТ.parents[2] / "джерела"))
import face_features
import колорит_коду
from ядро import річ_гардероба


class Люди(unittest.TestCase):
    def test_профілі(self):
        люди = list(день.склад(10))
        self.assertEqual(len(люди), 24)
        self.assertEqual(len({л["ід"] for л, _ in люди}), 24)
        self.assertEqual(sum(л["стать"] == "жінка" for л, _ in люди[:20]), 10)
        речі = json.loads(день.читати(день.ТУТ / "речі.json"))
        for л, п in люди:
            with self.subTest(людина=л["ід"]):
                if not л.get("новий"):
                    self.assertTrue((день.ТУТ / л["портрет"]).is_file())
                if л.get("повний_зріст"):
                    self.assertTrue((день.ТУТ / л["повний_зріст"]).is_file())
                ж = день.профіль(л, п)
                self.assertIn(л["розмір"], ж["розмір_профілю"])
                self.assertEqual(len(ж["мірки"]), 11)
                for к in ("робота", "побут", "люблю", "не_люблю", "не_ношу", "алергія", "метал", "білий"):
                    self.assertTrue(п[к] and п[к] in ж["про_себе"])
                колір = колорит_коду.розібрати(ж["колорит"], face_features.КОДИ_ОЧЕЙ)
                self.assertEqual(колір["невідомо"], ж["колорит"].get("unknown", {}))
                self.assertEqual(колорит_коду.без_волосся(колір), not ж["hair"])
                self.assertTrue(5 <= len(set(п["гардероб"])) <= 15)
                вхід = []
                for і, ключ in enumerate(п["гардероб"]):
                    р = речі[ключ]
                    self.assertTrue(р["фото"].startswith(("https://", "http://")))
                    вхід.append(dict(id=f"own-{і}", slot=р["slot"], name=р["назва"], hue=р["колір"],
                                     record=р["record"], photo=True))
                свої, відпали = річ_гардероба.для_добору(вхід, {})
                self.assertFalse(відпали)
                self.assertEqual(len(свої), len(вхід))
                self.assertGreaterEqual(len(п["збережені"]), 2)
                for образ in п["збережені"]:
                    self.assertLessEqual(set(образ["речі"]), set(п["гардероб"]))
                    self.assertLessEqual({"top", "bottom", "shoes"}, {речі[к]["slot"] for к in образ["речі"]})

    def test_пропуск_не_є_успіхом(self):
        with TemporaryDirectory() as т, redirect_stdout(StringIO()) as лог:
            шлях = Path(т) / "пара"
            день.підготувати(шлях, 10, True)
            self.assertEqual(день.звіт(шлях), 1)
            self.assertIn("0 із 2", лог.getvalue())
            for ід in ("жі1", "чо1"):
                кроки = json.loads(день.читати(шлях / ід / "день.json"))
                self.assertEqual(tuple(кроки), день.КРОКИ)
                день.записати(шлях / ід / "перевірено.json", {к: {"без_хиби": True, "доказ": "вхід тесту"} for к in кроки})
            self.assertEqual(день.звіт(шлях), 0)

    def test_дві_хвилі(self):
        а, б = (list(день.склад(номер)) for номер in (10, 11))
        self.assertEqual(а[:20], б[:20])
        for пара, наступна in zip(а[20:], б[20:]):
            self.assertNotEqual(пара[0]["ід"], наступна[0]["ід"])
            self.assertNotEqual(день.профіль(*пара), день.профіль(*наступна))
