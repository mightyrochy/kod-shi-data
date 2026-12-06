"""Динамічний вимір: хто справді читає поля Ситуації й ключі Сценарію знань, коли тести ядра ганяють продуктовий шлях
(розмова, пул, складання, суд, картка). Пише /tmp/розбір/розмова/динаміка.json: поле → {файл:рядок функція: разів}."""
import sys, os, json, collections
sys.path.insert(0, '/home/user/kod-shi-data/джерела')
os.chdir('/home/user/kod-shi-data/джерела')
from ядро import поняття
import сценарій
ЛОГ = collections.defaultdict(collections.Counter)
ПРОПУСК = ('поняття.py', 'динаміка.py', 'dataclasses.py', '<frozen', 'typing.py', 'copy.py', 'json/', 'collections/', 'abc.py', 'reprlib', 'unittest', 'pytest', '_pytest', 'pluggy')

def хто():
    ф = sys._getframe(2)
    while ф and any(п in ф.f_code.co_filename for п in ПРОПУСК):
        ф = ф.f_back
    if not ф: return '?'
    шлях = ф.f_code.co_filename.split('джерела/')[-1]
    return f'{шлях}:{ф.f_lineno} {ф.f_code.co_name}'

class Журнальний(dict):
    def __getitem__(self, к):
        ЛОГ['С.' + str(к)][хто()] += 1
        return dict.__getitem__(self, к)
    def get(self, к, *а):
        ЛОГ['С.' + str(к)][хто()] += 1
        return dict.get(self, к, *а)
    def items(self):
        ЛОГ['С.*перебір'][хто()] += 1
        return dict.items(self)

_блок = поняття._блок
def блок(де, д, поля, джерела):
    return Журнальний(_блок(де, д, поля, джерела))
поняття._блок = блок

О = сценарій._ОписСценарію
for ім in ('get', '__getitem__', '__contains__', 'поле', 'джерело'):
    стара = getattr(О, ім)
    def обгортка(self, к, *а, _с=стара):
        ЛОГ['Сц.' + str(к)][хто()] += 1
        return _с(self, к, *а)
    setattr(О, ім, обгортка)
Кл = сценарій.Сценарій
_ga = Кл.__getattribute__
ОП = сценарій.ОПИСАНІ_МНОЖИНА
def ga(self, ім):
    if ім in ОП:
        ф = sys._getframe(1).f_code.co_filename
        if 'сценарій.py' not in ф:
            ЛОГ['Сц.' + ім][хто()] += 1
    return _ga(self, ім)
Кл.__getattribute__ = ga

import pytest
тести = sys.argv[1:] or ['ядро/тести']
код = pytest.main(['-q', '-p', 'no:cacheprovider', *тести])
json.dump({к: dict(в) for к, в in ЛОГ.items()}, open('/tmp/розбір/розмова/динаміка.json', 'w'), ensure_ascii=False, indent=1)
print('код', код, 'полів', len(ЛОГ))
