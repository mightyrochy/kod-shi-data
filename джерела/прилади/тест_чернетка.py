# -*- coding: utf-8 -*-
"""Чернетці — коротка перевірка, повна — коли чернетку знято (задача #6726): за повну коротка не рахується.

python3 -I джерела/прилади/тест_чернетка.py     # з кореня репозиторію; без мережі й залежностей
"""
import copy
import json
import os
import re
import sys
import unittest

ТУТ = os.path.dirname(os.path.abspath(__file__))
sys.path.append(ТУТ)
import документ_без_коду as д  # noqa: E402

КОРІНЬ = os.path.dirname(os.path.dirname(ТУТ))
ПРОЦЕСИ = os.path.join(КОРІНЬ, ".github", "workflows")
# Важкі job, яких на чернетці нема. Решта PR-процесів і job — і є коротка частина.
ВАЖКІ = {
    "zbirka.yml": {"dosiazhnist", "pokaz", "stend", "yadro", "bazovyi", "pryimannia", "rozdily"},
    "obhortka.yml": {"obhortka_parts", "obhortka"},
    "testy-prylad.yml": set(),
    "perevirialnyk.yml": set(),
}


class Коротка(unittest.TestCase):
    """Записані відповіді API PR #3584; пропущені в чернетці job для API — `skipped`, тобто «зелені»."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(ТУТ, "документ_без_коду_події.json"), encoding="utf-8") as ф:
            cls.події = json.load(ф)

    def після_чернетки(self):
        """Голова, на якій був лише короткий запуск обов'язкового процесу: успішний, з пропущеним важким job."""
        п = copy.deepcopy(self.події)
        короткі = [з for з in п["запуски"] if з["path"] == д.ОБОВЯЗКОВІ[0]]
        self.assertTrue(короткі)
        for з in короткі:
            з["display_title"] = f"{д.КОРОТКА} · {п['pr']['title']}"
        п["check_runs"].append(dict(п["check_runs"][0], id=1, name="ядро", status="completed", conclusion="skipped"))
        return п

    def рішення(self, п):
        return д.рішення_pr(п["pr"], п["файли"], п["запуски"], п["check_runs"], п["статуси"])

    def test_коротка_не_рахується_за_повну(self):
        # Чернетку вже знято (`draft: false`), а повного запуску на голові ще нема.
        п = self.після_чернетки()
        self.assertFalse(п["pr"]["draft"])
        так, чому = self.рішення(п)
        self.assertFalse(так, чому)
        self.assertIn("повної на голові ще нема", чому)

    def гонка(self, **повна):
        """#6699: повний запуск (зняття чернетки) заведено на секунду раніше за короткий (пуш) — його id менший."""
        п = self.після_чернетки()
        короткі = [з for з in п["запуски"] if з["path"] == д.ОБОВЯЗКОВІ[0]]
        п["запуски"] += [dict(з, id=з["id"] - 1, display_title=п["pr"]["title"], **повна) for з in короткі]
        return self.рішення(п)

    def test_новіша_коротка_не_заступає_повну(self):
        так, чому = self.гонка()
        self.assertTrue(так, чому)

    def test_новіша_коротка_не_виручає_повну(self):
        for стан, висновок, причина in (("completed", "cancelled", "cancelled"), ("completed", "failure", "failure"),
                                        ("in_progress", None, "ще йде")):
            with self.subTest(причина):
                так, чому = self.гонка(status=стан, conclusion=висновок)
                self.assertFalse(так, чому)
                self.assertIn(причина, чому)

    def test_повна_на_тій_самій_голові(self):
        п = self.після_чернетки()
        повні = [dict(з, id=з["id"] + 1, display_title=п["pr"]["title"])
                 for з in п["запуски"] if з["path"] == д.ОБОВЯЗКОВІ[0]]
        п["запуски"] += [dict(з, status="in_progress", conclusion=None) for з in повні]
        так, чому = self.рішення(п)
        self.assertFalse(так, чому)
        self.assertIn("ще йде", чому)
        п["запуски"][-len(повні):] = повні
        так, чому = self.рішення(п)
        self.assertTrue(так, чому)


class Процеси(unittest.TestCase):
    """Файли PR-процесів: що пропускає чернетка, чим позначено її запуск і чим запускається повна."""

    @classmethod
    def setUpClass(cls):
        cls.тексти = {}
        for ім_я in sorted(os.listdir(ПРОЦЕСИ)):
            if ім_я == os.path.basename(д.СИГНАЛ_САМОЗЛИТТЯ):
                continue
            with open(os.path.join(ПРОЦЕСИ, ім_я), encoding="utf-8") as ф:
                т = ф.read()
            if "\n  pull_request:\n" in т:
                cls.тексти[ім_я] = т

    @staticmethod
    def важкі(текст):
        jobs = re.split(r"(?m)^  ([\w-]+):\n", текст.split("\njobs:\n", 1)[1])
        return {ім_я for ім_я, тіло in zip(jobs[1::2], jobs[2::2])
                if re.search(r"(?m)^    if:.*github\.event\.pull_request\.draft != true", тіло)}

    def test_коротка_частина(self):
        self.assertEqual({ім_я: self.важкі(т) for ім_я, т in self.тексти.items()}, ВАЖКІ)

    def test_позначка_й_повна_після_зняття_чернетки(self):
        for ім_я, текст in self.тексти.items():
            if not ВАЖКІ.get(ім_я):
                continue
            with self.subTest(ім_я):
                self.assertIn("\n    types: [opened, synchronize, reopened, ready_for_review]\n", текст)
                назва = re.search(r"(?m)^run-name: >-\n((?:  .*\n)+)", текст)
                self.assertIsNotNone(назва)
                self.assertEqual(
                    " ".join(р.strip() for р in назва[1].splitlines()),
                    "${{ github.event.pull_request.draft && format('" + д.КОРОТКА
                    + " · {0}', github.event.pull_request.title) || '' }}")

    def test_коротка_не_скасовує_повну(self):
        # Два запуски однієї голови (пуш у чернетку й зняття чернетки) — у різних групах concurrency.
        суфікс = "format('{0}{1}', github.ref, github.event.pull_request.draft && '-чернетка' || '')"
        for ім_я, текст in self.тексти.items():
            if not ВАЖКІ.get(ім_я):
                continue
            with self.subTest(ім_я):
                self.assertRegex(текст, r"(?m)^concurrency:\n  group: .*" + re.escape(суфікс))

    def test_новий_коміт_скасовує_попередній_запуск_гілки(self):
        for ім_я, текст in self.тексти.items():
            with self.subTest(ім_я):
                self.assertRegex(
                    текст, r"(?m)^concurrency:\n  group: .*github\.ref.*\n"
                           r"  cancel-in-progress: (true|\$\{\{ github\.event_name == 'pull_request' \}\})$")
                # Job з `always()` після скасування запуску все одно стає в чергу за машиною.
                self.assertNotRegex(текст, r"(?m)^    if:.*\balways\(\)")


if __name__ == "__main__":
    unittest.main()
