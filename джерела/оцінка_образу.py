# -*- coding: utf-8 -*-
"""Оцінка видимої частини її образу: запит речей і читання відповіді, суд ядра, передача доказів на картку."""
from день_оцінки import підготувати
from вирок_оцінки import ПРИЧИНА_ДІЛЯНКИ, сцена_для_моделі as _сцена_для_моделі, коди_нема_на_фото, показати, межі
from заміни_оцінки import зміни_кроками
from ядро import образ_з_фото as _ОЗФ
from ядро.поняття import Збій
from ядро.річ import з_фото, запис_фото
from ядро.суд import судити_фото, склад_фото
from ядро.величини.силует import КРАЙ_НА_ЗОНІ, ВИРІЗ

import slots as _СЛОТИ
import asyncio as _asyncio
import copy as _copy
import json as _json
import re as _re

import протокол as _ПР
import фрази_формату as _ФФ
import збирач_промптів as _ЗП
import внутрішня_мова as _ВМ
import brief as _БР   # щаблі ошатності кодами для стилістки
import річ_з_фото as _РФ
from річ_з_фото import ід_на_дріт, ід_з_дроту
import паспорт_поля as _ПП_о
import сценарій as _СЦ
import колір_річ as _КР
import дріт_моделі as _ДМ
import межа_текстів as _МТ
import trace as _СЛ
import схема_відповіді as _СВ

_ганяти = _РФ.ганяти   # доводить генератор-покроковик до кінця: `yield` у ньому — лише місце, де виконавець може поступитися (`суд_без_блоку`)


# ═══════════ 2. ЗАДАЧА «РЕЧІ»: ЩО НА ЇЇ ФОТО ════════════════════════════════════
# Оголошення — спільне з розмовою (`річ_з_фото.фото_речей`): оцінку відрізняє поле входу «outfit», і лише
# з ним іде рядок про «in_outfit» і саме поле в скелеті, а «owner», якого цей читач не бере, — без нього
# (`збирач_промптів.Поле.вихід`). Правила виміряно тут, на «Оціни мій образ», — звідси й причини нижче.
# ЧОМУ ЦІ РЯДКИ (для людей; моделі це не потрібно):
#   · «in_outfit» — вона може показати поруч річ, яку думає вдягти НАТОМІСТЬ (другі туфлі):
#     такою річчю код не судить образ, а пробує її як зміну (крок 4 шапки); «unknown» — кадр цього
#     не показує (дві пари поруч на тлі — модель читала то кремові «в образі», то чорні,
#     23 з 78, і зміна «чорні → кремові» йшла жінці як «твоя річ з фото»): така річ — її варіант;
#   · «frame» — колір міряє код пікселями в межах рамки (`річ_з_фото.виміряти`), тож рамка
#     мусить обіймати саму річ, без тла й шкіри;
#   · одна річ на кількох фото — один запис: інакше образ мав би дві однакові сукні, і
#     `перевірити_від_моделі` бачив би «слот двічі»;
#   · «description» — окремий опис речі для текстового кроку запису. «slot» і «kind» служать переліку.
#   · «slot» — з форми самої речі: на фото 2 сцени 6 стенда дві пари ботильйонів без
#     ніг і тіла лежать угорі кадру, і qwen читала їх «Sweater Top», «L-shaped top», «jeans» — взуттям
#     у 2 з 9 записаних викликів. Правило каже, з чого читати слот (підошва й носок, виріз
#     і рукави, дві холоші), а не «де річ у кадрі»: речі, розкладені без неї, теж мають свій слот;
#   · «name» — англійською (п.12): назву жінці пише мовна модель, функціональна — внутрішньою мовою;
#   · «kind» — вид речі кодом `item_type`, і СЛОТ БЕРЕТЬСЯ З НЬОГО (`внутрішня_мова.СЛОТ_ТИПУ`), а не
#     зі «slot» моделі: дві пари ботильйонів ф2 названо «Trousers (light/dark)» зі
#     слотом bottom, і обидві стали «низом»; куртку ф1 картка звала «сарафан». Вид — одне слово з
#     переліку на ту саму форму, що й правило слота; модель оцінки бачить його в «items» (`kind`). Слот — ПЕРШИМ, вид —
#     після нього (межі слота промпт не повторює — слот код бере з виду): з «kind» перед «slot» (qwen3.5-9b)
#     ті самі ботильйони ф2 стали «Top variant (beige/black)» — slot top, kind null чи top_garment — в обох викликах, а
#     без «kind» (та сама модель і фігура) — взуттям у трьох із трьох; промпт речей розмови
#     (`річ_з_фото.промпт_фото`: slot, тоді kind) білі сандалі назвав `shoes`/`sandals`;
#   · рамка «на око» і «відповідь — одразу обʼєкт»: 13 265 симв.
#     роздумів «Left: ~200 (if 600px wide)…» про пікселі рамок без JSON, у стелю 4000 т. за 110,8 с; другий
#     виклик тієї ж сцени — 3 328 симв. опису перед JSON. Рамку код і так міряє в тисячних (`_рамка`);
#   · замір на qwen3.5-9b, 19 викликів, обидві фігури ф2: усі 5 речей — 0 з 19, бо сорочку під
#     жакетом зливали з ним — звідси «a garment under an open jacket is its own item»; жакет `outerwear` — 5 з 18
#     (решта `top`: старе правило ставило верх і верхній шар однією формою) — звідси «worn open over another
#     garment»; на ф2 поряд із ботильйонами — 9 вигаданих `bottom` («trousers», «beige bottom») і взуття на L
#     2 з 9 — звідси «a photo of shoes alone has no top or bottom»;
#   · «photo» — ід з підпису «Photo ф1:» перед кадром (показ `викликОцінкиП`): на qwen3.5-9b —
#     бордову спідницю ф1 записано на ф2 3 рази з 5 (картка: «штани»), бо кадри йшли поспіль без підпису.


def промпт_речей(фото):
    """Промпт речей на фото оцінки рядком — спільна задача «речі з фото» (`річ_з_фото.фото_речей`) з полем
    «outfit»: фото — ід і розмір (самі зображення їдуть блоками, кожне під підписом `річ_з_фото.підписи_фото`)."""
    ф = [dict(id=str(х.get("ід")), width=х.get("ширина"), height=х.get("висота"))
         for х in (фото or []) if isinstance(х, dict) and х.get("ід")]
    коди = _РФ.коди_полів()
    дані = {"photos": ф, "outfit": True, "codes": {к: коди[к] for к in ("slot", "item_type")}}
    return _json.dumps(_ЗП.зібрати(_РФ.фото_речей(), дані), ensure_ascii=False)


def _чистий_запис(о):
    """Обʼєкт речі з сирої відповіді → запис для `ядро.образ_з_фото.скласти_речі`: вичищені рядки моделі, `in_outfit`
    булевим, щабель ошатності — числом шкали."""
    if not isinstance(о, dict):
        return о
    з = dict(о, photo=str(о.get("photo") or "").strip(), kind=str(о.get("kind") or "").strip(),
             name=" ".join(str(о.get("name") or "").split())[:80] or None,
             formality=_БР.число_щабля(о.get("formality")))
    if "in_outfit" in о:
        з["in_outfit"] = _ОЗФ.в_образі(str(о["in_outfit"]).strip().lower())
    if "description" in о:
        з["description"] = (о["description"] or "").strip() or None
    return з


def речі_з_відповіді(відповідь, фото, *, з_описами=False):
    """Відповідь задачі `РЕЧІ` → {речі, незнайомі, без_речей, причина, нотатки}."""
    # форма — схема протоколу `РЕЧІ_ОЦІНКИ`: кілька JSON-об'єктів — останній цілий за схемою, відкинуте кодами в
    # `нотатки` (СКЛАДАННЯ-1200); не тієї форми — причина `schema_mismatch` словами для одного повтору
    об, причина, нотатки = _СВ.СХЕМИ_ВІДПОВІДІ["РЕЧІ_ОЦІНКИ"].прочитати(відповідь)
    if not isinstance(об, dict) or not isinstance(об.get("items"), list):
        return dict(речі=[], незнайомі=[], без_речей=_ОЗФ.ід_фото(фото),
                    причина=причина or "відповідь без списку «items»", нотатки=нотатки)
    return _ОЗФ.скласти_речі([_чистий_запис(о) for о in об["items"]], фото, з_описами=з_описами, нотатки=нотатки)


# ═══════════ 4. СУД ОБРАЗУ ЦІЛИМ ════════════════════════════════════════════════
# Сім'ї правил, на які спирається твердження «що вдало» (`about`): префікс ід правила. Це
# коди корпусу, не слова: суперечність — знахідка з цим префіксом проти тих самих речей.
ПРО = {"colors_together": ("K-COL-", "K-COMP-"), "palette": ("K-PAL-",), "contrast": ("K-CLR-",),
       "silhouette": ("K-SIL-", "K-FIT-", "K-BOD-"), "formality": ("K-KOH-", "K-OCC-", "K-REG-"),
       "weather": ("K-WEA-",)}
# Без якого входу сім'я не судиться зовсім: твердження про неї — вигадка, а не оцінка.
ПРО_БЕЗ_ВХОДУ = {"formality": "occasion", "weather": "temperature"}
ВЕРДИКТИ = ("wear_as_is", "wear_with_change", "do_not_wear", "unknown")


# Поля сценарію, які код бере з її слів (коди вхідного перекладача): лише ті, що мають
# таблицю, — та сама `внутрішня_мова.ТАБЛИЦЯ`, що й у розмові про сценарій.
_ЗІ_СЛІВ = (("occasion", "нагода"), ("place", "місце"), ("dress_code", "дрес_код"),
            ("precipitation", "опади"), ("weather_band", "смуга_погоди"))


def _день_із_ситуації(запис):
    """Названі коди дня з тієї Ситуації, яку показує картка розмови."""
    if not запис:
        return {}
    from ядро.ситуація import етап_події, з_json

    день = з_json(запис)
    слова = день.сказала
    етап = етап_події(день)
    вхід = {
        "нагода": _ВМ.ключ("occasion", слова["подія"].значення),
        "місце": _ВМ.ключ("place", етап.місце) if етап else None,
        "пора": _ВМ.ключ("part_of_day", етап.частина_дня) if етап else None,
        "смуга_погоди": _ВМ.ключ("weather_band", слова["смуга_погоди"].значення),
        "опади": _ВМ.ключ("precipitation", слова["опади"].значення),
        "ошатність": list(слова["ошатність"].значення) if isinstance(слова["ошатність"].значення, tuple) else None,
    }
    return {к: значення for к, значення in вхід.items() if значення is not None}


