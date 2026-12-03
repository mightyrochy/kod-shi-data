# -*- coding: utf-8 -*-
"""Інструменти розмови: одне джерело переліку й договір виклику (корінь Е2-усе-з-розмови, етап Е3).

Інструмент — функція продукту, яку мовна модель розмови кличе за тим, чого людина хоче. Запис переліку несе ім'я
(код), що робить, коли кликати, вхід (JSON Schema аргументів), вихід (поля результату) і як показати результат у
розмові. З цього переліку беруть усі: промпт ходу (`мовний_шар`: коди, правило, скелет), форма відповіді ходу
(`схема_відповіді.форма_мовного_шару`, частина `tool`), перевірка виклику (`прийняти_виклик`) і показ, який кличе ту саму
функцію, що й кнопка вікна (`показ/мовний_шар.js`, `інструментомП`).

Договір виклику: модель кладе в хід `tool: {name, args}`; код перевіряє його схемою звідси. Розбіжність повертається
моделі словами на один повтор тим самим каналом, що й решта ходу (`language_contract.розбіжності`); після повтору —
запасний хід коду без зупинки: виконується прийнята частина (ім'я з переліку й аргументи, що пройшли схему), решта —
у записі ходу. Рідного виклику інструментів рушія договір не потребує: співрозмовницею може бути будь-яка модель.

Посилання на дані продукту (`переліки` запису): аргумент — ід запису з переліку цього ходу, який код дає моделі в
промпті (`переліки_промпту`: збережені сценарії — `saved_cases`). Стала схема лишається одна (рядок); допустимі значення
— ід переліку, з яким модель бачила хід, і звіряє їх той самий договір (`звірити_переліки`): ід поза переліком —
розбіжність на один повтор, як і решта вад виклику.
"""
import copy
import re

import пошук_речі as _ПР
import slots as _СЛОТИ
import силует_крої as _СК

