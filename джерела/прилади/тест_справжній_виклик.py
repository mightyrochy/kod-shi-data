"""Голови PR із записом, без запису й зі старим кодом на справжніх Git-об'єктах."""

import base64
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import документ_без_коду as злиття
import справжній_виклик as прилад

ПІДКАЗКА = "джерела/ядро/дані/запити.json"
СЦЕНА = "б1_концерт_стримано"
АВТОР = {"id": 100, "login": злиття.АВТОР}


class GitHub:
    """Емулює форму API, читаючи дані про голову та обміни з тестового дерева Git."""

    р = злиття.РЕПОЗИТОРІЙ

    def __init__(self, git, номер, sha, зміни, коментарі=()):
        self.git = git
        self.зміни, self.коментарі, self.статуси = зміни, коментарі, []
        self.pr = {
            "number": номер, "head": {"sha": sha, "ref": "codex/test", "repo": {"full_name": self.р}},
            "base": {"ref": "main", "repo": {"full_name": self.р}}, "state": "open", "draft": False,
            "changed_files": len(зміни), "user": АВТОР, "title": "Мірило", "labels": [{"name": злиття.МІТКА}],
        }

    def усі(self, шлях, *, повністю=False):
        """Повертає файли PR та незалежні від дерева PR коментарі."""
        if шлях.endswith("/files"):
            return self.зміни
        if шлях.endswith("/comments") and повністю:
            return self.коментарі
        raise AssertionError(шлях)

    def запит(self, метод, шлях, тіло=None):
        """Повертає метадані Git і фіксує статус, опублікований для SHA голови."""
        _, _, номер = шлях.rpartition("/")
        if метод == "POST" and "/statuses/" in шлях:
            self.статуси.append((номер, тіло["state"]))
            return 201, {}, ""
        if метод == "PUT":
            raise AssertionError("запит на злиття до перевірки доказу")
        if "/pulls/" in шлях:
            return 200, self.pr, ""
        if "/git/commits/" in шлях:
            return 200, {"tree": {"sha": self.git("rev-parse", f"{номер}^{{tree}}")}}, ""
        if "/git/trees/" in шлях:
            вузли = []
            for рядок in self.git("ls-tree", "-z", "-l", номер).strip("\0").split("\0"):
                поля, назва = рядок.split("\t", 1)
                режим, вид, sha, розмір = поля.split()
                вузол = {"path": назва, "mode": режим, "sha": sha, "type": вид}
                if вид == "blob":
                    вузол["size"] = int(розмір)
                вузли.append(вузол)
            return 200, {"tree": вузли, "truncated": False}, ""
        if "/git/blobs/" in шлях:
            дані = base64.b64encode(self.git("cat-file", "blob", номер).encode("utf-8")).decode()
            return 200, {"content": дані, "encoding": "base64"}, ""
        raise AssertionError(шлях)


