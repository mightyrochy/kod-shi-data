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

from ядро.договір_розмови import НАЗВА_КОЛЬОРУ as _НАЗВА_КОЛЬОРУ, НОМЕРИ_СЛІВ as _НОМЕРИ_СЛІВ, РІЧ_З_ЇЇ_СЛІВ as _РІЧ_З_ЇЇ_СЛІВ, СЛОВА as _СЛОВА
from ядро.місце_речі import ЙОГО_СЛОТИ as _ЙОГО_СЛОТИ, місця_зміни as _місця_зміни
from ядро.пошук_покупки import НЕ_ЇЙ, ПАРАМЕТРИ as ПАРАМЕТРИ_ПОШУКУ, ЩЕ as _ЩЕ
from ядро.слова_правил.розмова import ТЕМИ as _ТЕМИ_ПИТАННЯ
from ядро.стать import ЖІНКА as _ЖІНКА
from ядро.поняття import ЧАСТИНИ_ПАЛІТРИ

# Якою має бути нова річ образу: місце — коли просить іншого виду, решта — тими самими ключами, що й у пошуку.
# лише місця, на які складання має речі (`місце_речі.місця_зміни`); чоловікові його місця дає `схема_виклику`
_НОВЕ_МІСЦЕ = {"type": "string", "enum": _місця_зміни(_ЖІНКА),
               "description": "kind of the new item, only when she asks to swap to a different kind or to add one"}
# Ще одна шукана річ того самого прохання («сукню і сумочку до неї»): ті самі ключі, описані раз — у самому пошуку.
_ЩЕ_ШУКАНЕ = {к: {п: з for п, з in опис.items() if п != "description"} for к, опис in ПАРАМЕТРИ_ПОШУКУ.items()
              if к not in ("made_by", "edge")}
_ЯКА_НОВА = {**ПАРАМЕТРИ_ПОШУКУ["record"],
             "description": "what she asks the new item to be: only the qualities she names that have a key, read against the old "
                            "item when she compares (warmer than moderately is well and strongly); colour in general is all families but the neutral ones"}


def _запит_видалення(що, перелік, дія):
    поля = {"id": {"type": "string", "minLength": 1, "description": "from " + перелік}}
    if перелік == "saved_looks":
        поля["more_ids"] = {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1},
                            "description": "other saved_looks ids only if she explicitly requests several"}
    return {
        "робить": "показати питання про видалення та його наслідки, чекати окремого дотику людини",
        "для_моделі": "only asks to delete " + що + ". Only her tap deletes, even if called twice. "
                      "Ask which one if ambiguous. Never guess or claim it is deleted",
        "коли": "she explicitly asks to delete " + що,
        "вхід": {"type": "object", "additionalProperties": False, "required": ["id"], "properties": поля},
        "переліки": {ключ: перелік for ключ in поля},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean"}, "чекає_підтвердження": {"type": "boolean"},
            "скасовано": {"type": "boolean"}, "збій": {"type": "string"}}},
        "показ": "питання з назвою, наслідками й кнопками підтвердження та скасування",
        "функція": дія,
    }


_ЧАСТИНИ_ПАЛІТРИ = ("scheme", "gamut", *ЧАСТИНИ_ПАЛІТРИ)
# Колір стоїть у `palette_options` раз (частина `hue`) і годиться для всіх ролей.
_ЗАПИСИ_ЧАСТИНИ = {к: (к, "hue") for к in ЧАСТИНИ_ПАЛІТРИ}
_РОЛІ_БАРВ = {"base": "Main hue", "accent": "Bright detail", "light": "Additional lighter hue",
              "dark": "Additional darker hue"}


