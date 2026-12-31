#!/usr/bin/env python3
"""Десять жінок (#7806), драйвер восьмої перевірки: python3 збір.py <ім,...|усі> [воркерів].
Стенд на /tmp/стенд, жива модель за підпискою. Вид жінки задає env: збір (типово), DO=rozmova чи DO=otsinka."""
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
T = Path(__file__).resolve().parent; К = T.parents[2]
import про_себе; про_себе.скласти(К)
Z = json.loads((T/'запити.json').read_text(encoding='utf-8'))
def one(z):
    ж = z['ім']; d = T/'прогони'/ж
    if (d/'результат.json').exists(): return
    (d/'VIDPOVIDI').mkdir(parents=True, exist_ok=True); (d/'знімки').mkdir(exist_ok=True)
    е = dict(z['env']); ходи = е.pop('ХОДИ', None) or ([z['відповідь']] if z['відповідь'] else [])
    env = dict(os.environ, CHAT_TEXT=z['перше'], ZHINKA=str(T/'жінки'/f'{ж}.json'), OTSINKA='0', FOTO='1', ZHYVA='sonnet',
               ZHYVA_BIN=str(T/'claude_обгортка.py'), ZHYVA_EFFORT='low', VIDPOVIDI=str(d/'VIDPOVIDI'), ZNIMKY=str(d/'знімки'),
               ZVIT_OUT=str(d/'вердикти.txt'), CHROMIUM='/opt/pw-browsers/chromium', NODE_PATH='/opt/node-tools/node_modules')
    if ходи: env['ROZMOVA_HODY'] = json.dumps(ходи, ensure_ascii=False)
    if z['дія']: env['ROZMOVA'] = str(T/'жінки'/f'{ж}.дія.json')
    if е.get('DO') == 'otsinka': env.pop('OTSINKA')
    env.update(е)
    t = time.time()
    with open(d/'лог.txt', 'w') as l:
        try: rc = subprocess.run(['node', 'аудит/проби/_стенд9.js', 'http://127.0.0.1:8765', '/tmp/стенд', '/tmp/pyodide', str(z['сід'])],
                                 cwd=К, env=env, stdout=l, stderr=subprocess.STDOUT, timeout=2700).returncode
        except subprocess.TimeoutExpired: rc = None
    r = dict(жінка=ж, сід=z['сід'], rc=rc, секунд=round(time.time()-t))
    (d/'результат.json').write_text(json.dumps(r, ensure_ascii=False), encoding='utf-8')
    print(r, flush=True)
w = int(sys.argv[2]) if len(sys.argv) > 2 else 1
H = None if sys.argv[1] == 'усі' else set(sys.argv[1].split(','))
with ThreadPoolExecutor(w) as x: list(x.map(one, [z for z in Z if H is None or z['ім'] in H]))