class Мірило(unittest.TestCase):
    """Будує три незалежні голови на основі одного зміненого завдання моделі."""

    def setUp(self):
        тека = tempfile.TemporaryDirectory()
        self.addCleanup(тека.cleanup)
        self.корінь = Path(тека.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Автор")
        self.git("config", "user.email", "author@example.org")
        self.записати(ПІДКАЗКА, {"роль": "Було"})
        self.записати("zhnyvarka/код.py", "pass")
        self.записати("аудит/проби/живі_сцени.txt", f"{СЦЕНА}|вхід сцени\n")
        self.коміт("база")
        self.записати(ПІДКАЗКА, {"роль": "Стало"})
        self.нова_голова = self.коміт("нова підказка")

    def git(self, *аргументи):
        """Виконує Git у тимчасовій копії."""
        return subprocess.check_output(["git", *аргументи], cwd=self.корінь, encoding="utf-8").rstrip("\n")

    def записати(self, шлях, дані):
        """Записує файл відносно кореня тестового репозиторію."""
        файл = self.корінь / шлях
        файл.parent.mkdir(parents=True, exist_ok=True)
        текст = json.dumps(дані, ensure_ascii=False) if isinstance(дані, dict) else дані
        файл.write_text(текст, encoding="utf-8")

    def коміт(self, назва):
        """Фіксує поточне дерево й повертає SHA голови."""
        self.git("add", "-A")
        self.git("commit", "-qm", назва)
        return self.git("rev-parse", "HEAD")

    def API(self, номер, голова, зміни=(), коментарі=()):
        """Готує фікстуру API з точною головою."""
        return GitHub(self.git, номер, голова, [{"filename": ш} for ш in зміни], коментарі)

    def відбиток(self, голова):
        """Читає відбиток коду з доведеного дерева."""
        api = self.API(1, голова)
        return прилад.відбиток_коду(прилад._дерево(api, self.git("rev-parse", f"{голова}^{{tree}}")))

    def з_обміном(self, номер, код, *, модель="локальна-модель", сцена=СЦЕНА):
        """Додає на гілку тестовий запис у форматі VIDPOVIDI та готує коментар автора."""
        тека = f"{прилад.ТЕКА}/{номер}"
        обмін = f"{тека}/{сцена}/VIDPOVIDI/обмін/00001.json"
        опис = f"{тека}/запис.json"
        self.записати(опис, {"код": код, "сцени": {сцена: "00001.json"}, "так": True})
        self.записати(обмін, {"версія": 1, "запит": {"model": модель, "messages": [{"content": "Завдання"}]},
                             "відповідь": {"status": 200, "headers": {"x-model": модель},
                                           "body": '{"content":[{"type":"text","text":"Відповідь"}]}'}})
        голова = self.коміт("запис")
        запис = self.git("rev-parse", f"{голова}:{тека}")
        коментар = {"id": 1, "updated_at": "2026-12-03T10:00:00Z", "user": АВТОР,
                    "body": прилад.згода(код, запис)}
        return self.API(номер, голова, (ПІДКАЗКА, опис, обмін), [коментар])

    def статус(self, api, очікуваний, причина):
        """Звіряє шлях від PR API до публікації статусу на точній голові."""
        вивід = io.StringIO()
        with patch.dict("os.environ", {"GITHUB_RUN_ID": "1"}), contextlib.redirect_stdout(вивід):
            self.assertEqual(злиття.статус_справжнього_виклику(api, api.pr["number"]), int(очікуваний == "failure"))
        очікування = [(api.pr["head"]["sha"], очікуваний)] if очікуваний else []
        self.assertEqual(api.статуси, очікування)
        self.assertIn(причина, вивід.getvalue())
        print(f"PR #{api.pr['number']} {очікуваний or 'мовчить'} — {вивід.getvalue().strip()}")

    def test_без_запису(self):
        api = self.API(1, self.нова_голова, (ПІДКАЗКА,))
        self.статус(api, "failure", "нема теки")

    def test_запис_на_голові(self):
        api = self.з_обміном(2, self.відбиток(self.нова_голова))
        self.assertNotEqual(api.pr["head"]["sha"], self.нова_голова)
        self.статус(api, "success", "автор підтвердив")

    def test_запис_на_старому_коді(self):
        api = self.з_обміном(3, self.відбиток("HEAD^"))
        self.статус(api, "failure", "на старому коді")

    def test_без_зміни_модельного_контракту(self):
        api = self.API(4, self.нова_голова, ("джерела/ядро/дані/добір.json", "джерела/показ/екран/кольори.js"))
        self.статус(api, None, "")

    def test_інструкція_силуету(self):
        for шлях in ("джерела/ядро/силует.py", "джерела/ядро/дані/силует.json"):
            with self.subTest(шлях=шлях):
                self.статус(self.API(8, self.нова_голова, (шлях,)), "failure", "нема теки")

    def test_нове_джерело_виводиться_з_читача(self):
        self.записати("джерела/ядро/запит.py", 'Path(__file__).with_name("дані").joinpath("вказівки.json").open()')
        шлях = "джерела/ядро/дані/вказівки.json"
        self.записати(шлях, {"підказка": "до"})
        self.коміт("читач уже у базі")
        self.записати(шлях, {"підказка": "після"})
        self.статус(self.API(9, self.коміт("змінився лише JSON"), (шлях,)), "failure", "нема теки")

    def test_нову_сцену_додано_в_pr(self):
        сцена = "б1_нова_сцена"
        self.записати("аудит/проби/живі_сцени.txt", f"{СЦЕНА}|вхід сцени\n{сцена}|вхід нової сцени\n")
        api = self.з_обміном(10, self.відбиток(self.нова_голова), сцена=сцена)
        self.статус(api, "success", "автор підтвердив")

    def test_запис_сам_не_дає_згоди(self):
        api = self.з_обміном(5, self.відбиток(self.нова_голова))
        api.коментарі[0]["user"] = {"id": 101, "login": "інший"}
        self.статус(api, "failure", "нема «так» автора")
        кандидат = {"номер": api.pr["number"], "голова": api.pr["head"]["sha"], "спосіб": "код"}
        злито, _, рядки = злиття.злити(api, [кандидат])
        self.assertEqual(злито, [])
        self.assertIn("нема «так» автора", рядки[0])

    def test_заглушка(self):
        api = self.з_обміном(6, self.відбиток(self.нова_голова), модель="stub-rv6")
        self.статус(api, "failure", "нема успішного справжнього обміну")

    def test_перейменування_джерела(self):
        api = self.API(7, self.нова_голова, ("нова_назва",))
        api.зміни[0]["previous_filename"] = ПІДКАЗКА
        self.статус(api, "failure", "нема теки")


if __name__ == "__main__":
    unittest.main()
