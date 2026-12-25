"""Сім запитів Марти: python3 zbir.py <id,...|усі> <сіди> [воркерів]. Стенд, жива модель за підпискою."""
import json,os,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
T=Path('/tmp/sim'); D=Path('/tmp/дерево-сім'); Z=json.loads((T/'in/zapyty.json').read_text())['запити']+json.loads((T/'in/dodatkovi.json').read_text())
OBH='/tmp/porivn/аудит/проби/Порівняння-запису/claude_обгортка.py'
def one(a):
    z,s,ж=a; W=json.loads((T/f'in/{ж}.json').read_text()); d=T/(os.environ.get('TEKA') or 'прогони7')/f"{ж}__{z['id']}__с{s}"
    if (d/'результат.json').exists(): return
    if d.exists(): d.rename(d.with_name(d.name+f"__спроба{int(time.time())}"))
    (d/'VIDPOVIDI').mkdir(parents=True); (d/'знімки').mkdir()
    env=dict(os.environ,CHAT_TEXT=z['CHAT_TEXT'],OTSINKA='0',FOTO='1',ZHYVA='sonnet',ZHYVA_BIN=OBH,ZHYVA_EFFORT='low',ZHINKA=str(T/f'in/{ж}.json'),
      FOTO_ZRIST_PROFIL=str(T/'in/osnova.jpg'),VIDPOVIDI=str(d/'VIDPOVIDI'),ZNIMKY=str(d/'знімки'),ZVIT_OUT=str(d/'вердикти.txt'),
      CHROMIUM='/opt/pw-browsers/chromium',NODE_PATH='/opt/node-tools/node_modules')
    env.update(z.get('env') or {})
    if ж=='marta': env['PORTRET']=str(T/'in/portret.jpg')
    else: env.pop('FOTO_ZRIST_PROFIL')
    if os.environ.get('VIDPOVID')=='1': env['ROZMOVA_HODY']=json.dumps([z['якщо_спитає']+('. '+W['слова'] if W.get('слова') and os.environ.get('BEZ_SLIV')!='1' else '')],ensure_ascii=False)
    t=time.time()
    with open(d/'лог.txt','w') as l:
        try: rc=subprocess.run(['node','аудит/проби/рв6_стенд.js','http://127.0.0.1:8765','/tmp/збірка-гард','/tmp/pyodide',str(s)],cwd=D,env=env,stdout=l,stderr=subprocess.STDOUT,timeout=1500).returncode
        except subprocess.TimeoutExpired: rc=None
    k=list((d/'знімки').glob('вихід_збору_seed*.json')); c=json.loads(k[0].read_text())['картки'] if k else []
    p=next((x for x in c if str(x.get('рука'))=='1'),None); st='картки' if p and p.get('речі') and not p.get('збій') else 'нема'
    r=dict(жінка=ж,id=z['id'],сід=s,стан=st,rc=rc,секунд=round(time.time()-t),відповідь=os.environ.get('VIDPOVID')=='1'); 
    if st=='картки': (d/'результат.json').write_text(json.dumps(r,ensure_ascii=False))
    print(r,flush=True)
w=int(sys.argv[1]); Ж=sys.argv[2].split(','); H=set(sys.argv[3].split(',')) if len(sys.argv)>3 else None
J=[(z,100*(i+1)+1,ж) for i,z in enumerate(Z[:7]) for ж in Ж if H is None or z['id'] in H]
with ThreadPoolExecutor(w) as x: list(x.map(one,J))
