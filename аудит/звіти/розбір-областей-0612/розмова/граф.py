"""Модулі, досяжні з ядра продуктового шляху статичним графом імпортів (і вкладені в функції імпорти)."""
import ast, sys
from pathlib import Path
Д = Path('/home/user/kod-shi-data/джерела')
def імпорти(ф):
    try: д = ast.parse(ф.read_text(encoding='utf-8'))
    except Exception: return set()
    вих = set()
    for в in ast.walk(д):
        if isinstance(в, ast.Import):
            for а in в.names: вих.add(а.name.split('.')[0])
        elif isinstance(в, ast.ImportFrom):
            if в.level and в.module is None:
                for а in в.names: вих.add('ядро.' + а.name)
            elif в.level:
                вих.add('ядро.' + в.module)
            elif в.module:
                вих.add(в.module.split('.')[0] if not в.module.startswith('ядро') else в.module)
    return вих
def файл(м):
    if м.startswith('ядро.'):
        п = Д / 'ядро' / (м[5:] + '.py')
    else:
        п = Д / (м + '.py')
    return п if п.exists() else None
старт = ['ядро.' + п.stem for п in (Д / 'ядро').glob('*.py') if п.stem != '__init__']
бачено, черга = set(), list(старт)
while черга:
    м = черга.pop()
    if м in бачено: continue
    ф = файл(м)
    if not ф: continue
    бачено.add(м)
    черга += list(імпорти(ф))
if __name__ == '__main__':
    поза = sorted(м for м in бачено if not м.startswith('ядро.'))
    print(len(бачено), 'модулів; поза ядром', len(поза)); print(' '.join(поза))