ІНСТРУМЕНТИ = {
    "save_scenario": {
        "робить": "зберегти сценарій цієї розмови в збережені сценарії: новим або оновити відкритий",
        "для_моделі": "saves this case",
        "коли": "",
        # Назви аргументом нема: назва сценарію — її ввід у полі форми, а слова з відповіді моделі на екрані — не її
        # доведені слова (корінь Е2-текст-жінці); без назви оновлення лишає назву відкритого сценарію.
        "вхід": {"type": "object", "additionalProperties": False, "properties": {
            "as_new": {"type": "boolean",
                       "description": "true — a new one; else updates the open one"}}},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи збережено"},
            "as_new": {"type": "boolean", "description": "збережено новим, а не оновлено відкритий"},
            "name": {"type": "string", "description": "назва збереженого сценарію — її ввід у формі; без назви — порожньо"}}},
        "показ": "картка під реплікою: збережено чи ні й під якою назвою — тим самим підписом, що в кнопки «Зберегти»",
        "функція": "зберегтиСценарій",
    },
    "list_scenarios": {
        "робить": "показати її збережені сценарії переліком у розмові: назва, про що, дата; відкрити — дотиком",
        "для_моделі": "lists her saved cases",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "properties": {}},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи прочитано збережені"},
            "scenarios": {"type": "array", "description": "збережені: ід, назва — її ввід, про що, час, чи відкритий"}}},
        "показ": "картка під реплікою: перелік збережених тими самими рядками, що в «Збережених», дотик відкриває",
        "функція": "оновитиСценарії",
    },
    "open_scenario": {
        "робить": "відкрити збережений сценарій: його паспорт і розмову замість поточних",
        "для_моделі": "opens a saved case (unsaved is lost)",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["id"], "properties": {
            "id": {"type": "string", "minLength": 1, "description": "from saved_cases"}}},
        "переліки": {"id": "saved_cases"},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи відкрито"},
            "name": {"type": "string", "description": "назва відкритого — її ввід; без назви — порожньо"}}},
        "показ": "картка в розмові відкритого сценарію: який відкрито — її назвою чи підписом без назви",
        "функція": "відкритиСценарій",
        "заміна_сценарію": True,
    },
    "delete_scenario": {
        "робить": "видалити збережений сценарій: перший виклик лише питає (картка каже, що зникне), видаляє повторний виклик "
                  "того самого ід у її наступному ході — як два дотики «видалити» у «Збережених»",
        "для_моделі": "asks first; deletes on repeat",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["id"], "properties": {
            "id": {"type": "string", "minLength": 1, "description": "from saved_cases"}}},
        "переліки": {"id": "saved_cases"},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи видалено; false з чекає_підтвердження — лише спитано"},
            "чекає_підтвердження": {"type": "boolean", "description": "перший крок: спитано, чекає повтору"},
            "name": {"type": "string", "description": "назва сценарію — її ввід; без назви — порожньо"}}},
        "показ": "картка під реплікою: питання «видалити «…» назавжди?» з назвою сценарію, а після повтору — який "
                 "сценарій видалено, її назвою чи підписом без назви",
        "функція": "видалитиСценарій",
    },
    "new_scenario": {
        "робить": "почати новий сценарій: порожній паспорт і нова розмова",
        "для_моделі": "starts an empty case (unsaved is lost)",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "properties": {}},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи почато"}}},
        "показ": "картка в розмові нового сценарію: почато новий",
        "функція": "новийСценарій",
        "заміна_сценарію": True,
    },
    "switch_profile": {
        "робить": "перемкнути активний профіль і відкрити його розмову",
        "для_моделі": "opens a profile and its conversation",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["id"], "properties": {
            "id": {"type": "string", "minLength": 1, "description": "from profiles"}}},
        "переліки": {"id": "profiles"},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи перемкнуто"},
            "name": {"type": "string", "description": "назва відкритого профілю — її ввід; без назви — порожньо"}}},
        "показ": "картка в розмові відкритого профілю: який відкрито; під час оцінки — картка збою",
        "функція": "перемкнути",
        "заміна_сценарію": True,
    },
    "confirm_case": {
        "робить": "підтвердити, що паспорт нагоди зрозуміто правильно: зняти питання «Усе правильно?»",
        "для_моделі": "marks her passport confirmed",
        "коли": "she says it is right",
        "вхід": {"type": "object", "additionalProperties": False, "properties": {}},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи підтверджено"}}},
        "показ": "картка під реплікою: розуміння підтверджено — тим самим підписом, що в кнопки «так»",
        "функція": "підтвердитиРозумінняП",
    },
    "set_weather_feel": {
        "робить": "обрати відчуття погоди плиткою «Коли й погода» без градусів; уже обране лишається",
        "для_моделі": "sets the weather feel, no degrees",
        "коли": "she names the weather by a word",
        # Коди відчуттів — ті самі, що `ВІДЧУТТЯ_П` у показі (`внутрішня_мова`: weather_feel).
        "вхід": {"type": "object", "additionalProperties": False, "required": ["feel"], "properties": {
            "feel": {"type": "string", "enum": ["deep_frost", "frost", "cold", "cool", "mild", "warm", "hot"],
                     "description": "weather feel"}}},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи обрано"},
            "feel": {"type": "string", "description": "обране відчуття; порожньо, коли вибір знято"}}},
        "показ": "картка під реплікою: яке відчуття погоди обрано — тим самим підписом, що на плитці",
        "функція": "обратиВідчуттяП",
    },
    # «ЗНАЙДИ МЕНІ ТАКУ» (наряд Функція-купити-річ, сценарій Б; слово власника 12.11 14:13, 14:18): її опис речі модель
    # кладе кодами, код добирає речі каталогу, що відповідають кожному коду, і судить кожну для неї (`пошук_речі`).
    # Переліки кодів — ті самі, що читає пошук (`пошук_речі.ЧИТАЧІ`); крій — ядра (`силует_крої.КРОЇ`).
    "find_item": {
        "робить": "знайти в каталозі речі за її описом і оцінити кожну для неї",
        "для_моделі": "finds shop items with every code she named, judged for her",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["item_type"], "properties": {
            "item_type": {"type": "string", "enum": _ПР.ЧИТАЧІ["item_type"][1], "description": "kind of item"},
            "colour": {"type": "string", "enum": _ПР.ЧИТАЧІ["colour"][1], "description": "colour she named"},
            "length": {"type": "string", "enum": _ПР.ДОВЖИНИ, "description": "length she named"},
            "cut": {"type": "string", "enum": list(_СК.КРОЇ), "description": "cut she named"},
            "pattern": {"type": "string", "enum": _ПР.ЧИТАЧІ["pattern"][1], "description": "pattern she named"},
            "texture": {"type": "string", "enum": _ПР.ЧИТАЧІ["texture"][1],
                        "description": "fabric surface she named (leather, satin, denim…)"},
            "shine": {"type": "string", "enum": _ПР.ЧИТАЧІ["shine"][1],
                      "description": "shine she named; sequins or rhinestones — sequins_rhinestones"}}},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи пошук відбувся"},
            "catalogue_search": {"type": "object", "description": "варіанти з вердиктами для неї й заяви пошуку"}}},
        "показ": "картка під реплікою: знайдені речі каталогу (назва, ціна, крамниця) у порядку, в якому код радить; "
                 "оцінку кожної каже репліка",
        "функція": "знайтиРічП",
    },
    # ПАЛІТРА (екран «Палітра»): ті самі входи, що чипи рядів «Гама» й «Основа» з «хай обере стилістка»; без аргументів —
    # лише показати (порахувати, коли ще нема). Ключі — з переліку ходу `palette_options`, як чипи рядів: гами завжди,
    # основи показаної гами — лише порахованої палітри; `stylist` — чип «хай обере стилістка» своєї частини. Частину
    # ключа звіряє показ (`обратиПалітруП`). Схеми тут нема: її з розмови пише поле паспорта `palette`
    # (`застосуватиПаспортДоЕкрана`), і другий шлях до того самого вибору дав би моделі два коди однієї дії.
    "set_palette": {
        "робить": "показати її палітру в розмові (порахувати, коли ще нема) і обрати гаму чи основу або лишити їх "
                  "стилістці — як дотик чипа на екрані «Палітра»",
        "для_моделі": "shows her palette; sets picks",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "properties": {
            "gamut": {"type": "string", "minLength": 1, "description": "from palette_options"},
            "base": {"type": "string", "minLength": 1, "description": "from palette_options"}}},
        "переліки": {"gamut": "palette_options", "base": "palette_options"},
        "частини": {"gamut": "gamut", "base": "base"},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи палітру пораховано й обрано все назване"},
            "збій": {"type": "string", "description": "чому палітри нема: кольорів профілю нема чи бракує, збій"},
            "не_обрано": {"type": "array", "description": "частини, чийого ключа вже нема в ряду"}}},
        "показ": "картка під реплікою: та сама стрічка обраного, що на екрані «Палітра», і гама; без кольорів профілю — "
                 "той самий напис, що на екрані",
        "функція": "обратиПалітруП",
    },
    # ЗБЕРЕЖЕНІ ОБРАЗИ («Усі образи»): без ід — перелік тими самими плитками; з ід — дотик плитки.
    "looks": {
        "робить": "показати її збережені образи плитками «Усіх образів» або відкрити один — як дотик плитки",
        "для_моделі": "lists her saved looks; with id opens one",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "properties": {
            "id": {"type": "string", "minLength": 1, "description": "from saved_looks"}}},
        "переліки": {"id": "saved_looks"},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи прочитано чи відкрито"},
            "знайдено": {"type": "boolean", "description": "false — плитки за ід уже нема"},
            "looks": {"type": "array", "description": "ід плиток у картці: усі, новіші першими, чи відкрита"}}},
        "показ": "картка під реплікою: плитки «Усіх образів» — мініатюра, номер, дата й випадок, останній вердикт",
        "функція": "відкритиОбразБібліотекиП",
    },
    # ЗМІНА ОБРАЗУ НА ЕКРАНІ (наряд Розмова-діє-на-образ): «заміни черевики на…», «хочу сукню замість штанів у цьому
    # образі» — та сама заміна однієї речі, що й кнопка «Замінити» на картці (`замінитиРічП`), з її словами для
    # стилістки й видом нової речі, коли вона просить інший. Решта речей і решта образів лишаються.
    "change_look": {
        "робить": "замінити одну річ образу на екрані, як кнопка «Замінити» на картці, її словами про цю річ; решта "
                  "речей і решта образів лишаються",
        "для_моделі": "replaces one item of a look on her screen, as she asks; the rest of that look and the other "
                      "looks stay",
        "коли": "she asks to change, swap or replace something in a look she sees (not her day: words about her "
                "day are case facts)",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["item", "wish"], "properties": {
            "item": {"type": "string", "minLength": 1,
                     "description": "from looks_on_screen: the item she wants changed (front look unless she names another)"},
            "wish": {"type": "string", "minLength": 1, "maxLength": 300,
                     "description": "her words about the new item, as she said them"},
            "slot": {"type": "string", "enum": list(_СЛОТИ.КЛЮЧІ),
                     "description": "kind of the new item only when she asks for another kind (a dress instead of trousers)"}}},
        "переліки": {"item": "looks_on_screen"},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи річ замінено"},
            "result": {"type": "string", "description": "замінено | нема (іншої речі не знайшлось) | збій"},
            "look": {"type": "integer", "description": "номер образу на екрані"},
            "old": {"type": "string", "description": "назва замінної речі"},
            "new": {"type": "string", "description": "назва нової речі"}}},
        "показ": "картка під реплікою: що на що замінено в якому образі; не знайшлось — та сама заява, що після "
                 "кнопки «Замінити»",
        "функція": "замінитиРічП",
    },
}

