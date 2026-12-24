#!/usr/bin/env python3
"""Сліпі пари: образ руки 1 одного дня й сіду з двох боків — на картинці лише фото речей.

    python3 пари.py [--з прогони …] [--куди пари] [--ключ ключ.json] [--ціни ціна_час.md] [--зразок] [--жереб <число>]

У `--куди`: `пара-NN.jpg` і `пари.html` (власникові). Ключ і таблиця ціни й часу — поза цією текою. Бік ліворуч і порядок
пар — жереб (наявний ключ не перетасовується). Місця речей однакові з обох боків; річ без фото (доповнення, її річ без
знімка) опущена в обох. Фото речі — перше з фіду, те саме для обох боків. Пара з річчю поза набором (`прибрати.py`)
пропускається. `--зразок` бере ще й руку 2 і таку пару не пропускає: це перевірка вигляду, а не пари для судження.
"""
import argparse, base64, gzip, html, io, json, random, re, secrets, statistics, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw
from дні import ДНІ
from прибрати import ПОЗА_НАБОРОМ

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[2]
КЛІТИНА, ПРОМІЖОК = (360, 480), 40
МІСЦЯ = ("верхній_шар", "сукня", "комплект", "верх", "низ", "взуття", "сумка", "головний_убір", "шарф", "сережки",
         "намисто", "кольє", "браслет", "каблучка", "брошка", "пояс", "рукавички")
# Перше фото цих речей — підошва: беремо друге.
ІНШЕ_ФОТО = {"ж-10036": 1, "ж-10054": 1}


def каталог():
    """{ід фіду: (ціна, [фото])} з каталогу проб (фото й ціни в обох боках ті самі)."""
    шлях = КОРІНЬ.joinpath("проба/каталог/каталог_повний.xml.gz")
    if not шлях.exists():
        шлях = Path("/tmp/дерево-гілка/джерела/ядро/тести/фікстури/каталог_проб/каталог_повний.xml.gz")
    речі = {}
    for offer in re.findall(r"<offer [^>]*>.*?</offer>", gzip.decompress(шлях.read_bytes()).decode("utf-8"), re.S):
        ід = re.search(r'<offer [^>]*id="([^"]+)"', offer).group(1)
        ціна = re.search(r"<price>([^<]+)</price>", offer)
        речі[ід] = (float(ціна.group(1)) if ціна else 0.0, [html.unescape(u) for u in re.findall(r"<picture>([^<]+)</picture>", offer)])
    return речі


_КАДРИ = {}


