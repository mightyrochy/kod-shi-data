# Крок 1 з ЧАС.md: стенд без моделі пише виклики ядра в /tmp/роб/проф/<бік>/виклики.jsonl.
import json,os,subprocess,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import дні
ГАК="""  await стор.exposeFunction('__пиши', з => fs.appendFileSync(process.env.ZNIMKY + '/виклики.jsonl', з + '\\n'));
  await стор.addInitScript(() => addEventListener('DOMContentLoaded', () => { const ф = window.транспортМостуП;
    window.транспортМостуП = async (ім, р, ...а) => { const т = performance.now(), в = await ф(ім, р, ...а);
      await window.__пиши(JSON.stringify({ім, р, в, мс: performance.now() - т})); return в; }; }));
"""
день=next(д for д in дні.ДНІ if д["сцена"]=="ж1_робота_дощ_замша")
for бік in ("архів","гілка"):
    дні.стенд_із_записом(бік)
    ф=f"/tmp/дерево-{бік}/аудит/проби/рв6_стенд_факти.js"
    к=open(ф).read(); м="  const стор = await контекст.newPage();\n"
    assert к.count(м)==1
    open(ф,"w").write(к.replace(м,м+ГАК))
    о=f"/tmp/роб/проф/{бік}"; os.makedirs(о,exist_ok=True)
    if os.path.exists(о+"/виклики.jsonl"): os.remove(о+"/виклики.jsonl")
    env=dict(os.environ,**дні.змінні(день),DO="kartky",ZNIMKY=о,ZVIT_OUT=о+"/вердикти.txt",CHROMIUM="/opt/pw-browsers/chromium",NODE_PATH="/opt/node-tools/node_modules",FAKTY=json.dumps(дні.ЗАПИСИ[день["сцена"]],ensure_ascii=False))
    for k in ("MODEL","MODEL_MOVA","ZHYVA"): env.pop(k,None)
    with open(о+"/лог.txt","w") as л:
        subprocess.run(["node","аудит/проби/рв6_стенд_факти.js","http://127.0.0.1:8765",f"/tmp/збірка-{бік}","/tmp/pyodide","3"],cwd=f"/tmp/дерево-{бік}",env=env,stdout=л,stderr=subprocess.STDOUT,timeout=500)
    for л in open(о+"/виклики.jsonl"):
        з=json.loads(л); р=json.loads(з["р"])
        print(бік,з["ім"],(р or {}).get("дія") if isinstance(р,dict) else "",round(з["мс"]),len(з["р"]),len(з["в"] or ""))
