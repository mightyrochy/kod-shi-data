"""Граф імпортів джерела/: модуль -> модулі (верхні й усередині функцій), досяжність від точок входу."""
import ast, os, sys, json, re
from collections import defaultdict
К='/home/user/kod-shi-data/джерела'
модулі={}
for корінь,теки,файли in os.walk(К):
    теки[:]=[т for т in теки if т not in('__pycache__','тести','проби','показ','фікстури') and not т.startswith('.')]
    for ф in файли:
        if ф.endswith('.py'):
            шлях=os.path.join(корінь,ф); відн=os.path.relpath(шлях,К)[:-3].replace(os.sep,'.')
            if відн.endswith('.__init__'): відн=відн[:-9]
            модулі[відн]=шлях
def рядків(ш): return sum(1 for _ in open(ш,encoding='utf-8'))
ребра=defaultdict(set); верхні=defaultdict(set)
def розв(мод, ім, рівень, пакет):
    if рівень:
        база=мод.split('.')
        база=база[:-рівень] if not модулі[мод].endswith('__init__.py') else база[:len(база)-рівень+1]
        повне='.'.join(база+([ім] if ім else []))
    else: повне=ім
    return повне
for мод,ш in модулі.items():
    try: дерево=ast.parse(open(ш,encoding='utf-8').read())
    except SyntaxError: continue
    def додати(ціль, верх):
        if ціль in модулі:
            ребра[мод].add(ціль); 
            if верх: верхні[мод].add(ціль)
    def обхід(вузол, верх):
        for д in ast.iter_child_nodes(вузол):
            в=верх and not isinstance(д,(ast.FunctionDef,ast.AsyncFunctionDef))
            if isinstance(д,ast.Import):
                for а in д.names: додати(а.name, верх)
            elif isinstance(д,ast.ImportFrom):
                база=розв(мод,д.module or '',д.level,None)
                додати(база, верх)
                for а in д.names:
                    додати(f"{база}.{а.name}" if база else а.name, верх)
            elif isinstance(д,ast.Constant) and isinstance(д.value,str):
                # рядкові адреси «модуль:ім'я» (bridge._РЕЕКСПОРТИ) та import_module("x")
                s=д.value.split(':')[0]
                if мод=='bridge' and s in модулі and s!=мод: ребра[мод].add(s)
            обхід(д, в)
    обхід(дерево, True)
def досяжні(старт, лише_верхні=False):
    бачено=set(); стек=list(старт)
    while стек:
        м=стек.pop()
        if м in бачено: continue
        бачено.add(м); стек.extend((верхні if лише_верхні else ребра)[м])
    return бачено
if __name__=='__main__':
    json.dump({'модулі':{м:os.path.relpath(ш,К) for м,ш in модулі.items()},'ребра':{м:sorted(в) for м,в in ребра.items()}},
              open('/tmp/розбір/суд/граф_імпортів.json','w'),ensure_ascii=False)
    print(len(модулі),'модулів')
