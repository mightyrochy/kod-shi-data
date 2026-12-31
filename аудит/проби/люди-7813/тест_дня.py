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
                self.assertEqual(ж["імʼя"], л["ім'я"])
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

    def test_портрети_обох_статей(self):
        import міст_вхід
        import subprocess

        subprocess.run(["node", "-e", """
            const {відповідьЗадачі} = require('../види_речей.js');
            const промпти = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
            for (const стать of ['woman', 'man']) {
              const задача = відповідьЗадачі(JSON.parse(промпти[стать]));
              require('node:assert').strictEqual(задача, 'PORTRAIT_COLOURS', стать);
            }
        """], cwd=день.ТУТ, input=json.dumps(міст_вхід.промпти_кольору()), text=True, check=True)

    def test_одна_хвиля_для_пари_і_решти(self):
        import subprocess

        with TemporaryDirectory() as т, redirect_stdout(StringIO()):
            тека = Path(т) / "хвиля"
            день.підготувати(тека, 10)
            subprocess.run(["node", "-e", """
                const {вибрати, вхід} = require('./прогін.js');
                const assert = require('node:assert/strict');
                const тека = process.argv[1], план = require(тека + '/план.json');
                const пара = вибрати(план, '--пара'), решта = вибрати(план, '--решта');
                assert.deepEqual(пара.map(о => о.ід).sort(), ['жі1','чо1']);
                assert.equal(решта.length, 22);
                assert.deepEqual(new Set([...пара,...решта]), new Set(план));
                assert.throws(() => вибрати(план, '--пра'));
                assert.throws(() => вибрати(пара, '--решта'));
                for (const о of план) assert.equal(вхід(тека, о).DEN_7813, тека + '/' + о.ід);
            """, str(тека)], cwd=день.ТУТ, check=True)

class Хвиля(unittest.TestCase):
    def test_три_групи(self):
        from collections import Counter, defaultdict
        участь = defaultdict(set)
        with TemporaryDirectory() as т, redirect_stdout(StringIO()):
            for номер in range(10, 13):
                тека = Path(т) / str(номер)
                день.підготувати(тека, номер)
                групи = Counter()
                for л, п in день.склад(номер):
                    ід = л['ід']
                    д = json.loads(день.читати(тека / ід / 'день.json'))
                    self.assertIn('на цей день', д['оцінка'])
                    self.assertNotIn('вовна', день.профіль(л, п)['про_себе'].split('алергія на ')[-1].split('.')[0])
                    if л.get("новий"):
                        continue
                    група = д['кольори']['вибір']
                    участь[ід].add(група)
                    групи[л['стать'], група] += 1
                    if 'основу' in д['кольори']['слова']:
                        групи[л['стать'], 'пара'] += 1
                    слоти = {'чо1':'низ','чо2':'верх','жі1':'взуття','жі6':'верх','жі9':'верхній_шар'}
                    if ід in слоти:
                        self.assertEqual(д['заміна'], слоти[ід])
                for група in ('показаний','інший','словами'):
                    self.assertEqual(групи['чоловік', група], групи['жінка', група])
                    self.assertIn(групи['жінка', група], (3, 4))
                self.assertEqual((групи['чоловік','пара'], групи['жінка','пара']), (1,1))
        self.assertTrue(all(len(г) == 3 for г in участь.values()))