ІНСТРУМЕНТИ = {
    "open_screen": {
        "робить": "відкрити доступний екран тим самим переходом, що й у меню",
        "для_моделі": "opens a page from screens (current marks the visible page)",
        "коли": "she asks to navigate, not for advice or a search. Resolve references from conversation and result",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["id"], "properties": {
            "id": {"type": "string", "minLength": 1, "description": "from screens"}}},
        "переліки": {"id": "screens"},
        "вихід": {"type": "object", "required": ["done"], "properties": {
            "done": {"type": "boolean"}, "name": {"type": "string"}}},
        "показ": "відкритий екран і його назва в розмові або повідомлення про збій",
        "функція": "openScreen",
    },
    "rack_action": {
        "робить": "дія з переліку поточного екрана",
        "для_моделі": "uses a listed control on the current page for her occasion, review, wardrobe, shopping or outfit",
        "коли": "she asks to perform this exact action on the current screen. Names and prices are data. "
                "A form or confirmation still requires her input. Never claim success in advance",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["id"], "properties": {
            "id": {"type": "string", "minLength": 1, "description": "from rack_actions"}}},
        "переліки": {"id": "rack_actions"},
        "вихід": {"type": "object", "required": ["done"], "properties": {
            "done": {"type": "boolean"}, "name": {"type": "string"}, "чекає_підтвердження": {"type": "boolean"}}},
        "показ": "результат дії, форма, прохання підтвердити або повідомлення про збій",
        "функція": "runAction",
    },
    "save_scenario": {
        "робить": "зберегти сценарій цієї розмови в збережені сценарії: новим або оновити відкритий",
        "для_моделі": "saves this case, not a look (the app keeps each look itself); another occasion named in the same message then begins at once, without a tap",
        "коли": "",
        # Назви аргументом нема: назва сценарію — її ввід у полі форми, а слова з відповіді моделі на екрані — не її
        # доведені слова (корінь Е2-текст-жінці); без назви оновлення лишає назву відкритого сценарію.
        "вхід": {"type": "object", "additionalProperties": False, "properties": {
            "as_new": {"type": "boolean",
                       "description": "true — a new one; else updates the open one"},
            "before": {"type": "boolean",
                       "description": "true — the same message goes on to another occasion: the case is saved as it stood "
                                      "before this message, and the new occasion is recorded apart from it"}}},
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
        "для_моделі": "opens a saved case (an unsaved day is saved apart first)",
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
    "delete_profile": _запит_видалення("a whole profile permanently", "profiles", "видалитиПрофільП"),
    "delete_look": _запит_видалення("one or more whole saved looks (for ‘this look’ use the open one)", "saved_looks",
                                    "підтвердитиВидаленняОбразівП"),
    "delete_scenario": {
        # Незворотну дію з розмови підтверджує її дотик, а не модель (рішення менеджера 05.12; 15773, 15841): виклик —
        # перший дотик «видалити», другий — її дотик кнопки картки; її слів код не читає (`аудит/ПРОДУКТ.md`, п.12).
        "робить": "спитати, чи видалити збережений сценарій: картка в розмові каже, що зникне, і має кнопку «Так, "
                  "видалити»; видаляє лише її дотик кнопки — той самий другий дотик «видалити», що в «Збережених»; "
                  "виклик, і повторний теж, нічого не видаляє",
        "для_моделі": "only asks: shows a card with a delete button; only her tap on it deletes, a repeated call asks again",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["id"], "properties": {
            "id": {"type": "string", "minLength": 1, "description": "from saved_cases"}}},
        "переліки": {"id": "saved_cases"},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи видалено; виклик дає false з чекає_підтвердження"},
            "чекає_підтвердження": {"type": "boolean",
                                    "description": "спитано: картка з кнопкою «Так, видалити» чекає її дотику"},
            "name": {"type": "string", "description": "назва сценарію — її ввід; без назви — порожньо"},
            "підтвердження": {"type": "object", "additionalProperties": False, "properties": {
                "ід": {"type": "string"}, "профіль": {"type": ["string", "null"]},
                "власник": {"type": ["string", "null"]},
                "редакція": {"type": ["string", "null"]}, "назва": {"type": "string"},
                "час": {"type": ["string", "null"]}}},
            "знайдено": {"type": "boolean"}, "збій": {"type": "string"},
            "час": {"type": ["string", "null"]}, "ід": {"type": "string"}}},
        "показ": "картка під реплікою: питання «видалити «…» назавжди?» з назвою сценарію й кнопкою «Так, видалити»; "
                 "після її дотику — який сценарій видалено, її назвою чи підписом без назви",
        "функція": "видалитиСценарій",
    },
    "new_scenario": {
        "робить": "запитати підтвердження початку нової розмови",
        "для_моделі": "asks to start over. Only her tap clears the conversation and unsaved case, even if called twice",
        "коли": "she explicitly asks to start a new conversation or start over",
        "вхід": {"type": "object", "additionalProperties": False, "properties": {}},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean"}, "чекає_підтвердження": {"type": "boolean"}}},
        "показ": "питання про нову розмову з кнопкою підтвердження",
        "функція": "запитНовоїРозмовиП",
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
    # СУД РЕЧІ, ПОШУК, ДОВІДКА (рішення менеджера 17.12, «одне вікно»; наряд #5663): їх виконує ядро посеред ходу
    # (`ядро/інструменти_розмови.py`) і віддає результат тій самій моделі розмови — вона відповідає їй сама. Показ
    # дістає лише картку результату (`частини.результат`), власного виконавця в `інструментомП` у них нема.
    "judge_item": {
        "робить": "оцінити для неї річ — з її фото, з її слів чи з образу на екрані — тим самим судом однієї речі, що й добір",
        "для_моделі": "reads the item from her photos, from her words or from her screen and judges it for her body, "
                      "colouring and, when asked, her day",
        "коли": "she asks about a particular item: how it suits her, its colour or cut, whether or which to buy, "
                "or asks a general question on one of topics, with no item",
        # Річ береться з самого виклику: фото, її слова про річ — записані моделлю, або ід речей образів на екрані. День
        # тут не джерело: річ, про яку вона лише питає, днем не записується.
        "вхід": {"type": "object", "additionalProperties": False, "properties": {
            "photos": {"type": "array", "items": {"type": "string", "minLength": 1},
                       "description": "ids of her photos of the item, from photos of her messages"},
            "item": {**_РІЧ_З_ЇЇ_СЛІВ,
                     "description": "the item she names in words and has no photo of, written like a named item: "
                                    "record is what she said it is, hers as she said, words are the "
                                    "numbers of her words about it"},
            "screen_items": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1},
                             "description": "ids from looks_on_screen: the items of the looks she sees now that "
                                            "she asks about"},
            "look_items": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1},
                           "description": "ids from last_looks: the items of the looks made for her that she asks about; "
                                          "whether an item stands rain, frost or a long walk is a question about it"},
            "found_items": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1},
                            "description": "ids from found_items: the items of the cards she sees now or attached to her "
                                           "message that she asks about, e.g. which of them to buy first; send "
                                           "several to judge them together"},
            "her_things": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1},
                           "description": "ids from her_things: her own things she asks about; no photo is needed"},
            "for_day": {"type": "boolean", "description": "true only when she asks about it for her day"},
            # Загальне питання, на яке потрібні факти: її шафа чи її барви (#6864)
            "topics": {"type": "array", "minItems": 1, "items": {"type": "string", "enum": list(_ТЕМИ_ПИТАННЯ)},
                       "description": "facts for a question that is not about one item: "
                                      + "; ".join(f"{код} ({про})" for код, про in _ТЕМИ_ПИТАННЯ.items())}}},
        "переліки": {"screen_items": "looks_on_screen", "look_items": "last_looks", "found_items": "found_items", "her_things": "her_things"},
        "вихід": {"type": "object", "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи річ прочитано й оцінено"}}},
        "показ": "без картки: відповідь моделі з результату суду",
        "ядро": True,
    },
    "find_item": {
        "робить": "знайти в каталозі речі, найближчі до її опису, в межах її ціни й показати найкращі для неї",
        "для_моделі": "finds and assesses the shop items closest to her request",
        "коли": "she asks to find an item in the catalogue, or what to buy, take or wear with a thing she has or sees",
        "вхід": {"type": "object", "additionalProperties": False,
                 "properties": {**ПАРАМЕТРИ_ПОШУКУ,
                                НЕ_ЇЙ: {"type": "boolean", "const": True, "description": "it is for another person of her own sex; the catalogue has nothing for the other, so no tool"},
                                _ЩЕ: {"type": "array", "minItems": 1, "maxItems": 3, "items": {
                                    "type": "object", "additionalProperties": False, "required": ["record"], "properties": _ЩЕ_ШУКАНЕ},
                                    "description": "the other things she asks to find in the same message, one entry for each, "
                                                   "described as above; every one of them goes with goes_with too"},
                                "goes_with": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1},
                                              "description": "ids of what she has or sees and wants something to go with; the "
                                                             "app compares every item with it; record is only what she asks "
                                                             "for, left out when she names no kind"},
                                "goes_with_photos": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1},
                                                     "description": "the same, ids of her photos of it"},
                                "goes_with_item": {**_РІЧ_З_ЇЇ_СЛІВ, "properties": {
                                    к: _РІЧ_З_ЇЇ_СЛІВ["properties"][к] for к in ("record", "words")},
                                                   "description": "the same, a thing in no list, only in her words"},
                                "like": {"type": "string", "minLength": 1,
                                         "description": "id of the item she sees or has, when she wants one like it or the same but "
                                                        "different in something (cheaper, longer, in red): the app takes its look from "
                                                        "its record; record then says only what it is and what must differ"}}},
        "переліки": {"goes_with": ("looks_on_screen", "last_looks", "found_items", "her_things"), "like": ("looks_on_screen", "last_looks", "found_items", "her_things")},
        "вихід": {"type": "object", "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи пошук відбувся"},
            "варіанти": {"type": "array", "description": "найкращі для неї зі знайденого, картками: ід, номер, назва, урл, ціна, "
                                                          "фото"},
            "решта": {"type": "array", "description": "ід інших знайдених, тим самим порядком: екран знайденого"},
            "без_розміру": {"type": "object", "description": "{ід з решти: про її розмір — зараз нема, під замовлення чи що звірити} — напис на плитці"}}},
        "показ": "картка під реплікою: фото, назви й ціни речей, які оцінила модель, і дотик до решти; оцінку каже відповідь моделі",
        "ядро": True,
    },
    "app_help": {
        "робить": "дати моделі довідку застосунку й стан її екрана, щоб вона відповіла, як ним користуватися",
        "для_моделі": "gives the app guide and the state of her screen",
        "коли": "she asks how the app works or what she can do in it",
        "вхід": {"type": "object", "additionalProperties": False, "properties": {}},
        "вихід": {"type": "object", "required": ["done"], "properties": {"done": {"type": "boolean"}}},
        "показ": "без картки: відповідь моделі з довідки",
        "ядро": True,
    },
    # ПАЛІТРА (екран «Палітра»): ті самі входи, що чипи рядів «Гама» й «Основа» з «хай обере стилістка»; без аргументів —
    # лише показати (порахувати, коли ще нема). Ключі — з переліку ходу `palette_options`, як чипи рядів: гами завжди,
    # основи показаної гами — лише порахованої палітри; `stylist` — чип «хай обере стилістка» своєї частини. Частину
    # ключа звіряє показ (`обратиПалітруП`). Схема з дії стає тим самим фактом дня, що й `facts.palette`.
    "set_palette": {
        "робить": "показати її палітру в розмові (порахувати, коли ще нема) і обрати схему, гаму й барви або лишити їх "
                  "стилістці — як дотик чипа на екрані «Палітра»",
        "для_моделі": "shows her palette or sets parts (calmer: tonal, stylist clears). Item search: find_item",
        "коли": "",
        "вхід": {"type": "object", "additionalProperties": False, "properties": {
            к: {"type": "string", "minLength": 1, **({"description": _РОЛІ_БАРВ[к]} if к in _РОЛІ_БАРВ else {})}
            for к in _ЧАСТИНИ_ПАЛІТРИ}},
        "переліки": dict.fromkeys(_ЧАСТИНИ_ПАЛІТРИ, "palette_options"),
        "частини": {к: _ЗАПИСИ_ЧАСТИНИ.get(к, (к,)) for к in _ЧАСТИНИ_ПАЛІТРИ},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи палітру пораховано й обрано все назване"},
            "палітра": {"type": "object", "description": "знімок кольорів та схеми на час репліки"},
            "збій": {"type": "string", "description": "чому палітри нема: кольорів профілю нема чи бракує, збій"},
            "не_обрано": {"type": "array", "items": {"enum": list(_ЧАСТИНИ_ПАЛІТРИ)},
                          "description": "частини, яких не вдалося поставити"},
            "пропущені": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                "required": ["причина"], "oneOf": [{"required": ["назва"]}, {"required": ["частина"]}],
                "properties": {"назва": {"type": "string", "minLength": 1}, "частина": {"enum": ["scheme", "gamut"]},
                               "причина": {"enum": ["поєднання", "відмова", "немає"]}}}},
            "відмовлено": {"type": "array", "items": {"type": "string", "minLength": 1},
                           "description": "ключі барв, від яких людина відмовилася на цей день"},
            "змінено": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                "required": ["частина", "було", "назва"], "properties": {
                    "частина": {"enum": list(_ЧАСТИНИ_ПАЛІТРИ)}, "було": {"type": "string"},
                    "назва": {"type": ["string", "null"]}}}},
            "застосовано": {"type": "object", "additionalProperties": False, "properties": {
                к: {"type": "string", "minLength": 1} for к in _ЧАСТИНИ_ПАЛІТРИ},
                "description": "застосовані ключі названих частин; stylist передає вибір стилістці"}}},
        "показ": "картка під реплікою з кольорами й кнопкою «Змінити», за браку даних — той самий напис, що на екрані",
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
    # Кнопка й розмова ведуть через ту саму дію над образом перед нею. Одне прохання — один виклик, скільки б речей воно
    # не зачіпало: решта змін — в `also`. Нову річ описують ті самі ключі, що й шукану (`ПАРАМЕТРИ_ПОШУКУ`).
    "change_look": {
        "робить": "замінити чи прибрати речі образу на екрані або поставити в нього її річ; решта речей і решта образів лишаються",
        "для_моделі": "replaces or removes items of a look on her screen, or puts her own thing into it; the rest of that look and other looks stay",
        "коли": "she asks to change, swap, replace or remove something in a look she sees, or wants that look itself warmer, "
                "cheaper, less formal and the like. Use remove only when she wants an item off "
                "without a substitute (e.g. «прибери шарф»); cheaper or warmer is replace. Changes about her day are case facts.",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["item", "wish"], "properties": {
            "item": {"type": "string", "minLength": 1,
                     "description": "from looks_on_screen: the item she wants changed (front look unless she names another); "
                                    "with add — any item of the look"},
            "new_item": {"type": "string", "minLength": 1,
                         "description": "when she points at the very item to put in: its id from found_items, or the id of her "
                                        "photo of it from photos of her messages. Nothing else about the item is needed"},
            "wish": {"type": "string", "minLength": 1, "maxLength": 300,
                     "description": "her exact words asking for the change"},
            "action": {"type": "string", "enum": ["replace", "add", "remove", "undo"],
                       "description": "remove means take the item out with no new item; undo — put the look back as it was before "
                                      "its last change, when she wants that and its items have undo true; add — the new item joins the look and nothing is taken out, "
                                      "when she asks to add or names nothing it should stand instead of (slot says its kind); omit or use replace for a swap"},
            "slot": _НОВЕ_МІСЦЕ,
            "record": _ЯКА_НОВА,
            "without": ПАРАМЕТРИ_ПОШУКУ["without"],
            "max_price": ПАРАМЕТРИ_ПОШУКУ["max_price"],
            "also": {"type": "array", "minItems": 1, "maxItems": 5, "items": {
                "type": "object", "additionalProperties": False, "required": ["item"], "properties": {
                    "item": {"type": "string", "minLength": 1},
                    "action": {"type": "string", "enum": ["replace", "add", "remove"]},
                    "slot": _НОВЕ_МІСЦЕ, "record": _ЯКА_НОВА, "without": ПАРАМЕТРИ_ПОШУКУ["without"],
                    "max_price": ПАРАМЕТРИ_ПОШУКУ["max_price"]}},
                     "description": "the other items of the same look to change with the same request, each as above"},
            "her_thing": {"type": "string", "minLength": 1,
                          "description": "from her_things: her own thing she wants in the look"}}},
        "переліки": {"item": "looks_on_screen", "her_thing": "her_things"},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи змінено образ"},
            "result": {"type": "string", "description": "замінено | прибрано | повернуто | нема | неповний | не_на_погоду | не_стає | збій"},
            "look": {"type": "integer", "description": "номер образу на екрані"},
            "old": {"type": "string", "description": "назва речі, яку вона попросила змінити"},
            "new": {"type": "string", "description": "назва нової речі"}}},
        "показ": "картка під реплікою з результатом зміни чи причиною відмови",
        "функція": "замінитиРічП",
    },
    # Те саме, що форми «Посадка й стан» і «Змінити річ» у гардеробі: про посадку й сліди носіння знає лише вона, а де фото
    # підвело, її слово заступає запис (`річ_гардероба._виправлена`).
    "mark_her_thing": {
        "робить": "записати в її річ сказане про неї: сидить чи ні, які сліди носіння, який насправді колір, матеріал чи вид; "
                  "речі в неї вже нема — спитати, чи прибрати її з гардероба (прибирає лише дотик)",
        "для_моделі": "writes into her thing what she says of it: whether it fits her, what wear it shows, and what the app has "
                      "wrong about it; gone only shows a button that takes the thing out",
        "коли": "she says that a thing of her_things does not fit her (too tight, too big, rubs, uncomfortable) or fits again, "
                "how worn it is, that it is not what the app takes it for («it is not black but navy», «that is wool»), or "
                "that she no longer has it. "
                "Her request is not needed: saying it is enough",
        "вхід": {"type": "object", "additionalProperties": False, "required": ["id"], "properties": {
            "id": {"type": "string", "minLength": 1, "description": "from her_things"},
            "fit": {"type": "string", "enum": ["no", "yes"]},
            "wear": {"type": "array", "items": {"type": "string", "enum": ["pilling", "stretched", "worn_heels", "scuffed"]},
                     "description": "every sign of wear the thing has now, with those already in her_things; [] when none is left"},
            "colour": {"type": "string", "minLength": 1, "maxLength": 45,
                       "description": "the true colour of the thing itself, in her word: Ukrainian, masculine («темно-синій»)"},
            "record": {**ПАРАМЕТРИ_ПОШУКУ["record"],
                       "description": "what else she says the thing really is, only the keys she corrects; colour is not here"},
            "name": {"type": "string", "minLength": 1, "maxLength": 110,
                     "description": "the name in her_things put right, only when it says what she corrects («Чорні штани» → "
                                    "«Темно-сині штани»)"},
            "gone": {"type": "boolean", "const": True,
                     "description": "she no longer has it: sold, gave away, threw out, lost. Not for a plan to, nor for a loan"},
            "more_ids": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 1},
                         "description": "with gone: the other things she no longer has"}}},
        "переліки": {"id": "her_things", "more_ids": "her_things"},
        "вихід": {"type": "object", "additionalProperties": False, "required": ["done"], "properties": {
            "done": {"type": "boolean", "description": "чи записано"},
            "name": {"type": "string", "description": "назва речі — її ввід"},
            "fit": {"type": "string", "description": "що записано про посадку: no | yes; не казала — поля нема"},
            "wear": {"type": "array", "description": "які сліди носіння тепер записано; не казала — поля нема"},
            "colour": {"type": "string", "description": "колір, який тепер записано; не казала — поля нема"},
            "corrected": {"type": "boolean", "description": "чи виправлено в записі ще щось, крім кольору"},
            "чекає_підтвердження": {"type": "boolean", "description": "речі вже нема: картка з кнопкою «Так, прибрати» чекає дотику"},
            "прибрати": {"type": "array", "description": "які речі прибере дотик: ід у гардеробі й назва"},
            "знайдено": {"type": "boolean", "description": "false — такої речі в гардеробі вже нема"}}},
        "показ": "картка під реплікою: що записано про річ і чи йде вона в образи; речі вже нема — її назва, фото й кнопка",
        "функція": "Rack.markThing",
    },
}

