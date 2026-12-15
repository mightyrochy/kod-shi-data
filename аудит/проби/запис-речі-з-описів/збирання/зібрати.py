"""Збирає один знімок із журналів моделі, без мережі, читання фото й пошуку слів у тексті."""
import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
КОРІНЬ = ТУТ.parents[3]
sys.path.insert(0, str(КОРІНЬ / "джерела"))
import ознаки  # noqa: E402
import оцінка  # noqa: E402
import вода  # noqa: E402
import параметри  # noqa: E402
import стопа  # noqa: E402
import підошва  # noqa: E402
from ядро import запис, відтінки, читач  # noqa: E402
from ядро.поняття import НЕВІДОМО  # noqa: E402

УТОЧНЕННЯ = json.loads((ТУТ / "уточнення.json").read_text())
НАЗВИ = json.loads((ТУТ / "відтінки.json").read_text())
ВИНЯТКИ = json.loads((ТУТ / "описи.json").read_text())


БЕЗ_ПОКАЗУ = json.loads((ТУТ / "без_показу.json").read_text())


def рядки(тека, історія=False):
    бачені = set()
    for файл in sorted(Path(тека).glob("*.jsonl.gz")):
        with gzip.open(файл) as вхід:
            for рядок in вхід:
                дані = json.loads(рядок)
                ід = дані["ід"]
                if not історія and ід in бачені:
                    raise ValueError(f"Повтор {ід}")
                бачені.add(ід)
                yield ід, дані


def палітра(колір, правки):
    if isinstance(колір, str) and колір.startswith("["):
        try:
            колір = json.loads(колір)
        except ValueError:
            return колір
    if not isinstance(колір, list):
        return колір
    вихід = []
    for пункт in колір:
        п = пункт if isinstance(пункт, dict) else {"shade": пункт}
        назва = п.get("shade")
        if not isinstance(назва, str):
            if not вихід:
                return "unknown"
            continue
        if назва in правки.get("оздоба", ()):
            continue
        код = правки.get("відтінки", {}).get(назва) or відтінки.блок(назва) or НАЗВИ.get(назва)
        if п.get("share") == 0:
            continue
        вихід.append({**п, "shade": код or назва})
    return вихід or "unknown"


def відповіді(рядок):
    """Назву та склад комплекту модель визначила окремо. Відповіді про факти йдуть за ними."""
    таблиця, вид = None, {}
    for сире in рядок["сирі_відповіді"]:
        дані = читач.перший_обʼєкт(сире)[0] or {}
        код = дані.get("code")
        if not isinstance(код, dict):
            continue
        if "kind" in код:
            вид = код
        if len(код) > 4:
            таблиця = дані
            break
    if таблиця is None:
        raise ValueError(f"Немає відповіді про факти {рядок['ід']}")
    return таблиця, вид


def частини(код, вид, правки):
    склад = код.get("parts")
    if not isinstance(склад, list) and код.get("kind") == "set":
        склад = вид.get("parts")
    if not isinstance(склад, list):
        return код.get("parts", "unknown")
    вихід = []
    поправки = {п["номер"]: п for п in правки.get("поправки_частин", [])}
    for н, ч in enumerate(склад):
        зміна = поправки.get(н, {})
        if зміна.get("дублікат"):
            continue
        ч = dict(ч) if isinstance(ч, dict) else {"kind": ч}
        ч = {п: в for п, в in ч.items() if п not in запис.ВИВЕДЕНІ or п == "slot"}
        if "kind" in зміна:
            ч["kind"] = зміна["kind"]
        види = запис.місця_виду(ч["kind"]) if isinstance(ч.get("kind"), str) else ()
        if len(види) == 1:
            ч["slot"] = види[0]
        for п in (*запис.ОЦІНКИ, "dressiness_basis"):
            ч.pop(п, None)
        if "colour" in ч:
            ч["colour"] = палітра(ч["colour"], правки)
        вихід.append(ч)
    return вихід


def джерела_частин(рядок, код, правки):
    """Зіставляє окремі відповіді про складники. Слова про цілий комплект не успадковуються."""
    склад = код.get("parts")
    описи = рядок["запис"].get("частини_запису")
    if not описи or not isinstance(склад, list):
        return
    сирі = рядок["сирі_відповіді"][-len(описи):]
    дублікати = {п["номер"] for п in правки.get("поправки_частин", []) if п.get("дублікат")}
    сирі = [т for н, т in enumerate(сирі) if н not in дублікати]
    if len(сирі) != len(склад):
        raise ValueError(f'Різний склад комплекту {рядок["ід"]}')
    вихід = []
    for сире, ч in zip(сирі, склад):
        запис_частини = запис.розібрати(сире, ч["slot"])
        поля = [п for п in запис_частини["крамниця"] if п != "kind"
                and ч.get(п) not in (НЕВІДОМО, None, [], "none")
                and ч[п] == запис_частини["код"].get(п)]
        вихід.append({"kind": ч["kind"], "крамниця": поля})
    return вихід


