#!/usr/bin/env python3
"""Лише читання портрета сцени через міст (#7137, після #7147): Профіль → «Додати портрет» → portrait.jpg.
Драйвер пускає до моста один виклик (STELYA=1); решту сторінка дістає заглушкою.
Запуск з кореня репозиторію: python3 аудит/проби/Міст-сцена-7137/скрипти/портрет.py <зібраний index.html> <тека> [stub|real]"""
import json, os, subprocess, sys, time
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parents[4]
ДРАЙВЕР = КОРІНЬ / 'аудит/проби/Прогін-пачки-1219-хмара/Б-примірка-ПК1280/скрипти/драйвер.js'
ФОТО = КОРІНЬ / 'аудит/проби/Прохід-через-міст-2026-11-21/вхід/portrait.jpg'
ІНДЕКС, ТЕКА, РЕЖИМ = sys.argv[1], Path(sys.argv[2]).resolve(), (sys.argv[3:] or ['stub'])[0]
ТЕКА.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, INDEX=ІНДЕКС, MIST=РЕЖИМ, STELYA='1', NODE_PATH='/opt/node-tools/node_modules')
п = subprocess.Popen(['node', str(ДРАЙВЕР), str(ТЕКА), '1280x800'], cwd=КОРІНЬ, env=env)


def чекати(ф, с=400):
    т0 = time.time()
    while not ф.exists():
        if п.poll() is not None or time.time() - т0 > с: raise SystemExit('нема ' + str(ф))
        time.sleep(1)


КРОКИ = ({'дія': 'тап', 'мітка': 'кнопка: Профіль'},
         {'дія': 'тап', 'мітка': 'кнопка: Додати портрет', 'чекати': False},
         {'дія': 'файл', 'css': '#ф-портрет input', 'шляхи': [str(ФОТО)], 'пауза': 8000},
         {'дія': 'чекай', 'пауза': 8000},
         {'дія': 'кадр', 'весь': True})
try:
    чекати(ТЕКА / 'готово.txt')
    for n, к in enumerate(КРОКИ):
        т = ТЕКА / 'черга' / ('%04d.tmp' % n); т.write_text(json.dumps(к, ensure_ascii=False), encoding='utf-8')
        т.rename(т.with_suffix('.json'))
        в = ТЕКА / 'черга' / ('%04d.відп.json' % n)
        чекати(в, 1000); time.sleep(0.5)
        о = json.loads(в.read_text(encoding='utf-8'))
        print(n, к['дія'], о.get('помилка', ''), 'викликів', о.get('справжніх'), flush=True)
        if о.get('помилка'): raise SystemExit('крок не вдався')
    print((о.get('текст') or '')[:1500])
finally:
    if п.poll() is None:
        (ТЕКА / 'черга' / ('%04d.json' % len(КРОКИ))).write_text('{"дія":"кінець"}', encoding='utf-8')
        try: п.wait(timeout=60)
        except subprocess.TimeoutExpired: п.kill()
