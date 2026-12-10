# -*- coding: utf-8 -*-
"""Тест хука `.claude/хуки/дотримання_диспетчера.py` (наряд Хук-дотримання-диспетчера-цитати).

python3 джерела/прилади/тест_хук_дотримання_диспетчера.py [-v]      # з кореня репозиторію

(а) кожна цитата хука (`ЦИТАТИ`) — підрядок названого розділу чинного файла договору на поточному дереві;
(б) стенд: транскрипт із добою роботи (проміжки між записами понад годину — простій — не лічаться) без листа «ДИСПЕТЧЕР ПЕРЕДАЧА» — нагадування на кожному Stop, не частіше за раз
    на годину, а не раз на транскрипт;
(в) лист `send_message` на адресу «попередній — <id>» чи «передає: <id>» з рядка «диспетчер» хук не відхиляє.
"""
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta

ТУТ = os.path.dirname(os.path.abspath(__file__))
КОРІНЬ = os.path.normpath(os.path.join(ТУТ, "..", ".."))
ХУК = os.path.join(КОРІНЬ, ".claude", "хуки")
sys.path.insert(0, ХУК)
хук = importlib.import_module("дотримання_диспетчера")

Я, ПОПЕРЕДНІЙ, ПЕРЕДАЄ, МЕНЕДЖЕР, ЧУЖА = "session_AAA1", "session_BBB2", "session_CCC3", "session_MMM4", "session_ZZZ9"
СТАН = (f"| роль | адреса | коли | кому |\n|---|---|---|---|\n"
        f"| диспетчер | {Я} (ДИСПЕТЧЕР-32; попередній — {ПОПЕРЕДНІЙ}; передає: {ПЕРЕДАЄ}) | 2026-11-26 | усі |\n"
        f"| менеджер | {МЕНЕДЖЕР} (Fable) | 2026-11-26 | диспетчер |\n")


def пробіли(т):
    return re.sub(r"\s+", " ", т)


def розділ(файл, назва):
    """Текст розділу `## <назва>` до наступного `## ` (None — розділу нема)."""
    with open(os.path.join(КОРІНЬ, файл), encoding="utf-8") as ф:
        частини = re.split(r"(?m)^## ", ф.read())
    for ч in частини[1:]:
        if ч.splitlines()[0].strip() == назва:
            return пробіли(ч)
    return None


class Цитати(unittest.TestCase):
    def test_кожна_цитата_є_в_розділі_договору(self):
        впали = []
        for ключ, (файл, назва, текст) in хук.ЦИТАТИ.items():
            тіло = розділ(файл, назва)
            if тіло is None:
                впали.append(f"{ключ}: у {файл} нема розділу «{назва}»")
            elif пробіли(текст) not in тіло:
                впали.append(f"{ключ}: текст не є підрядком «{назва}» у {файл}")
        self.assertEqual(впали, [], "\n" + "\n".join(впали))


