"""Дошка 17722: чи доходить її день до тексту картки її словами — на записах Sonnet.

Для кожної записаної відповіді тексту картки (`VIDPOVIDI/*.txt` з `facts` і `text`), у фактах якої є смуга погоди її
дня, рахує: чи стоять у text її слова про погоду (останнє слово уривку смуги: «вісім», «десять»), чи «мороз» замість
них, чи погоди нема; чи стоять хвилини пішки (факт `пішки_хв`); чи названо всі факти дня (`ДЕНЬ`) в about одного
речення; а коли взуття складу має `sole` — чи названо підошву
(«підошв», «протектор» чи слово з її `sole`). Слова відповіді лічить лише цей вимір, продукт їх не читає.

Запуск із кореня: python3 аудит/звіти/показ-день-її-словами-0712/виміряти.py аудит/проби/<тека> …
"""
import glob
import json
import os
import re
import sys

ДЕНЬ = ("подія", "смуга_погоди", "опади", "рух", "пішки_хв")


def розібрати(шлях):
    """(запит, відповідь) записаного виклику чи None."""
    текст = open(шлях, encoding="utf-8").read()
    if "── ВІДПОВІДЬ" not in текст:
        return None
    промпт, відповідь = текст.split("── ВІДПОВІДЬ", 1)
    try:
        запит = json.JSONDecoder().raw_decode(промпт[промпт.index('{"task"'):])[0]
        return запит, json.JSONDecoder().raw_decode(відповідь[відповідь.index("{"):])[0]
    except ValueError:
        return None


def факти(о):
    if isinstance(о, dict):
        if isinstance(о.get("facts"), dict):
            return о["facts"]
        о = list(о.values())
    for в in о if isinstance(о, list) else ():
        if р := факти(в):
            return р
    return None


def слова(в):
    if isinstance(в, dict):
        return [с for х in в.values() for с in слова(х)]
    if isinstance(в, list):
        return [с for х in в for с in слова(х)]
    return re.findall(r"\w{5,}", str(в))


def main(теки):
    підсумок = {}
    for тека in теки:
        for шлях in sorted(glob.glob(тека + "/**/VIDPOVIDI/*.txt", recursive=True)):
            if not (р := розібрати(шлях)):
                continue
            запит, відповідь = р
            ф = факти(запит)
            if not ф or not isinstance(відповідь, dict) or "text" not in відповідь:
                continue
            поля = {х.get("field"): х.get("value") for х in ф.values() if isinstance(х, dict)}
            if "смуга_погоди" not in поля:
                continue
            сказано = " ".join(с.get("says", "") for с in відповідь["text"])
            уривок = (поля["смуга_погоди"] or {}).get("уривок") or ""
            її = уривок.split()[-1] if уривок else ""
            к = "%s %s" % (os.path.basename(тека.rstrip("/")), шлях.split("/")[-3].split("__")[0])
            п = підсумок.setdefault(к, dict(карток=0, погода_її_словами=0, мороз_замість=0, погоди_нема=0,
                                            з_хвилинами=0, хвилини_сказано=0, усі_факти_дня_в_одному=0,
                                            зі_взуттям_sole=0,
                                            підошву_названо=0, без_підошви=[]))
            п["карток"] += 1
            if її and її in сказано:
                п["погода_її_словами"] += 1
            elif re.search("мороз", сказано, re.I):
                п["мороз_замість"] += 1
            else:
                п["погоди_нема"] += 1
            if "пішки_хв" in поля:
                п["з_хвилинами"] += 1
                п["хвилини_сказано"] += bool(re.search(r"\b20\b|двадцят", сказано))
            день = {н for н, х in ф.items() if isinstance(х, dict) and х.get("field") in ДЕНЬ}
            п["усі_факти_дня_в_одному"] += any(день <= set(с.get("about") or ()) for с in відповідь["text"])
            взуття = [х["sole"] for х in ф.values() if isinstance(х, dict) and х.get("state") == "item" and х.get("sole")]
            if взуття and поля.get("опади") is not None:
                п["зі_взуттям_sole"] += 1
                названо = bool(re.search("підошв|протектор", сказано, re.I)) or any(
                    с[:5].lower() in сказано.lower() for п_ in взуття for с in слова(п_))
                п["підошву_названо"] += названо
                if not названо:
                    п["без_підошви"].append(os.path.basename(шлях)[:8])
    разом = {}
    for к, п in підсумок.items():
        print(к, json.dumps(п, ensure_ascii=False))
        for поле, число in п.items():
            if isinstance(число, int):
                разом[поле] = разом.get(поле, 0) + число
    print("разом", json.dumps(разом, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
