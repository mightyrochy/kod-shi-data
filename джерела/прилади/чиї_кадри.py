# -*- coding: utf-8 -*-
"""ЧИЇ КАДРИ: котре фото товару показує котрий колір, коли крамниця цього не каже (корінь `Річ-кадр-варіант`).

Крамниця продає товар у кількох кольорах, а галерею дає одну на всі. Колір без свого фото жінці не показують, тож такі
речі пропадали всі. Жнива лишають у них `кадри_без_господаря`; тут модель із зором дивиться на них раз на товар і каже,
який колір із переліку крамниці на кожному. Кольору, якого на жодному кадрі не видно, фото не дістається.

Удруге про товар питають, лише коли крамниця додала кадр чи колір. Знайдені кадри лягають у `каталог_показ.json.gz`
(`адреси`): звідти їх беруть добір, картка й збірка (`фід_фото.накласти_показ`), і річ сама стає в чергу запису.
Назвала крамниця кадр кольору сама — діє її слово.

ФАЙЛ `каталог_чиї_кадри.jsonl`: рядок — [товар, {"кольори": […], "кадри": {адреса без запиту: колір або null}}], за товаром.

ЗАПУСК (з `джерела/`)
  python3 прилади/чиї_кадри.py                                    скільки товарів ще не питано; нічого не пише
  python3 прилади/чиї_кадри.py --питати [--ліміт 20] [--паралельно 6]   лише з дозволу власника на прохід
"""
import argparse
import concurrent.futures
import gzip
import html
import json
import os
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

ДЖЕРЕЛА = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ДЖЕРЕЛА), str(ДЖЕРЕЛА / "прилади")]

import за_підпискою  # noqa: E402
from ядро.прийом_запису import КрокСпинився  # noqa: E402

ВІДПОВІДІ = ДЖЕРЕЛА / "каталог_чиї_кадри.jsonl"
ПОКАЗ = ДЖЕРЕЛА / "каталог_показ.json.gz"
ПАРАМ = "кадри_без_господаря"
КАДРІВ = 40      # стільки знімків іде в один запит; довшої галереї з цих крамниць не траплялось
ЗБЕРІГАТИ_ЩО = 25    # обрив забере не більш як стільки відповідей
СТОРОНА = 700    # кольору більшого знімка не треба

ЗАПИТ = """A Ukrainian shop sells one item in several colours and does not say which photo shows which colour. The numbered photos above are its gallery.

Item: {назва}
Colours on sale, in the shop's own words:
{кольори}

For every photo look only at this item, not at the clothes worn with it, and say which of these colours it is. The shop's colour names can be fanciful, so weigh each photo against the whole list and against the other photos. Some colours on sale may have no photo, and some photos may show a colour that is no longer on sale: answer null for those. Photos given the same colour must show the same shade; a photo of a clearly different shade is another colour or null. Answer null too when two names fit equally well, or when the photo shows the item in several colours at once.

Reply with JSON only: {{"photos": [{{"photo": 1, "looks": "the item's colour as you see it", "colour": "A" or null}}, ...]}}"""


@dataclass
class Товар:
    """Товар крамниці, у якого котромусь кольору бракує фото. `речі` — {ід: колір} лише таких кольорів."""
    назва: str
    кольори: list
    кадри: list
    речі: dict


def без_запиту(адреса):
    return адреса.partition("?")[0]


def _колір(офер):
    п = офер.get("параметри") or {}
    стиль = п.get("~стиль")
    return " ".join(х for х in (п.get("колір"), f"({стиль})" if стиль else None) if х)


def товари(офери):
    """{товар: Товар} — кожен товар, у якого є кадри без господаря. Колір, що двом речам товару той самий, речей не
    розрізняє: він у переліку раз, а фото за ним не дається нікому."""
    групи = defaultdict(list)
    for о in офери:
        групи[без_запиту(о.get("url") or "")].append(о)
    вихід = {}
    for ключ, група in групи.items():
        кадри = dict.fromkeys(а for о in група for а in ((о.get("параметри") or {}).get(ПАРАМ) or "").split())
        лічба = Counter(map(_колір, група))
        речі = {о["id"]: _колір(о) for о in група
                if (о.get("параметри") or {}).get(ПАРАМ) and _колір(о) and лічба[_колір(о)] == 1}
        if ключ and речі:
            вихід[ключ] = Товар(html.unescape(група[0].get("назва") or ""), sorted(filter(None, лічба)), list(кадри), речі)
    return вихід


def відомо(товар, відповідь):
    """Чи модель уже бачила кожен кадр і кожен колір товару."""
    return відповідь is not None and set(товар.кольори) <= set(відповідь["кольори"]) \
        and {без_запиту(а) for а in товар.кадри[:КАДРІВ]} <= set(відповідь["кадри"])