class Стенд(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.тека, "аудит"))
        with open(os.path.join(self.тека, "аудит", "СТАН.md"), "w", encoding="utf-8") as ф:
            ф.write(СТАН)
        self.стан = os.path.join(self.тека, "стан")

    def транскрипт(self, початок, листи=(), до="2026-11-26T10:00:00Z", крок=timedelta(minutes=30)):
        """Записи щокроку від `початок` до `до` (крок ≤ години — сесія працює)."""
        шлях = os.path.join(self.тека, "т.jsonl")
        записи, т, кінець = [], datetime.fromisoformat(початок.replace("Z", "+00:00")), datetime.fromisoformat(до.replace("Z", "+00:00"))
        while т <= кінець:
            записи.append({"type": "assistant", "timestamp": т.strftime("%Y-%m-%dT%H:%M:%SZ"),
                           "message": {"content": [], "stop_reason": "end_turn"}})
            т += крок
        for кому, текст in листи:
            записи.append({"type": "assistant", "timestamp": початок, "message": {"content": [
                {"type": "tool_use", "name": хук.ІМ_ЛИСТ, "input": {"session_id": кому, "message": текст}}]}})
        with open(шлях, "w", encoding="utf-8") as ф:
            ф.write("\n".join(json.dumps(з, ensure_ascii=False) for з in записи) + "\n")
        return шлях

    def запуск(self, вхід, зараз):
        середовище = dict(os.environ, CLAUDE_PROJECT_DIR=self.тека, ДОТРИМАННЯ_ТЕКА=self.стан,
                          ДОТРИМАННЯ_ЗАРАЗ=зараз, CLAUDE_CODE_REMOTE_SDK_URL=f"https://x/sessions/cse_{Я[8:]}")
        р = subprocess.run([sys.executable, "-X", "utf8", os.path.join(ХУК, "дотримання_диспетчера.py")],
                           input=json.dumps(вхід), capture_output=True, text=True, env=середовище, timeout=60)
        return json.loads(р.stdout) if р.stdout.strip() else None

    def stop(self, шлях, зараз):
        return self.запуск({"transcript_path": шлях, "cwd": self.тека}, зараз)

    def test_нагадування_про_передачу_щогодини_а_не_раз(self):
        т = self.транскрипт("2026-11-20T00:00:00Z")
        перший = self.stop(т, "2026-11-26T10:00:00Z")
        self.assertIsNotNone(перший)
        self.assertIn("«ДИСПЕТЧЕР ПЕРЕДАЧА»", перший["reason"])
        self.assertIsNone(self.stop(т, "2026-11-26T10:20:00Z"), "у межах години — одне")
        self.assertIsNone(self.stop(т, "2026-11-26T10:59:00Z"), "у межах години — одне")
        self.assertIsNotNone(self.stop(т, "2026-11-26T11:01:00Z"), "понад годину — знову")
        self.assertIsNotNone(self.stop(т, "2026-11-26T12:30:00Z"), "понад годину — знову")

    def test_до_доби_й_після_листа_нагадування_нема(self):
        self.assertIsNone(self.stop(self.транскрипт("2026-11-26T01:00:00Z"), "2026-11-26T10:00:00Z"))
        т = self.транскрипт("2026-11-20T00:00:00Z", [(МЕНЕДЖЕР, "ДИСПЕТЧЕР ПЕРЕДАЧА #1 гілка")])
        self.assertIsNone(self.stop(т, "2026-11-26T10:00:00Z"))

    def test_простій_у_вік_не_лічиться(self):
        перша = self.транскрипт("2026-11-20T00:00:00Z", до="2026-11-20T12:00:00Z")
        with open(перша, encoding="utf-8") as ф:
            стара = ф.read()
        друга = self.транскрипт("2026-11-26T02:00:00Z", до="2026-11-26T10:00:00Z")
        with open(друга, "a", encoding="utf-8") as ф:
            ф.write(стара)
        # 12 + 8 = 20 год роботи, між ними майже шість діб простою
        self.assertIsNone(self.stop(друга, "2026-11-26T10:00:00Z"), "20 год роботи й шість діб простою — не доба")
        третя = self.транскрипт("2026-11-25T08:00:00Z", до="2026-11-26T10:00:00Z")
        with open(третя, "a", encoding="utf-8") as ф:
            ф.write(стара)
        self.assertIsNotNone(self.stop(третя, "2026-11-26T10:00:00Z"), "26 + 12 год роботи — понад добу")

    def з_відмовами(self, робота, відмов_годин):
        """`робота` год звичайних записів, далі щогодинні пари «пульс — відмова квоти» (записаний формат CLI)."""
        шлях = self.транскрипт("2026-11-08T00:00:00Z", до=(datetime(2026, 11, 8) + робота).strftime("%Y-%m-%dT%H:%M:%SZ"))
        т = datetime(2026, 11, 8) + робота
        with open(шлях, "a", encoding="utf-8") as ф:
            for _ in range(відмов_годин):
                т += timedelta(hours=1)
                for зсув, запис in ((0, {"type": "user", "message": {"role": "user", "content": "ПУЛЬС"}}),
                                    (2, {"type": "assistant", "isApiErrorMessage": True, "error": "rate_limit",
                                         "message": {"model": "<synthetic>", "stop_reason": "stop_sequence", "content": [
                                             {"type": "text", "text": "You've hit your weekly limit · resets Dec 10, 12am (UTC)"}]}})):
                    запис["timestamp"] = (т + timedelta(seconds=зсув)).strftime("%Y-%m-%dT%H:%M:%SZ")
                    ф.write(json.dumps(запис, ensure_ascii=False) + "\n")
        return шлях, т

    def test_відмови_квоти_у_вік_не_лічаться(self):
        шлях, кінець = self.з_відмовами(timedelta(hours=7), 33)
        зараз = (кінець + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        вік = хук.робочий_вік(шлях, datetime.fromisoformat(зараз.replace("Z", "+00:00")))
        self.assertLess(вік, timedelta(hours=9), f"7 год роботи + 33 год відмов квоти, а вік {вік}")
        self.assertIsNone(self.stop(шлях, зараз), "вік ≈7 год — нагадування нема")

    def test_та_сама_доба_звичайної_роботи_нагадує(self):
        шлях = self.транскрипт("2026-11-08T00:00:00Z", до="2026-11-09T16:00:00Z")
        self.assertIsNotNone(self.stop(шлях, "2026-11-09T16:05:00Z"), "40 год звичайної роботи — нагадування є")

    def test_лист_попередникові_й_наступникові_без_відмови(self):
        for кому in (ПОПЕРЕДНІЙ, ПЕРЕДАЄ):
            вхід = {"tool_name": хук.ІМ_ЛИСТ, "tool_input": {"session_id": кому, "message": f"НОВИЙ ДИСПЕТЧЕР: {Я}"}}
            self.assertIsNone(self.запуск(вхід, "2026-11-26T10:00:00Z"), кому)

    def test_лист_чужій_сесії_відхиляється(self):
        вхід = {"tool_name": хук.ІМ_ЛИСТ, "tool_input": {"session_id": ЧУЖА, "message": "привіт"}}
        р = self.запуск(вхід, "2026-11-26T10:00:00Z")
        self.assertEqual(р["hookSpecificOutput"]["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main()
