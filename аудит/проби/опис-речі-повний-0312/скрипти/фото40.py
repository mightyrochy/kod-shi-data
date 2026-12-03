"""Фото 40 речей огляду (`аудит/звіти/запис-речі-код/приклади.yaml`) для моделі: до двох власних кадрів, 640 px,
у /tmp/запис300/модель — без запису в `ohliad-zapysu/`. Запуск з кореня репозиторію."""
import gzip, json, io, os, sys, urllib.request, yaml
sys.path.insert(0, "аудит/звіти/запис-речі-код/скрипти")
from кадри_спільні import власні
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
сорок = [п["ід"] for п in yaml.safe_load(open("аудит/звіти/запис-речі-код/приклади.yaml", encoding="utf-8"))]
R = {}
for л in gzip.open("каталог_записи_v1.jsonl.gz", "rt", encoding="utf-8"):
    р = json.loads(л)
    if р.get("ід") in сорок: R[р["ід"]] = р
def взяти(url):
    з = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(з, timeout=25) as в: б = в.read()
    І = Image.open(io.BytesIO(б)); І.load(); return І.convert("RGB")
def одна(ід):
    кадри = [к for к in власні(R[ід]["кадри"]) if к.startswith("http")]; готово = []
    for к in кадри[:5]:
        if len(готово) == 2: break
        try:
            І = взяти(к)
            if І.width < 120 or І.height < 120: continue
            готово.append(І)
        except Exception: continue
    for н, І in enumerate(готово):
        І = І.copy(); І.thumbnail((640, 640)); І.save("/tmp/запис300/модель/%s-%d.jpg" % (ід, н + 1), quality=78)
    return ід, len(готово)
with ThreadPoolExecutor(10) as п: рез = list(п.map(одна, сорок))
print(len(сорок), "без фото:", [і for і, н in рез if not н], "з одним:", sum(1 for _, н in рез if н == 1), "з двома:", sum(1 for _, н in рез if н == 2))
