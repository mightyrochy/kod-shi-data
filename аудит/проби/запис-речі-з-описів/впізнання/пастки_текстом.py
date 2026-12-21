"""Дві пастки: базова чорна футболка (лише текст; фото — затемнений кадр ж-03723) і дві майже однакові речі.

    python3 пастки_текстом.py   # -> відповіді/пастки_текстом.json
"""
import json
from concurrent.futures import ThreadPoolExecutor
from впізнання import ТУТ, ВИБРАТИ, ДОПИСАТИ, СУСІДИ, Каталог, _ряд, дописати, додати, модель, фото

к = Каталог()
вих = {}
речі = {р["id"]: р for р in json.loads((ТУТ / "речі.json").read_text(encoding="utf-8"))}


def футболка(н):
    чорні = [(ід, о) for ід, м, в, о, _ in к.р if м == "верх" and в == "t_shirt" and "black" in о.lower()[:120]
             and "short" in о.lower() and "no visible" in о.lower() and "print" in о.lower() and "white" not in о.lower()]
    чорні.sort()
    ід, о = чорні[len(чорні) * н // 4]
    с = к.сусіди(о, "верх", "t_shirt", ід.split("@")[1], 6)
    в, ц = модель(СУСІДИ.format(вид="t-shirt", опис=о, сусіди=_ряд(с)))
    return {"id": ід, "опис": о, "сусіди": с, "відповідь": в, "ціна": ц}


def темна(_):
    р = dict(речі["ж-03723"])
    о = ("The item is a basic long-sleeved top in black. It has a fitted silhouette, a crew neckline and long narrow sleeves. "
         "It has no visible logos, prints or fastenings.")
    с = к.сусіди(о, "верх", "t_shirt", "нема", 6)
    в, ц = модель(СУСІДИ.format(вид="t-shirt", опис=о, сусіди=_ряд(с)))
    ц += дописати(р, о, в["open"], фото("ж-03723", чорна=True))
    return {"id": "ж-03723 затемнена", "опис": о, "сусіди": с, "відповідь": в, "ціна": ц}


def пара(аб):
    """Двоє лиш одне проти одного: своє фото, два описи."""
    а, б = аб
    сус = [{"опис": речі[б]["опис"]}]
    в, ц = модель(СУСІДИ.format(вид=речі[а]["вид"], опис=речі[а]["опис"], сусіди=_ряд(сус)))
    if в.get("open"):
        ц += дописати(речі[а], речі[а]["опис"], в["open"], фото(а))
    return {"id": f"{а} проти {б}", "відповідь": в, "ціна": ц}


with ThreadPoolExecutor(6) as п:
    ф = [п.submit(футболка, н) for н in range(4)] + [п.submit(темна, 0)] + [
        п.submit(пара, х) for х in (("ж-05041", "ж53-0f1bf75710ab2060c8d5"), ("ж53-0f1bf75710ab2060c8d5", "ж-05041"),
                                   ("ж-03265", "ж-04598"), ("ж-04598", "ж-03265"))]
    вих = [х.result() for х in ф]
(ТУТ / "відповіді/пастки_текстом.json").write_text(json.dumps(вих, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
