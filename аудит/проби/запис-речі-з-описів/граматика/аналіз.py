"""Англійська граматика цілого опису без переліку характеристик товару."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

КОРІНЬ = Path(__file__).resolve().parents[1]


def проби(тип):
    вихід = {}
    for тека in ("початок", "частини/5908-01"):
        for шлях in sorted((КОРІНЬ / тека / тип).glob("*.jsonl.gz")):
            with gzip.open(шлях) as ф:
                for р in map(json.loads, ф):
                    assert р["ід"] not in вихід
                    вихід[р["ід"]] = р
    assert len(вихід) == 400
    return вихід


def відбиток(текст):
    return hashlib.sha256(текст.encode()).hexdigest()


def мережа():
    import en_core_web_sm
    return en_core_web_sm.load(exclude=["ner"])


def дерево(документ):
    return [(с.idx, с.text, с.lemma_, с.pos_, с.dep_, с.head.i) for с in документ]


def зберегти(тека, частина, опис):
    вихід = тека / f"{частина}.jsonl.gz"
    тимчасовий = вихід.with_suffix(".tmp")
    модель = мережа()
    with gzip.open(тимчасовий, "wt", compresslevel=3, encoding="utf-8") as ф:
        for н, (ід, документ) in enumerate(zip(опис, модель.pipe(опис.values(), batch_size=32), strict=True), 1):
            assert документ.text == опис[ід]
            дані = [ід, відбиток(документ.text), дерево(документ)]
            print(json.dumps(дані, ensure_ascii=False, separators=(",", ":")), file=ф)
            if н % 1000 == 0:
                print(частина, н, flush=True)
    тимчасовий.replace(вихід)
    print(частина, len(опис), flush=True)


def читати(шлях):
    with gzip.open(шлях) as ф:
        yield from map(json.loads, ф)


def відібрати(тека):
    тексти = проби("вхід")
    вихід = {}
    for ч in range(3):
        for і, х, розбір in читати(тека / f"{ч}.jsonl.gz"):
            if і in тексти:
                assert відбиток(тексти[і]["опис"]) == х
                вихід[і] = [і, х, розбір]
    assert вихід.keys() == тексти.keys()
    with gzip.open(тека / "проба.jsonl.gz", "wt", encoding="utf-8") as ф:
        for і in тексти:
            print(json.dumps(вихід[і], ensure_ascii=False, separators=(",", ":")), file=ф)


if __name__ == "__main__":
    архів, тека = map(Path, sys.argv[1:])
    тека.mkdir(exist_ok=True, parents=True)
    with gzip.open(архів) as ф:
        з_каталогу = {і: р["опис"] for і, р in map(json.loads, ф)}
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as пул:
        роботи = [пул.submit(зберегти, тека, ч, dict(list(з_каталогу.items())[ч::3])) for ч in range(3)]
        for робота in роботи:
            робота.result()
    відібрати(тека)