def сценарій_оцінки(екран, слова=None, ситуація=None, плитки=None):
    """Названі поля дня → (сценарій суду, звідки кожне поле).

    Перевага за полем: екран оцінки, слова цього питання, ошатність із плитки,
    день зі Ситуації розмови. Порожнє поле наступному джерелу не заважає."""
    # ЗІ СЛІВ — ТЛУМАЧЕННЯ, НЕ ЇЇ СЛОВА (корінь Е2-опора-пояснення, п.7; дошка 16251). `сценарій_слів` — те, що мовна
    # модель прочитала з її питання (`показ/оцінка.js`), без уривка її слів і без звірки з ним; доти такі поля стояли в
    # «звідки» як «her_words», поруч зі справжнім її словом. Тепер вид — «reading» (`паспорт_поля.ТЛУМАЧЕННЯ`).
    сц, звідки = {}, {}
    for к, v in (екран or {}).items():
        if v not in (None, ""):
            сц[к], звідки[к] = v, "screen"
    с = слова if isinstance(слова, dict) else {}
    for код_поля, ключ_ядра in _ЗІ_СЛІВ:
        к = _ВМ.ключ(код_поля, с.get(код_поля))
        if к and ключ_ядра not in сц:
            сц[ключ_ядра], звідки[ключ_ядра] = к, _ПП_о.ТЛУМАЧЕННЯ
    # ── ПОРА ДНЯ — ЯК ДАЛА МОДЕЛЬ ─────────────────────────────────────────────────
    # «Оціни мій вечірній образ»: перекладач питання дає `part_of_day: evening`, а сцена брала зі слів
    # усе, крім часу, — вечір, названий нею, суд оцінки не бачив (K-KOH-06, світло). Тепер пора дня —
    # порою, як у паспорті розмови (`мовний_шар.паспорт_з_шару`). Годину її слів сцена не бере: частину дня
    # дає модель, правила судять нею (корінь Е2-частина-дня, кроки 1–2).
    пора = _ВМ.ключ("part_of_day", с.get("part_of_day"))
    if "пора" not in сц and пора:
        сц["пора"], звідки["пора"] = пора, _ПП_о.ТЛУМАЧЕННЯ
    # Щабель і гілка надходять з однієї відповіді. Плитка не доповнює іншу норму зі слів.
    for джерело, звідси in ((с, _ПП_о.ТЛУМАЧЕННЯ), (плитки if isinstance(плитки, dict) else {}, "tiles")):
        ф = джерело.get("formality")
        if "ошатність" in сц or not isinstance(ф, dict):
            continue
        try:
            a, b = int(ф.get("from")), int(ф.get("to"))
        except (TypeError, ValueError):
            continue
        if 1 <= min(a, b) and max(a, b) <= 10:
            сц["ошатність"], звідки["ошатність"] = [min(a, b), max(a, b)], звідси
            if гілка := _ВМ.ключ("formality_branch", джерело.get("formality_branch")):
                сц["гілка_ошатності"], звідки["гілка_ошатності"] = гілка, звідси
    for к, v in _день_із_ситуації(ситуація).items():
        if к not in сц:
            сц[к], звідки[к] = v, "situation"
    return сц, звідки


_ЦИКЛ = {"суд": 0, "судів": 0}


def суд_кроками(d):
    """Оцінює показане. Запасні отримують власний суд лише під час примірки."""
    from нагода_з_показу import з_показу

    сц, звідки = сценарій_оцінки(d.get("сценарій_оцінки"), d.get("сценарій_слів"), d.get("сценарій_ситуації"),
                                плитки=d.get("сценарій_плитки"))
    сцен, незн = з_показу({к: v for к, v in сц.items() if v not in (None, "")}, None)
    день, профіль = підготувати(d, сц, звідки)
    yield
    шкіра = ((день.риси_портрета or {}).get("шкіра") or {}).get("hex")
    речі = yield from _ОЗФ.виміряти_кроками(d.get("речі"), d.get("пікселі") or {}, d.get("пікселі_фото") or {}, шкіра)
    вих = склад_фото(речі)
    образ, запасні, межа = вих["образ"], вих["запасні"], вих["межа_образу"]
    вих.update(речі=речі, сцена={к: v for к, v in сцен.items() if not str(к).startswith("_")},
               сцена_звідки=звідки, незнайомі_поля=незн)
    if not образ:
        вих.update(суд=dict(findings=[], blockers=[], checklist={}), рівень="unknown", зміни=[],
                   без_входу=межі(речі, образ, сцен, уточнити=межа["уточнити"]),
                   чому="needs_confirmation" if межа["уточнити"] else "no_item_with_slot")
        return вих
    записи = {р["ід"]: з_фото(р) for р in речі if р["ід"] in образ or р["ід"] in запасні}
    невідомих = len(межа["уточнити"])
    yield
    носіння = _ОЗФ.носіння_з_кадру(речі, set(образ))
    виміри = {}
    вирок = судити_фото({і: записи[і] for і in образ}, день, профіль, невідомих=невідомих,
                        носіння=tuple(з for з in носіння if з["item"] in образ), виміри=виміри)
    if isinstance(вирок, Збій):
        raise ValueError(вирок)
    вих.update(показати(вирок, речі, сцен, межа))
    yield
    вих["зміни"], вих["зміни_звіт"] = yield from зміни_кроками(
        речі, записи, образ, запасні, вирок, день, профіль, невідомих=невідомих, носіння=носіння, виміри=виміри)
    return вих


def суд(d):
    """`суд_кроками`, доведений до кінця за один виклик (проби, батарея, не-Pyodide)."""
    return _ганяти(суд_кроками(d))


async def суд_без_блоку(d):
    """`суд_кроками` у Pyodide: між кроками — `asyncio.sleep(0)`, тобто хід головному потоку сторінки (дотик жінки,
    малювання). Той самий результат, що в `суд`; різниця лише в тому, чи сторінка чує дотики, поки суд іде. Каталогу
    суд не чекає: зміни оцінки — лише серед її речей (`зміни_кроками`)."""
    г, слід = суд_кроками(d), _СЛ.свій_слід()    # слід — свій на весь суд
    _ЦИКЛ["суд"] += 1
    try:
        while True:
            _СЛ.у_своєму(слід, next, г)
            await _asyncio.sleep(0)
    except StopIteration as к:
        return к.value
    finally:
        _ЦИКЛ["суд"] -= 1
        _ЦИКЛ["судів"] += 1


# ═══════════ 5. ВНУТРІШНЯ МОВА ДЛЯ МОДЕЛІ ═══════════════════════════════════════
def _код(поле, ключ):
    """Ключ ядра → код внутрішньої мови (або ключ як є, коли коду в таблиці нема)."""
    return _ВМ.код(поле, ключ) or ключ


def речі_для_моделі(суд_):
    """На дріт потрапляють коди з опису без службових полів, обчислених самою програмою."""
    from ядро.запис import ВИВЕДЕНІ
    from ядро.поняття import НЕВІДОМО

    вих = []
    for р in суд_.get("речі") or []:
        вим = р.get("вимір") or {}
        запис = {к: в for к, в in запис_фото(р)["код"].items() if к not in ВИВЕДЕНІ and в != НЕВІДОМО}
        спір = вим.get("спір") or (вим.get("ненадійний") or {}).get("спір")
        з = {"id": р["ід"], "photo": р.get("фото"),
             "frame": ([р["рамка"][к] for к in ("ліво", "верх", "право", "низ")] if р.get("рамка") else None),
             "location_status": (ПРИЧИНА_ДІЛЯНКИ if вим.get("причина") == ПРИЧИНА_ДІЛЯНКИ else None),
             "color_observed": (_код("color_name", (вим.get("ненадійний") or {}).get("слово")) if спір else None),
             "kind": запис.get("kind") or р.get("вид"), "slot": _код("slot", р.get("слот")),
             "color": _код("color_name", вим.get("слово") or р.get("колір")),
             "color_measured": bool(_КР.точка_кольору(вим)),
             # слово стилістки, з яким вимір розійшовся, — інформація суду, не мовчання
             "color_named": (_код("color_name", р.get("колір")) if спір else None),
             "near_face": р.get("біля_обличчя"), "record": запис or None,
             "confirmed": True if (р.get("виправлено") or р.get("джерело") == _ОЗФ.ДЖЕРЕЛО_ЇЇ) else None,
             "source": ("her" if р.get("джерело") == _ОЗФ.ДЖЕРЕЛО_ЇЇ else None)}
        вих.append({к: v for к, v in з.items() if v not in (None, "", [])})
    return вих


# РЕЧІ КАРТКИ ДЛЯ ПЕРЕКЛАДАЧКИ (на картці образу). Перекладачка «Оціни образ» бачила лише
# тексти: кольорове слово моделі («maroon») перекладала навмання («марунного» при коді `burgundy`), вид — з англійського
# слова. Тепер з карткою їде перелік речей образу й запасних — номер, назва, ключ виду й код виміряного кольору (дані
# суду, не слова), і шар дає колір і вид кожної речі з кодів (`мовний_шар._абзац_речей`).
# НОВА РІЧ ЗМІНИ — ТЕЖ. Річ, яку жінка бачить під текстом «Що змінити», перекладачка не знала: «взуття
# SAFARI» стало «лоферами» над «Чоботи SAFARI замшеві» (Ж:03), «Black ankle boots» її запасних — «лоферами» (6б Ж:08).
# Тепер нова річ кожної зміни стоїть у переліку з кодами виду й кольору й посиланням на свій текст (`заміна`).
def речі_для_шару(суд_, змінити=None):
    """Речі суду (і речі крамниці змін картки `змінити`) → [{н, назва, тип, код_кольору, заміна?}] для `речі`
    мовного шару (`мовний_шар.промпт`); `заміна` — ключ тексту зміни картки, чия це нова річ."""
    нова = {з["зміна"]["нова"]: "змінити.%d" % і for і, з in enumerate(змінити or []) if з.get("зміна")}
    вих = []
    for р in суд_.get("речі") or []:
        if not р.get("назва"):
            continue
        колір = _ВМ.код("color_name", (р.get("вимір") or {}).get("слово") or р.get("колір"))
        тип = _ВМ.ключ("item_type", р.get("вид")) if р.get("вид") else None
        вих.append({к: v for к, v in {"н": len(вих) + 1, "тип": тип, "слот": р.get("слот"),
                                     "код_кольору": колір, "заміна": нова.get(р.get("ід"))}.items() if v})
    for і, з in enumerate(змінити or []):
        с = з.get("зміна") or {}
        в = с.get("річ") or {}
        if с.get("звідки") == "own" or not в.get("назва"):
            continue
        тип = _ВМ.ключ("item_type", с.get("вид")) if с.get("вид") else None
        вих.append({к: v for к, v in {"н": len(вих) + 1, "тип": тип, "слот": в.get("слот"),
                                     "код_кольору": _ВМ.код("color_name", в.get("колір")),
                                     "заміна": "змінити.%d" % і}.items() if v})
    return вих


