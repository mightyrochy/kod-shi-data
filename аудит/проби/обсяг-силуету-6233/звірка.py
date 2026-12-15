"""Читає записані входи K-SIL-03. Виводить коди й адреси без описів та даних людини."""

import argparse
import gzip
import json
from collections import defaultdict
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parents[3]
ПРОБИ = КОРІНЬ / "аудит/проби/Прогін-пачки-1214-хмара-3"
БАЗА = "джерела/каталог_записи_речей_v2.jsonl.gz"
МІСЦЯ = {"top": "верх", "bottom": "низ", "set": "комплект", "dress": "сукня"}
ПОЛЯ = ("fit", "silhouette")


def читати(шлях):
    return json.loads(шлях.read_text(encoding="utf-8"))


def обміни(сцена):
    for шлях in sorted((сцена / "VIDPOVIDI").glob("seed3_*.txt")):
        if not any(назва in шлях.name for назва in ("ПАКЕТ", "ОБРАЗИ", "ВИБІР")):
            continue
        рядки = шлях.read_text(encoding="utf-8").splitlines()
        межа = next(і for і, рядок in enumerate(рядки) if рядок.startswith("── ВІДПОВІДЬ"))
        запит = json.loads("\n".join(рядки[1:межа]))
        відповідь, _ = json.JSONDecoder().raw_decode("\n".join(рядки[межа + 1:]).lstrip())
        yield шлях.name.split("_")[1], запит, відповідь


def записи(сцени, запис_збірки):
    іди = set()
    описи = set()
    for _, картки, обміни_сцени in сцени:
        іди.update(р["id"] for к in картки for р in к["речі"])
        for _, запит, _ in обміни_сцени:
            if "pool" in запит:
                описи.update((р["kind"], р["description"]) for р in рядки_пулу(запит["pool"]))
    за_ідом = {}
    за_описом = defaultdict(dict)
    місця = {місце: вид for вид, місце in МІСЦЯ.items()}
    with gzip.open(запис_збірки or КОРІНЬ / БАЗА, "rt", encoding="utf-8") as файл:
        for рядок in файл:
            ід, запис = json.loads(рядок)
            місце, опис = запис["місце"], запис.get("опис")
            if ід in іди:
                за_ідом[ід] = запис
            if not isinstance(місце, str) or not isinstance(опис, str):
                continue
            ключ = (місця.get(місце), опис)
            if ключ in описи:
                за_описом[ключ].setdefault(ід, запис)
    return за_ідом, за_описом


def рядки_пулу(пул):
    for рядок in пул["rows"]:
        річ = dict(zip(пул["cols"], рядок, strict=True))
        if річ["kind"] in МІСЦЯ:
            yield річ


def позначка(код):
    return "/".join(str(код.get(поле, "—")) for поле in ПОЛЯ)


def коди(річ, код):
    частини = код.get("parts")
    if річ["слот"] == "комплект" and isinstance(частини, list):
        return " · ".join(f"{ч.get('slot') or ч.get('kind')} {позначка(ч)}" for ч in частини)
    return позначка(код)


def вибране(картки, обміни_сцени, за_ідом):
    вибори = [(н, з, в) for н, з, в in обміни_сцени if "chosen" in в and "verdict" in з]
    assert len(вибори) == 2
    # Коли руки вибрали різні іди, відповіді можуть прийти у зворотному порядку.
    вибори.sort(key=lambda в: next(к["рука"] for к in картки if к["вирок"].split(":", 1)[0] == в[2]["chosen"]))
    for картка, (номер, запит, відповідь) in zip(картки, вибори, strict=True):
        ід_образу = відповідь["chosen"]
        assert ід_образу == картка["вирок"].split(":", 1)[0]
        образ, = (о for о in запит["verdict"] if о["id"] == ід_образу)
        додатки = образ.get("additions", [])
        assert {р["name"] for р in додатки} <= {р["назва"] for р in картка["речі"]}
        assert len(образ["items"]) + len(додатки) == len(картка["речі"])
        власні = {р["n"]: р.get("record", {}) for р in запит.get("her_items", [])}
        print(f"рука {картка['рука']} · обмін {номер} · {картка['вирок']} · worn={образ.get('worn', '—')}")
        for річ in картка["речі"]:
            місце, ід = річ["слот"], річ["id"]
            if місце in МІСЦЯ.values() or місце in ("верхній_шар", "пояс"):
                код = за_ідом.get(ід, {}).get("код", власні.get(ід, {}))
                print(f"  {місце}\t{ід}\t{коди(річ, код)}")


