"""Мірило наряду «Стенд-збій-ядра»: `ВИРАЗ_ЗБОЮ` стенда `аудит/проби/рв6_стенд.js` на записаному стані `ЗБ`.
Кінцеві рядки (`build · failed`, `core · failed`, `core · request_limit_exceeded`) — збій; проміжний
`hand_N · failed` та звичайні рядки — ні. Запуск з кореня: python3 джерела/прилади/тест_стенд_вираз_збою.py"""
import json, re, subprocess, sys, pathlib

КОРІНЬ = pathlib.Path(__file__).resolve().parents[2]
текст = (КОРІНЬ / 'аудит/проби/рв6_стенд.js').read_text(encoding='utf-8')
збіг = re.search(r'^const ВИРАЗ_ЗБОЮ = (".*");$', текст, re.M)
assert збіг, 'ВИРАЗ_ЗБОЮ не знайдено в стенді'
вираз = json.loads(збіг.group(1))

def дає(діагноз):
    код = 'const ЗБ=%s; process.stdout.write(String(Boolean(%s)))' % (json.dumps({'діагноз': діагноз}, ensure_ascii=False), вираз)
    return subprocess.run(['node', '-e', код], capture_output=True, text=True, check=True).stdout == 'true'

випадки = [
    (['core · failed: worker: мовчить 300 с, виклик ядро'], True),
    (['core · cards_on_screen_s=1', 'core · failed: x'], True),
    (['core · request_limit_exceeded · {}'], True),
    (['build · failed: x · stack=y'], True),
    (['hand_2 · failed: Error: x'], False),
    (['core · cards_on_screen_s=1.0 · requests=3', 'hand_1 · language_rewrite_failed: x'], False),
    ([], False),
]
впало = [(д, о) for д, о in випадки if дає(д) != о]
for д, о in впало: print('✗', д, 'очікувано', о)
sys.exit(1 if впало else 0)
