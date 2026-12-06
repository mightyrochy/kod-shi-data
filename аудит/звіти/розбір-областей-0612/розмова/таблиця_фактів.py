import sys; sys.path.insert(0,'/tmp/розбір/розмова')
from відтворити import результат
from ядро.поняття import НЕВІДОМО
for сц, ходи in результат.items():
    for і, х in enumerate(ходи, 1):
        print(f'## {сц} · хід {і} · «{х["її"]}»')
        for к, в in х['прочитане'].прийняті.items():
            if к.startswith('facts.'):
                print(f'   {к[6:]:13} = {str(в.значення):22} {в.джерело:9} «{в.уривок}»')
            elif к == 'stages':
                for е in в: print(f'   stage        = place={е.місце} part={е.частина_дня} out={е.надворі} «{е.уривок}»')
            elif к == 'story' and в.значення != НЕВІДОМО:
                for р in в.значення: print(f'   story[{р["про"]}] = {р["текст"]} «{р["уривок"]}»')
            elif к == 'named_items':
                for р in в: print(f'   named_item   = {р.запис} colour={р.колір} hers={р.її_річ} «{р.уривок}»')
            elif к == 'wishes' and в.значення != НЕВІДОМО:
                print(f'   wishes = {в.значення} «{в.уривок}»')
            elif к == 'refusals':
                print(f'   refusals = {в[0]}')
            elif к == 'app_action':
                print(f'   app_action = {в}')
            elif к in ('need','question'):
                print(f'   {к} = {в}')
        for в in х['прочитане'].відкинуті:
            print(f'   ВІДКИНУТО {в.ключ}: {в.чому} | сире={str(в.сире)[:150]}')