# Переліки цього ходу: ім'я в промпті → ключ входу ендпойнта `мова`, який дає показ (`ходомРозмовиП`), і поля запису.
ПЕРЕЛІКИ = {"saved_cases": {"вхід": "збережені", "поля": {"id": "ід", "name": "назва", "case": "випадок",
                                                         "date": "час", "open": "відкрито"},
                          "опис": 'her saved cases (name — her title); reason code if unreadable'},
            "profiles": {"вхід": "профілі", "поля": {"id": "ід", "name": "назва", "open": "відкрито"},
                         "опис": 'her profiles (name — her input)'},
            "saved_looks": {"вхід": "образи", "поля": {"id": "ід", "look": "номер", "case": "випадок", "date": "дата",
                                                       "verdict": "вердикт", "open": "відкрито"},
                            "опис": "reason code if unreadable"},
            "looks_on_screen": {"вхід": "на_екрані", "поля": {"id": "ід", "look": "образ", "kind": "слот",
                                                               "name": "назва", "front": "перед_нею"},
                                "коди": {"kind": "slot"},
                                "опис": "items of the looks on her screen now (front — the look in front of her)"},
            "palette_options": {"вхід": "палітра", "поля": {"id": "ід", "part": "частина", "name": "мітка",
                                                             "advised": "радимо", "chosen": "обрано"},
                                "опис": "gamuts; bases once shown"}}
