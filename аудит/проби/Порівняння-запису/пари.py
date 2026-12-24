#!/usr/bin/env python3
"""Сторінка сліпих пар: картки руки 1 одного дня й сіду з двох боків поруч, без назви боку.

    python3 пари.py [--з прогони] [--сторінка пари.html] [--ключ ключ.json] [--жереб <число>]

Бік ліворуч — жереб; ключ — окремим файлом (наявний ключ не перетасовується: жереб береться з нього). Фото — те, що
стояло на картці, вшите в сторінку зменшеним; не скачалось — стоїть адреса. Записи `НЕДІЙСНІ` в пари не беруться.
"""
import argparse, base64, gzip, html, io, json, random, re, secrets, urllib.request
from pathlib import Path
from PIL import Image

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[2]
НЕДІЙСНІ = frozenset(("ж-00023@sezone.ua", "ж-01674@onebyone.ua"))


def каталог():
    """{ід: (назва крамниці, ціна, [фото])} з каталогу проб дерева «гілка» (речі, фото й ціни в обох боках ті самі)."""
    шлях = Path("/tmp/дерево-гілка/джерела/ядро/тести/фікстури/каталог_проб/каталог_повний.xml.gz")
    текст = gzip.decompress(шлях.read_bytes()).decode("utf-8")
    речі = {}
    for offer in re.findall(r"<offer [^>]*>.*?</offer>", текст, re.S):
        ід = re.search(r'<offer [^>]*id="([^"]+)"', offer).group(1)
        ціна = re.search(r"<price>([^<]+)</price>", offer)
        назва = html.unescape(re.search(r"<name>(.*?)</name>", offer, re.S).group(1)).strip()
        речі[ід] = (назва, ціна and ціна.group(1), [html.unescape(u) for u in re.findall(r"<picture>([^<]+)</picture>", offer)])
    return речі


def запис_речі(к, ід):
    """Ід картки `ж…@крамниця` → offer каталогу (`id` без крамниці)."""
    return к.get(ід) or к.get(ід.partition("@")[0])


_КАДРИ = {}


def кадр(адреса):
    """data:-адреса зменшеного фото; крамниця не віддала — сама адреса."""
    if адреса not in _КАДРИ:
        try:
            if адреса.startswith("https://"):
                з = urllib.request.Request(адреса, headers={"User-Agent": "Mozilla/5.0"})
                байти = urllib.request.urlopen(з, timeout=30).read(15_000_000)
            else:
                байти = (КОРІНЬ / адреса).read_bytes()
            ф = Image.open(io.BytesIO(байти)).convert("RGB")
            ф.thumbnail((360, 480))
            б = io.BytesIO()
            ф.save(б, "JPEG", quality=78)
            _КАДРИ[адреса] = "data:image/jpeg;base64," + base64.b64encode(б.getvalue()).decode()
        except Exception as помилка:
            print(f"фото не взято: {адреса}: {type(помилка).__name__}")
            _КАДРИ[адреса] = адреса if адреса.startswith("https://") else ""
    return _КАДРИ[адреса]


def картка(тека, к, фото_її):
    """(речі картки руки 1, разом): фото й ціна — з картки; назва — крамниці з фіду, бо назви продукту видають бік."""
    вихід = next((тека / "знімки").glob("вихід_збору_seed*.json"))
    рука = next(x for x in json.loads(вихід.read_text(encoding="utf-8"))["картки"] if str(x.get("рука")) == "1")
    на_картці = []
    ф = тека / "знімки/фото_карток.txt"
    if ф.exists():
        блок = re.search(r"═══ картка \d+ · рука 1 .*?(?=\n═══|\Z)", ф.read_text(encoding="utf-8"), re.S)
        на_картці = re.findall(r"(https://\S+)", блок.group(0)) if блок else []
    речі, разом = [], 0.0
    for р in рука["речі"]:
        ід = р["id"]
        if ід.startswith("її-"):
            речі.append(("твоя річ", кадр(фото_її) if фото_її else "", ""))
            continue
        з = запис_речі(к, ід)
        if з is None:  # доповнення без товару в каталозі
            речі.append(("доповнення без товару в крамниці", "", ""))
            continue
        назва, ціна, адреси = з
        адреса = next((а for а in на_картці if а in адреси), адреси[0] if адреси else "")
        разом += float(ціна or 0)
        речі.append((назва, кадр(адреса) if адреса else "", f"{float(ціна):,.0f} ₴".replace(",", " ") if ціна else "ціни нема"))
    return речі, f"{разом:,.0f} ₴".replace(",", " ")


