"""Окремий пробний запуск чоловічих рецептів із розбором семи форматів карток."""

import argparse
import asyncio
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

from bs4 import BeautifulSoup

import виконавець as в
import жниварка as ж


ДОМЕНИ = {"begentle.ua", "m8mate.com.ua", "danstar.com.ua", "diko.com.ua",
          "airstep.com.ua", "nvbrand.ua", "triko.com.ua"}
РЕЦЕПТИ = Path(__file__).with_name("рецепти.tsv")
РОЗМІР = re.compile(r"X{0,3}[SL]|M|[2-6]XL|\d{2}")


def текст(вузол):
    """Згортає пробіли всередині одного підпису або значення."""
    return " ".join(вузол.get_text(" ", strip=True).split()) if вузол else ""


def рядки_опису(опис):
    """Читає підписані рядки з розривами br, зберігаючи вкладене виділення тексту."""
    if not опис:
        return
    for межа in опис.select("br"):
        межа.replace_with("\n")
    for абзац in опис.select("p"):
        абзац.insert_after("\n")
    for рядок in опис.get_text().splitlines():
        пара = re.fullmatch(r"\s*(Колір|Склад|Тканина|Підкладка|Крій|Застібка|Виробництво)\s*[:–—]\s*(.{1,120})",
                            рядок.strip(), re.I)
        if пара and пара[2].strip():
            yield пара[1].capitalize(), пара[2].strip().rstrip(".")


def заміри(блок):
    """Зв’язує значення у сантиметрах із заголовками колонок, без висновку про наявність."""
    for секція in блок.select("details"):
        if not re.fullmatch(r"Заміри виробу,\s*см\s*\+?", текст(секція.find("summary")), re.I):
            continue
        таблиця = секція.find("table")
        if not таблиця or таблиця.select_one("[colspan], [rowspan]"):
            continue
        шапка = [текст(к) for к in таблиця.select("thead tr > th")]
        розміри = шапка[1:]
        if not розміри or len(set(розміри)) != len(розміри) or not all(РОЗМІР.fullmatch(р) for р in розміри):
            continue
        for рядок in таблиця.select("tbody > tr"):
            клітинки = [текст(к) for к in рядок.find_all(["th", "td"], recursive=False)]
            if len(клітинки) == len(шапка) and клітинки[0] and all(
                    re.fullmatch(r"\d+(?:[.,]\d+)?(?:\s*[-–]\s*\d+(?:[.,]\d+)?)?", м) for м in клітинки[1:]):
                yield клітинки[0] + ", см", ", ".join(f"{р} — {м}" for р, м in zip(розміри, клітинки[1:]))


def пари_картки(домен, блок, опис):
    """Бере лише підписані властивості поточного товару і його вибраного кольору."""
    if домен in {"begentle.ua", "m8mate.com.ua"}:
        yield from рядки_опису(опис)
    elif домен == "airstep.com.ua":
        for рядок in блок.select(".sp-char-row"):
            yield текст(рядок.select_one(".sp-char-key")), текст(рядок.select_one(".sp-char-val"))
    elif домен == "diko.com.ua":
        yield from заміри(блок)
    elif домен == "nvbrand.ua":
        активні = блок.select("ul.colors label.product__color.active")
        if len(активні) == 1 and активні[0].select_one('input[type="radio"][checked]'):
            фото = активні[0].select("img[alt]")
            if len(фото) == 1 and not фото[0].find_parent("a"):
                yield "Колір", фото[0]["alt"].strip()
    elif домен == "danstar.com.ua" and опис:
        for абзац in опис.select("p"):
            if re.match(r"^Колір\s*:", текст(абзац), re.I):
                for вибір in абзац.select(":scope > strong"):
                    if not вибір.find("a"):
                        yield "Колір", текст(вибір)
    elif домен == "triko.com.ua":
        for рядок in блок.select('tr[data-qaid="attribute_item"]'):
            ключ = текст(рядок.select_one('[data-qaid="attribute_name"]'))
            if ключ in ("Тип тканини", "Розмір чоловічі"):
                yield ключ, текст(рядок.select_one('[data-qaid="attribute_value"]'))


