"""Чи дешевшає запис у пам'ять і скільки часу забирають фото. Відповідь — «ok», речей не кодує."""
import sys,json,os,subprocess,tempfile,time,io,base64; sys.path.insert(0,'/tmp/w/фч')
import кадри_речі as К
from PIL import Image
Р=json.load(open('/tmp/w/фч/речі.json')); П=open('/tmp/w/ціна4/питання.md').read()
def блоки(ns,ст,обр):
    в=[]
    for n in ns:
        в.append({"type":"text","text":f"Item {n}"})
        for _,i in К.підготувати([Image.open(f'/tmp/w/фч/к/{n}_{j}.jpg').convert('RGB') for j in Р[n]['є']],ст,обр,обр):
            б=io.BytesIO(); i.save(б,'JPEG',quality=90); в.append({"type":"image","source":{"type":"base64","media_type":"image/jpeg","data":base64.b64encode(б.getvalue()).decode()}})
    return в
def к(бл,env,effort='low'):
    т0=time.time()
    with tempfile.TemporaryDirectory() as т:
        open(т+'/s','w').write(П+'\nAnswer only: ok'); os.mkdir(т+'/w')
        o=subprocess.run(['claude','-p','--model','claude-sonnet-5-6','--effort',effort,'--tools','','--strict-mcp-config','--no-session-persistence','--system-prompt-file',т+'/s','--input-format','stream-json','--output-format','stream-json','--verbose'],input=json.dumps({"type":"user","message":{"role":"user","content":бл+[{"type":"text","text":"Reply only: ok"}]}})+'\n',capture_output=True,text=True,timeout=300,cwd=т+'/w',env={**os.environ,'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC':'1',**env})
    r=[json.loads(l) for l in o.stdout.splitlines() if l.startswith('{')]; r=[x for x in r if x.get('type')=='result'][-1]; u=r['usage']
    return round(time.time()-т0,1),{'вхід':u['input_tokens'],'запис':u['cache_creation'],'чит':u['cache_read_input_tokens'],'вих':u['output_tokens']},round(r['total_cost_usd'],4),r.get('duration_api_ms')
Н=[n for n in Р if n[0]!='r']; 
print('перший 5хв, без фото',к([],{'FORCE_PROMPT_CACHING_5M':'1'}))
print('ще раз 5хв, без фото',к([],{'FORCE_PROMPT_CACHING_5M':'1'}))
а=Н[:5];b=Н[5:10]
print('5 речей як є, 1 год',к(блоки(а,1000,False),{}))
print('5 речей обрізано, 5 хв',к(блоки(b,1000,True),{'FORCE_PROMPT_CACHING_5M':'1'}))
print('5 речей обрізано, 5 хв, інші',к(блоки(Н[10:15],1000,True),{'FORCE_PROMPT_CACHING_5M':'1'}))
print('5 речей, без пам\'яті',к(блоки(Н[15:20],1000,True),{'DISABLE_PROMPT_CACHING':'1'}))