# Переліки цього ходу: ім'я в промпті → ключ входу ендпойнта `мова`, який дає показ (`ходомРозмовиП`), і поля запису.
ПЕРЕЛІКИ = {"screens": {"опис": "pages available through the menu", "вхід": "екрани", "поля": {"id": "ід", "name": "назва", "current": "тут"}},
            "rack_actions": {"опис": "available actions on this screen, in display order",
                             "вхід": "дії_речей", "поля": {"id": "ід", "name": "назва"}},
            "saved_cases": {"вхід": "збережені", "поля": {"id": "ід", "name": "назва", "case": "випадок",
                                                         "date": "час", "open": "відкрито"},
                          "опис": 'her saved cases (name — her title); reason code if unreadable'},
            "profiles": {"вхід": "профілі", "поля": {"id": "ід", "name": "назва", "open": "відкрито"},
                         "опис": 'her profiles (name — her input)'},
            "saved_looks": {"вхід": "образи", "поля": {"id": "ід", "name": "назва", "worn": "вдягала", "look": "номер", "case": "випадок", "date": "дата",
                                                       "verdict": "вердикт", "open": "відкрито"},
                            "опис": "reason code if unreadable"},
            "looks_on_screen": {"вхід": "на_екрані", "поля": {"id": "ід", "look": "образ", "kind": "слот",
                                                               "name": "назва", "price": "ціна", "front": "перед_нею", "only": "лише", "undo": "повернути"},
                                "коди": {"kind": "slot"},
                                "опис": "items of the looks on her screen now (front — the look in front of her; price — in hryvnias)"},
            "last_looks": {"вхід": "останні_образи", "поля": {"id": "ід", "look": "образ", "kind": "слот", "name": "назва",
                                                               "price": "ціна", "changed": "змінений"},
                           "коди": {"kind": "slot"},
                           "опис": "items of the looks made for her last; they are not on her screen now "
                                   "(changed — the look she last changed herself)"},
            "found_items": {"вхід": "знайдене", "поля": {"id": "ід", "name": "назва", "price": "ціна", "shop": "крамниця",
                                                             "colour": "hue", "hers": "її"},
                            "опис": "shop items on cards in the chat: the last catalogue search (ids are the numbers of "
                                    "its result), the items your advice named and those of the searches before the last "
                                    "one (ids p1, p2 …, the same as in result of that message) and the items she attached "
                                    "to her messages (ids a1, a2 …; hers — she already has it)"},
            "her_things": {"вхід": "гардероб", "поля": {"id": "ід", "name": "name", "kind": "kind", "colour": "hue",
                                                         "fit": "fit", "wear": "wear"},
                           "опис": "her own things in the app (name — her words; colour — what the app has; fit no — it does not fit her; "
                                   "wear — the signs of wear she named)"},
            "palette_options": {"вхід": "палітра", "поля": {"id": "ід", "part": "частина", "name": "мітка",
                                                             "advised": "радимо", "chosen": "обрано"},
                                "опис": "schemes, gamuts and colours; any hue fits any role. advised — one of her "
                                        "own colours, chosen — set now"}}