# ЗАУВАЖЕННЯ — ІНФОРМАЦІЯ, НЕ ЛІЧИЛЬНИК (аудит/ПРОДУКТ.md п.17). Доти зміна несла моделі
# `weight_before`/`weight_after` — суму сил знахідок до й після, — а поле `changes` казало «lowers the total
# weight of findings»; жінка читала «помітно зменшить кількість зауважень», «зате з'явиться невелике нове
# зауваження» (≥14 прогонів розбору 02.10). Сума лишається там, де вона робота коду, — у відборі змін
# (ще не переведені на спільний контракт сім'ї в `зміни`) і в звіті власника;
# моделі — лише ЯКІ знахідки зміна знімає й додає, тобто що в образі зміниться.
# РІЧ КРАМНИЦІ — КОДАМИ, БЕЗ НАЗВИ. Назва крамниці їхала моделі українською (`free_text`, uk), а
# правило каже її не називати: qwen3.5-9b: модель називала річ сама й навмання («на чорні
# замшеві чоботи» над «Бежеві казаки із замші», Ж:11), а кирилиця назв поруч із її питанням тягла всю відповідь в
# українську при `"language": "English"` (24 з 25). Тепер моделі — вид і колір речі кодами; назву жінка читає на
# картці під текстом, а перекладачка бачить річ із цими кодами поруч із текстом зміни (`речі_для_шару`).
def зміни_для_моделі(суд_):
    """Перевірені зміни → внутрішня мова: що замінити, чим (її річ за ідом або річ крамниці кодами виду й
    кольору, з ціною) і які знахідки зміна знімає й додає — без сум і ваг."""
    вих = []
    for с in суд_.get("зміни") or []:
        з = {"id": с["ід"], "replace": [с["ціль"]], "removes": с.get("знято") or [], "adds": с.get("додано") or []}
        if с.get("зменшено"):
            з["lowers"] = с["зменшено"]
        if с.get("складові"):
            з["replace"] = [ч["ціль"] for ч in с["складові"]]
            з["replacements"] = [{"replace": ч["ціль"], "with_own": ч["нова"]} for ч in с["складові"]]
            з["together"] = True
            вих.append(з)
            continue
        if с["звідки"] == "own":
            з["with_own"] = с["нова"]
        else:
            в = с.get("річ") or {}
            з["with_shop"] = {к: v for к, v in {"kind": с.get("вид"), "color": _ВМ.код("color_name", в.get("колір")),
                                                  "price": в.get("ціна"), "shop": в.get("крамниця"),
                                                  "slot": _код("slot", в.get("слот"))}.items() if v}
        вих.append(з)
    return вих


# ═══════════ 6. ЗАДАЧА «ОЦІНКА»: ВІДПОВІДЬ НА ЇЇ ПИТАННЯ ═════════════════════════
# ЧОМУ ЦІ РЯДКИ (для людей):
#   · «answer» першим — власник: «відповідь на її питання першим рядком»;
#   · «works» — образ ЦІЛИМ (кольори між собою, до її палітри, контраст, силует), а не перелік
#     речей: саме цього не робила розмова (В-4); `about` і `items` — коди, за якими сторож
#     звіряє твердження з судом коду (В-7: «усі пасують» поруч із «не з палітри»);
#   · «change» — лише з перевірених змін: код перевірив новий склад із кожною;
#   · «unknown» лише на вході — позначки «немає входу» коду; у відповіді його нема: блок
#     будує код, а вибір стилістки (1 пункт у Б4) не читав ніхто;
#   · рядка «не відсилай до інших екранів» тут нема навмисно: відсилання робила ДОВІДКА про
#     застосунок, якої в цьому виклику нема (В-8, В-12), а заборона без причини — шум.
# (п.17, п.21) «зменшить кількість зауважень», «зайвий акцент, який знайшла клітинка» — суд
# коду жінка чула як лічильник і як дійову особу. Знахідки — те, що модель знає про образ, а не рахунок.
_БЕЗ_ЛІЧИЛЬНИКА = ("The check is what you know about the outfit, not a score: never count findings or remarks, "
                   "never say a change lowers, removes or adds them, and never mention the check, the code or "
                   "a system; say what changes in the outfit itself, in plain words.")
# НА ФОТО НЕМА (ПРОДУКТ п.9, п.14). Код зняв із суду те, чого на фото нема (`суд_образу.відсутнє_на_фото`),
# а модель про це не знала: бачила образ без взуття й писала «додай взуття… і, бажано, сумку» (Б4, виклик 12;
# картка 6б `otsinka_z_chatu_seed3.png`). Тепер вона знає, чого нема на фото, і що її задача — її питання про те,
# що є: про відсутнє не судить, крім питання про нього. Рядок «на фото нема …» на картці пише мовний прохід.
_НА_ФОТО = ("Judge the items in \"outfit\" for her question. A thing in \"not_in_photo\" is not a flaw and "
            "not missing from her outfit — she may simply not have photographed it: never ask her to add it, never "
            "call the outfit incomplete for it, and leave it out of every text, unless her question asks about it; "
            "then answer from those outfit items.")
_СПІЛЬНІ_ПРАВИЛА_ОЦІНКИ = (
    "Leave the wearing status of items in \"worn_unknown\" open until she confirms it.",
    _НА_ФОТО,
    "When the outfit fact shows a single item and its state is known, judge that item itself: its color with her palette and near her face, "
    "its cut and fabric, and her occasion and weather when she named them.",
    _БЕЗ_ЛІЧИЛЬНИКА,
)
# МОВА ТЕКСТІВ — МОВА «language», НЕ ЇЇ ПИТАННЯ (ПРОДУКТ п.12). Поле «question» казало «with its
# language», і qwen при `"language": "English"` писала жінці сама українською — 10 з 10 сцен живого 15 (`01…10_…/
# seed*_04`): на «ви» («підкреслює вашу шкіру»), «я б додав», коди фото «(п1)», биті слова («біливі», «Замінка»),
# «марунного» замість бордового. Мовний шар такий текст лише правив, а не перекладав: «природне» він
# лишає, речей і кодів кольору не звіряє. Тепер модель пише мовою «language» (як помічниця, `міст_помічниця`), а
# українською жінці пише перекладачка — на «ти», у жіночому роді, з речами картки й кодами їхнього кольору.
# Крок 3.6: правило мови — межа `для_неї` (договір людського виходу, `людський_вихід`), а не редакція цієї задачі.
ОЦІНКА = _ЗП.Оголошення(
    задача="оцінка",
    роль="You are a stylist. A woman has put an outfit together herself and asks for your view. "
         "You see her photos and the code's check of the outfit as a whole. Her photos show what she chose to "
         "show, often not the whole outfit.",
    вхід=(
        _ЗП.Поле("question", "her words or translated question; lang_source marks a default; answer in \"language\"",
                 без="She asked no question."),
        _ЗП.Поле("occasion", "where she is going or the formality she named",
                 без="She did not name the occasion: do not judge formality or fitness for an event."),
        _ЗП.Поле("weather", "the weather she named",
                 без="She did not name the weather: do not judge warmth or weather."),
        _ЗП.Поле("items", "her items: id identifies the same item across photo corrections; "
                 "photo and frame give its current location, never infer a photo number from id. "
                 "location_status=item_region_color_dispute means the measured region disagrees with the named item: "
                 "color_observed is unverified, so do not judge or replace that item. "
                 "color is measured from the photo "
                          "when color_measured is true; color_named, when present, is the color the item "
                          "list named and the measurement disagreed with: look at the photo before you speak "
                          "about that color. The record contains known attributes of this item. The field "
                          "near_face says whether the item is close to her face (null when the place of the item on her is unknown); confirmed is true for an "
                          "item she checked or corrected on the list and source is her for an item she added "
                          "herself, without a photo: take what the list says about such an item over your own "
                          "reading of the photos", треба=True),
        _ЗП.Поле("outfit", "ids of the items you may judge. The outfit fact records shown (items identified as worn "
                          "together), judged (items you may assess), and needs_confirmation (items whose wearing "
                          "status, slot or location she can clarify). A held outfit fact means the assessment is "
                          "partial. Do not describe the judged items as her entire outfit or say an item awaiting "
                          "confirmation is absent. Give no overall verdict while the outfit fact is held.", треба=True),
        _ЗП.Поле("alternatives", "ids of her items shown as alternatives, not worn in the outfit"),
        _ЗП.Поле("not_in_photo", "kinds of things that are not on her photos (shoes, bag, outerwear, more pieces…): "
                                 "the code did not judge them, and her card tells her so in one line"),
        _ЗП.Поле("check", "Findings report concerns. Supports describe links and details are observations. Points refer to checklist facts. "
                          "Each checklist fact gives its criterion and the code's result. For held facts, topic gives "
                          "the subject in plain Ukrainian; use it to say exactly what remains uncertain.", треба=True),
        _ЗП.Поле("facts", "facts of this call, by reference number. A sample about map is "
                          '{"f1":"item"}; copy the actual reference and state from the facts.', треба=True),
        _ЗП.Поле("supported", "what works in the outfit by the code's check: an about code with the ids of the "
                              "outfit items the check supports it for"),
        _ЗП.Поле("worn_unknown", "ids awaiting her choice between worn and alternative. Leave them out of "
                                 "the assessment and all suggested changes"),
        _ЗП.Поле("changes", "changes the code has verified: together=true means all replacements form one "
                            "indivisible change; describe every pair, never suggest just one part. "
                            "Otherwise each replaces one outfit item (\"replace\") with her "
                            "alternative or a shop item (its kind and color as codes); removes, lowers and adds — the "
                            "findings it takes away, makes weaker and brings"),
        _ЗП.Поле("unknown", "inputs the code has no value for, so nothing that needs them was judged: "
                            "no_input — the inputs, why — the reason code, items — her items concerned"),
    ),
    правила=(*_СПІЛЬНІ_ПРАВИЛА_ОЦІНКИ,
             "Each says contains one sentence and its about map names every fact it uses, with the exact state. "
             "When writing about a checklist topic you must name that checklist fact and its state. "
             "Use its result even when the photo or the question suggests a different result. "
             "passed affirms the topic, failed means the criterion was not met, held means the result is inconclusive, "
             "no_input means the needed information is missing, not_applicable means the criterion does not apply. "
             "A finding with checklist references in its because field must be cited together with one of those references. "
             "Discuss topics relevant to her question or advice, and acknowledge uncertainty as requested below. "
             "Put uncertainty (held or no_input) under unknown; leave not_applicable out. "
             "Do not quote the names of states, fact numbers, or rule codes in says."),
    наприкінці="\n".join((
        "Acknowledge each checklist fact with state held under unknown. You can group closely related facts "
        "in one sentence provided about names each fact and its state.",
        "\"answer\": answer her question first and directly, in one to three sentences; "
        "without a question, give your view of the outfit as a whole.",
        "\"verdict\": unknown when the outfit fact is held; otherwise give your overall view of whether she should wear it as it is.",
        "\"works\": what works in the outfit as a whole — colors with each other, colors to her palette, "
        "contrast near her face, silhouette. Each point names its items and one \"about\" code.",
        # «Що вдало» є завжди — коли суд хоч щось підтримує, хоч один пункт стоїть на цьому; решту знімає
        # сторож (`_суперечить`), «items» зміни ставить сам код (`items_not_target`), понад два «change» — теж він
        "\"works\" has at least one point when \"supported\" is not empty, and every point is one of "
        "\"supported\": its \"about\" and only items listed with it.",
        # ОЦІНКА-3321 (п.12): що саме названо в тексті, код знає лише з ід — слів він не читає
        "Every point lists in \"items\" the ids of all her items its \"text\" speaks about, and the \"text\" "
        "names no garment, color or accessory that is not one of those items: a thing that is not in "
        "\"items\" of the input does not exist for her. A shop item of a change is shown to her beside "
        "your \"text\" with its own name: do not name it — when you speak of its kind or colour, they are "
        "its \"kind\" and \"color\" — and say why the change helps her.",
        "Name her item by its kind and colour.",
        "\"change\": prefer her own alternatives; explain the change's benefit or how she can do the finding's fix. Use advice to explain conditions in answer. Advice alone does not justify a change.",
    )),
    вихід="ТЕКСТ_ОЦІНКИ",
    скелет={
        "answer": [{"about": {"<fact number>": "<state>"}, "says": "<direct answer to her question>"}],
        "verdict": " | ".join(ВЕРДИКТИ),
        "works": [{"about": " | ".join(ПРО), "items": ["<item number>"],
                   "text": [{"about": {"<fact number>": "<state>"}, "says": "<what works and why>"}]}],
        "change": [{"id": "<change or finding number>", "items": ["<item number>"],
                    "text": [{"about": {"<fact number>": "<state>"}, "says": "<why this helps her>"}]}],
        "unknown": [{"about": {"<fact number>": "<state>"}, "says": "<what remains uncertain>"}],
    },
    межі=("лише_вхід", "невідомо", "для_неї", "без_чисел_тіла", "без_шкал"),
    мова_промпту="en",
    # Схема — останнім ключем, після даних.
    скелет_наприкінці=True,
)