def скласти(ід, рядок):
    з = рядок["запис"]
    правки = УТОЧНЕННЯ.get(ід, {})
    дані, вид = відповіді(рядок)
    код = дані["code"]
    # Беремо сказане моделлю до втручання словника фраз. Він, зокрема, переносив рукави сусідньої речі.
    код["kind"] = з["код"].get("kind", НЕВІДОМО)
    код["parts"] = частини(з["код"], вид, правки)
    дані["from_shop"] = джерела = list(з["крамниця"])
    крамниця = дані.get("shop_says") or {}
    for поле in ("heel_cm", "lining"):
        слово = крамниця.get(поле)
        if слово not in (None, "unknown", "uncertain", [], НЕВІДОМО):
            знач, збій = запис.поле_запису(поле, слово, з["місце"], повний=True)
            if not збій and знач != НЕВІДОМО:
                код[поле] = знач
                джерела.append(поле)
        if поле not in джерела and поле == "lining":
            код[поле] = НЕВІДОМО
    сирий = код.get("colour")
    код["colour"] = палітра(сирий, правки)
    for поле in (*запис.ОЦІНКИ, "dressiness_basis"):
        код.pop(поле, None)
    первинні = {п: код.get(п) for п in правки if п in запис.ПОЛЯ}
    код.update({п: в for п, в in правки.items() if п in запис.ПОЛЯ})
    for поле, додати in правки.get("з_крамниці", {}).items():
        if додати:
            джерела.append(поле)
        else:
            джерела[:] = [п for п in джерела if п != поле]
    if "heel_cm" in правки and правки["heel_cm"] != НЕВІДОМО:
        джерела.append("heel_cm")
    опис = ВИНЯТКИ.get(ід, з["опис"])
    місце = правки.get("місце", з["місце"])
    р, _ = запис.record_description(опис, json.dumps(дані, ensure_ascii=False), місце, shop=True)
    if ід in БЕЗ_ПОКАЗУ:
        р["без_показу"] = БЕЗ_ПОКАЗУ[ід]
    р["картка"] = рядок["картка"]
    if перелік := джерела_частин(рядок, р["код"], правки):
        р["джерела_частин"] = перелік
    if "місце" in правки:
        первинні["місце"] = з["місце"]
    if первинні:
        р["уточнено"] = первинні
    if код["colour"] != сирий:
        р["названі_кольори"] = сирий
    for поле in ("частини_запису", "опис_каже", "вид_з"):
        if поле in з:
            р[поле] = з[поле]
    return р


def зібрати(описи, факти, вихід, *, без_оцінок=False):
    оцінки = {} if без_оцінок else json.loads(gzip.decompress((ТУТ / "оцінки.json.gz").read_bytes()))
    картки = параметри.індекс(КОРІНЬ / "каталог_записи_v1.jsonl.gz", вода.ЗАЯВИ)
    перші = {}
    for ід, р in рядки(описи, історія=True):
        перші.setdefault(ід, set()).add((р["картка"], р["статус"], р.get("запис", {}).get("опис")))
    кількість = Counter()
    збої = Counter()
    with вихід.open("wb") as архів, gzip.GzipFile(filename="", fileobj=архів, mode="wb", mtime=0,
                                                 compresslevel=6) as файл:
        for ід, в in рядки(факти):
            if (в["картка"], в["статус"], в.get("запис", {}).get("опис")) not in перші.pop(ід):
                raise ValueError(f"Різні знімки {ід}")
            if в["статус"] != "ok":
                кількість[в["статус"]] += 1
                continue
            р = скласти(ід, в)
            параметри.доповнити(р, картки[ід])
            стопа.доповнити(ід, р)
            підошва.доповнити(р)
            вода.звірити(ід, р)
            ознаки.деталі(р)
            if not без_оцінок:
                оцінка.вкласти(р, оцінки.pop(ід))
                # Відбиток охоплює точно ті дані, які бачила модель. Додаткове джерело читаємо після звірки.
                параметри.утеплення_картки(р, картки[ід])
            кількість["записів"] += 1
            збої.update(з.split(":")[0] for з in р["збої"])
            for п in ("kind", "colour", "sleeve_length", "length", "heel_cm", "dressiness", "fiber", "material"):
                знач, помилка = запис.поле_факту(п, р["код"].get(п, НЕВІДОМО), р["місце"])
                if знач not in (None, НЕВІДОМО) and not помилка:
                    кількість[п] += 1
            файл.write((json.dumps([ід, р], ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    if перші or оцінки:
        raise ValueError("Не всі ID зведено")
    print(кількість, збої.most_common(12), hashlib.sha256(вихід.read_bytes()).hexdigest())


if __name__ == "__main__":
    import argparse
    парсер = argparse.ArgumentParser(description=__doc__)
    for назва in ("описи", "факти", "вихід"):
        парсер.add_argument(назва, type=Path)
    парсер.add_argument("--без-оцінок", action="store_true", help="вхід для партії.py підготувати")
    зібрати(**vars(парсер.parse_args()))