ПЕРЕЛІК_МАКС = 30


def схема_виклику():
    """JSON Schema частини `tool` відповіді ходу: один виклик інструмента з переліку з його аргументами."""
    return {"type": "object", "additionalProperties": False, "required": ["name"],
            "description": "one call of a tool listed under Tools in codes, only when her new message asks the app to do it",
            "oneOf": [{"properties": {"name": {"const": ім}, "args": copy.deepcopy(о["вхід"])}}
                      for ім, о in ІНСТРУМЕНТИ.items()],
            "properties": {"name": {"enum": list(ІНСТРУМЕНТИ)}, "args": {"type": "object"}}}


def скелет():
    """Частина `tool` у скелеті відповіді ходу — форма, а не значення."""
    return {"name": "a tool from codes", "args": {"<argument>": "its value"}}


def коди_для_промпту():
    """Рядки переліку для сталого словника кодів ходу: ім'я, що робить, коли кликати, аргументи з їхніх описів.
    Тип і коди аргументу — у схемі виклику (`схема_виклику`), тож аргумент із переліком кодів — лише назвою."""
    р = ["Tools (results below your reply):"]
    for ім, о in ІНСТРУМЕНТИ.items():
        # аргументи з тим самим описом поспіль — одним рядком: «gamut, base, scheme — from palette»
        групи = []
        for к, с in о["вхід"]["properties"].items():
            опис = None if "enum" in с else с["description"]
            if групи and опис is not None and групи[-1][1] == опис:
                групи[-1][0].append(к)
            else:
                групи.append(([к], опис))
        аргументи = "; ".join(", ".join(к) + ("" if опис is None else " — " + опис) for к, опис in групи)
        # «коли» лише там, де воно більше, ніж «вона просить це зробити»: це каже опис частини `tool` у формі ходу
        р.append("- %s: %s%s.%s" % (ім, о["для_моделі"], "; when " + о["коли"] if о["коли"] else "",
                                    " args: " + аргументи if аргументи else ""))
    return tuple(р)