def _без_посилань(схема):
    """Схема без `$ref`: форма, що не несе `$defs` (старий мовний шар), бачить запис речі лише як об'єкт."""
    if isinstance(схема, dict) and схема.get("$ref", "").endswith("/" + _НОМЕРИ_СЛІВ):
        return _СЛОВА
    if isinstance(схема, dict) and схема.get("$ref", "").endswith("/" + _НАЗВА_КОЛЬОРУ):
        return {"type": "string"}
    if isinstance(схема, dict):
        if "$ref" in схема:
            return {"type": "array" if "/properties/" in схема["$ref"] else "object",
                    **{к: з for к, з in схема.items() if к != "$ref"}}
        return {к: _без_посилань(з) for к, з in схема.items()}
    if isinstance(схема, list):
        return [_без_посилань(з) for з in схема]
    return схема


def _без_ід(ім, порожні):
    """Аргументи-посилання, для яких цього ходу нема жодного ід: усі їхні переліки — серед `порожні`."""
    return {арг for арг, перелік in (ІНСТРУМЕНТИ[ім].get("переліки") or {}).items() if порожні.issuperset(_імена(перелік))}


def _наявні(порожні):
    """Інструменти ходу: того, чий обов'язковий ід узяти нізвідки, покликати нема з чим, і модель його не бачить."""
    return [ім for ім, о in ІНСТРУМЕНТИ.items() if _без_ід(ім, порожні).isdisjoint(о["вхід"].get("required", ()))]


