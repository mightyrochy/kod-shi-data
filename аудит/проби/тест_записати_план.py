"""Перевіряє передачу режимів із JSON-плану до CLI приладу без запуску моделей."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import записати_план as план
import записати_сцену as сцена


class ПеревіркаПлану(unittest.TestCase):
    """Звіряє режими, сумісність реєстру й відмову до будь-яких побічних дій."""

    def запуск(self, питання):
        """Запускає справжній CLI плану й приладу в режимі друку змінних."""
        with tempfile.TemporaryDirectory() as тека:
            тека = Path(тека)
            файл = тека / "ПЛАН.json"
            файл.write_text(json.dumps({"scenes": питання}, ensure_ascii=False), encoding="utf-8")
            вихід = тека / "запис"
            результат = subprocess.run([sys.executable, str(Path(план.__file__)), str(файл),
                "збірка", "кеш", str(вихід), "--лише-змінні"], capture_output=True, text=True, encoding="utf-8")
            self.assertFalse(вихід.exists(), "перевірка змінних створила теку прогону")
            return результат

    def test_режими_питань(self):
        """Повний шлях із фото доходить до приладу замість палітри реєстру."""
        for id_, режим, фото in (("ж4_робота", "повне +фото", "1"), ("ж1_свято_тріада", "повне", "0")):
            with self.subTest(id=id_):
                результат = self.запуск({id_: [{"pr": 3040, "question": f"питання → {режим} → ДО → краще"}]})
                self.assertEqual(результат.returncode, 0, результат.stderr)
                змінні = json.loads(результат.stdout)
                self.assertEqual((змінні["OTSINKA"], змінні["FOTO"]), ("0", фото))
                self.assertNotIn("DO", змінні)

    def test_без_режиму(self):
        """Питання без поля режиму зберігає палітру реєстру."""
        результат = self.запуск({"ж4_робота": [{"pr": 1, "question": "питання без режиму"}]})
        self.assertEqual(результат.returncode, 0, результат.stderr)
        self.assertEqual(json.loads(результат.stdout)["DO"], "palitra")

    def test_сцена_з_ходами_після_збирання(self):
        id_ = "ж3_мороз_зміна_з_чату"
        результат = self.запуск({id_: [{"pr": 5188, "question": "чи змінився образ? → повне → ДО → краще"}]})
        self.assertEqual(результат.returncode, 0, результат.stderr)
        змінні = json.loads(результат.stdout)
        self.assertEqual((змінні["SCENA"], змінні["DO"]), (id_, "kartky"))
        листи = json.loads(Path(змінні["ROZMOVA"]).read_text(encoding="utf-8"))
        self.assertEqual(len(листи), 3)
        self.assertTrue(all(лист["після_збирання"] and лист["вона"].strip() for лист in листи))

    def test_невідомий_режим_відмова_питання(self):
        """Питання з режимом, якого прилад не виконає, — відмова питання з PR і причиною; сцену пише решта її питань,
        а без них — режим реєстру (нічний 05.11: 11 таких питань забрали запис шести сцен)."""
        погане = {"pr": 3085, "question": "питання → невідоме → ДО"}
        результат = self.запуск({"ж4_робота": [погане, {"pr": 3086, "question": "п → повне → ДО"}], "ж1_свято_тріада": [погане]})
        self.assertEqual(результат.returncode, 0, результат.stderr)
        for id_ in ("ж4_робота", "ж1_свято_тріада"):
            self.assertIn(f"ВІДМОВА ПИТАННЯ {id_}: PR #3085", результат.stderr)
        self.assertIn("відмов сцени: 0 · відмов питання: 2", результат.stderr)
        декодер, текст = json.JSONDecoder(), результат.stdout
        перша, кінець = декодер.raw_decode(текст)
        друга, _ = декодер.raw_decode(текст, кінець + 1)
        self.assertEqual((перша["SCENA"], перша["OTSINKA"]), ("ж4_робота", "0"))
        self.assertNotIn("DO", перша)
        self.assertEqual((друга["SCENA"], друга["DO"]), ("ж1_свято_тріада", "palitra"))

    def test_змінні_режиму_з_питання(self):
        """Змінні, які стенд читає, доходять до приладу; довільна інструкція — відмова сцени."""
        фото = "аудит/проби/знімки/f142_ohliad_bella_pislia.jpg"
        результат = self.запуск({"ж4_робота": [{"pr": 1, "question": f"п → повне +фото (OTSINKA=0 FOTO_RECHI={фото}; руки 1–2) → ДО"}]})
        self.assertEqual(результат.returncode, 0, результат.stderr)
        змінні = json.loads(результат.stdout)
        self.assertEqual((змінні["FOTO"], змінні["OTSINKA"], змінні["FOTO_RECHI"]), ("1", "0", str(сцена.КОРІНЬ / фото)))
        результат = self.запуск({"ж4_робота": [{"pr": 2, "question": "п → повне, після перезбору каталогу → ДО"}]})
        self.assertIn("ВІДМОВА ПИТАННЯ ж4_робота: PR #2: Сцена ж4_робота: «після перезбору каталогу» — довільна інструкція",
                      результат.stderr)
        self.assertEqual(json.loads(результат.stdout)["DO"], "palitra")

    def test_файли_сцени(self):
        """Файл сцени — шлях від кореня репозиторію, стенду — абсолютний; ім'я без теки чи файлу нема — відмова сцени
        до старту, а не ENOENT стенда (нічний 05.11: ROZMOVA=R_*.json трьох сцен)."""
        результат = self.запуск({"ж4_робота_живіт": []})
        self.assertEqual(результат.returncode, 0, результат.stderr)
        self.assertEqual(json.loads(результат.stdout)["ROZMOVA"], str(сцена.КОРІНЬ / "аудит/перевірки/rozbir_0210/R_zhyvit.json"))
        результат = self.запуск({"ж4_робота": [{"pr": 3, "question": "п → повне, ROZMOVA=R_zhyvit.json → ДО"}]})
        self.assertIn("ВІДМОВА СЦЕНИ ж4_робота: Сцена ж4_робота: ROZMOVA=R_zhyvit.json — нема файлу", результат.stderr)
        self.assertEqual(результат.stdout, "")

    def test_присвоєння_змінних_у_режимі(self):
        """Присвоєння змінних у формах, яких розбір раніше не брав, — не довільний текст: «+ FOTO=1», змінна словами
        («приміряння», «сід 3») і «ЗМІННА=значення і ЗМІННА з реєстру»; решта тексту поряд лишається відмовою."""
        вхід = сцена.вхід_реєстру("ж1_оціни_образ_6б")
        змінні = сцена.змінні_режиму("ж1_оціни_образ_6б", "повне +фото, FOTO=1, OTSINKA=1; сцени стенда 6 і 6б, оцінка та приміряння", вхід)
        self.assertEqual((змінні["PRYMIRKA"], змінні["FOTO"], "OTSINKA" in змінні), ("1", "1", False))
        self.assertEqual(сцена.змінні_режиму("ж4_робота", "повне + FOTO=1", "")["FOTO"], "1")
        self.assertEqual(сцена.змінні_режиму("ж4_робота", "повне, OTSINKA=0, сід 3", "")["SEED"], "3")
        вхід = сцена.вхід_реєстру("ж1_робота_блуза_фото")
        сцена.змінні_режиму("ж1_робота_блуза_фото", "повне +фото, FOTO_RECHI=bluza.jpg і PASPORT із реєстру", вхід)
        for режим in ("повне +фото, FOTO_RECHI=bluza.jpg і PASPORT із реєстру; після карток виконати заміну речі", "повне, кілька фото і приміряння"):
            with self.assertRaisesRegex(ValueError, "довільна інструкція"):
                сцена.змінні_режиму("ж1_робота_блуза_фото", режим, вхід)

    def test_фото_сцени_з_теки_репозиторію(self):
        """Ім'я фото без теки (як у питанні PR `FOTO_RECHI=bluza.jpg`) знаходиться в `фото_сцен/` репозиторію без
        змінних середовища, і ця тека — раніше запасної: однойменне фото в `TEKA_FOTO_SCENY` її не підміняє."""
        очікуване = str(сцена.ТЕКА_ФОТО_СЦЕН / "bluza.jpg")
        with patch.dict("os.environ", {"TEKA_FOTO_SCENY": ""}):
            self.assertEqual(сцена.файли_сцени("ж1_робота_блуза_фото", {"FOTO_RECHI": "bluza.jpg"})["FOTO_RECHI"], очікуване)
        with tempfile.TemporaryDirectory() as тека:
            (Path(тека) / "bluza.jpg").write_bytes(b"x")
            with patch.dict("os.environ", {"TEKA_FOTO_SCENY": тека}):
                self.assertEqual(сцена.файли_сцени("ж1_робота_блуза_фото", {"FOTO_RECHI": "bluza.jpg"})["FOTO_RECHI"], очікуване)

    def test_фото_сцени_з_теки_ноутбука(self):
        """Файл, якого нема в репозиторії: відмова «нема файлу» до старту; є в запасній теці `TEKA_FOTO_SCENY` — старт."""
        змінні = lambda: {"FOTO_RECHI": "тест_лише_на_ноутбуці.jpg"}
        with patch.dict("os.environ", {"TEKA_FOTO_SCENY": ""}), self.assertRaisesRegex(ValueError, "нема файлу.*TEKA_FOTO_SCENY"):
            сцена.файли_сцени("ж1_робота_блуза_фото", змінні())
        with tempfile.TemporaryDirectory() as тека:
            (Path(тека) / "тест_лише_на_ноутбуці.jpg").write_bytes(b"x")
            with patch.dict("os.environ", {"TEKA_FOTO_SCENY": тека}):
                self.assertEqual(сцена.файли_сцени("ж1_робота_блуза_фото", змінні())["FOTO_RECHI"], str(Path(тека) / "тест_лише_на_ноутбуці.jpg"))
            with patch.dict("os.environ", {"TEKA_FOTO_SCENY": тека}), self.assertRaisesRegex(ValueError, "нема файлу"):
                сцена.файли_сцени("ж1_робота_блуза_фото", {"FOTO_RECHI": "іншого_нема.jpg"})

    def test_реєстр_файли_є(self):
        """Кожна файлова змінна реєстру веде до файлу в репозиторії, без запасної теки ноутбука `TEKA_FOTO_SCENY`."""
        нема = []
        for рядок in (сцена.КОРІНЬ / "аудит/проби/живі_сцени.txt").read_text(encoding="utf-8").splitlines():
            if рядок.startswith("#") or "|" not in рядок:
                continue
            id_ = рядок.split("|")[0]
            try:
                with patch.dict("os.environ", {"TEKA_FOTO_SCENY": ""}):
                    сцена.файли_сцени(id_, dict(о.partition("=")[::2] for о in рядок.split("|")[3].split() if "=" in о))
            except ValueError as причина:
                нема.append(f"{id_}: {причина}")
        self.assertEqual(нема, [])

    def test_реєстр_фото_у_тексті_має_змінну(self):
        """Клас дошки 14280: сцена, де текст жінки подає фото («Ось фото», «з фото»), має FOTO_RECHI у вході, і прилад
        без нього відмовляє до старту."""
        без_змінної = []
        for рядок in (сцена.КОРІНЬ / "аудит/проби/живі_сцени.txt").read_text(encoding="utf-8").splitlines():
            if рядок.startswith("#") or "|" not in рядок:
                continue
            поля = рядок.split("|")
            try:
                сцена.фото_без_змінної(поля[0], поля[2], dict(о.partition("=")[::2] for о in поля[3].split() if "=" in о))
            except ValueError:
                без_змінної.append(поля[0])
        self.assertEqual(без_змінної, [])
        for id_ in ("ж4_робота_спідниця_фото", "ж4_робота_бежева_блузка_фото"):
            self.assertTrue(Path(сцена.сцена_реєстру(id_)["змінні"]["FOTO_RECHI"]).is_file())
        with self.assertRaisesRegex(ValueError, "FOTO_RECHI"):
            сцена.фото_без_змінної("х", "Ось фото моєї сумки", {})
        сцена.фото_без_змінної("х", "робочий день в офісі", {})

    def test_ci_рядок_збігається_з_планом(self):
        """CI-розбір рядка й план дають однакову відповідь на ті самі питання."""
        import режими_рядків_pr as ci
        for режим, вада in (("повне, OTSINKA=0, руки 1–4", False), ("повне, після перезбору", True), ("невідоме", True)):
            питання = {"pr": 1, "question": f"п → {режим} → ДО"}
            try:
                план.режим_питань("ж4_робота", [питання]); відмова = False
            except ValueError:
                відмова = True
            self.assertEqual(відмова, вада)
            self.assertEqual(bool(ci.перевірити([{"id": "ж4_робота", "question": питання["question"]}])[0][2]), вада)

    def test_одна_сцена_на_кілька_питань(self):
        """Один запис покриває палітру, повне з фото й оцінку різних PR."""
        режими = ("палітра", "повне", "повне +фото", "оцінка")
        питання = [{"pr": 1, "question": f"питання → {режим} → ДО"} for режим in режими]
        результат = self.запуск({"ж4_робота": питання})
        self.assertEqual(результат.returncode, 0, результат.stderr)
        змінні = json.loads(результат.stdout)
        self.assertEqual(змінні["FOTO"], "1")
        self.assertNotIn("DO", змінні)
        self.assertNotIn("OTSINKA", змінні)

    def test_коментар_несе_її_слова_з_питання(self):
        """Режим «коментар» бере слова коментаря з питання (оцінка a215f192, №28–30): стенд отримує KOMENT=1 і KOMENT_TEKST;
        три питання сцени з тими самими словами — один коментар; різні слова й питання без слів — відмова з назвою питання."""
        питання = "після коментаря «пальто я б прибрала» на мінус дванадцять збір приносить інше пальто, а міді-сукні лишаються? → коментар → ДО → краще"
        результат = self.запуск({"ж8_мороз_тепло": [{"pr": n, "question": питання} for n in (4070, 4031, 4092)]})
        self.assertEqual(результат.returncode, 0, результат.stderr)
        змінні = json.loads(результат.stdout)
        self.assertEqual((змінні["DO"], змінні["KOMENT"], змінні["KOMENT_TEKST"]), ("koment", "1", "пальто я б прибрала"))
        результат = self.запуск({"ж8_мороз_тепло": [{"pr": 1, "question": питання}, {"pr": 2, "question": питання.replace("пальто я б", "куртку я б")}]})
        self.assertIn("різні слова коментаря", результат.stderr)
        результат = self.запуск({"ж8_мороз_тепло": [{"pr": 3, "question": "питання без цитати → коментар → ДО → краще"}]})
        self.assertIn("ВІДМОВА ПИТАННЯ ж8_мороз_тепло: PR #3: питання «питання без цитати» у режимі «коментар», а її слів у лапках", результат.stderr)
        self.assertNotIn("KOMENT_TEKST", результат.stdout)   # відмовлене питання не стає тихим типовим коментарем

    def test_слова_коментаря_з_комами_й_режим_розмови_з_ходами(self):
        """Слова з комами не ламаються об розбір частин режиму; «розмова «хід» «хід»» дає ходи стенду JSON-масивом."""
        змінні = сцена.змінні_режиму("ж8_мороз_тепло", "коментар «взуття не моє, хочу без каблука (і без принта)», FOTO=1", "")
        self.assertEqual(змінні["KOMENT_TEKST"], "взуття не моє, хочу без каблука (і без принта)")
        змінні = сцена.змінні_режиму("ж1_палітра_й_образи_з_розмови", "розмова «Покажи мої образи» «Відкрий останній»", "OTSINKA=0")
        self.assertEqual((змінні["DO"], json.loads(змінні["ROZMOVA_HODY"])), ("rozmova", ["Покажи мої образи", "Відкрий останній"]))
        with self.assertRaises(ValueError):
            сцена.змінні_режиму("ж4_робота", "повне «слова»", "")
        with self.assertRaises(ValueError):
            сцена.змінні_режиму("ж4_робота", "коментар «раз» «два»", "")
        питання = [{"pr": 1, "question": "п → розмова «хід один» «хід два» → ДО"}, {"pr": 2, "question": "п → розмова «хід два» «хід три» → ДО"}]
        self.assertEqual(план.режим_питань("ж1_палітра_й_образи_з_розмови", питання), "розмова «хід один» «хід два» «хід три»")
        результат = self.запуск({"ж1_палітра_й_образи_з_розмови": питання})
        self.assertEqual(json.loads(результат.stdout)["ROZMOVA_HODY"], '["хід один", "хід два", "хід три"]')

    def test_сцена_оцінки_не_вимикається_режимом_питання(self):
        """Режим питання «повне +фото» не вимикає сцен 6 і 6б, яких вимагає реєстр (оцінка a215f192, №17: ж1_оціни_образ_6б ішла з
        OTSINKA=0); явне OTSINKA=0 у режимі питання лишається, а сцени без вимоги реєстру бачать OTSINKA=0, як доти."""
        результат = self.запуск({"ж1_оціни_образ_6б": [{"pr": 4277, "question": "картка оцінки → повне +фото → ДО → краще"}]})
        self.assertEqual(результат.returncode, 0, результат.stderr)
        змінні = json.loads(результат.stdout)
        self.assertNotIn("OTSINKA", змінні)
        self.assertEqual(змінні["FOTO"], "1")
        self.assertEqual(план.режим_питань("ж1_оціни_образ_6б", [{"pr": 1, "question": "п → повне +фото → ДО"}]), "повне +фото (стенд: сцени 6 і 6б)")
        self.assertEqual(сцена.змінні_режиму("ж1_оціни_образ_6б", "повне +фото, OTSINKA=0", "", "повне +фото (стенд: сцени 6 і 6б)")["OTSINKA"], "0")
        self.assertEqual(сцена.змінні_режиму("ж4_робота", "повне", "", "повне")["OTSINKA"], "0")

    def test_ci_рядок_коментаря(self):
        """Рядок ЖИВИЙ ПІСЛЯ з режимом «коментар» без слів у питанні — вада рядка з назвою питання, зі словами — придатний."""
        import режими_рядків_pr as ci
        без = ci.перевірити([{"id": "ж8_мороз_тепло", "question": "питання без слів → коментар → ДО → краще"}])[0]
        self.assertIn("коментар", без[2])
        зі = ci.перевірити([{"id": "ж8_мороз_тепло", "question": "після «пальто я б прибрала» збір → коментар → ДО → краще"}])[0]
        self.assertIsNone(зі[2])
        self.assertEqual(зі[1], "коментар «пальто я б прибрала»")


    def test_послідовний_запуск_і_журнал(self):
        """Запускач передає режим аргументом, завершує всі сцени й зберігає червоний код."""
        with tempfile.TemporaryDirectory() as тека:
            тека = Path(тека)
            файл = тека / "ПЛАН.json"
            файл.write_text(json.dumps({"scenes": {"ж4_робота": [
                {"pr": 3040, "question": "питання → повне +фото → ДО"}], "ж1_свято_тріада": []}}), encoding="utf-8")
            вихід = тека / "запис"
            with patch.object(sys, "argv", ["записати_план", str(файл), "збірка", "кеш", str(вихід)]), \
                    patch.object(план.subprocess, "run", side_effect=[subprocess.CompletedProcess([], 1), subprocess.CompletedProcess([], 0)]) as запуск:
                self.assertEqual(план.виконати(), 1)
            self.assertEqual(запуск.call_count, 2)
            self.assertEqual(запуск.call_args_list[0].args[0][-2:], ["--режим", "повне +фото"])
            self.assertNotIn("--режим", запуск.call_args_list[1].args[0])
            записи = [json.loads(рядок) for рядок in (вихід / "done.txt").read_text(encoding="utf-8").splitlines()]
            self.assertEqual([запис["rc"] for запис in записи], [1, 0])


class ПеревіркаДереваСтенда(unittest.TestCase):
    """Стенд іде з живого шляху штампа сторінки: дерево новіше за штамп — живий шлях штампа з git у тимчасову теку."""

    def test_дерево_штампа(self):
        with tempfile.TemporaryDirectory() as тека:
            корінь = Path(тека) / "репо"

            def git(*а):
                return subprocess.run(["git", *а], cwd=корінь, check=True, capture_output=True, text=True).stdout.strip()

            def писати(шлях, текст):
                (корінь / шлях).parent.mkdir(parents=True, exist_ok=True)
                (корінь / шлях).write_text(текст, encoding="utf-8")

            корінь.mkdir()
            git("init", "-q", "-b", "main")
            git("config", "user.email", "проба@local"); git("config", "user.name", "проба")
            писати("джерела/код.py", "А = 1\n")
            писати("аудит/проби/рв6_стенд.js", "require('./модуль.js');\n")
            писати("аудит/проби/модуль.js", "// 1\n")
            писати("аудит/проби/жінки/ж1.json", "{}\n")
            писати("аудит/проби/архів/великий.txt", "не живий шлях\n")
            git("add", "-A"); git("commit", "-qm", "штамп")
            штамп = git("rev-parse", "HEAD")
            with patch.object(сцена, "КОРІНЬ", корінь):
                self.assertEqual(сцена.корінь_стенда(штамп, "node", Path(тека) / "с0"), (корінь, []), "дерево = штамп")
                писати("джерела/код.py", "А = 2\n")
                git("commit", "-qam", "продукт після штампа")
                писати("аудит/проби/модуль.js", "// 2, не закомічено\n")
                стенд, зміни = сцена.корінь_стенда(штамп, "node", Path(тека) / "с1")
                self.assertEqual(зміни, ["аудит/проби/модуль.js", "джерела/код.py"])
                self.assertEqual(стенд, Path(тека) / "с1")
                for шлях in ("джерела/код.py", "аудит/проби/модуль.js", "аудит/проби/рв6_стенд.js", "аудит/проби/жінки/ж1.json"):
                    self.assertEqual((стенд / шлях).read_text(encoding="utf-8"), git("show", f"{штамп}:{шлях}") + "\n", шлях)
                self.assertFalse((стенд / "аудит/проби/архів").exists(), "теки-архіви проб не викладаються")


if __name__ == "__main__":
    unittest.main()