def запитати(товар, спитати=за_підпискою.спитати, кадр=за_підпискою.кадр):
    """Один запит про товар → відповідь для файла. Номер стоїть перед кожним знімком: без нього модель у довгій
    галереї збивається з ліку. Відповідь не за формою — ValueError."""
    кадри, вміст = товар.кадри[:КАДРІВ], []
    for номер, адреса in enumerate(кадри, 1):
        вміст += [{"type": "text", "text": f"Photo {номер}:"}, кадр(адреса, СТОРОНА)]
    мітки = {_мітка(і): колір for і, колір in enumerate(товар.кольори)}
    перелік = "\n".join(f"{м}. {к}" for м, к in мітки.items())
    текст = спитати([*вміст, {"type": "text", "text": ЗАПИТ.format(назва=товар.назва, кольори=перелік)}])
    try:
        фото = {р["photo"]: р["colour"] for р in json.loads(текст[текст.index("{"):текст.rindex("}") + 1])["photos"]}
        if set(фото) != set(range(1, len(кадри) + 1)) or not set(фото.values()) <= {None, *мітки}:
            raise ValueError("не ті номери чи мітки")
    except (KeyError, TypeError, ValueError) as збій:
        raise ValueError(f"відповідь не за формою ({збій}): {текст[:200]}") from збій
    return {"кольори": товар.кольори, "кадри": {без_запиту(а): мітки.get(фото[н]) for н, а in enumerate(кадри, 1)}}


def _мітка(номер):
    return chr(65 + номер) if номер < 26 else _мітка(номер // 26 - 1) + _мітка(номер % 26)


def накласти(показ, усі, відповіді):
    """Дані показу з кадрами, які назвала модель. Її попередні кадри знімаються, тож річ, якій крамниця дала своє фото,
    і кадр, якого в галереї вже нема, тут не лишаються. Кольору на жодному кадрі не видно — знімається й адреса, колись
    узята зі сторінки товару: сторінка показує головний кадр, чийого б кольору він не був."""
    названі = {а for відповідь in відповіді.values() for а in відповідь["кадри"]}
    адреси = {ід: кадри for ід, кадри in показ["адреси"].items() if not all(без_запиту(а) in названі for а in кадри)}
    без_показу = dict(показ["без_показу"])
    for ключ, товар in усі.items():
        if ключ not in відповіді:
            continue
        чиї = відповіді[ключ]["кадри"]
        for ід, колір in товар.речі.items():
            свої = [а for а in товар.кадри if чиї.get(без_запиту(а)) == колір]
            адреси.pop(ід, None)
            if свої:
                адреси[ід] = свої
                без_показу.pop(ід, None)
    return {**показ, "адреси": адреси, "без_показу": без_показу}


def _прочитати(шлях):
    if not шлях.exists():
        return {}
    with open(шлях, encoding="utf-8") as ф:
        return dict(json.loads(р) for р in ф if р.strip())


def _записати(шлях, дані):
    тимчасовий = шлях.with_name(шлях.name + ".нове")
    тимчасовий.write_bytes(дані)
    os.replace(тимчасовий, шлях)


def зберегти(усі, відповіді, файл=ВІДПОВІДІ, показ=ПОКАЗ):
    """Відповіді — у свій файл, їхні кадри — в дані показу; без змін файли лишаються байт у байт."""
    _записати(файл, "".join(json.dumps([т, відповіді[т]], ensure_ascii=False) + "\n" for т in sorted(відповіді)).encode())
    with gzip.open(показ, "rt", encoding="utf-8") as ф:
        було = json.load(ф)
    стало = накласти(було, усі, відповіді)
    if стало != було:
        _записати(показ, gzip.compress(json.dumps(стало, ensure_ascii=False, sort_keys=True).encode(), mtime=0))


def пройти(черга, відповіді, спитати_товар, паралельно, зберегти_все):
    """Питає товари черги; збій одного решти не спиняє. Повертає {товар: чому не вийшло}."""
    збої = {}
    with concurrent.futures.ThreadPoolExecutor(паралельно) as робітники:
        задачі = {робітники.submit(спитати_товар, товар): ключ for ключ, товар in черга.items()}
        for скільки, задача in enumerate(concurrent.futures.as_completed(задачі), 1):
            ключ = задачі[задача]
            try:
                відповіді[ключ] = задача.result()
            except concurrent.futures.CancelledError:
                continue
            except КрокСпинився as збій:
                збої[ключ] = f"спинено: {збій}"
                for інша in задачі:
                    інша.cancel()
            except (OSError, ValueError) as збій:
                збої[ключ] = str(збій)
            if скільки % ЗБЕРІГАТИ_ЩО == 0:
                зберегти_все()
    зберегти_все()
    return збої


def main():
    розбір = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    розбір.add_argument("--питати", action="store_true")
    розбір.add_argument("--ліміт", type=int)
    розбір.add_argument("--паралельно", type=int, default=6)
    а = розбір.parse_args()
    import фід_каталог
    import фід_розбір
    усі = товари(фід_розбір.офери_фіду(фід_каталог.каталог_на_диску("каталог_повний.xml")))
    відповіді = _прочитати(ВІДПОВІДІ)
    черга = {к: т for к, т in усі.items() if not відомо(т, відповіді.get(к))}
    print(f"товарів із кадрами без господаря: {len(усі)}, речей у них без фото: {sum(len(т.речі) for т in усі.values())}; "
          f"ще не питано: {len(черга)}")
    if not а.питати:
        return
    збої = пройти(dict(list(черга.items())[:а.ліміт]), відповіді, запитати, а.паралельно, lambda: зберегти(усі, відповіді))
    знайшли = sum(колір in (відповіді.get(к) or {"кадри": {}})["кадри"].values() for к, т in усі.items() for колір in т.речі.values())
    print(f"дістали фото: {знайшли} речей; не вийшло: {len(збої)}")
    for ключ, чому in sorted(збої.items()):
        print(f"  {ключ}: {чому}")


if __name__ == "__main__":
    main()