def варіанти(домен, блок):
    """Повертає підписані варіанти розміру окремо від даних про залишки."""
    if домен == "danstar.com.ua":
        for перемикач in блок.select('input[name="attribute_pa_size"][type="radio"][id]'):
            yield текст(блок.find("label", attrs={"for": перемикач["id"]}))
    elif домен == "airstep.com.ua":
        for кнопка in блок.select("button.sp-sz[data-value]"):
            if текст(кнопка) == кнопка["data-value"]:
                yield текст(кнопка)
    elif домен == "nvbrand.ua":
        for підпис in блок.select(".sizes-list__label:has(input[type=radio]) .sizes-list__size"):
            yield текст(підпис)
    elif домен in {"begentle.ua", "m8mate.com.ua"}:
        for вибір in блок.select('select[name^="attribute_pa_rozmir-"], select[name="attribute_pa_size"]'):
            for опція in вибір.select("option[value]"):
                if опція["value"]:
                    yield текст(опція)


@dataclass
class Поля:
    """Докази з однієї сторінки, без припущень про інші моделі крамниці."""

    пари: dict = field(default_factory=dict)
    розміри: list = field(default_factory=list)
    конфлікт: str = ""
    ціна_грн: float | None = None


def доповнення(html, р):
    """Повертає однозначні пари, розміри й застереження в межах одного блока рецепта."""
    домен = р["домен"]
    сел = {"блок": р["селектор_блоку"], "назва": р.get("селектор_назви")}
    суп = BeautifulSoup(html, ж.ПАРСЕР_HTML)
    for зайве in суп(["script", "style", "noscript", "svg"]):
        зайве.decompose()
    блок, _ = ж.вузол_товару(суп, суп.find("h1"), сел)
    заголовок = ж.заголовок_товару(блок, сел)
    if заголовок is None:
        return Поля()
    if р.get("селектор_виключень"):
        for зайве in блок.select(р["селектор_виключень"]):
            зайве.decompose()
    ж.прибрати_чуже(суп, заголовок, сел)
    if блок.decomposed or заголовок.decomposed:
        return Поля()
    опис = блок.select_one(р["селектор_опису"]) if р.get("селектор_опису") else None
    значення = {}
    for ключ, вміст in пари_картки(домен, блок, опис):
        if ключ and вміст and вміст.casefold() not in {"-", "—", "не вказано", "невідомо", "оберіть колір"}:
            значення.setdefault(ключ, set()).add(вміст)
    пари = {к: next(iter(в)) for к, в in значення.items() if len(в) == 1}
    дані = Поля(пари)
    колір = ж.колір_речі({}, текст(заголовок), "")[0]
    в_описі = ж.колір_речі({}, пари.get("Колір"), "")[0]
    if колір and в_описі and колір != в_описі:
        дані.конфлікт = f"Колір у назві — {колір}, в описі — {пари.pop('Колір')}"
    if домен == "danstar.com.ua":
        ціни = блок.select("p.price .woocommerce-Price-amount")
        if len(ціни) == 1 and re.fullmatch(r"[\d\s.,]+(?:грн\.?|₴)", текст(ціни[0])):
            дані.ціна_грн = ж._ціна_число(текст(ціни[0]))
    підписи = list(варіанти(домен, блок))
    if "Розмір чоловічі" in пари:
        підписи.append(пари["Розмір чоловічі"])
    дані.розміри = list(dict.fromkeys(з for з in підписи if РОЗМІР.fullmatch(з)))
    return дані


def доповнити_факти(ф, дані, домен):
    """Подає поля обох способів читання на вхід спільного укладача запису."""
    хар = ф.setdefault("характеристики", {})
    сирі = ф.setdefault("характеристики_сирі", [])
    for ключ, вміст in дані.пари.items():
        if (ключ, вміст) not in map(tuple, сирі):
            сирі.append([ключ, вміст])
        канон = ж._ключ_характеристики("Тканина" if ключ == "Тип тканини" else ключ)
        if канон and (канон not in хар or канон == "колір" and домен == "danstar.com.ua"):
            хар[канон] = вміст
            if канон == "склад":
                ф["склад_джерело"] = f"характеристика «{ключ}»"
    if дані.розміри and not ф.get("розміри") and not any(в.get("розмір") for в in ф.get("варіанти") or []):
        джерело = "характеристика «Розмір чоловічі»" if домен == "triko.com.ua" else "вибір розміру на картці"
        ф.update(розміри=дані.розміри, розміри_джерело=джерело)
    if дані.ціна_грн and дані.ціна_грн == ф.get("ціна") and not ф.get("валюта"):
        ф["валюта"] = "UAH"
    if домен == "danstar.com.ua":
        початок = re.match(r"^(Чоловіча|Жіноча) (куртка|штормовка)\b", ф.get("опис") or "", re.I)
        if початок:
            хар.setdefault("стать", початок[0])