# Регістр знахідки й стан пункту чекліста → коди дроту (вихід власного суду коду, не слова людини).
_РЕГІСТР_КОД = {"гейт": "gate", "репліка": "remark", "питання": "question"}
_СТАН_КОД = {"пройдено": "passed", "провал": "failed"}


# ── СУД — КОДАМИ, НЕ ПРОЗОЮ КОДУ (аудит/ПРОДУКТ.md п.12) ─────────
# ЩО БУЛО. «check» і «unknown» везли в англійський промпт оцінки фрази коду українською:
# суть і ремонт знахідок, імена пунктів чекліста («рівно один фокус»), бік чекліста словом
# («надлишок»), а ід речей її фото й змін — кирилицею («ф1·2», «з1»). На стенді (сід 3) —
# 7 958 знаків кирилиці від коду на два виклики «ОЦІНКА: відповідь».
# ЩО ТЕПЕР. Знахідка й блокер — заявами (`statements`, `fix`: ті самі коди, що в ремонті й
# виборі, `дріт_моделі.заяви`); пункт — кодом (`внутрішня_мова.ЧЕКЛІСТ_КОДИ`); що означає кожен
# код, модель читає в одному словнику виклику (`task.statement_codes`). Слова лишаються в
# обʼєкті суду — для звіту власника й сторожа; на дріт ідуть лише коди.
# Знахідка без заяв (старий суд) — як доти, прозою (`what`): мовчки губити її не можна.
def _вільний(т):
    """Рядок коду → позначений вільний текст внутрішньої мови (мова — українська ядра)."""
    return {"free_text": str(т), "lang": "uk"} if т not in (None, "") else None


def _заяви(обʼєкт, ключ_заяв):
    """Заяви обʼєкта на дріт (`дріт_моделі.заяви`): код рядком або `{код: значення}`; без заяв — None."""
    return _ДМ.заяви(обʼєкт.get(ключ_заяв)) or None


def _ід_усюди(в):
    """`ід_на_дріт` над усім деревом даних: кожен рядок, що є ід точно, — латинкою."""
    if isinstance(в, dict):
        return {к: _ід_усюди(v) for к, v in в.items()}
    if isinstance(в, list):
        return [_ід_усюди(v) for v in в]
    return ід_на_дріт(в)


def _код_клітинки(пункт):
    """Ядро віддає точний код перевірки. У давньому записі є лише номер."""
    return пункт.get("код") or _ВМ.код_пункту(пункт.get("пункт"))


def перевірка_для_моделі(суд_):
    """Суд коду → «check» задачі `ОЦІНКА`: знахідки, блокери й коди пунктів чекліста, що
    пройдено (`passed` — доказ «що вдало») чи провалено (`failed`); «без входу» — у `unknown`."""
    с = суд_.get("суд") or {}
    знахідки = []
    for з in с.get("findings") or []:
        знахідки.append({к: v for к, v in {
            "id": з.get("ід"), "rule": з.get("правило"), "register": _РЕГІСТР_КОД.get(з.get("регістр"), з.get("регістр")),
            "items": з.get("речі") or [], "statements": _заяви(з, "заяви"),
            "what": None if з.get("заяви") else _вільний(з.get("суть")),
            "advice": _заяви(з, "поради"),
            "fix": _заяви(з, "ремонт_заяви") or (None if з.get("заяви") else _вільний(з.get("ремонт"))),
            "gate_on_her_item": (True if з.get("без_замків") else None)}.items() if v not in (None, "", [])})
    # блокер — кодом закритого переліку (`дріт_моделі._БЛОКЕР`); його суть словами їде лише тоді,
    # коли нема ні заяв, ні коду з переліку (та сама межа, що в `дріт_моделі.вердикт`)
    блокери = [{к: v for к, v in {"code": _ДМ.код_переліку(_ДМ.БЛОКЕР, б.get("код")), "items": б.get("речі") or [],
                                  "statements": _заяви(б, "заяви"),
                                  "what": (None if б.get("заяви") or б.get("код") in _ДМ.БЛОКЕР
                                           else _вільний(б.get("суть")))}.items()
                if v not in (None, "", [])}
               for б in с.get("blockers") or []]
    пункти = {}
    for п in суд_.get("пункти") or []:
        if п.get("стан") in _СТАН_КОД:
            пункти.setdefault(_СТАН_КОД[п["стан"]], []).append(_код_клітинки(п) or п.get("що"))
    вих = {"findings": знахідки, "blockers": блокери, "points": пункти}
    for розділ in ("supports", "details"):
        вих[розділ] = [{"id": з["ід"], "items": з["речі"], "statements": _заяви(з, "заяви"),
                       **({"roles": з["ролі"]} if з.get("ролі") else {})} for з in с.get(розділ) or []]
    return {к: v for к, v in вих.items() if v}


_ДОПИТ_СХЕМА = {ключ: ОЦІНКА.скелет[ключ] for ключ in ("answer", "unknown")}
_ДОПИТ_ПРАВИЛО = ("Her new question about the same outfit: answer it alone, in one to four sentences; "
                  "keep to what you already told her unless the check contradicts it; "
                  "suggest replacements only from \"changes\".")


def _питання_дроту(питання):
    """Її питання → «question» дроту: внутрішня мова перекладача як є, рядок — вільним текстом із мовою."""
    from паспорт_поля import походження, ТИПОВЕ
    return питання if isinstance(питання, dict) else {"free_text": str(питання), "lang": "uk",
                                                    "lang_source": походження(ТИПОВЕ)}


def хвіст_допиту(питання, попередня):
    """Хвіст «now» допиту: її нове питання, що модель уже сказала (і попередні питання), правило відповіді."""
    return {"question": _питання_дроту(питання), "previous": попередня or {}, "rule": _ДОПИТ_ПРАВИЛО}


# МОВА — У СХЕМІ, ПІСЛЯ ДАНИХ. Правило мови стояло в «task», перед ~9 тис. симв. даних, а її
# питання — кирилицею прямо в даних: qwen3.5-9b: кирилиця в текстах 24 з 25 відповідей при
# `"language": "English"`, з нею коди фото «(p2)» і «Ваш образ». Схема стоїть останнім ключем, і модель
# пише відповідь, дивлячись на неї: тепер підпис кожного «answer» і «text» у ній каже мову.
def _схема_мовою(в, мова):
    """Скелет відповіді з мовою в підписі кожного «answer» і «text»: «<…>» → «<…, in English>»."""
    if isinstance(в, dict):
        return {к: (v[:-1] + ", in %s>" % мова if к == "says" and isinstance(v, str) and v.endswith(">")
                    else _схема_мовою(v, мова)) for к, v in в.items()}
    return [_схема_мовою(v, мова) for v in в] if isinstance(в, list) else в


def промпт_допиту(суд_, питання, попередня, мова_тексту=None, питання_оцінки=None):
    """Збирає допит із даних оцінки, спільних настанов, схеми «answer» й нового питання в «now»."""
    межа, дані = _факти_оцінки(суд_, питання_оцінки)
    п = _ЗП.зібрати(ОЦІНКА, дані, мова_тексту=мова_тексту)
    п[_ЗП.КЛЮЧІ_EN["схема_відповіді"]] = _схема_мовою(_ДОПИТ_СХЕМА, мова_тексту or _ЗП.МОВА_EN)
    п[_ЗП.КЛЮЧІ_EN["наприкінці"]] = _МТ.номерами(хвіст_допиту(питання, попередня), межа.реєстр)
    return межа.тіло(_json.dumps(п, ensure_ascii=False, default=str))