def кадр(адреси):
    """Перше фото зі списку, яке віддається, вписане в клітину на білому; нема жодного — None."""
    for адреса in адреси:
        if адреса not in _КАДРИ:
            try:
                if адреса.startswith("https://"):
                    з = urllib.request.Request(urllib.parse.quote(адреса, safe=":/?=&%#"), headers={"User-Agent": "Mozilla/5.0"})
                    байти = urllib.request.urlopen(з, timeout=30).read(15_000_000)
                else:
                    байти = (КОРІНЬ / адреса).read_bytes()
                ф = Image.open(io.BytesIO(байти)).convert("RGB")
                к = min(КЛІТИНА[0] / ф.width, КЛІТИНА[1] / ф.height)
                ф = ф.resize((max(1, round(ф.width * к)), max(1, round(ф.height * к))), Image.LANCZOS)
                тло = Image.new("RGB", КЛІТИНА, "white")
                тло.paste(ф, ((КЛІТИНА[0] - ф.width) // 2, (КЛІТИНА[1] - ф.height) // 2))
                _КАДРИ[адреса] = тло
            except Exception as помилка:
                print(f"фото не взято: {адреса}: {type(помилка).__name__}")
                _КАДРИ[адреса] = None
        if _КАДРИ[адреса] is not None:
            return _КАДРИ[адреса]
    return None


def речі_руки(тека, рука):
    вихід = next((тека / "знімки").glob("вихід_збору_seed*.json"))
    return next(x for x in json.loads(вихід.read_text(encoding="utf-8"))["картки"] if str(x.get("рука")) == рука)["речі"]


def образ(тека, рука, к, фото_її):
    """{місце: [кадри]} — лише речі, які мають фото; порядок у місці за ід."""
    місця = {}
    for р in sorted(речі_руки(тека, рука), key=lambda р: р["id"]):
        ід = р["id"].partition("@")[0]
        if ід.startswith("її-"):
            ф = кадр([фото_її]) if фото_її else None
        elif ід in к:
            адреси = к[ід][1]
            ф = кадр(адреси[ІНШЕ_ФОТО.get(ід, 0):])
            if ф is None:
                raise LookupError(f"нема жодного фото: {р['id']}")
        else:  # доповнення без товару в каталозі
            ф = None
        if ф is not None:
            місця.setdefault(р.get("слот"), []).append(ф)
    return місця


def картинка(образи, шлях):
    порядок = [м for м in МІСЦЯ if any(м in о for о in образи)]
    порядок += sorted({str(м) for о in образи for м in о} - set(порядок))
    рядки = [(м, н) for м in порядок for н in range(max(len(о.get(м, ())) for о in образи))]
    # Два стовпці речей на бік: картинка лишається читною з телефона.
    ш, в = КЛІТИНА
    бік = 2 * ш
    висота = в * ((len(рядки) + 1) // 2)
    полотно = Image.new("RGB", (2 * бік + ПРОМІЖОК, висота), "white")
    for с, о in enumerate(образи):
        for н, (м, к) in enumerate(рядки):
            if к < len(о.get(м, ())):
                полотно.paste(о[м][к], (с * (бік + ПРОМІЖОК) + (н % 2) * ш, (н // 2) * в))
    ImageDraw.Draw(полотно).rectangle([бік + ПРОМІЖОК // 2 - 2, 0, бік + ПРОМІЖОК // 2 + 2, висота], fill=(90, 90, 90))
    полотно.save(шлях, "JPEG", quality=85)


def прогони_з(теки):
    слова = {д["сцена"]: (д["слова"], д["фото"]) for д in ДНІ}
    прогони = {}
    for корінь in теки:
        for ф in корінь.glob("*/результат.json"):
            if "__спроба" in ф.parent.name:
                continue
            р = json.loads(ф.read_text(encoding="utf-8"))
            if р.get("стан", "картки") != "картки":
                continue
            сл, фото = слова.get(р["сцена"], ("", ""))
            прогони[(р["сцена"], р.get("сід", 3), р.get("бік", р.get("прохід")))] = (
                ф.parent, dict(р, слова=р.get("слова", сл), фото=р.get("фото", фото)))
    return прогони


def таблиця_ціни(прогони, к, шлях):
    """Ціна й час — по всіх прогонах боку разом: середнє (найменше–найбільше). Пари тут не розрізняються."""
    боки = {}
    for (_, _, бік), (тека, р) in прогони.items():
        д = боки.setdefault(бік, {"образ руки 1, ₴ (речі крамниць)": [], "модель за прогін, $ за списком CLI": [],
                                  "до всіх карток, с": [], "увесь прогін, с": []})
        д["образ руки 1, ₴ (речі крамниць)"].append(sum(к.get(x["id"].partition("@")[0], (0,))[0] for x in речі_руки(тека, "1")
                                                        if not x["id"].startswith("її-")))
        ціна = тека / "ціна.jsonl"
        if ціна.exists():
            д["модель за прогін, $ за списком CLI"].append(sum((json.loads(л)["result"] or {}).get("total_cost_usd", 0)
                                                               for л in ціна.read_text(encoding="utf-8").splitlines()))
        м = re.search(r"усі картки: ([\d.]+) с", (тека / "лог.txt").read_text(encoding="utf-8", errors="replace"))
        if м:
            д["до всіх карток, с"].append(float(м.group(1)))
        д["увесь прогін, с"].append(р["секунд"])
    назви = sorted(боки)
    клітина = lambda х: f"{statistics.mean(х):,.2f} ({min(х):,.2f}–{max(х):,.2f}; n={len(х)})".replace(",", " ") if х else "—"
    рядки = ["# Ціна й час", "", "Середнє по всіх прогонах боку (найменше–найбільше; n).", "",
             "| | " + " | ".join(назви) + " |", "|---|" + "---|" * len(назви)]
    рядки += [f"| {п} | " + " | ".join(клітина(боки[б][п]) for б in назви) + " |" for п in next(iter(боки.values()))]
    шлях.write_text("\n".join(рядки) + "\n", encoding="utf-8")


def головна():
    п = argparse.ArgumentParser(description=__doc__)
    п.add_argument("--з", type=Path, nargs="+", default=[ТУТ / "прогони"])
    п.add_argument("--куди", type=Path, default=ТУТ / "пари")
    п.add_argument("--ключ", type=Path, default=ТУТ / "ключ.json")
    п.add_argument("--ціни", type=Path, default=ТУТ / "ціна_час.md")
    п.add_argument("--зразок", action="store_true")
    п.add_argument("--жереб", type=int)
    а = п.parse_args()
    прогони = прогони_з(а.з)
    ключ = json.loads(а.ключ.read_text(encoding="utf-8")) if а.ключ.exists() else {}
    жереб = ключ.get("жереб", а.жереб if а.жереб is not None else secrets.randbits(32))
    к, пари, пропущені = каталог(), [], []
    for сцена, сід in sorted({(с, н) for с, н, _ in прогони}):
        боки = [прогони.get((сцена, сід, б)) for б in ("архів", "гілка")]
        if not all(боки):
            пропущені.append(f"{сцена} с{сід}: бракує боку")
            continue
        for рука in "12" if а.зразок else "1":
            чужі = sorted({р["id"] for тека, _ in боки for р in речі_руки(тека, рука) if р["id"].partition("@")[0] in ПОЗА_НАБОРОМ})
            if чужі and not а.зразок:
                пропущені.append(f"{сцена} с{сід}: річ поза набором {чужі}")
                continue
            порядок = ["архів", "гілка"]
            random.Random(f"{жереб}:{сцена}:{сід}:{рука}").shuffle(порядок)
            try:
                образи = [образ(прогони[(сцена, сід, б)][0], рука, к, боки[0][1]["фото"]) for б in порядок]
            except LookupError as помилка:
                пропущені.append(f"{сцена} с{сід}: {помилка}")
                continue
            пари.append((сцена, сід, рука, порядок, образи, боки[0][1]["слова"], чужі))
    random.Random(f"{жереб}:порядок").shuffle(пари)
    а.куди.mkdir(parents=True, exist_ok=True)
    for стара in а.куди.glob("пара-*.jpg"):
        стара.unlink()
    блоки = []
    for н, (_, _, _, _, образи, слова, _) in enumerate(пари, 1):
        шлях = а.куди / f"пара-{н:02}.jpg"
        картинка(образи, шлях)
        дані = base64.b64encode(шлях.read_bytes()).decode()
        кнопки = "".join(f"<label><input type=radio name=п{н} value=\"{в}\"> {в}</label>" for в in ("ліва", "права", "однаково"))
        блоки.append(f"<section><h2>Пара {н}</h2><p>«{html.escape(слова)}»</p><img src=\"data:image/jpeg;base64,{дані}\" alt=\"\">"
                     f"<div class=в>{кнопки}</div></section>")
    сторінка = """<!doctype html><html lang=uk><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Люстерко: пари</title><style>
body{font:15px/1.4 system-ui,sans-serif;margin:0 auto;max-width:1200px;padding:8px}img{width:100%}
.в{display:flex;gap:18px;justify-content:center;font-size:18px;padding:10px 0}textarea{width:100%;height:12em}</style>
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
    (а.куди / "пари.html").write_text(сторінка, encoding="utf-8")
    а.ключ.write_text(json.dumps({"жереб": жереб, "пари": {f"{н:02}": {"сцена": с, "сід": с_, "рука": р, "ліва": п_[0], "права": п_[1],
                                                                    **({"поза_набором": ч} if ч else {})}
                                                          for н, (с, с_, р, п_, _, _, ч) in enumerate(пари, 1)},
                                  "пропущені": пропущені}, ensure_ascii=False, indent=1), encoding="utf-8")
    if прогони:
        таблиця_ціни(прогони, к, а.ціни)
    print(f"пар {len(пари)}, пропущено {len(пропущені)}: {пропущені[:5]} → {а.куди}")


if __name__ == "__main__":
    головна()