_ТИПИ = {"object": dict, "string": str, "boolean": bool, "array": list}


def _вади_значення(значення, схема, шлях):
    """Розбіжності значення зі схемою підмножини JSON Schema, якою записано входи переліку."""
    тип = схема.get("type")
    if тип and not (isinstance(значення, _ТИПИ[тип]) and not (тип != "boolean" and isinstance(значення, bool))):
        return ["%s: must be %s" % (шлях, тип)]
    if "enum" in схема and значення not in схема["enum"]:
        return ["%s: must be one of %s" % (шлях, ", ".join(map(str, схема["enum"])))]
    if тип == "string":
        if len(значення.strip()) < схема.get("minLength", 0):
            return ["%s: must not be empty" % шлях]
        if len(значення) > схема.get("maxLength", len(значення)):
            return ["%s: longer than %d characters" % (шлях, схема["maxLength"])]
    return []


def прийняти_виклик(виклик):
    """Виклик моделі → (прийнятий виклик чи None, розбіжності рядками `tool…: що не так`).

    Прийнятий — ім'я з переліку й лише ті аргументи, що пройшли схему; без обов'язкового аргументу виклику нема.
    Розбіжності — вхід одного повтору моделі й запис ходу."""
    if виклик in (None, "", {}, []) or (isinstance(виклик, str) and виклик.strip().lower() in ("none", "null")):
        return None, []
    if not isinstance(виклик, dict):
        return None, ["tool: must be an object {\"name\", \"args\"}"]
    ім = виклик.get("name")
    if ім not in ІНСТРУМЕНТИ:
        return None, ["tool.name: %s is not a tool; tools: %s" % (ім, ", ".join(ІНСТРУМЕНТИ))]
    вхід = ІНСТРУМЕНТИ[ім]["вхід"]
    аргументи = виклик.get("args") if виклик.get("args") is not None else {}
    вади = ["tool.%s: not a key of the call" % к for к in виклик if к not in ("name", "args")]
    if not isinstance(аргументи, dict):
        return None, вади + ["tool.args: must be an object"]
    прийняті = {}
    for к, з in аргументи.items():
        схема = вхід["properties"].get(к)
        if схема is None:
            вади.append("tool.args.%s: not an argument of %s" % (к, ім))
            continue
        if з is None:
            continue
        в = _вади_значення(з, схема, "tool.args." + к)
        if в:
            вади += в
        else:
            прийняті[к] = з.strip() if isinstance(з, str) else з
    бракує = [к for к in вхід.get("required", ()) if к not in прийняті]
    вади += ["tool.args.%s: required value is missing" % к for к in бракує]
    return (None if бракує else {"name": ім, "args": прийняті}), вади


def _перелік(d, ім):
    """Записи переліку `ім` зі входу ендпойнта: лише словники з непорожнім ід, не більше `ПЕРЕЛІК_МАКС`."""
    о = ПЕРЕЛІКИ[ім]
    сирі = (d or {}).get(о["вхід"]) if isinstance(d, dict) else None
    return [з for з in (сирі if isinstance(сирі, list) else ())
            if isinstance(з, dict) and isinstance(з.get(о["поля"]["id"]), str) and з[о["поля"]["id"]]][:ПЕРЕЛІК_МАКС]