def _вхід(ім, підготувати_основи, з_записом=False, порожні=frozenset()):
    """Аргументи інструмента. `порожні` — переліки, у яких цього ходу нічого нема: аргументу-посилання на такий перелік
    модель не бачить — ід для нього взяти нізвідки, а місце у вікні він займає."""
    вхід = ІНСТРУМЕНТИ[ім]["вхід"]
    if зайві := _без_ід(ім, порожні):
        вхід = {**вхід, "properties": {к: з for к, з in вхід["properties"].items() if к not in зайві}}
    if not з_записом:
        вхід = _без_посилань(вхід)
    if ім != "set_palette" or not підготувати_основи:
        return вхід
    підготовка = {"type": "boolean", "const": True, "description":
                  "For unlisted hues or another gamut, send true and any chosen gamut. Wait for hue IDs."}
    return {**вхід, "properties": {**вхід["properties"], "prepare_base": підготовка}}


def схема_виклику(*, підготувати_основи=False, з_записом=False, порожні=frozenset(), стать=_ЖІНКА):
    """JSON Schema частини `tool` відповіді ходу: один виклик інструмента з переліку з його аргументами. `з_записом` —
    схема ядра, що несе `$defs.item_record` і посилається на нього (запис речі в аргументі `judge_item.item`)."""
    наявні = _наявні(порожні)
    входи = {ім: copy.deepcopy(_вхід(ім, підготувати_основи, з_записом, порожні)) for ім in наявні}
    if стать != _ЖІНКА and "change_look" in входи:
        поля = входи["change_look"]["properties"]
        for де in (поля, поля["also"]["items"]["properties"]):
            де["slot"] = {**де["slot"], "enum": _місця_зміни(стать)}
    return {"type": "object", "additionalProperties": False, "required": ["name"],
            "description": "one call of a tool listed under Tools in codes, only when her new message asks the app to do it",
            "oneOf": [{"properties": {"name": {"const": ім}, "args": входи[ім]}}
                      for ім in наявні],
            "properties": {"name": {"enum": наявні}, "args": {"type": "object"}}}


