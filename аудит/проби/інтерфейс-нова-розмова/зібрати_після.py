# Збирає /tmp/shots/після.html: зібраний index.html + зміни #6586 з джерел (компілятор байткоду 3.12.1 тут недоступний).
import re
root='джерела/'
src=open('index.html').read()
h=open(root+'показ.html').read(); c=open(root+'показ.css').read()
ph=re.search(r'<div class="pair-chat-head">.*?</div>',h).group(0)
po=re.search(r'<div class="pair-chat-head">.*?</div>',src).group(0)
s=src.replace(po,ph,1)
s=s.replace(' .studio #pair-handle,.pair-chat-head button,.studio #pair-curtain{display:none}',' .studio #pair-handle,.pair-chat-head [data-ux=collapse],.studio #pair-curtain{display:none}',1)
s=s.replace('html[data-pair-page=mirror] :is(#pair-handle,.pair-chat-head button,','html[data-pair-page=mirror] :is(#pair-handle,.pair-chat-head [data-ux=collapse],',1)
s=s.replace('</style>',c[c.index('.pair-chat-head #розмова-нова'):]+'</style>',1)
js=open(root+'показ/екран/розмова.js').read()
i=js.index('/* НОВА РОЗМОВА'); j=js.index("Екран.слухати({'чат-слати'")
a="Екран.слухати({'чат-слати': 'розмова-слати',"
s=s.replace(a,js[i:j]+a,1)
import os; os.makedirs('/tmp/shots',exist_ok=True)
open('/tmp/shots/після.html','w').write(s)
open('/tmp/shots/до.html','w').write(src)
