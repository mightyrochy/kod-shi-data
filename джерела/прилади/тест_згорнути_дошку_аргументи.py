# -*- coding: utf-8 -*-
"""Тест розбору аргументів `згорнути_дошку.py`: `--help`/`-h`, невідомий аргумент, `--лише-перевірити` і згортання.

Перевіряє поведінку приладу запуском у тимчасовій теці (без читання тексту коду):
- `--help` і `-h` друкують довідку з шапки приладу, виходять з кодом 0 і не змінюють файлів на диску;
- невідомий прапорець чи позиційний аргумент дає помилку `argparse` (код 2) і не змінює файлів на диску;
- `--лише-перевірити` (з текою `аудит/дошка/` і без неї) зберігає звичний вивід і нічого не пише на диск;
- запуск без аргументів згортає файл у `аудит/БЕКЛОГ.md` і видаляє його з `аудит/дошка/`.
- справжній `git commit` звіряє через pre-commit підготовлений рядок дошки й перевіряє вибір окремого шляху.

Запуск: python3 джерела/прилади/тест_згорнути_дошку_аргументи.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ТУТ = os.path.dirname(os.path.abspath(__file__))
if ТУТ not in sys.path:
    sys.path.insert(0, ТУТ)
from запуск_python import запустити_python

ПРИЛАД = os.path.join(ТУТ, 'згорнути_дошку.py')
ПОЛЯ = os.path.join(ТУТ, 'дошка_поля.py')

ДОШКА_ПОЧАТОК = (
    '# Дошка\n\n'
    '| № | джерело | вага | статус | доказ | файли | команда |\n'
    '|---|---|---|---|---|---|---|\n'
    '| 1 | джерело 1 | низька | **ВІДКРИТО** · факт | доказ | файл | команда |\n'
    '| 2 | джерело 2 | низька | **ЗАКРИТО #7** · факт | доказ | файл | команда |\n'
)

НОВИЙ_РЯДОК = (
    '| 16997 | диспетчер · симптом '
    '<!-- дошка: дата=2026-11-21; рід=процес; попередник=ні; механізм=інше; корінь=жоден --> '
    '| середня | **ВІДКРИТО** · виявлено: диспетчер; внесено: давнє | доказ | файл | команда |\n'
)


def створити_пісочницю(з_файлом=True):
    """Створює тимчасову копію приладу з мінімальною дошкою й опційним файлом у `аудит/дошка/`."""
    тека = tempfile.mkdtemp(prefix='згорнути_дошку_аргументи_')
    прилади = os.path.join(тека, 'джерела', 'прилади')
    os.makedirs(прилади)
    шлях_приладу = os.path.join(прилади, 'згорнути_дошку.py')
    shutil.copy(ПРИЛАД, шлях_приладу)
    shutil.copy(ПОЛЯ, os.path.join(прилади, 'дошка_поля.py'))
    аудит = os.path.join(тека, 'аудит')
    os.makedirs(аудит)
    дошка = os.path.join(аудит, 'БЕКЛОГ.md')
    with open(дошка, 'w', encoding='utf-8') as ф:
        ф.write(ДОШКА_ПОЧАТОК)
    файл_дошки = os.path.join(аудит, 'дошка', 'гілка.md')
    if з_файлом:
        os.makedirs(os.path.dirname(файл_дошки))
        with open(файл_дошки, 'w', encoding='utf-8') as ф:
            ф.write(НОВИЙ_РЯДОК)
    return тека, шлях_приладу, дошка, файл_дошки


class АргументиЗгорнутиДошку(unittest.TestCase):
    """Перевіряє CLI-аргументи `згорнути_дошку.py` у тимчасовій теці."""

    def _перевірити_без_запису(self, дошка, файл_дошки):
        """Звіряє, що дошка й файл у `аудит/дошка/` залишились побайтово незмінними."""
        with open(дошка, encoding='utf-8') as ф:
            self.assertEqual(ф.read(), ДОШКА_ПОЧАТОК)
        self.assertTrue(os.path.isfile(файл_дошки))
        with open(файл_дошки, encoding='utf-8') as ф:
            self.assertEqual(ф.read(), НОВИЙ_РЯДОК)

    def test_довідка(self):
        """`--help` і `-h` друкують довідку з шапки, дають код 0 і не чіпають файлів."""
        for прапорець in ('--help', '-h'):
            with self.subTest(прапорець=прапорець):
                тека, шлях_приладу, дошка, файл_дошки = створити_пісочницю(з_файлом=True)
                try:
                    р = запустити_python([sys.executable, шлях_приладу, прапорець],
                                         cwd=тека, capture_output=True, text=True)
                    self.assertEqual(р.returncode, 0, msg=р.stderr)
                    self.assertEqual(р.stderr, '')
                    self.assertIn('--лише-перевірити', р.stdout)
                    self.assertIn('ЗГОРТАННЯ ДОШКИ', р.stdout)
                    self.assertIn('ЗАПУСК', р.stdout)
                    self._перевірити_без_запису(дошка, файл_дошки)
                finally:
                    shutil.rmtree(тека, ignore_errors=True)

    def test_невідомий_аргумент(self):
        """Невідомий прапорець або позиційний аргумент дає код 2 і не згортає дошки."""
        for зайвий in ('--нема-такого', 'зайвий'):
            with self.subTest(аргумент=зайвий):
                тека, шлях_приладу, дошка, файл_дошки = створити_пісочницю(з_файлом=True)
                try:
                    р = запустити_python([sys.executable, шлях_приладу, зайвий],
                                         cwd=тека, capture_output=True, text=True)
                    self.assertEqual(р.returncode, 2)
                    self.assertEqual(р.stdout, '')
                    self.assertIn(зайвий, р.stderr)
                    self._перевірити_без_запису(дошка, файл_дошки)
                finally:
                    shutil.rmtree(тека, ignore_errors=True)

    def test_лише_перевірити(self):
        """`--лише-перевірити` зберігає чинний вивід (з текою й без неї) і нічого не пише."""
        тека, шлях_приладу, дошка, файл_дошки = створити_пісочницю(з_файлом=True)
        try:
            for прапорці_py in ([], ['-I']):
                with self.subTest(режим='з_файлом', прапорці_py=прапорці_py):
                    р = запустити_python([sys.executable, *прапорці_py, шлях_приладу, '--лише-перевірити'],
                                         cwd=тека, capture_output=True, text=True)
                    self.assertEqual(р.returncode, 0, msg=р.stderr)
                    self.assertEqual(р.stderr, '')
                    self.assertEqual(
                        р.stdout.strip(),
                        'файлів 1, згорнуто 1; нових рядків 1, замін 0, змін стану 0, вже було 0; помилок 0',
                    )
                    self._перевірити_без_запису(дошка, файл_дошки)
        finally:
            shutil.rmtree(тека, ignore_errors=True)

        тека, шлях_приладу, дошка, _ = створити_пісочницю(з_файлом=False)
        try:
            р = запустити_python([sys.executable, шлях_приладу, '--лише-перевірити'],
                                 cwd=тека, capture_output=True, text=True)
            self.assertEqual(р.returncode, 0, msg=р.stderr)
            self.assertEqual(р.stderr, '')
            self.assertEqual(р.stdout.strip(), 'аудит/дошка/ нема — нічого згортати')
            with open(дошка, encoding='utf-8') as ф:
                self.assertEqual(ф.read(), ДОШКА_ПОЧАТОК)
        finally:
            shutil.rmtree(тека, ignore_errors=True)

    def test_без_аргументів_згортає(self):
        """Без аргументів прилад згортає файл у дошку й видаляє його, як і раніше."""
        тека, шлях_приладу, дошка, файл_дошки = створити_пісочницю(з_файлом=True)
        try:
            р = запустити_python([sys.executable, шлях_приладу], cwd=тека, capture_output=True, text=True)
            self.assertEqual(р.returncode, 0, msg=р.stderr)
            self.assertEqual(р.stderr, '')
            self.assertEqual(
                р.stdout.strip(),
                'файлів 1, згорнуто 1; нових рядків 1, замін 0, змін стану 0, вже було 0; помилок 0',
            )
            self.assertFalse(os.path.exists(файл_дошки))
            with open(дошка, encoding='utf-8') as ф:
                згорнута = ф.read()
            self.assertIn(НОВИЙ_РЯДОК.strip(), згорнута)
        finally:
            shutil.rmtree(тека, ignore_errors=True)

    def test_застарілі_рядки(self):
        """Згортання розрізняє кінцевий стан, видалені прилади і живі рядки."""
        тека, шлях_приладу, дошка, _ = створити_пісочницю(з_файлом=False)
        self.addCleanup(shutil.rmtree, тека)
        корінь = Path(тека)
        прилади = корінь / 'джерела/прилади'
        (прилади / 'живий.py').touch()
        (прилади / 'старий.py').touch()  # локальний слід видаленого файлу
        subprocess.run(['git', 'init', '-q'], cwd=тека, check=True)
        subprocess.run(['git', 'add', 'джерела/прилади/живий.py'], cwd=тека, check=True)
        (прилади / 'живий.py').unlink()  # CI може пропустити файл у розрідженій копії
        рядки = {
            3: '| 3 | джерело <!-- дошка: рід=процес --> | мала | **ЗНЯТО** · замінено | — | — | — |\n',
            4: '| 4 | джерело <!-- дошка: рід=мірило --> | мала | **ВІДКРИТО** | — | `старий.py` | — |\n',
            5: '| 5 | джерело <!-- дошка: рід=видима --> | мала | **ВІДКРИТО** | — | `старий.py` | — |\n',
            6: '| 6 | джерело <!-- дошка: рід=процес --> | мала | **ВІДКРИТО** | — | `старий.py`, `живий.py` | — |\n',
            7: '| 7 | джерело <!-- дошка: рід=вимір --> | мала | **ВІДКРИТО** | — | — | — |\n',
            8: '| 8 | джерело | мала | **ВІДКРИТО** | — | `старий.py` | — |\n',
            9: '| 9 | джерело | мала | **ВІДКРИТО** · далі ПЕРЕНЕСЕНО | — | — | — |\n',
            10: '| 10 | джерело <!-- дошка: рід=вимір --> | мала | **ВІДКРИТО** | — | '
                'джерела/прилади/старий.py:27 | — |\n',
            11: '| 11 | джерело <!-- дошка: рід=процес --> | мала | **ВІДКРИТО** | — | `старий.py` | — |\n',
            12: '| 12 | джерело <!-- дошка: рід=процес --> | мала | **ЗНЯТОГО** прикладу нема | — | — | — |\n',
            13: '| 13 | старий шлях <!-- дошка: рід=мірило --> | мала | **ДУБЛЬ** | — | `старий.py` | — |\n',
            14: '| 14 | джерело давнього формату | мала | **ПЕРЕНЕСЕНО** | — | — | — |\n',
            15: '| 15 | захищена тема <!-- дошка: рід=процес --> | мала | **ЗАСТАРІЛО** | — | — | — |\n',
        }
        рядки = {н: р.replace(' -->', '; механізм=інше -->') for н, р in рядки.items()}
        дошка = Path(дошка)
        до = ДОШКА_ПОЧАТОК + ''.join(рядки.values())
        дошка.write_text(до, encoding='utf-8')
        архів = корінь / 'аудит/дошка_архів/застаріле.md'
        архів.parent.mkdir()
        архів_до = '# Застарілі рядки дошки\n\n| № | Джерело |\n|---|---|\n\n## Причини перенесення\n\n'
        архів.write_text(архів_до, encoding='utf-8')
        архів.with_name('залишено.md').write_text(
            '- **11.** Вада є в новому приладі.\n'
            '- **13.** Рядок про старий шлях збережено до Н7.\n'
            '- **15.** Тему несе інший корінь.\n',
            encoding='utf-8',
        )
        р = запустити_python([sys.executable, шлях_приладу, '--лише-перевірити'],
                             cwd=тека, capture_output=True, text=True)
        self.assertEqual(р.returncode, 0, р.stderr)
        self.assertEqual(дошка.read_text(encoding='utf-8'), до)
        self.assertEqual(архів.read_text(encoding='utf-8'), архів_до)
        р = запустити_python([sys.executable, шлях_приладу], cwd=тека, capture_output=True, text=True)
        self.assertEqual(р.returncode, 0, р.stderr)
        після = дошка.read_text(encoding='utf-8')
        архівоване = архів.read_text(encoding='utf-8')
        for номер in (3, 4, 10):
            self.assertNotIn(рядки[номер], після)
            self.assertIn(рядки[номер], архівоване)
            self.assertLess(архівоване.index(рядки[номер]), архівоване.index('## Причини перенесення'))
        for номер in (5, 6, 7, 8, 9, 11, 12, 13, 14, 15):
            self.assertIn(рядки[номер], після)
            self.assertNotIn(рядки[номер], архівоване)
        self.assertIn('- **3.** кінцевий стан: ЗНЯТО', архівоване)
        self.assertIn('- **4.** названих файлів нема: `старий.py`', архівоване)
        р = запустити_python([sys.executable, шлях_приладу], cwd=тека, capture_output=True, text=True)
        self.assertEqual(р.returncode, 0, р.stderr)
        self.assertEqual(архів.read_text(encoding='utf-8'), архівоване)

    def test_архівування_за_вироком(self):
        """Давній частковий рядок іде в застаріле лише за чинним вироком СТАРЕ."""
        тека, шлях_приладу, дошка, фрагмент = створити_пісочницю()
        self.addCleanup(shutil.rmtree, тека)
        дошка, фрагмент = Path(дошка), Path(фрагмент)
        вихідна = ДОШКА_ПОЧАТОК.replace('**ВІДКРИТО**', '**ЧАСТКОВО**')
        дошка.write_text(вихідна, encoding='utf-8')
        архів = дошка.parent / 'дошка_архів/застаріле.md'
        шлях_вироків = дошка.parent / 'звіти/розклад/вироки/старе.tsv'
        шлях_вироків.parent.mkdir(parents=True)
        шлях_вироків.write_text('1\tнизька\tСТАРЕ\tПідпис дає ядро.\n'
                               '1\tнизька\tНЕЯСНО\tПотрібен прогін.\n'
                               '2\tнизька\tСТАРЕ\tІнший рядок.\n', encoding='utf-8')
        subprocess.run(['git', 'init', '-q'], cwd=тека, check=True)
        subprocess.run(['git', 'add', 'аудит/звіти'], cwd=тека, check=True)
        шлях_вироків.unlink()  # Хук і розріджена копія читають вирок з індексу Git.

        стан = '**ПРОЯВ ЗНИК ІЗ КОДУ**'
        посилання = '../звіти/розклад/вироки/старе.tsv?plain=1#L'
        хід = f'стан 1: {стан} · [вирок 1]({посилання}1) · Підпис дає ядро.\n'
        команда = [sys.executable, шлях_приладу]
        випадки = (
            f'стан 1: {стан} · Підпис дає ядро.\n',
            хід.replace(' · Підпис дає ядро.', ''),
            хід.replace('вирок 1', 'вирок 2'),
            хід.replace('#L1', '#L2'),
            хід.replace('#L1', '#L3'),
            хід.replace('старе.tsv', 'відсутнє.tsv'),
        )
        for хибний_хід in випадки:
            with self.subTest(хід=хибний_хід):
                фрагмент.write_text(хід + хибний_хід, encoding='utf-8')
                р = запустити_python([*команда, '--лише-перевірити'], cwd=тека, capture_output=True, text=True)
                self.assertEqual(р.returncode, 1, р.stdout)
                self.assertIn(f'рядок 1: {стан[2:-2]}:', р.stderr)
                self.assertEqual(дошка.read_text(encoding='utf-8'), вихідна)
                self.assertFalse(архів.exists())

        р = запустити_python(команда, cwd=тека, capture_output=True, text=True)
        self.assertEqual(р.returncode, 1, р.stdout)
        self.assertEqual(фрагмент.read_text(encoding='utf-8'), хід + випадки[-1])
        self.assertEqual(дошка.read_text(encoding='utf-8'), вихідна)
        self.assertFalse(архів.exists())

        фрагмент.write_text(хід, encoding='utf-8')
        р = запустити_python([*команда, '--лише-перевірити'], cwd=тека, capture_output=True, text=True)
        self.assertEqual(р.returncode, 0, р.stderr)
        self.assertIn('до застарілих 1', р.stdout)
        self.assertEqual(дошка.read_text(encoding='utf-8'), вихідна)
        self.assertFalse(архів.exists())
        self.assertEqual(фрагмент.read_text(encoding='utf-8'), хід)

        р = запустити_python(команда, cwd=тека, capture_output=True, text=True)
        self.assertEqual(р.returncode, 0, р.stderr)
        self.assertNotIn('| 1 |', дошка.read_text(encoding='utf-8'))
        self.assertIn(хід.removeprefix('стан 1: ').strip(), архів.read_text(encoding='utf-8'))
        self.assertFalse(фрагмент.exists())
        self.assertNotIn('| 1 |', архів.with_name('закрито.md').read_text(encoding='utf-8'))

    def test_повернений_рядок_лишається_на_дошці(self):
        """Явно повернений рядок переживає повторне згортання й допускає новий кінцевий стан."""
        тека, шлях_приладу, дошка, фрагмент = створити_пісочницю(з_файлом=False)
        self.addCleanup(shutil.rmtree, тека)
        subprocess.run(['git', 'init', '-q'], cwd=тека, check=True)
        subprocess.run(['git', 'add', 'джерела'], cwd=тека, check=True)
        дошка, фрагмент = Path(дошка), Path(фрагмент)
        архів = дошка.parent / 'дошка_архів/застаріле.md'
        винятки = архів.with_name('залишено.md')
        рядок = ('| 3 | джерело <!-- дошка: рід=мірило; механізм=інше --> | мала '
                 '| **ВІДКРИТО** | — | `старий.py` | — |\n')
        дошка.write_text(ДОШКА_ПОЧАТОК + рядок, encoding='utf-8')

        def згорнути():
            """Запускає прилад у новому процесі й звіряє код виходу."""
            р = запустити_python([sys.executable, шлях_приладу], cwd=тека, capture_output=True, text=True)
            self.assertEqual(р.returncode, 0, р.stderr)

        згорнути()
        self.assertIn(рядок, архів.read_text(encoding='utf-8'))
        фрагмент.parent.mkdir()
        фрагмент.write_text('стан! 3: **ВІДКРИТО** · Ваду відтворено в іншому приладі.\n', encoding='utf-8')
        згорнути()
        повернений = рядок.replace('**ВІДКРИТО**', '**ВІДКРИТО** · Ваду відтворено в іншому приладі.')
        self.assertIn(повернений, дошка.read_text(encoding='utf-8'))
        self.assertFalse(фрагмент.exists())
        self.assertNotIn('| 3 |', архів.read_text(encoding='utf-8'))
        згорнути()
        self.assertIn(повернений, дошка.read_text(encoding='utf-8'))
        self.assertNotIn('| 3 |', архів.read_text(encoding='utf-8'))
        self.assertEqual(винятки.read_text(encoding='utf-8').count('- **3.**'), 1)

        фрагмент.write_text('стан 3: **ЗНЯТО** · Підтверджено усунення.\n', encoding='utf-8')
        згорнути()
        self.assertNotIn('| 3 |', дошка.read_text(encoding='utf-8'))
        self.assertIn('- **3.** кінцевий стан: ЗНЯТО', архів.read_text(encoding='utf-8'))
        self.assertNotIn('- **3.**', винятки.read_text(encoding='utf-8'))


    def test_коміт_дошки_читає_індекс_репозиторію(self):
        """Справжній хук приймає справний підготовлений рядок і відхиляє хибний."""
        тека, _, _, фрагмент = створити_пісочницю()
        self.addCleanup(shutil.rmtree, тека)
        фрагмент = Path(фрагмент)
        відносний = фрагмент.relative_to(тека).as_posix()
        хук = Path(тека) / '.githooks' / 'pre-commit'
        хук.parent.mkdir()
        shutil.copy(Path(ТУТ).parents[1] / '.githooks' / 'pre-commit', хук)

        def git(*аргументи, check=True):
            return subprocess.run(['git', *аргументи], cwd=тека, check=check, capture_output=True,
                                  text=True, encoding='utf-8')

        git('init', '-q')
        git('config', 'user.name', 'Тест хука')
        git('config', 'user.email', 'hook@example.org')
        git('config', 'commit.gpgsign', 'false')
        git('config', 'core.hooksPath', '.githooks')
        свідок = Path(тека) / 'джерела/прилади/живий.py'
        свідок.touch()
        git('add', '.githooks', 'джерела', 'аудит/БЕКЛОГ.md')
        git('commit', '-qm', 'База дошки')
        свідок.unlink()  # запис про файл лишився в індексі

        рядок = НОВИЙ_РЯДОК.replace('| доказ | файл | команда |', '| доказ | `джерела/прилади/живий.py` | команда |')
        фрагмент.write_text(рядок, encoding='utf-8')
        git('add', '--', відносний)
        хибний = рядок.replace('механізм=інше; ', '')
        фрагмент.write_text(хибний, encoding='utf-8')
        коміт = git('commit', '-m', 'Додано рядок дошки', check=False)
        self.assertEqual(коміт.returncode, 0, коміт.stderr)
        self.assertEqual(коміт.stderr, '')
        self.assertEqual(git('show', f'HEAD:{відносний}').stdout, рядок)
        self.assertEqual(фрагмент.read_text(encoding='utf-8'), хибний)

        git('add', '--', відносний)
        коміт = git('commit', '-m', 'Хибний рядок дошки', check=False)
        self.assertEqual(коміт.returncode, 1, коміт.stderr)
        self.assertIn(f'ПОМИЛКА {відносний}', коміт.stderr)
        self.assertIn('механізм', коміт.stderr)

        оновлений = рядок.replace('симптом', 'уточнений симптом')
        фрагмент.write_text(оновлений, encoding='utf-8')
        коміт = git('commit', '-m', 'Коміт одного шляху', '--', відносний, check=False)
        self.assertEqual(коміт.returncode, 0, коміт.stderr)
        self.assertEqual(коміт.stderr, '')
        self.assertEqual(git('show', f'HEAD:{відносний}').stdout, оновлений)


if __name__ == '__main__':
    unittest.main()