def скелет():
    """Частина `tool` у скелеті відповіді ходу — форма, а не значення."""
    return {"name": "a tool from codes", "args": {"<argument>": "its value"}}


def коди_для_промпту(*, підготувати_основи=False, порожні=frozenset()):
    """Рядки переліку для сталого словника кодів ходу: ім'я, що робить, коли кликати, аргументи з їхніх описів.
    Тип і коди аргументу — у схемі виклику (`схема_виклику`), тож аргумент із переліком кодів — лише назвою."""
    р = ["Tools (results below your reply):"]
    for ім in _наявні(порожні):
        о = ІНСТРУМЕНТИ[ім]
        # аргументи з тим самим описом поспіль — одним рядком: «gamut, base, scheme — from palette»
        групи = []
        for к, с in _вхід(ім, підготувати_основи, порожні=порожні)["properties"].items():
            if к in о.get("частини", {}):
                опис = "from " + о["переліки"][к]
            else:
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


_ТИПИ = {"object": dict, "string": str, "boolean": bool, "array": list, "integer": int}


def _вади_значення(значення, схема, шлях):
    """Розбіжності значення зі схемою підмножини JSON Schema, якою записано входи переліку."""
    тип = схема.get("type")
    if тип and not (isinstance(значення, _ТИПИ[тип]) and not (тип != "boolean" and isinstance(значення, bool))):
        return ["%s: must be %s" % (шлях, тип)]
    if "enum" in схема and значення not in схема["enum"]:
        return ["%s: must be one of %s" % (шлях, ", ".join(map(str, схема["enum"])))]
    if "minimum" in схема and значення < схема["minimum"]:
        return ["%s: must be at least %s" % (шлях, схема["minimum"])]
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
    """Записи переліку `ім` зі входу ендпойнта: усі словники з непорожнім ід."""
    о = ПЕРЕЛІКИ[ім]
    сирі = (d or {}).get(о["вхід"]) if isinstance(d, dict) else None
    return [з for з in (сирі if isinstance(сирі, list) else ())
            if isinstance(з, dict) and isinstance(з.get(о["поля"]["id"]), str) and з[о["поля"]["id"]]]