def пул(запит, за_описом, словник):
    for рядок in рядки_пулу(запит["pool"]):
        вид = рядок["kind"]
        if вид not in ("top", "bottom"):
            continue
        збіги = за_описом.get((вид, рядок["description"]), [])
        if len(збіги) != 1:
            yield рядок["n"], МІСЦЯ[вид], f"збігів опису {len(збіги)}"
            continue
        (ід, запис), = збіги.items()
        код = запис["код"]
        fit, silhouette = (код.get(поле) for поле in ПОЛЯ)
        if not all(код.get(поле) in словник[поле] for поле in ПОЛЯ):
            continue
        # Пошук явних свідчень у значеннях словника для тестів, без обчислення правила.
        if fit == "oversized" or silhouette in ("wide", "full", "cocoon"):
            yield рядок["n"], МІСЦЯ[вид], ід, позначка(код)


def main():
    парсер = argparse.ArgumentParser(description=__doc__)
    парсер.add_argument("--запис-збірки", type=Path, help="записи v2 на момент прогону")
    аргументи = парсер.parse_args()
    сцени, версії = [], set()
    for шлях in sorted(ПРОБИ.glob("*__ПІСЛЯ")):
        версії.add(читати(шлях / "результат.json")["sha"])
        знімок = читати(шлях / "знімки/вихід_збору_seed3.json")
        картки = sorted((к for к in знімок["картки"] if к["рука"] in (1, 2)), key=lambda к: к["рука"])
        сцени.append((шлях.name.split("__")[0], картки, list(обміни(шлях))))
    assert len(сцени) == 8
    sha, = версії
    print(f"Знімок прогону {sha}")
    за_ідом, за_описом = записи(сцени, аргументи.запис_збірки)
    мітки = читати(КОРІНЬ / "джерела/ядро/дані/мітки_речі.json")
    словник = {поле: мітки["поля"][поле]["значення"]["коди"] for поле in ПОЛЯ}
    for назва, картки, обміни_сцени in сцени:
        assert len(картки) == 2
        print(f"\n{назва}")
        вибране(картки, обміни_сцени, за_ідом)
        for номер, запит, _ in обміни_сцени:
            if "pool" in запит:
                print(f"пул обміну {номер}")
                for факт in пул(запит, за_описом, словник):
                    print("  " + "\t".join(факт))


    за_ідом_пулу = {ід: з for збіги in за_описом.values() for ід, з in збіги.items()}
    for верх, низ in (("ж-02347@gepur.com", "ж53-518cc711e63696e45f71@tm-beart.com"),
                      ("ж-10956@skripka.com.ua", "ж-06437@alot.com.ua")):
        print(f"Контроль носіння {верх} і {низ}")
        межа_носіння(за_ідом_пулу[верх], за_ідом_пулу[низ])


def межа_носіння(верх, низ):
    """Фіксовані входи для проби. Змінюємо лише спосіб носіння в тих самих записах."""
    from ядро import річ, суд
    from ядро.поняття import Ситуація

    записи = {н: річ.читати({"id": н, "слот": з["місце"], "мітки_речі": з}) for н, з in
              (("ф1", верх), ("ф2", низ))}
    for значення in (None, "none", "defined_waist", "exposed_wrist"):
        як = ({"item": "ф1", "visible_line": значення}, {"item": "ф2", "visible_line": "none"})
        висновок = суд.судити_фото(записи, Ситуація(1), {}, носіння=як)
        адреси = [з.речі for з in висновок.заяви if з.правило == "K-SIL-03"]
        print(f"  видима лінія {значення} → {адреси}")
        assert адреси == ([("ф1", "ф2")] if значення == "none" else [])


if __name__ == "__main__":
    main()
