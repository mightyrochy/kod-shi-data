#!/usr/bin/env python3
"""Запити повтору з запису 14.12-3: python3 -I перетворити.py <тека запису> → запити/<сцена>__стар.json і __нов.json.

`стар` — перший `*ПАКЕТ_V1_ОБРАЗИ_V1*.txt` сцени дослівно (від рядка «── ПРОМПТ (N симв.) ──» рівно N символів).
`нов` — той самий запит, де в `case` усе, що стояло «unknown» (чого вона не казала), стоїть «not_said», а в
`knowledge_legend` між «uncertain» і «missing_input» є рядок «not_said». Слово й рядок легенди беруться з коду
(`ядро.запит.НЕ_КАЗАЛА`, `_ЛЕГЕНДА_НЕ_КАЗАЛА`), тож подання не дублюється; що код дає те саме для порожньої ситуації,
тримає `ядро/тести/тест_не_казала.py`."""
import glob, json, os, re, sys

К = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(К, '..', '..', '..', 'джерела'))
from ядро import запит  # noqa: E402

СЦЕНИ = {'ж3': 'ж3_мороз_зміна_з_чату', 'ж8': 'ж8_зима'}


def запис(тека):
    файл = sorted(glob.glob(f'{тека}/VIDPOVIDI/*ПАКЕТ_V1_ОБРАЗИ_V1*.txt'))[0]
    т = open(файл, encoding='utf-8').read()
    м = re.match(r'── ПРОМПТ \((\d+) симв\.\) ──\n', т)
    return файл, т[м.end():м.end() + int(м.group(1))]


def новий(текст):
    q = json.loads(текст)
    q['case'] = {к: (запит.НЕ_КАЗАЛА if в == 'unknown' else в) for к, в in q['case'].items()}
    лег = {}
    for к, в in q['knowledge_legend'].items():
        if к == 'missing_input':
            лег[запит.НЕ_КАЗАЛА] = запит._ЛЕГЕНДА_НЕ_КАЗАЛА
        лег[к] = в
    q['knowledge_legend'] = лег
    return json.dumps(q, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    тека_запису = sys.argv[1]
    for скор, сцена in СЦЕНИ.items():
        файл, текст = запис(f'{тека_запису}/{сцена}__ПІСЛЯ')
        json.loads(текст)
        open(f'{К}/запити/{скор}__стар.json', 'w', encoding='utf-8').write(текст)
        н = новий(текст)
        open(f'{К}/запити/{скор}__нов.json', 'w', encoding='utf-8').write(н)
        print(скор, os.path.basename(файл), len(текст), len(н))