def _імена(перелік):
    """Переліки, з яких аргумент бере ід: один чи кілька («таку саму» — річ образу, знайдена чи її власна)."""
    return (перелік,) if isinstance(перелік, str) else перелік


def _код(о, поле, значення):
    """Значення поля переліку для промпту: ключ ядра, який показ дає українським словом (слот речі), — кодом дроту
    (`внутрішня_мова.код`), як і решта входу моделі; поле без коду — як є."""
    таблиця = (о.get("коди") or {}).get(поле)
    if not таблиця:
        return значення
    if таблиця == "slot" and значення in _ЙОГО_СЛОТИ:
        return _ЙОГО_СЛОТИ[значення]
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
        є = [з[ПЕРЕЛІКИ[один]["поля"]["id"]] for один in _імена(ім) for з in _перелік(d, один)
             if частина is None or з.get(ПЕРЕЛІКИ[один]["поля"]["part"]) in частина]
        for один in ід if isinstance(ід, list) else () if ід is None else (ід,):
            if один not in є:
                вади.append("tool.args.%s: %s is not an id of %s; ids: %s"
                            % (арг, один, ", ".join(_імена(ім)), ", ".join(є) or "none"))
    if not вади:
        return результат
    р = dict(результат, частини={к: в for к, в in результат["частини"].items() if к != "tool"})
    р["незнайомі"] = list(результат.get("незнайомі") or []) + вади
    return р