# Поле, якого бракує пункту чекліста (`суд_чеклісти._чому_без_входу`: «<рід>:<поле>»), → код входу на дроті.
# Сталий брак, поля, яких не пише система (`system:`), і не передані шляхом (`not_passed:`) сюди
# не потрапляють: вони — лише у звіті (П2(а)).
_ВХІД_КОД = {"lab": "item_colour", "візерунок": "item_pattern", "площа": "item_area", "крій": "item_cut",
             "тип": "item_kind", "блиск": "item_shine", "слот": "item_slot", "край_джерело": "item_hem_length",
             "метал": "item_metal", "текстура": "item_fabric_texture", "near_дистанція": "viewing_distance",
             "вікна": "her_palette", "волосся": "her_hair_colour", "бік_температури": "her_undertone_side",
             "очі": "her_eye_colour", "шкіра_волосся": "her_skin_hair_colour", "den": "tights_den",
             "ланцюг_см": "chain_length", "ремінь_см": "bag_strap_length", "ремонтопридатна": "shoe_sole_construction",
             "смуга_погоди": "temperature", "сонце": "direct_sun",
             "господар": "host_context", "креативне": "creative_environment",
             "роль": "role", "супутник_рівень": "companion_formality", "сезон": "occasion_season",
             "життєвий_перехід": "life_transition", "заявлений_злам": "declared_break",
             "тон_колготи": "matching_opaque_tights", "заявлена_колона": "declared_column", "гардероб": "wardrobe",
             "довжина_виробу_см": "item_length_cm",      # річ каталогу без числа крамниці
             "тривалість_год": "duration_h"}             # час на ногах: години події чи дорога пішки (A9)
# Похідне від входу сцени (клас E дослідження 5280): без нагоди нема й дистанції огляду, без погоди — погоди дня.
_ПОХІДНЕ_ВІД = {"viewing_distance": "occasion", "temperature": "temperature"}
# Заяви правил про вхід, якого система не пише ні зі слів жінки, ні з фото, ні з фіду (слово власника
# 15.10, П2(а): такі — лише у звіті власника): жінка не може його дати, тож на картці «Чого я не знаю» вони
# нічого не питають. Ознака — реєстр кодів заяв, не слова; її входи (обхват литки, довжина стопи) тут не стоять.
# Час на ногах (`wear_cost_no_duration*`, K-END-01) — теж її вхід: години події й дорогу пішки пишуть її слова
# (`duration_h`, `walk_min`), тож питання про них іде на картку (дошка 16281, 16257).
ВХОДИ_БЕЗ_ПИСАЧА = frozenset({
    "outer_ease_not_in_feed", "outer_shoulder_not_measured", "item_insole_length_unknown", "shoe_size_not_checked",
    "leg_proportion_template_crotch",
    "items_register_unknown",
    "dividing_line_item_length_unknown"})
# Вхід пункту чекліста, про який уже питає заява правила про її речі (позначка з `items`): окремим рядком
# «немає входу» він не йде — питання про час на ногах на картці одне, з названими речами.
_НЕ_ЖІНЦІ = frozenset(("journal", "stylist"))       # адресати заяв не для картки (`statements.АДРЕСАТИ`)
_ВХІД_У_ЗАЯВАХ = {"duration_h": frozenset({"wear_cost_no_duration", "wear_cost_no_duration_surface"})}


def _позначка_пункту(б):
    """Пункт «немає входу» → (код входу, причина кодом). Правило само сказало «без входу» (`rule_said`) —
    вхід і причина з його заяв: остання каже, чого не знає, перші — чому."""
    рід, _, поле = str(б.get("why") or "").partition(":")
    if рід != "rule_said":
        return _ВХІД_КОД.get(поле, поле), рід
    заяви = [к for м in б.get("missing") or [] if isinstance(м, dict)
             for к in _ЗП.коди_заяв({"statements": м.get("statements") or []})]
    return (заяви[-1], "+".join(заяви[:-1]) or рід) if заяви else ("point_input", рід)


def _код_заяви(з):
    """Код заяви: поле `code` заяви (`дріт_моделі.заяви`), перший ключ `{код: значення}` чи рядок коду.

    Доти тут стояв лише перший ключ словника, а заява на дроті — `{"code": …, "values": …}`: кодом ставало
    слово «code», тож `ВХОДИ_БЕЗ_ПИСАЧА` не відсіював нічого, «Чого я не знаю» мала входи `code` і
    зливала різні питання в один рядок, а вхід моделі ніс `statements: ["code"]` (дошка 16281)."""
    if isinstance(з, dict):
        return з["code"] if "code" in з else next(iter(з), None)
    return з


def заяви_їй(заяви):
    """Заяви, адресовані жінці, — ТИМ САМИМ шляхом, що на картці рук 1–2: `внутрішня_мова.повідомлення("card_unchecked")`
    лишає жінці лише заяви з `ЇЙ_У_НЕПЕРЕВІРЕНОМУ`, решту віддає журналу, а заява з адресатом журналу чи стилістки
    картці не йде (`міст_відповіді._лише_її`). Тут — одна точка для обох гілок позначок: журнальні `rule_input_missing`,
    `cannot_tell_*` з пунктів правил доходили на картку оцінки словами «вхід правила відсутній» тому, що гілка пунктів
    адресата не питала взагалі (дошка 16498)."""
    пов = _ВМ.повідомлення("card_unchecked", *[з for з in заяви or [] if isinstance(з, dict)])
    return [з for з in (пов or {}).get("statements") or [] if з.get("recipient") not in _НЕ_ЖІНЦІ]


def позначки_без_входу(суд_):
    """«Немає входу» для картки й моделі — позначки, лише про ЦЕЙ образ: якого входу нема й чому, кодами.

    Позначка — `no_input` (входи) і `why` (причина: `photo_field_missing`, `catalogue_field_missing`,
    `not_given` чи заяви правила), без норми пункту: дослідження 5280 (К3) — коли модель мала визначення
    пункту, вона заперечувала саму норму («бюджет блиску перевищено» на пункті, якого ніхто не перевіряв,
    35 з 44 рядків Б4). Пункти з однією причиною — одна позначка. Не йдуть: сталий брак і поля, яких нема в
    системі (`system:`, слово власника 15.10, П2(а) — лише у звіті власника), похідне від названого
    входу сцени (`_ПОХІДНЕ_ВІД`) і питання черги без її речей (K-SIZ-01, K-EYE-01: 55 % промпта без
    стосунку до фото). Звіт власника бере `без_входу` повним переліком — там нічого не знято. Картка «Чого я не
    знаю» (`прийняти_оцінку`) бере позначки як є, зі значеннями заяв (назви її речей); на дріт — `невідоме_для_моделі`."""
    вих, групи = [], {}
    входи = {б["input"] for б in суд_.get("без_входу") or [] if б.get("input")}
    заявами = {_код_заяви(з) for б in суд_.get("без_входу") or [] if б.get("items") and not б.get("check")
               for з in б.get("statements") or []}
    for б in суд_.get("без_входу") or []:
        if б.get("input"):
            вих.append(dict(no_input=[б["input"]], **({"items": б["items"]} if б.get("items") else {})))
        elif б.get("check"):
            if not б.get("why") or str(б["why"]).startswith(("system:", "not_passed:")):
                continue        # без причини (запис до 5281) — лише у звіті власника, як і сталий брак
            if str(б.get("why")) == "rule_said":
                # правило само сказало «без входу»: на картку йдуть лише його заяви жінці, тим самим шляхом, що й рук 1–2
                її = [з for м in б.get("missing") or [] if isinstance(м, dict)
                      for з in заяви_їй(м.get("statements") or [])]
                if її:
                    вих.append(dict(items=list(dict.fromkeys(і for м in б["missing"] if isinstance(м, dict)
                                                             for і in м.get("items") or [])), statements=її))
                continue
            вхід, чому = _позначка_пункту(б)
            if _ПОХІДНЕ_ВІД.get(вхід) not in входи and not (_ВХІД_У_ЗАЯВАХ.get(вхід, frozenset()) & заявами):
                групи.setdefault(чому, []).append(вхід)
        elif б.get("items"):
            # заява журналу (адресат `journal` чи `stylist`, `внутрішня_мова.МЕТАДАНІ_ЗАЯВ`) — теж лише у звіті
            # власника, як на картці рук 1–2 (`міст_відповіді._лише_її`): доки код заяви читався як «code», такі
            # заяви стояли на картці входом «code» (дошка 16281)
            заяви = [з for з in заяви_їй(_заяви(б, "statements") or []) if _код_заяви(з) not in ВХОДИ_БЕЗ_ПИСАЧА]
            if б.get("statements") and not заяви:
                continue        # усі заяви — про вхід без писача (5815) чи журналу: лише у звіті власника
            вих.append({к: v for к, v in (("items", б.get("items")), ("statements", заяви),
                                          ("what", None if б.get("statements") else б.get("what"))) if v})
    return вих + [dict(no_input=list(dict.fromkeys(в)), why=ч) for ч, в in групи.items()]


def невідоме_для_моделі(суд_):
    """«unknown» задачі `ОЦІНКА` — позначки `позначки_без_входу` без того, що модель уже знає інакше.

    Стенд, сід 3 (`seed3_39`): `{"no_input": ["occasion"]}` і `{"no_input": ["temperature"]}` стояли поруч із рядками
    «без» сцени («She did not name the occasion…»), заяви про її речі несли значення — назви речей
    (`{"free_text": "Fitted blazer", "lang": "uk"}`: англійська назва з позначкою uk) і «item_id» паспорта, а однакові
    записи йшли двічі. Тепер: входу, про який уже каже рядок «без», тут нема; заява — лише кодом (її речі — в «items»
    позначки); однакова позначка — один раз. Словник кодів виклику (`task.statement_codes`) меншає сам."""
    нагода, погода = _сцена_для_моделі(суд_)
    рядком_без = {"occasion": not нагода, "temperature": not погода}
    вих = []
    for б in позначки_без_входу(суд_):
        б = dict(б)
        if б.get("no_input") and len(б["no_input"]) == 1 and рядком_без.get(б["no_input"][0]) and not б.get("items"):
            continue
        if б.get("statements"):
            б["statements"] = list(dict.fromkeys(_код_заяви(з) for з in б["statements"]))
        if б not in вих:
            вих.append(б)
    return вих


def _межа_з_суду(суд_):
    """Старий запис без межі показує саме той склад, який тоді судили."""
    if межа := суд_.get("межа_образу"):
        return межа
    межа = склад_фото(суд_.get("речі") or [])["межа_образу"]
    return dict(межа, суджені=list(суд_.get("образ") or []))


def _коди_відсутнього_на_фото(суд_, лише_речі=False):
    return коди_нема_на_фото(суд_.get("не_на_фото") or [], лише_речі=лише_речі)


