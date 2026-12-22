"""51 річ: готові описи (нез — Haiku; сліпа — h чи s) → коди чинної картки зі словами крамниці. python3 спосіб51.py <h|s> <тека>"""
import sys; о,тека=sys.argv[1:3]; sys.argv=['x','h','h2']; sys.path.insert(0,'/tmp/w/п30')
import спосіб as S; from спосіб import *
Т=Path('/tmp/w/око'); R=json.load(open(Т/'речі.json'))
i27=[x['ід'] for x in json.load(open('/tmp/w/нез/вибірка.json'))]; i24=[x['ід'] for x in json.load(open('/tmp/w/сліпа/вибірка.json'))]
for x in R: x['ід']=(i27 if x['n'][0]=='н' else i24)[int(x['n'][1:])]
S.Т=Т; S.В=R; F=S.фід(); Ц=Т/тека; Ц.mkdir(exist_ok=True)
def опис(x):
    н=x['n'][1:]
    if x['n'][0]=='н': return json.loads(Path(f'/tmp/w/нез/записи/{н}.json').read_text())['запис']['опис'] if о=='h' else Path(f'/tmp/w/нез/описи_s/{н}.txt').read_text()
    return json.loads(Path(f'/tmp/w/сліпа/{о}/{н}.json').read_text())['опис']
def один(x):
    ц=Ц/f"{x['n']}.json"
    if ц.exists(): return
    т=опис(x); пом=None
    for n in (1,2):
        в,_=П.проба.виклик(К.запит_картки(т,крамниця=крамниця(x,F),помилка=пом))
        try: ц.write_text(json.dumps({'сире':в,'запис':К.запис(т,К.прочитати(в,остання=n==2))},ensure_ascii=False,indent=1)); return
        except ValueError as e: пом=str(e); print(x['n'],n,пом[:160])
if __name__=='__main__':
    print('фід',len(F)); json.dump(R,open(Т/'речі_ід.json','w'),ensure_ascii=False)
    with ThreadPoolExecutor(10) as e: list(e.map(один,R))
    print(тека,len(list(Ц.iterdir())))