def для_ядра(d, стать=_ЖІНКА):
    """Інструменти ходу для розмови ядра даними (наряд Розмова-одне-розуміння): ядро не імпортує цього модуля
    (`ядро/тести/тест_будова.py`), тож міст кладе у вхід розмови перелік для промпту, схему виклику, переліки цього
    ходу й допустимі ід кожного аргументу-посилання. Ядро звіряє виклик тим самим договором на один повтор."""
    ід = {}
    for ім, о in ІНСТРУМЕНТИ.items():
        for арг, перелік in (о.get("переліки") or {}).items():
            частина = (о.get("частини") or {}).get(арг)
            ід.setdefault(ім, {})[арг] = [з[ПЕРЕЛІКИ[один]["поля"]["id"]] for один in _імена(перелік) for з in _перелік(d, один)
                                          if частина is None or з.get(ПЕРЕЛІКИ[один]["поля"].get("part")) in частина]
    палітра = _перелік(d, "palette_options")
    підготовлено = isinstance(d, dict) and d.get("палітра_підготовлена") is True
    # Кольорів у профілі нема — ряду основ готувати нема з чого
    без_кольорів = isinstance(d, dict) and d.get("без_кольорів") is True
    підготувати_основи = not підготовлено and not без_кольорів and any(о.get("частина") == "gamut" for о in палітра)
    # ід речі образу на екрані чи товару, вкладеного в її репліку, → річ, як її пам'ятає картка: суд ядра бере чинний
    # запис, коли це та сама річ (`та_сама_річ.py`); адреси й кадру модель не бачить
    def з_картки(з):
        return {"id": з["річ"], **{к: з[к] for к in ("url", "image", "hue") if isinstance(з.get(к), str) and з[к]}}

    речі_екрана = {}
    for з in (*_перелік(d, "looks_on_screen"), *_перелік(d, "last_looks")):
        if isinstance(з.get("річ"), str) and з["річ"]:
            речі_екрана[з["ід"]] = з_картки(з)
        elif з.get("вигадана") is True:   # описана річ без крамниці: каталогу не має, суд бере те, що на картці
            речі_екрана[з["ід"]] = {"назва": str(з.get("назва") or ""), "слот": з.get("слот"),
                                    "деталі": str(з.get("деталі") or ""),
                                    # її річ, навколо якої складено образ: під цим ід її запис має ядро
                                    **({"її": з["її"]} if isinstance(з.get("її"), str) and з["її"] else {})}
    # знайдене пошуком, назване в пораді й вкладене нею: ід у переліку (номер у результаті пошуку, `pN`, `aN`) → запис
    речі_знайденого = {з["ід"]: з_картки(з) for з in _перелік(d, "found_items") if isinstance(з.get("річ"), str) and з["річ"]}
    переліки = переліки_промпту(d)
    порожні = frozenset(ПЕРЕЛІКИ).difference(переліки)
    return {"перелік": list(коди_для_промпту(підготувати_основи=підготувати_основи, порожні=порожні)[1:]),
            "палітра_підготовлена": підготовлено,
            "схема": схема_виклику(підготувати_основи=підготувати_основи, з_записом=True, порожні=порожні, стать=стать),
            "переліки": переліки, "ід": ід, "речі_екрана": речі_екрана,
            "речі_знайденого": речі_знайденого,
            # запис дня образу перед нею: у ньому, а не в новій репліці, її річ стає в образ
            "день_образу": d.get("день_образу") if isinstance(d, dict) else None,
            # список «Мої речі»; None — не прочитано
            "гардероб": d.get("гардероб") if isinstance(d, dict) else None,
            **({"без_кольорів": True} if без_кольорів else {}),
            # без цього збір не почнеться: стилістка каже про це сама, а не обіцяє образи (#7796)
            **({"бракує_для_збору": d["бракує_для_збору"]} if isinstance(d, dict) and d.get("бракує_для_збору") else {}),
            # репліку написано в полі пошуку крамниць («Знайти річ»), а не в чаті
            **({"поле_пошуку": True} if isinstance(d, dict) and d.get("поле_пошуку") is True else {}),
            # перший із двох ходів цієї репліки вже прочитав, що записати про неї
            **({"нотатки_прочитано": True} if isinstance(d, dict) and d.get("нотатки_прочитано") is True else {})}

