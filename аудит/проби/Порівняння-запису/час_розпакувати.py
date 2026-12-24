# Крок 2 з ЧАС.md: вантаж Python із зібраної сторінки → /tmp/роб/проф/вантаж-<бік>.
import re,base64,io,zipfile,bz2,sys
for б in ("архів","гілка"):
    h=open(f"/tmp/збірка-{б}/index.html",encoding="utf-8").read()
    м=max(re.findall(r"[A-Za-z0-9+/=]{100000,}",h),key=len)
    z=zipfile.ZipFile(io.BytesIO(base64.b64decode(м)))
    z.extractall(f"/tmp/роб/проф/вантаж-{б}")
    n=z.namelist(); print(б,len(n),[x for x in n if 'каталог' in x][:12],[x for x in n if x.endswith('.pyc')][:3],[x for x in n if x.startswith('bridge')])