def дані_оцінки(суд_, питання=None):
    """Суд коду + її питання → дані задачі `ОЦІНКА` (внутрішня мова)."""
    нагода, погода = _сцена_для_моделі(суд_)
    дані = {
        "items": речі_для_моделі(суд_),
        "outfit": list(суд_.get("образ") or []),
        "alternatives": list(суд_.get("запасні") or []),
        "check": перевірка_для_моделі(суд_),
        "changes": зміни_для_моделі(суд_),
        "unknown": невідоме_для_моделі(суд_),
    }
    опори = опори_вдалого(суд_)
    if опори:
        дані["supported"] = опори
    нема = _коди_відсутнього_на_фото(суд_)
    if нема:
        дані["not_in_photo"] = нема
    не_видно = _межа_з_суду(суд_).get("носіння")
    if не_видно:
        дані["worn_unknown"] = не_видно
    if питання and not _ВМ.невідомо((питання or {}).get("free_text") if isinstance(питання, dict) else питання):
        дані["question"] = _питання_дроту(питання)
    if нагода:
        дані["occasion"] = нагода
    if погода:
        дані["weather"] = погода
    return дані


_СТАНИ_КЛІТИНОК = dict(_СТАН_КОД, **{"утримано": "held", "без входу": "no_input",
                                        "не стосується": "not_applicable"})


def _без_сирих_чисел(значення):
    """Лишає якісні ознаки знахідки. Числові складові суду потрібні для розрахунку, а не для прози."""
    if isinstance(значення, dict):
        return {к: о for к, в in значення.items() if (о := _без_сирих_чисел(в)) is not None}
    if isinstance(значення, list):
        return [о for в in значення if (о := _без_сирих_чисел(в)) is not None]
    return None if type(значення) in (int, float) else значення


def _знахідка_для_тексту(запис, клітинки):
    """Клітинка дає критерій, а заява про видимий край уточнює, якої зони він стосується."""
    запис = dict(запис)
    заяви = запис.pop("statements", None) or []
    if клітинки:
        запис.pop("strength", None)
        запис.pop("what", None)
        запис["checklist"] = клітинки
        заяви = [з for з in заяви if з.get("code") in (КРАЙ_НА_ЗОНІ, ВИРІЗ)]
    для_тексту = []
    for заява in заяви:
        v = заява.get("values")
        ознаки = _без_сирих_чисел(v)
        if not v or ознаки:
            для_тексту.append(dict(заява, values=ознаки))
    if для_тексту:
        запис["statements"] = для_тексту
    return запис


def _клітинки_оцінки(суд_):
    """Пункти того самого вироку, що дав заяви."""
    чекліст = (суд_.get("суд") or {}).get("checklist") or {}
    клітинки = {_код_клітинки(п): п for п in суд_.get("пункти") or []}
    клітинки.update((п["код"], п) for бік in чекліст.values() for п in бік.get("пункти", []) if п.get("код"))
    return клітинки


def _факти_оцінки(суд_, питання=None, латинка=False):
    """Вхід тексту картки: клітинка несе результат суду, а виміри, з яких він виведений, лишаються в суді. `латинка` —
    текст пише модель українською: латинська літера в прозі поза знаком — причина повтору (`Межа.латинка`)."""
    дані = дані_оцінки(суд_, питання)
    межа = _МТ.Межа(латинка=латинка)
    for річ in дані["items"]:
        ід = річ["id"]
        межа.предмет(ід, **{к: в for к, в in річ.items() if к not in ("id", "length", "palette_strength")})
    # Заяви правил можуть називати її річ ідом із паспорта, а перелік — ідом оцінки.
    for ід, номер in list(межа.реєстр.items()):
        межа.реєстр.setdefault("її-" + ід, номер)
    for зміна in суд_.get("зміни") or []:
        if зміна.get("звідки") != "own":
            межа.зареєструвати([зміна.get("нова"), (зміна.get("річ") or {}).get("id")])
    for річ in дані["items"]:
        річ.pop("length", None)
        річ.pop("palette_strength", None)
    for поле in ("occasion", "weather", "not_in_photo", "worn_unknown", "unknown"):
        if дані.get(поле):
            стан = "no_input" if поле == "unknown" else _МТ.ВІДОМЕ
            межа.факт(стан, dict(field=поле, value=дані[поле]))
    склад = _межа_з_суду(суд_)
    межа.факт("held" if склад["уточнити"] else _МТ.ВІДОМЕ,
              dict(field="outfit", value=dict(shown=склад["показані"], judged=склад["суджені"],
                                              needs_confirmation=склад["уточнити"])))
    перевірка = дані["check"]
    посилання, правила = [], {}
    for код, клітинка in _клітинки_оцінки(суд_).items():
        стан = _СТАНИ_КЛІТИНОК.get(клітинка.get("стан"))
        if not стан or not код:
            continue
        тема = _ВМ.ТЕМИ_КЛІТИНОК.get(код) if стан == "held" else None
        номер = межа.факт(стан, dict(point=код, criterion=_ВМ.ПУНКТИ_ЧЕКЛІСТА.get(код), topic=тема))
        посилання.append(номер)
        for правило in клітинка.get("правила") or []:
            правила.setdefault(правило, []).append(номер)
    перевірка["points"] = посилання
    знахідки = []
    for запис in перевірка.get("findings", []):
        клітинки_знахідки = правила.get(запис.get("rule")) or []
        запис = _знахідка_для_тексту(запис, клітинки_знахідки)
        знахідки.append(запис)
        ід = запис.get("id")
        номер = межа.факт(_МТ.ВІДОМЕ, {к: в for к, в in запис.items() if к != "id"})
        межа.причини(номер, клітинки_знахідки)
        if ід:
            межа.реєстр[ід] = номер
    if знахідки:
        перевірка["findings"] = знахідки
    for розділ in ("supports", "details"):
        for запис in перевірка.get(розділ, ()):
            факт = {к: в for к, в in запис.items() if к != "id"}
            межа.реєстр[запис["id"]] = межа.факт(_МТ.ВІДОМЕ, факт)
    for зміна in дані["changes"]:
        зміна.get("with_shop", {}).pop("shop", None)
        номер = межа.факт(_МТ.ВІДОМЕ, {к: в for к, в in зміна.items() if к != "id"})
        межа.реєстр[зміна["id"]] = номер
    дані["facts"] = межа.вхід()
    return межа, _МТ.номерами(дані, межа.реєстр)


def промпт_оцінки(суд_, питання=None, мова_тексту=None):
    """Збирає промпт картки і звіряє, що в тілі немає ідів реєстру виклику."""
    межа, дані = _факти_оцінки(суд_, питання)
    п = _ЗП.зібрати(ОЦІНКА, дані, мова_тексту=мова_тексту)
    ключ = _ЗП.КЛЮЧІ_EN["схема_відповіді"]
    п[ключ] = _схема_мовою(п[ключ], мова_тексту or _ЗП.МОВА_EN)
    return межа.тіло(_json.dumps(п, ensure_ascii=False, default=str))


# ═══════════ 7. СТОРОЖ: ТВЕРДЖЕННЯ МОДЕЛІ ПРОТИ СУДУ КОДУ ═══════════════════════
def _текст(v):
    """Рядок моделі → рядок без зайвих пробілів (вільний текст або {free_text})."""
    if isinstance(v, dict):
        v = v.get("free_text") or v.get("text")
    return " ".join(str(v or "").split())


def _названі(v):
    """Поле «items» відповіді моделі → ід оцінки (список або один рядок; порожнє — [])."""
    if isinstance(v, str):
        v = [v]
    return [ід_з_дроту(str(і)) for і in v] if isinstance(v, list) else []


_СЛУЖБОВИЙ_ТЕКСТ = _re.compile(
    r"(?:\b(?:wear_as_is|wear_with_change|do_not_wear)\b|[\"'](?:answer|verdict|works|change|unknown|items?)[\"']\s*:|^\s*(?:answer|verdict|works|change|unknown|items?)\s*[:=]|"
    r"\b(?:p\d+(?:-\d+)?|[ch]\d+|[fb]-(?:o\d+|set)-\d+)\b|#(?![0-9a-f]{6}\b)\d+)", _re.I | _re.M)


def _текст_картки(v):
    """Вільний текст лише коли в ньому нема ключів протоколу чи внутрішніх ід."""
    текст = _текст(v)
    return "" if _СЛУЖБОВИЙ_ТЕКСТ.search(текст) else текст


# ІД У ДУЖКАХ — НЕ ДЛЯ НЕЇ. Модель ставила ід речі за її назвою в кожному тексті картки, а сторож
# (`_текст_картки`) стояв лише на «answer»: приклади: «Молочний верх (p2)… курткою (p1)» (Ж:05), «(p1)… (p1-2)…
# (p2)» (Ж:08), у допиті «лофери (h1)» (Ж:01); перекладачка ід лишала. Ід — внутрішня мова, не слово: ід у дужках
# знято з кожного тексту, а текст, де ід лишився й поза дужками, жінці не йде.
_ІД_ДРОТУ = r"(?:[pрп]\d+(?:[-·]\d+)?|[chсн]\d+|[fb]-(?:o\d+|set)-\d+)"
_ІД_У_ДУЖКАХ = _re.compile(r"\s*\(\s*%s(?:\s*[,;/]\s*%s)*\s*\)" % (_ІД_ДРОТУ, _ІД_ДРОТУ), _re.I)


def _без_ід(v):
    """Текст моделі без ід у дужках («верх (p2)» → «верх»); ід поза дужками чи ключ протоколу — порожньо."""
    return _текст_картки(_ІД_У_ДУЖКАХ.sub("", _текст(v)))


def _коди_без_входу(запис):
    """Позначка `позначки_без_входу` → коди входів, яких нема, для рядка «Чого я не знаю»: лише `no_input`
    (`occasion`, `item_shine`…). Заява правила жінці (`wear_cost_no_duration`) — не вхід, а питання: вона йде на
    картку повідомленням `card_unchecked` (`_повідомлення_картки`), яке слова складає так само, як для рук 1–2."""
    return list(запис.get("no_input") or [])


def _повідомлення_картки(запис):
    """Заяви жінці позначки → повідомлення `card_unchecked` (None — заяв нема): те саме повідомлення, що на картці рук
    1–2 (`міст_відповіді._питання_кодами`), тож слова питання одні, де б вона його не побачила."""
    return _ВМ.повідомлення("card_unchecked", *заяви_їй(запис.get("statements") or []))