def _код(о, поле, значення):
    """Значення поля переліку для промпту: ключ ядра, який показ дає українським словом (слот речі), — кодом дроту
    (`внутрішня_мова.код`), як і решта входу моделі; поле без коду — як є."""
    таблиця = (о.get("коди") or {}).get(поле)
    if not таблиця:
        return значення
    import внутрішня_мова as _ВМ
    return _ВМ.код_або_невідомо(таблиця, значення)


def переліки_промпту(d):
    """Переліки цього ходу для промпту: {ім'я: [{id, name, …}]} — лише непорожні; назва — її ввід як є.

    Перелік, що не прочитався, вхід несе кодом причини (рядок, напр. `saved_cases_unreadable`): він іде в промпт як є,
    щоб модель не сказала «збережених нема»."""
    вих = {}
    for ім, о in ПЕРЕЛІКИ.items():
        сирі = (d or {}).get(о["вхід"]) if isinstance(d, dict) else None
        if isinstance(сирі, str) and re.fullmatch(r"[a-z][a-z0-9_]{2,60}", сирі):
            вих[ім] = сирі
            continue
        записи = [{к: _код(о, к, з[п]) for к, п in о["поля"].items() if з.get(п) not in (None, "")}
                  for з in _перелік(d, ім)]
        if записи:
            вих[ім] = записи
    return вих


def звірити_переліки(результат, d):
    """Розбір ходу → той самий, де виклик з ід поза переліком цього ходу знято, а вада — у `незнайомі` (повтор).

    Прийнятий виклик (`частини.tool`) уже пройшов сталу схему; тут — лише посилання на дані продукту."""
    виклик = ((результат or {}).get("частини") or {}).get("tool")
    if not isinstance(виклик, dict) or not ІНСТРУМЕНТИ.get(виклик.get("name"), {}).get("переліки"):
        return результат
    вади = []
    for арг, ім in ІНСТРУМЕНТИ[виклик["name"]]["переліки"].items():
        ід = (виклик.get("args") or {}).get(арг)
        # спільний перелік кількох аргументів (`palette_options`) ділить записи частиною: ід гами — не ід основи
        частина = ІНСТРУМЕНТИ[виклик["name"]].get("частини", {}).get(арг)
        є = [з[ПЕРЕЛІКИ[ім]["поля"]["id"]] for з in _перелік(d, ім)
             if частина is None or з.get(ПЕРЕЛІКИ[ім]["поля"]["part"]) == частина]
        if ід is not None and ід not in є:
            вади.append("tool.args.%s: %s is not an id of %s; ids: %s" % (арг, ід, ім, ", ".join(є) or "none"))
    if not вади:
        return результат
    р = dict(результат, частини={к: в for к, в in результат["частини"].items() if к != "tool"})
    р["незнайомі"] = list(результат.get("незнайомі") or []) + вади
    return р


def для_ядра(d):
    """Інструменти ходу для розмови ядра даними (наряд Розмова-одне-розуміння): ядро не імпортує цього модуля
    (`ядро/тести/тест_будова.py`), тож міст кладе у вхід розмови перелік для промпту, схему виклику, переліки цього
    ходу, скелет `tool` для промпту й допустимі ід кожного аргументу-посилання — ядро звіряє виклик ними тим самим договором на один повтор."""
    ід = {}
    for ім, о in ІНСТРУМЕНТИ.items():
        for арг, перелік in (о.get("переліки") or {}).items():
            частина = (о.get("частини") or {}).get(арг)
            поля = ПЕРЕЛІКИ[перелік]["поля"]
            ід.setdefault(ім, {})[арг] = [з[поля["id"]] for з in _перелік(d, перелік)
                                          if частина is None or з.get(поля.get("part")) == частина]
    return {"перелік": list(коди_для_промпту()[1:]), "скелет": скелет(), "схема": схема_виклику(),
            "переліки": переліки_промпту(d), "ід": ід}