def перевірити(результат, поля):
    """Зберігає суперечності джерела і повторює оцінку після вилучення сумнівного кольору."""
    к, з = результат["картка"], результат["записи"][0]
    if з.get("склад_непевний") and з.get("склад_структура") and "Склад" in поля.пари:
        з["склад"] = з["склад_структура"]["цитата"]
    if поля.конфлікт:
        к.update(колір="", колір_hex="", колір_джерело="", застереження=[поля.конфлікт])
        з.update(колір=None, кольори_акценти=[], колір_джерело=поля.конфлікт, застереження=[поля.конфлікт])
        з["джерела_полів"]["колір"] = поля.конфлікт
        нема = (з.get("нема_від_магазину") or "").split(", ")
        з["нема_від_магазину"] = ж.nema_str(list(dict.fromkeys(["колір", *filter(None, нема)])))
        результат.update(стан=в.завершити(к), бал=к["бал"], поля_є=к["поля_є"])


class Зліпок:
    """Додає пари до зліпка браузера тільки на час читання поточної картки."""

    def __init__(self, вкладка, пари):
        self.вкладка = вкладка
        self.url = вкладка.url
        self.пари = пари

    async def evaluate(self, скрипт, селектори):
        dom = await self.вкладка.evaluate(скрипт, селектори)
        return dict(dom, rows=[*dom.get("rows", []), *self.пари.items()])


class Читач(в.Виконавець):
    """Залишає спільному виконавцеві обхід, розпізнавання товару, поріг і журнал."""

    async def _розібрати(self, вкладка, р, url, html, джерело):
        if р["домен"] not in ДОМЕНИ or в.домен_із(вкладка.url) != р["домен"]:
            return await super()._розібрати(вкладка, р, url, html, джерело)
        поля = доповнення(html, р)

        def факти(сторінка, адреса, селектори):
            ф = джерело.факти_з_картки(сторінка, адреса, селектори)
            if ф.get("є_товар") and not ф.get("dom_помилка"):
                доповнити_факти(ф, поля, р["домен"])
            return ф

        читач = SimpleNamespace(рецепт_селекторів=джерело.рецепт_селекторів, факти_з_картки=факти,
                               канонічний_запис=джерело.канонічний_запис)
        дані = await super()._розібрати(Зліпок(вкладка, поля.пари), р, url, html, читач)
        if "картка" in дані:
            перевірити(дані, поля)
        return дані


def main(argv=None):
    """Запускає обмежену пробу лише за локальними рецептами."""
    п = argparse.ArgumentParser(description=__doc__)
    п.add_argument("--журнал", help="окремий каталог поза репозиторієм")
    п.add_argument("--магазини", help="домени через кому, без параметра — сім змінених крамниць")
    п.add_argument("--крамниці-json", action="store_true")
    п.add_argument("--стеля", type=int, default=3)
    п.set_defaults(сторінок=1, розділів=0, пауза=2, без_огляду=True, оновити_перелік=False,
                   видимо=False, секунд_на_магазин=900, паралельно=3)
    а = п.parse_args(argv)
    вибір = {д.strip().lower() for д in а.магазини.split(",")} if а.магазини else ДОМЕНИ
    рецепти = [dict(р, читач="чоловічі-1") for р in в.читати_рецепти(РЕЦЕПТИ) if р["домен"] in вибір]
    if len(рецепти) != len(вибір):
        п.error("невідомий домен у виборі крамниць")
    if а.крамниці_json:
        print(json.dumps([р["домен"] for р in рецепти]))
        return
    if not а.журнал or а.стеля < 1:
        п.error("потрібні окремий --журнал і додатна --стеля")
    asyncio.run(Читач(а).усі(рецепти))


if __name__ == "__main__":
    main()