def _дані_заяви(запис, назви):
    """Назви її речей позначки й значення заяв (назви з `free_text`, числа) — щоб рядок був про конкретне."""
    вих = [назви[і] for і in запис.get("items") or [] if назви.get(і)]

    def йти(в):
        if isinstance(в, dict):
            if в.get("free_text"):
                вих.append(_текст(в["free_text"]))
            else:
                [йти(х) for х in в.values()]
        elif isinstance(в, (list, tuple)):
            [йти(х) for х in в]
        elif isinstance(в, (int, float)) and not isinstance(в, bool):
            вих.append(str(в))
    йти([з[next(iter(з))] for з in запис.get("statements") or [] if isinstance(з, dict)])
    return вих


def _вільний_текст_без_входу(запис):
    """Вільний текст з позначеного поля `what` (слова вже чиї-небудь, не коду)."""
    return _текст(запис["what"].get("free_text")) if isinstance(запис.get("what"), dict) else ""


# ═══════════ РЕЄСТР ЕКЗЕМПЛЯРІВ ФОТО (наряд 6.2, Р15) ═══════════════════════════
# Екземпляр — річ суду під своїм ідом: фото й місце на ньому (рамка чи її дотик), вимір, місце в образі. Цей ід несуть
# відповідь моделі (`ід_на_дріт`), вимір, суд і картка; перенос міняє фото й рамку, ід лишається.
def екземпляри(суд_):
    """Реєстр екземплярів суду: ід → місце на фото, стан ділянки й опори суду."""
    образ = set(суд_.get("образ") or [])
    return {р["ід"]: dict(фото=р.get("фото"), рамка=р.get("рамка"), дотик=bool(р.get("дотик")),
                          причина_ділянки=(р.get("вимір") or {}).get("причина"),
                          слот=р.get("слот"), в_образі=р["ід"] in образ,
                          виміряно=bool(_КР.точка_кольору(р.get("вимір") or {})),
                          у_палітрі=((р.get("палітра") or {}).get("стан") == "у палітрі"),
                          біля_обличчя=р.get("біля_обличчя"))
            for р in суд_.get("речі") or [] if isinstance(р, dict) and р.get("ід")}


def _свідчення_вдалого(суд_):
    """Позитивні зв’язки ядра з їхніми власними адресами. Брак зауважень не засвідчує зв’язку."""
    с = суд_.get("суд") or {}
    for з in (*с.get("supports", ()), *с.get("details", ())):
        коди = {_код_заяви(заява) for заява in _заяви(з, "заяви") or ()}
        if коди.intersection(("accessories_share_shade", "scheme_accent_repeated", "large_items_share_tone")):
            yield "colors_together", з["речі"]
        if коди.intersection(("outfit_vertical_creases", "outfit_open_layer_vertical_edges",
                              "outfit_visible_colour_column", "outfit_leg_line_tonal_shoes")):
            yield "silhouette", з["речі"]


def _суперечить(про, речі, суд_):
    """Чому твердження «вдало» (`про`, речі) суперечить суду коду чи реєстру екземплярів, або None."""
    нема = {б.get("input") for б in суд_.get("без_входу") or []}
    if про in ПРО_БЕЗ_ВХОДУ and ПРО_БЕЗ_ВХОДУ[про] in нема:
        return "no_input:%s" % ПРО_БЕЗ_ВХОДУ[про]
    if not речі:
        return "no_instance"
    префікси = ПРО.get(про) or ()
    for з in (суд_.get("суд") or {}).get("findings") or []:
        if з.get("регістр") not in ("гейт", "репліка"):
            continue
        if str(з.get("правило") or "").startswith(префікси) and set(з.get("речі") or []) & set(речі):
            return "finding:%s:%s" % (з.get("ід"), з.get("правило"))
    for п in суд_.get("пункти") or []:
        if п.get("стан") == "провал" and any(str(х).startswith(префікси) for х in п.get("правила") or []):
            return "failed_point:%s:%s" % (п.get("бік"), п.get("пункт"))
    # ЕКЗЕМПЛЯР ПІД ТВЕРДЖЕННЯМ: «колір — твій» — лише виміряний колір у її палітрі («на межі», «поза» й колір без
    # виміру — не успіх палітри); «пасують» — лише між виміряними кольорами, і їх два;
    if not any(тема == про and set(адреси) == set(речі) for тема, адреси in _свідчення_вдалого(суд_)):
        return "no_support:%s" % про
    return None


def опори_вдалого(суд_):
    """Ті самі докази для запиту й перевірки відповіді. Різні пари речей не об’єднуємо."""
    вих = []
    for про, адреси in _свідчення_вдалого(суд_):
        опора = {"about": про, "items": адреси}
        if опора not in вих and _суперечить(про, адреси, суд_) is None:
            вих.append(опора)
    return вих


def повтор_вдалого(суд_, картка, реєстр):
    """Рядок для ОДНОГО повтору, коли на картці нема «що вдало», а суд його підтримує (`опори_вдалого`)."""
    опори = опори_вдалого(суд_)
    if not опори or not картка or (картка.get("вдало") or []):
        return None
    return (_json.dumps(dict(reason="works_missing", supported=_МТ.номерами(опори, реєстр)), ensure_ascii=False)
            + "\n" + _ФФ.ПОВТОР_ЛИШЕ_JSON_EN)


def сторож_оцінки_об(об, суд_, причина=None, нотатки=None):
    """Сторож оцінки образу: валідація об'єкта відповіді проти фактів суду."""
    if not isinstance(об, dict):
        return dict(картка=None, сторож=[], причина=причина or _ПР.ПРИЧИНА_НЕМАЄ_JSON, нотатки=нотатки)
    сторож = []
    образ = set(суд_.get("образ") or [])
    запасні = set(суд_.get("запасні") or [])
    межа_образу = _межа_з_суду(суд_)
    вердикт = об.get("verdict") if об.get("verdict") in ВЕРДИКТИ else None
    if об.get("verdict") not in (None, "") and вердикт is None:
        сторож.append(dict(де="verdict", чому="code_outside_list", що=об.get("verdict")))
    if межа_образу["уточнити"] and вердикт not in (None, "unknown"):
        сторож.append(dict(де="verdict", чому="partial_outfit", що=вердикт))
        вердикт = "unknown"
    рів = суд_.get("рівень") or "clean"
    if вердикт == "wear_as_is" and рів == "gate":
        сторож.append(dict(де="verdict", чому="contradicts_gate", що=вердикт))
    вдало = []
    for н, п in enumerate(об.get("works") if isinstance(об.get("works"), list) else []):
        if not isinstance(п, dict):
            continue
        про = п.get("about") if п.get("about") in ПРО else None
        названі = _названі(п.get("items"))
        речі = [і for і in названі if і in образ]
        текст = _без_ід(п.get("text"))
        if not текст:
            if _текст(п.get("text")):
                сторож.append(dict(де="works[%d]" % н, чому="id_in_text", текст=_текст(п.get("text"))))
            continue
        if про is None:
            сторож.append(dict(де="works[%d]" % н, чому="about_outside_list", що=п.get("about"), текст=текст))
            continue
        # ОЦІНКА-3321 (п.12): текст «що вдало» говорить про річ, якої в образі нема (її ід — поза образом), —
        # запис не йде жінці: слів код не читає, а ід, за якими модель назвала речі, читає. Одного ід поза
        # образом досить: решта ід не каже, чи не про ту саму річ текст
        поза = [і for і in названі if і not in образ]
        if поза:
            сторож.append(dict(де="works[%d]" % н, чому="items_not_in_outfit", що=поза, текст=текст))
            continue
        # пункт без жодного ід — ні про що з її фото (реєстр, `_суперечить`: `no_instance`), а не про весь образ
        чому = _суперечить(про, речі, суд_)
        if чому:
            сторож.append(dict(де="works[%d]" % н, чому=чому, про=про, речі=речі, текст=текст))
            continue
        вдало.append(dict(про=про, речі=речі, текст=текст))
    зміни = {с["ід"]: с for с in суд_.get("зміни") or []}
    # РЕМОНТ ЗНАХІДКИ — ТЕЖ «ЩО ЗМІНИТИ»: знахідка суду з ремонтом, який вона зробить сама
    # («додай шар чи сильний аксесуар»), стоїть у «change» своїм ідом; речі для неї нема, тож показ малює
    # лише текст. Знахідка без ремонту зміною не стає.
    ремонти = {з.get("ід") for з in (суд_.get("суд") or {}).get("findings") or []
               if з.get("ід") and (з.get("ремонт_заяви") or з.get("ремонт"))}
    змінити = []
    for н, з in enumerate(об.get("change") if isinstance(об.get("change"), list) else []):
        if not isinstance(з, dict):
            continue
        ід = ід_з_дроту(str(з.get("id") or ""))
        if ід not in зміни and ід not in ремонти:
            сторож.append(dict(де="change[%d]" % н, чому="change_not_verified", що=ід, текст=_текст(з.get("text"))))
            continue
        # та сама межа для «що змінити»: її речі, про які текст, — з образу чи з її запасних; ід поза ними —
        # запис знято (без дійсної зміни «wear_with_change» піде в повтор — `change_missing` нижче)
        названі = _названі(з.get("items"))
        поза = [і for і in названі if і not in образ and і not in запасні]
        if поза:
            сторож.append(dict(де="change[%d]" % н, чому="items_not_in_outfit", що=поза, ід=ід,
                               текст=_текст(з.get("text"))))
            continue
        # ЗМІНА ↔ РІЧ — ІДАМИ: «items» перевіреної зміни мусять нести річ, яку вона міняє. Приклади:
        # «Обмін… ботильйонів на бежеві…» з items [p2] над спідницею крамниці, що міняє спідницю (6б Ж:01), «Заміни
        # бежеві чоботи на… босоніжки» з items верху й низу (6б Ж:10). Слів код не читає: про ту саму річ текст чи
        # ні, кажуть лише ід. Ціль перевіреної зміни код знає сам: на живих 1016-1 із 6 знятих так
        # записів 4 мали текст про ту саму річ, тож «items» ставить код — ціль зміни, — а запис лишається; про що
        # текст, судить живий прогін, сторож лише записує поставлене
        цілі_зміни = ([ч["ціль"] for ч in зміни[ід].get("складові") or [зміни[ід]]] if ід in зміни else [])
        if цілі_зміни and not set(цілі_зміни) <= set(названі):
            сторож.append(dict(де="change[%d]" % н, чому="items_not_target", що=названі, ід=ід,
                               ціль=зміни[ід]["ціль"], текст=_текст(з.get("text"))))
            названі = цілі_зміни
        if len(змінити) >= 2 or any(с["ід"] == ід for с in змінити):
            сторож.append(dict(де="change[%d]" % н, чому="over_two_or_repeat", що=ід))
            continue
        текст = _без_ід(з.get("text"))
        if _текст(з.get("text")) and not текст:
            сторож.append(dict(де="change[%d]" % н, чому="id_in_text", ід=ід, текст=_текст(з.get("text"))))
        if ід not in зміни and not текст:
            сторож.append(dict(де="change[%d]" % н, чому="fix_without_text", що=ід))
            continue
        змінити.append(dict(ід=ід, речі=названі, текст=текст, зміна=зміни.get(ід)))
    # «з зміною» без жодної дійсної зміни — твердження без опори: сторож знімає вердикт (як код поза
    # переліком), а показ іде в ОДИН повтор із названими ідами (`повтор_вердикту`)
    if вердикт == "wear_with_change" and not змінити:
        сторож.append(dict(де="verdict", чому="change_missing", що=вердикт))
        вердикт = None
    # блок «Чого я не знаю» — від коду лише позначки «немає входу» кодами (п.12): слова дає
    # мовний прохід картки; лише те, що стосується цього образу, не повний звіт власника
    не_знаю, бачено = [], set()
    назви = {р.get("ід"): _текст(р.get("назва")) for р in суд_.get("речі") or []}
    for б in позначки_без_входу(суд_):
        входи = _коди_без_входу(б)
        if входи == ["item_location"] and б.get("items") and set(б["items"]) <= set(межа_образу["уточнити"]):
            continue     # на картці вже є дія уточнення цих ділянок
        повід = _повідомлення_картки(б)
        ключ = (tuple(входи) + (б.get("why"),) if входи else
                _json.dumps(повід, sort_keys=True, ensure_ascii=False) if повід else _вільний_текст_без_входу(б))
        if ключ and ключ not in бачено:
            бачено.add(ключ)
            не_знаю.append(dict(входи=входи, чому=б.get("why"), речі=list(б.get("items") or []),
                                дані=_дані_заяви(б, назви)) if входи
                           else dict(повідомлення=повід, речі=list(б.get("items") or [])) if повід
                           else dict(текст=ключ))
    відповідь = _без_ід(об.get("answer"))
    if not відповідь:
        відповідь = next((п["текст"] for п in вдало + змінити if п["текст"]), "")
    картка = dict(відповідь=відповідь, вердикт=вердикт, вдало=вдало,
                  змінити=змінити, не_знаю=не_знаю, речі_шару=речі_для_шару(суд_, змінити),
                  межа_образу=межа_образу, нема_на_фото=dict(коди=_коди_відсутнього_на_фото(суд_, лише_речі=True)))
    return dict(картка=картка, сторож=сторож,
                причина=(None if картка["відповідь"] else "empty_answer_field"), нотатки=нотатки,
                # межа сторожа — кодами полів, не фразою (аудит/ПРОДУКТ.md п.12)
                сторож_межа=dict(звіряє=["about", "items", "change_id", "verdict", "answer"],
                                 не_читає=["text"]))


