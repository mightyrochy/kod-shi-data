"""Готовий модуль `картка_речі.py` на описах проб: опис → запит → запис. Проби: 45 і 27 речей із еталоном, 8 комплектів."""
import sys,json,hashlib,random
sys.path[:0]=['/tmp/w/картка/джерела','/tmp/w/колір','/tmp/w/джер/озн']
import проба
from ядро import картка_речі as К
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ТУТ=Path(__file__).parent; Н=json.load(open('/tmp/w/джер/пр/набір.json')); О=Path('/tmp/w/джер/озн')
A=list(json.load(open(О/'еталон.json'))); B=list(json.load(open(О/'мітка2/еталон.json'))); C=sorted(i for i in Н if Н[i]['місце']=='комплект')
def ф(i): return hashlib.md5(i.encode()).hexdigest()+'.json'
def крок(i):
    if (ТУТ/'записи'/ф(i)).exists(): return
    помилка=None
    for n in range(2):
        в,u=проба.виклик(К.запит_картки(Н[i]['опис'],помилка=помилка)); (ТУТ/'сирі'/f'{n}_{ф(i)}').write_text(json.dumps([в,u],ensure_ascii=False))
        try:
            (ТУТ/'записи'/ф(i)).write_text(json.dumps(К.запис(Н[i]['опис'],К.прочитати(в)),ensure_ascii=False)); return
        except ValueError as е: помилка=str(е); print(i,n,помилка[:200])
if __name__=='__main__':
    with ThreadPoolExecutor(10) as e: list(e.map(крок,A+B+C))
    print(len(A),len(B),len(C),len(list((ТУТ/'записи').iterdir())))
