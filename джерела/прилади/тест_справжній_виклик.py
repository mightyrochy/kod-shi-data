"""Голови PR із записом, без запису й зі старим кодом на справжніх Git-об'єктах."""

import base64
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import документ_без_коду as злиття
import справжній_виклик as прилад

ПІДКАЗКА = "джерела/ядро/дані/запити.json"
ЗАПИТ_РОЗМОВИ = "джерела/ядро/запит.py"
ЕКРАН = "джерела/показ/екран/кольори.js"
ЧИТАЧ_КАТАЛОГУ = "джерела/ядро/запис.py"
МІТКИ_КАТАЛОГУ = "джерела/ядро/дані/мітки_речі.json"
ВІДТІНКИ = "джерела/ядро/дані/відтінки.json"
СЦЕНА = "б1_концерт_стримано"
АВТОР = {"id": 100, "login": злиття.АВТОР}


class GitHub:
    """Емулює форму API, читаючи дані про голову та обміни з тестового дерева Git."""

    р = злиття.РЕПОЗИТОРІЙ

    def __init__(self, git, номер, sha, зміни, коментарі=()):
        self.git = git
        self.зміни, self.коментарі = зміни, коментарі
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
        """Повертає метадані Git для точного SHA голови."""
        _, _, номер = шлях.rpartition("/")
        if метод == "PUT":
            raise AssertionError("запит на злиття до перевірки доказу")
        if "/pulls/" in шлях:
            return 200, self.pr, ""
        if "/git/commits/" in шлях:
            return 200, {"tree": {"sha": self.git("rev-parse", f"{номер}^{{tree}}")}}, ""
        if "/git/trees/" in шлях:
            вузли = []
            for рядок in filter(None, self.git("ls-tree", "-z", "-l", номер).strip("\0").split("\0")):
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
    """Будує незалежні голови PR і main для локального приладу та сторожа."""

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
        self.git("update-ref", "refs/remotes/origin/main", self.коміт("база"))
        self.git("switch", "-qc", "codex/test")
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

    def команда(self, *аргументи):
        """Запускає прилад у тестовій робочій копії як на ноутбуці."""
        return subprocess.check_output([sys.executable, прилад.__file__, *аргументи], cwd=self.корінь,
                                       encoding="utf-8").strip()

    def з_обміном(self, номер, код, *, модель="локальна-модель", сцена=СЦЕНА, зміни=(ПІДКАЗКА,)):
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
        return self.API(номер, голова, (*зміни, опис, обмін), [коментар])

    def перевірка(self, api, очікуваний, причина):
        """Перевіряє вердикт сторожа, якого викликає самозлиття."""
        вердикт, повідомлення = злиття._виклик.перевірити(api, api.pr, api.зміни)
        self.assertIs(вердикт, очікуваний, повідомлення)
        if причина:
            self.assertIn(причина, повідомлення)
        else:
            self.assertEqual(повідомлення, "")

    def test_без_запису(self):
        api = self.API(1, self.нова_голова, (ПІДКАЗКА,))
        self.перевірка(api, False, "нема теки")

    def test_запис_на_голові(self):
        api = self.з_обміном(2, self.команда("--код"))
        self.assertNotEqual(api.pr["head"]["sha"], self.нова_голова)
        self.перевірка(api, True, "автор підтвердив")

    def test_запис_на_старому_коді(self):
        код = self.команда("--код")
        self.записати(ПІДКАЗКА, {"роль": "Нова версія"})
        self.коміт("правка завдання після виклику")
        self.assertNotEqual(self.команда("--код"), код)
        api = self.з_обміном(3, код)
        self.перевірка(api, False, "на старому коді")

    def test_злиття_main_зберігає_запис(self):
        код = self.команда("--код")
        api = self.з_обміном(15, код)
        self.git("switch", "-q", "main")
        self.записати(ЕКРАН, "// спільна зміна показу")
        self.git("update-ref", "refs/remotes/origin/main", self.коміт("нова база без модельних змін"))
        self.git("switch", "-q", "codex/test")
        self.git("merge", "--no-edit", "origin/main")
        api.pr["head"]["sha"] = self.git("rev-parse", "HEAD")
        self.assertEqual(self.команда("--код"), код)
        self.перевірка(api, True, "автор підтвердив")

    def test_немодельна_правка_гілки_зберігає_запис(self):
        код = self.команда("--код")
        api = self.з_обміном(16, код, зміни=(ПІДКАЗКА, ЕКРАН))
        self.записати(ЕКРАН, "// зміна показу в PR")
        api.pr["head"]["sha"] = self.коміт("правка показу після виклику")
        self.assertEqual(self.команда("--код"), код)
        self.перевірка(api, True, "автор підтвердив")

    def test_ноутбук_зі_збірки_і_сторож_дають_той_самий_відбиток(self):
        код = self.команда("--код")
        self.записати("index.html", "<!doctype html>")
        self.коміт("збірка для ноутбука")
        self.assertEqual(self.git("rev-parse", "HEAD^"), self.нова_голова)
        self.assertEqual(self.команда("--код"), код)
        self.git("switch", "-qc", "запис-з-голови", self.нова_голова)
        api = self.з_обміном(17, код)
        self.assertEqual(self.команда("--згода", "17"), api.коментарі[0]["body"])
        self.перевірка(api, True, "автор підтвердив")

    def test_без_зміни_модельного_контракту(self):
        self.git("switch", "-qc", "немодельна-правка", "origin/main")
        дані = "джерела/ядро/дані/добір.json"
        self.записати(дані, {"добір": []})
        self.записати(ЕКРАН, "// зміна показу")
        api = self.API(4, self.коміт("немодельна правка"), (дані, ЕКРАН))
        self.assertEqual(self.команда("--код"), "")
        self.перевірка(api, None, "")

    def test_лише_прохід_каталогу(self):
        self.записати(ЧИТАЧ_КАТАЛОГУ, 'Path(__file__).with_name("дані").joinpath("мітки_речі.json").open()')
        self.записати(МІТКИ_КАТАЛОГУ, {"мітки": {}})
        self.записати(ВІДТІНКИ, {"відтінки": []})
        голова = self.коміт("правка проходу каталогу")
        шляхи = (ЧИТАЧ_КАТАЛОГУ, МІТКИ_КАТАЛОГУ, ВІДТІНКИ)
        for зміни in [(шлях,) for шлях in шляхи] + [шляхи]:
            with self.subTest(зміни=зміни):
                self.перевірка(self.API(11, голова, зміни), None, "")

    def test_розмова_окремо_і_разом_з_каталогом_вимагає_запису(self):
        self.записати(ЗАПИТ_РОЗМОВИ, 'ЗАВДАННЯ = "Новий запит розмови"')
        self.записати(ЧИТАЧ_КАТАЛОГУ, 'Path(__file__).with_name("дані").joinpath("мітки_речі.json").open()')
        self.записати(МІТКИ_КАТАЛОГУ, {"мітки": {}})
        голова = self.коміт("правка розмови й проходу каталогу")
        self.перевірка(self.API(12, голова, (ЗАПИТ_РОЗМОВИ,)), False, "нема теки")
        api = self.API(13, голова, (ЗАПИТ_РОЗМОВИ, ЧИТАЧ_КАТАЛОГУ, МІТКИ_КАТАЛОГУ))
        self.перевірка(api, False, "нема теки")
        кандидат = {"номер": api.pr["number"], "голова": голова, "спосіб": "код"}
        злито, _, рядки = злиття.злити(api, [кандидат])
        self.assertEqual(злито, [])
        self.assertIn("нема теки", рядки[0])

    def test_інструкція_силуету(self):
        for шлях in ("джерела/ядро/силует.py", "джерела/ядро/дані/силует.json"):
            with self.subTest(шлях=шлях):
                self.перевірка(self.API(8, self.нова_голова, (шлях,)), False, "нема теки")

    def test_нове_джерело_виводиться_з_читача(self):
        self.git("switch", "-q", "main")
        self.записати("джерела/ядро/запит.py", 'Path(__file__).with_name("дані").joinpath("вказівки.json").open()')
        шлях = "джерела/ядро/дані/вказівки.json"
        self.записати(шлях, {"підказка": "до"})
        база = self.коміт("читач уже у базі")
        self.git("update-ref", "refs/remotes/origin/main", база)
        self.git("switch", "-qc", "дані-читача", база)
        self.записати(шлях, {"підказка": "після"})
        self.коміт("змінився лише JSON")
        код = self.команда("--код")
        api = self.з_обміном(9, код, зміни=(шлях,))
        self.перевірка(api, True, "автор підтвердив")
        self.записати(шлях, {"підказка": "змінилася після виклику"})
        api.pr["head"]["sha"] = self.коміт("ще раз змінився лише JSON")
        self.assertNotEqual(self.команда("--код"), код)
        self.перевірка(api, False, "на старому коді")

    def test_нову_сцену_додано_в_pr(self):
        сцена = "б1_нова_сцена"
        код = self.команда("--код")
        self.записати("аудит/проби/живі_сцени.txt", f"{СЦЕНА}|вхід сцени\n{сцена}|вхід нової сцени\n")
        api = self.з_обміном(10, код, сцена=сцена)
        self.перевірка(api, True, "автор підтвердив")

    def test_запис_сам_не_дає_згоди(self):
        api = self.з_обміном(5, self.команда("--код"))
        api.коментарі[0]["user"] = {"id": 101, "login": "інший"}
        self.перевірка(api, False, "нема «так» автора")
        кандидат = {"номер": api.pr["number"], "голова": api.pr["head"]["sha"], "спосіб": "код"}
        злито, _, рядки = злиття.злити(api, [кандидат])
        self.assertEqual(злито, [])
        self.assertIn("нема «так» автора", рядки[0])

    def test_заглушка(self):
        api = self.з_обміном(6, self.команда("--код"), модель="stub-rv6")
        self.перевірка(api, False, "нема успішного справжнього обміну")

    def test_згода_на_інше_дерево_запису(self):
        код = self.команда("--код")
        api = self.з_обміном(14, код)
        api.коментарі[0]["body"] = прилад.згода(код, "1" * 40)
        self.перевірка(api, False, "нема «так» автора")

    def test_перейменування_джерела(self):
        self.git("mv", ПІДКАЗКА, "нова_назва")
        self.коміт("перейменовано модельне джерело")
        код = self.команда("--код")
        api = self.з_обміном(7, код, зміни=("нова_назва",))
        api.зміни[0]["previous_filename"] = ПІДКАЗКА
        self.перевірка(api, True, "автор підтвердив")


if __name__ == "__main__":
    unittest.main()
