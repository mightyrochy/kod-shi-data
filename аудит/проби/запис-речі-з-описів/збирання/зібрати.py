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
from ядро import запис, відтінки, читач  # noqa: E402
from ядро.поняття import НЕВІДОМО  # noqa: E402

УТОЧНЕННЯ = json.loads((ТУТ / "уточнення.json").read_text())
НАЗВИ = json.loads((ТУТ / "відтінки.json").read_text())
ОЦІНКИ = json.loads(gzip.decompress((ТУТ / "оцінки.json.gz").read_bytes()))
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


def частини(код, вид, оцінки, правки):
    склад = код.get("parts")
    if not isinstance(склад, list) and код.get("kind") == "set":
        склад = вид.get("parts")
    if not isinstance(склад, list):
        return код.get("parts", "unknown")
    вихід = []
    for ч in склад:
        ч = dict(ч) if isinstance(ч, dict) else {"kind": ч}
        ч = {п: в for п, в in ч.items() if п not in запис.ВИВЕДЕНІ or п == "slot"}
        види = запис.місця_виду(ч["kind"]) if isinstance(ч.get("kind"), str) else ()
        if len(види) == 1:
            ч["slot"] = види[0]
        ключ = (ч.get("kind"), ч.get("slot"))
        збіг = [к for к in оцінки.get("частини", []) if (к["kind"], к["slot"]) == ключ]
        if len(збіг) == 1 and sum(isinstance(п, dict) and п.get("kind") == ч.get("kind") for п in склад) <= 1:
            ч.update(збіг[0])
        if "colour" in ч:
            ч["colour"] = палітра(ч["colour"], правки)
        вихід.append(ч)
    return вихід


def скласти(ід, рядок):
    з = рядок["запис"]
    правки = УТОЧНЕННЯ.get(ід, {})
    оцінки = ОЦІНКИ[ід]
    дані, вид = відповіді(рядок)
    код = дані["code"]
    # Беремо сказане моделлю до втручання словника фраз. Він, зокрема, переносив рукави сусідньої речі.
    код["kind"] = з["код"].get("kind", НЕВІДОМО)
    код["parts"] = частини(з["код"], вид, оцінки, правки)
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
    код.update(оцінки["річ"])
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
    р = запис.з_опису(опис, json.dumps(дані, ensure_ascii=False), місце, картка=True)
    if ід in БЕЗ_ПОКАЗУ:
        р["без_показу"] = БЕЗ_ПОКАЗУ[ід]
    р["картка"] = рядок["картка"]
    р["оцінено"] = оцінки["джерело"]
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


def зібрати(описи, факти, вихід):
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
            кількість["записів"] += 1
            збої.update(з.split(":")[0] for з in р["збої"])
            for п in ("kind", "colour", "sleeve_length", "length", "heel_cm", "dressiness", "fiber", "material"):
                знач, помилка = запис.поле_факту(п, р["код"].get(п, НЕВІДОМО), р["місце"])
                if знач not in (None, НЕВІДОМО) and not помилка:
                    кількість[п] += 1
            файл.write((json.dumps([ід, р], ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    if перші or кількість["записів"] != len(ОЦІНКИ):
        raise ValueError("Не всі ID зведено")
    print(кількість, збої.most_common(12), hashlib.sha256(вихід.read_bytes()).hexdigest())


if __name__ == "__main__":
    зібрати(*map(Path, sys.argv[1:]))
