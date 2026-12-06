"""Відповіді Sonnet на записані запити розмови — тим самим нинішнім читачем, схема — із запиту."""
import sys, json
from pathlib import Path
sys.path.insert(0, '/tmp/розбір/розмова')
sys.path.insert(0, '/home/user/kod-shi-data/джерела')
from витяг import текст_запиту, текст_відповіді, обʼєкт, вид
from ядро import читач, ситуація as С, договір_розмови as Д
from ядро.поняття import НЕВІДОМО
П = Path('/home/user/kod-shi-data/аудит/проби')

def прочитати(запит_т, відповідь_т):
    о = обʼєкт(запит_т)
    реп = [{'хто': 'вона' if р['who'] == 'her' else 'стилістка', 'текст': р['text']} for р in о['conversation']]
    з = С._Записи(Д.слова_її(реп), {})
    пр = читач.читати(відповідь_т, читач.Межа('розмова', о['task']['answer_schema'], Д.ЗАПИСИ, frozenset(('need', 'question'))), з)
    return реп[-1]['текст'] if реп else '', пр, о

def показати(мітка, її, пр):
    print(f'## {мітка} · «{її}»')
    for к, в in пр.прийняті.items():
        if к.startswith('facts.'):
            print(f'   {к[6:]:13} = {str(в.значення):22} {в.джерело:9} «{в.уривок}»')
        elif к == 'stages':
            for е in в: print(f'   stage = place={е.місце} part={е.частина_дня} out={е.надворі} «{е.уривок}»')
        elif к == 'story' and в.значення != НЕВІДОМО:
            for р in в.значення: print(f'   story[{р["про"]}] = {р["текст"]} «{р["уривок"]}»')
        elif к == 'named_items':
            for р in в: print(f'   named_item = {р.запис} colour={р.колір} hers={р.її_річ} «{р.уривок}»')
        elif к == 'wishes' and в.значення != НЕВІДОМО:
            print(f'   wishes = {в.значення} «{в.уривок}»')
        elif к == 'refusals':
            print(f'   refusals = {в[0]}')
        elif к == 'app_action':
            print(f'   app_action = {в}')
        elif к in ('need', 'question'):
            print(f'   {к} = {в}')
    for в in пр.відкинуті:
        print(f'   ВІДКИНУТО {в.ключ}: {в.чому}')

def з_обміну(ф):
    д = json.load(open(ф))
    return текст_запиту(д), текст_відповіді(д)

# 1) окремі відповіді Sonnet на запити прогону 06.12
for сц in ('ж8_зима', 'ж7_мороз_без_відкритого'):
    зт, _ = з_обміну(П / 'Прогін-пачки-0612' / сц / 'VIDPOVIDI/обмін/00001.json')
    від = (П / 'sonnet-підписка-смуга-0612' / f'відповідь_{сц}.json').read_text()
    показати(f'Sonnet смуга-0612 · {сц}', *прочитати(зт, від)[:2])
# 2) 0412 на запитах 5298
for назва, тека in (('мінус-вісім', 'ж7_мінус_вісім_пішки'), ('плюс-два', 'ж7_смуга_плюс_2')):
    зт, місц = з_обміну(П / 'справжні-виклики/5298' / тека / 'VIDPOVIDI/обмін/00001.json')
    від = (П / 'sonnet-підписка-розмова-0412' / f'відповідь_голова-5298_{назва}.json').read_text()
    print(f'## Sonnet 0412 · {тека} (старий договір без номерів слів — сирі факти):', json.dumps({к: (в or {}).get('value') for к, в in json.loads(від)['facts'].items() if в}, ensure_ascii=False), '| app_action/tool:', json.loads(від).get('app_action', json.loads(від).get('tool')))
# 3) повні сцени Перегляд-Sonnet-0512 (договір c261d943 — уривок `quote`, а не номери слів): сирі записи відповіді
for сц in ('ж8_зима__1', 'ж3_мороз_зміна_з_чату__1'):
    for ф in sorted((П / 'Перегляд-Sonnet-0512' / сц / 'VIDPOVIDI/обмін').glob('*.json')):
        зт, від = з_обміну(ф)
        if вид(зт) != 'розмова':
            continue
        о = обʼєкт(зт); в = обʼєкт(від) or {}
        її = [р['text'] for р in о['conversation'] if р['who'] == 'her'][-1]
        print(f'## Sonnet 0512 · {сц} · {ф.name}{" (повтор)" if "retry" in о else ""} · «{її}»')
        print('   facts:', json.dumps({к: (х.get('value'), х.get('quote')) for к, х in (в.get('facts') or {}).items() if х}, ensure_ascii=False))
        for к in ('stages', 'refusals', 'wishes', 'named_items', 'story', 'app_action', 'need'):
            if в.get(к): print(f'   {к}:', json.dumps(в[к], ensure_ascii=False)[:600])