def прийняти_оцінку(відповідь, суд_):
    """Відповідь задачі `ОЦІНКА` → {картка, сторож, причина}; розбір і сторож — форми `OUTFIT_REVIEW_V1`
    (`схема_відповіді`).

    Картка — поля, які показ пише жінці (після мовної моделі): `відповідь`, `вдало`,
    `змінити`, `не_знаю`, і `вердикт` (код для звіту). Сторож звіряє КОДИ твердження з судом
    коду й знімає те, чому суд суперечить; кожне зняте — рядком у `сторож` зі своєю причиною
    (звіт власника без стелі). Слів відповіді код не читає: суперечність у самому тексті
    «answer» сторож не бачить, і це сказано у звіті полем `сторож_межа` (які поля звіряє, яких не читає)."""
    об, причина, нотатки = _СВ.СХЕМИ_ВІДПОВІДІ["OUTFIT_REVIEW_V1"].прочитати(відповідь)
    # сторож форми — `_сторож_оцінки_об` цього модуля: `схеми_розбору` прив'язує його до форми для мосту (3.3)
    return сторож_оцінки_об(об, суд_, причина=причина, нотатки=нотатки)


def _прийняти_речення_оцінки(межа, речення, де, сторож):
    """Повертає речення з перевіреними опорами."""
    if речення is None:
        return []
    частина = "unknown" if де == "unknown" else "text"
    суд = межа.судити({частина: речення})
    сторож.extend(dict(в, де=де) for в in суд["відкинуто"] if в["чому"] != "facts_not_told")
    слова = []
    for р in суд[частина]:
        непридатні = [н for н, стан in р["about"].items()
                      if стан == "not_applicable" or (частина == "text" and стан in ("held", "no_input"))]
        if непридатні:
            сторож.append(dict(де=де, чому="unchecked_in_main_text", про=непридатні, зняте=р["says"]))
        else:
            слова.append(р)
    return слова


def _текст_речень(речення):
    """З'єднує речення для одного поля картки."""
    return " ".join(р["says"] for р in речення)


def _причина_повтору_оцінки(сторож):
    """У повторі лишаються лише номери фактів, які може називати відповідь."""
    return _МТ.причина([dict(з, про=[н for н in (з.get("про") or [])
                                     if з.get("чому") in ("latin_in_text", "wrong_form") or _re.fullmatch(r"f[0-9]+", н)])
                       for з in сторож])


def _українською(мова_тексту):
    """Мову тексту дає показ (`мова_тексту` кроку оцінки): модель пише українською — латинку міряє межа, англійською —
    переклад (`мовний_шар`)."""
    return мова_тексту in ("Ukrainian", "uk")


def прийняти_текст_оцінки(відповідь, суд_, мова_тексту=None):
    """Читає нумеровані речення оцінки, тоді передає текст і перевірені посилання сторожеві картки."""
    об, причина, нотатки = _СВ.СХЕМИ_ВІДПОВІДІ["ТЕКСТ_ОЦІНКИ"].прочитати(відповідь)
    межа, _ = _факти_оцінки(суд_, латинка=_українською(мова_тексту))
    сторож = []
    невідоме = _прийняти_речення_оцінки(межа, (об or {}).get("unknown"), "unknown", сторож)
    рядки, пропуски, повтор_невідомого = межа.рядки_невідомого(невідоме, ("held",))
    if об is None:
        if not рядки:
            return сторож_оцінки_об(None, суд_, причина=причина, нотатки=нотатки)
        об = {}
    іди = {}
    for ід, номер in межа.реєстр.items():
        іди.setdefault(номер, ід)
    відповідь = _текст_речень(_прийняти_речення_оцінки(межа, об.get("answer"), "answer", сторож))
    картка = dict(answer=відповідь, verdict=об.get("verdict"))
    for поле in ("works", "change"):
        картка[поле] = []
        for пункт in об.get(поле) or []:
            текст = _текст_речень(_прийняти_речення_оцінки(межа, пункт.get("text"), поле, сторож))
            if not текст:
                continue
            картка[поле].append(dict(пункт, text=текст, id=іди.get(пункт.get("id"), ""),
                                      items=[іди.get(н, н) for н in пункт["items"]]))
    р = сторож_оцінки_об(картка, суд_, нотатки=нотатки)
    if рядки:
        р["картка"]["не_знаю"][:0] = рядки
        if not р["картка"]["відповідь"]:
            р["картка"]["відповідь"] = "Відкрий «Чого я не знаю», щоб побачити, що я не змогла перевірити."
            р["причина"] = причина
    р["сторож"].extend(сторож + пропуски)
    повтор = [повтор_невідомого] if повтор_невідомого else []
    if сторож:
        повтор.append("Check each rejected sentence's fact numbers and states against facts. "
                      "Put uncertainty under unknown. Reasons: " + _причина_повтору_оцінки(сторож))
    повтор.extend(х for х in (повтор_вердикту(суд_, р["сторож"], межа.реєстр),
                             повтор_вдалого(суд_, р["картка"], межа.реєстр)) if х)
    р["повтор"] = межа.тіло("\n".join(повтор)) if повтор else None
    return р


def прийняти_текст_допиту(відповідь, суд_, мова_тексту=None):
    """Приймає речення допиту за тими самими фактами, що й картку."""
    об, причина, _ = _СВ.СХЕМИ_ВІДПОВІДІ["ТЕКСТ_ДОПИТУ"].прочитати(відповідь)
    if об is None:
        return dict(відповідь=None, причина=причина)
    межа, _ = _факти_оцінки(суд_, латинка=_українською(мова_тексту))
    сторож = []
    текст = _прийняти_речення_оцінки(межа, об.get("answer"), "answer", сторож)
    невідоме = _прийняти_речення_оцінки(межа, об.get("unknown"), "unknown", сторож)
    return dict(відповідь=_текст_речень(текст + невідоме),
                причина=_причина_повтору_оцінки(сторож) or None, сторож=сторож)


def повтор_вердикту(суд_, сторож, реєстр):
    """Рядок для ОДНОГО повтору, коли `verdict` суперечить суду: «як є» проти гейта або «з зміною» без
    дійсної зміни (`change_missing`) — що саме в суді, кодами."""
    чому = {с.get("чому") for с in сторож or []}
    if "change_missing" in чому and "contradicts_gate" not in чому:
        зміни = [реєстр.get(с.get("ід")) for с in суд_.get("зміни") or []]
        ремонти = [реєстр.get(з.get("ід")) for з in (суд_.get("суд") or {}).get("findings") or []
                   if з.get("ід") and (з.get("ремонт_заяви") or з.get("ремонт"))]
        її = (суд_.get("образ") or []) + (суд_.get("запасні") or [])
        дані = dict(reason="change_missing", verified_changes=зміни, findings_with_fix=ремонти)
        if "items_not_in_outfit" in чому:
            дані["her_items"] = її
        return _json.dumps(_МТ.номерами(дані, реєстр), ensure_ascii=False) + "\n" + _ФФ.ПОВТОР_ЛИШЕ_JSON_EN
    if "contradicts_gate" not in чому:
        return None
    гейти = [реєстр.get(з.get("ід")) for з in (суд_.get("суд") or {}).get("findings") or []
             if з.get("регістр") == "гейт" or з.get("без_замків")]
    блок = [_ДМ.код_переліку(_ДМ.БЛОКЕР, б.get("код")) for б in (суд_.get("суд") or {}).get("blockers") or []]
    return (_json.dumps(dict(reason="contradicts_gate", blocking_findings=гейти, structure_blockers=блок),
                        ensure_ascii=False) + "\n" + _ФФ.ПОВТОР_ЛИШЕ_JSON_EN)