def головна():
    п = argparse.ArgumentParser(description=__doc__)
    п.add_argument("--з", type=Path, default=ТУТ / "прогони")
    п.add_argument("--сторінка", type=Path, default=ТУТ / "пари.html")
    п.add_argument("--ключ", type=Path, default=ТУТ / "ключ.json")
    п.add_argument("--жереб", type=int)
    а = п.parse_args()
    прогони = {}
    for ф in а.з.glob("*/результат.json"):
        if "__спроба" in ф.parent.name:
            continue
        р = json.loads(ф.read_text(encoding="utf-8"))
        if р["стан"] == "картки":
            прогони[(р["сцена"], р["сід"], р["бік"])] = (ф.parent, р)
    ключ = json.loads(а.ключ.read_text(encoding="utf-8")) if а.ключ.exists() else {}
    жереб = ключ.get("жереб", а.жереб if а.жереб is not None else secrets.randbits(32))
    к, пари, пропущені = каталог(), [], []
    for сцена, сід in sorted({(с, н) for с, н, _ in прогони}):
        боки = [прогони.get((сцена, сід, б)) for б in ("архів", "гілка")]
        if not all(боки):
            пропущені.append(f"{сцена} с{сід}: бракує боку")
            continue
        чужі = НЕДІЙСНІ & {р["id"] for тека, _ in боки
                           for x in json.loads(next((тека / "знімки").glob("вихід_збору_seed*.json")).read_text(encoding="utf-8"))["картки"]
                           if str(x.get("рука")) == "1" for р in x["речі"]}
        if чужі:
            пропущені.append(f"{сцена} с{сід}: запис недійсний {sorted(чужі)}")
            continue
        порядок = ["архів", "гілка"]
        random.Random(f"{жереб}:{сцена}:{сід}").shuffle(порядок)
        пари.append((сцена, сід, порядок, [картка(прогони[(сцена, сід, б)][0], к, боки[0][1]["фото"]) for б in порядок],
                     боки[0][1]["слова"]))
    random.Random(f"{жереб}:порядок").shuffle(пари)
    а.ключ.write_text(json.dumps({"жереб": жереб, "пари": {str(н): {"сцена": с, "сід": с_, "ліва": п_[0], "права": п_[1]}
                                                          for н, (с, с_, п_, _, _) in enumerate(пари, 1)},
                                  "пропущені": пропущені}, ensure_ascii=False, indent=1), encoding="utf-8")
    е = html.escape
    блоки = []
    for н, (_, _, _, картки, слова) in enumerate(пари, 1):
        сторони = "".join(
            "<div class=к>" + "".join(
                f"<div class=р>{f'<img src=\"{е(ф)}\" alt=\"\">' if ф else '<div class=б>без фото</div>'}"
                f"<div>{е(назва)}<br><small>{е(ціна)}</small></div></div>" for назва, ф, ціна in речі)
            + f"<p>Разом {е(разом)}</p></div>" for речі, разом in картки)
        кнопки = "".join(f"<label><input type=radio name=п{н} value=\"{в}\"> {в}</label>" for в in ("ліва", "права", "однаково"))
        блоки.append(f"<section><h2>Пара {н}</h2><p>«{е(слова)}»</p><div class=д>{сторони}</div><div class=в>{кнопки}</div></section>")
    сторінка = """<!doctype html><html lang=uk><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Люстерко: пари</title><style>
body{font:15px/1.4 system-ui,sans-serif;margin:0 auto;max-width:900px;padding:8px}
.д{display:grid;grid-template-columns:1fr 1fr;gap:8px}.к{border:1px solid #ccc;border-radius:8px;padding:6px}
.р{margin-bottom:8px}img{width:100%;max-height:260px;object-fit:contain}.б{color:#888;padding:12px 0}
.в{position:sticky;bottom:0;background:#fff;padding:10px 0;display:flex;gap:18px;justify-content:center;font-size:18px}
textarea{width:100%;height:12em}</style>
<h1>Котрий образ кращий?</h1>""" + "".join(блоки) + """
<h2>Відповіді</h2><p id=л></p><textarea id=т readonly></textarea><p><button id=копія>Скопіювати</button></p>
<script>
const КЛЮЧ='люстерко-пари-""" + str(жереб) + """', усього=""" + str(len(пари)) + """;
let в={}; try{в=JSON.parse(localStorage.getItem(КЛЮЧ))||{}}catch(e){}
function показати(){const н=Object.keys(в).sort((a,b)=>a-b);
  document.getElementById('т').value=н.map(k=>k+': '+в[k]).join('\\n');
  document.getElementById('л').textContent='Відповіла на '+н.length+' з '+усього}
for(const i of document.querySelectorAll('input[type=radio]')){const n=i.name.slice(1); i.checked=в[n]===i.value;
  i.addEventListener('change',()=>{в[n]=i.value; try{localStorage.setItem(КЛЮЧ,JSON.stringify(в))}catch(e){} показати()})}
document.getElementById('копія').onclick=()=>{const t=document.getElementById('т'); t.select(); navigator.clipboard?.writeText(t.value).catch(()=>document.execCommand('copy'))};
показати();
</script></html>"""
    а.сторінка.write_text(сторінка, encoding="utf-8")
    print(f"пар {len(пари)}, пропущено {len(пропущені)}: {пропущені[:5]} → {а.сторінка} ({а.сторінка.stat().st_size // 1024} КБ)")


if __name__ == "__main__":
    головна()
