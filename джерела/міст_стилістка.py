# -*- coding: utf-8 -*-
"""міст_стилістка.py — ендпойнт `стилістка`: відповідь на ЇЇ ПИТАННЯ ПРО ОБРАЗ (М-1, 8/8).

ЩО БУЛО. З мовним шаром (а він увімкнений типово — модель шару = модель продукту) питання
жінки з розмови йшло `помічникП` — моделі-довідці про застосунок: без фото, без її речей,
без вердикту коду й сценарію. На «чи підійде ця спідниця?» вона чесно відповідала «я не
бачу фото». ЩО ТЕПЕР. Перекладач називає, про що питання
(`question_about`: app | look); про застосунок — довідці, як доти; про образ — сюди:
функціональна модель зі збирача промптів бачить питання, її речі з фото (слова моделі з
зором і вердикт коду, `річ_з_фото.для_моделі`), випадок кодами паспорта і самі фото її речей
(показ чіпляє їх блоками в межах стелі моста). Відповідь — вільний текст (форма «plain text», як
`міст_помічниця.ДОВІДКА`); до жінки її доносить перекладач репліки (`мовний_шар`, поле `answer`).

ДВА КРОКИ, ЯК `мова`: {питання, речі?, паспорт?, сценарій?, фото_речей?, мова_тексту?} → {промпт};
{відповідь_моделі} → {відповідь, причина}. Python між кроками стану не тримає.

П-4: шаблон — англійський (`мова_промпту="en"`; доти ключі, межі й «мова» стояли
українською, хоч тексти були англійські), речі — англійськими ключами й кодами (`_річ`: доти
модель читала «вердикт_коду», «означення» та інші ключі ядра, і оголошення мусило їх називати).
Відповідь — мовою `мова_тексту`: English із мовним шаром, Ukrainian без нього.

ТЕКСТ, А НЕ JSON. Оголошення вимагало `{"answer": "<text>"}` і межу
«one JSON object», а `прийняти` брав лише JSON: на ж15 qwen3.5-9b відповіла прозою в 9 з 11 викликів,
`прийняти` дав `not_json_object`, і репліка жінці йшла без відповіді. Тепер форма — «plain text»
(`відповідь_як="текст"`, скелета й межі JSON нема), а `прийняти` бере текст цілим; JSON з «answer»
теж читається. Означень кодів заяв при кожній речі нема: їх раз на виклик дає `task.statement_codes`.

«CASE» КОДАМИ, ІДИ ЛАТИНКОЮ. Доти «case» був рядком коду українською
(`паспорт_рядком`: «звичайний день. Хоче: сукня_без_уточнення»), а ід речей — кирилицею («ф1·2»).
Тепер «case» — той самий випадок кодами, що в описі й пакеті складання (`пакет_моделі.випадок_для_пакета`
→ `дріт_моделі.випадок`: подія її словами, нагода, намір, межі — кодами), а ід — `річ_з_фото.ід_на_дріт`
(«ф1·2» → «p1-2», як в ОЦІНЦІ); `прийняти` ідів не читає, тож назад їх вертати нема чого."""
import json as _json

import схема_відповіді as _СВ
import збирач_промптів as _ЗП
import спільні_вимоги as _ВИМ
import річ_з_фото as _РФ
import суд_покупки as _СП
import brief as _БР  # щаблі ошатності кодами (НГ-3)
import дріт_моделі as _Д
import внутрішня_мова as _ВМ
import нагода_з_показу as _НП
import пакет_моделі as _ПМ
import міст_помічниця as _МП  # запобіжник обіцянки — один на обох (Е2-межі-показу)

ЗОВНІШНІ_ВХОДИ = {
    "питання": "вхід із показу (`стилісткаП`): її питання про образ — вільний текст від перекладача "
               "(`question.free_text`)",
    "речі": "вхід із показу: її речі з паспорта (`ПАСПОРТ_П.речі_з_фото`) — як їх бачить код",
    "паспорт": "вхід із показу: паспорт випадку (`ПАСПОРТ_П`) — «case» складається з його кодів",
    "сценарій": "вхід із показу: сценарій (`вхідМостаП().сценарій`) — нагода й місце, коли паспорт події не знає",
    "фото_речей": "вхід із показу: ід фото, які показ чіпляє до виклику блоками, у тому самому порядку",
    "відповідь_моделі": "вхід із показу: сира відповідь моделі на промпт першого кроку",
    "мова_тексту": "вхід із показу: мова відповіді — English із мовним шаром, Ukrainian без нього",
    "покупка": "вихід ядра покупки: оцінені кандидати, фотоприв'язки, власні речі та варіанти до пари",
    "day_constraint": "правило й причина межі дня для одного кандидата (ядро.покупка.оцінити)",
    "pairings": "варіанти до пари з добору поточного дня (ядро.покупка._пари)",
    "for_items": "видимі номери кандидатів, до яких можна запропонувати річ із добору (ядро.покупка._пари)",
    "search": "запитані коди й підсумок збігів у каталозі (ядро.покупка.пошук)",
}

# ОГОЛОШЕННЯ ЗАДАЧІ — англійською (аудит/ПРОДУКТ.md п.12: промпти функціональної моделі — англійською,
# на збирачі). Відповідь для неї пише ця модель, а природною мовою її доносить перекладач репліки.
ПИТАННЯ = _ЗП.Оголошення(
    задача="питання_образу",
    роль=_ВИМ.РОЛЬ_ЗАСТОСУНКУ + " She has asked you a question about her "
         "look; you answer it.",
    вхід=(
        _ВИМ.поле("question", треба=True),
        _ЗП.Поле("items", "her own items from this conversation, as the code sees them: features as "
                          "codes, formality as a step: " + _БР.ЩАБЛІ_EN + "; \"verdict\" is the code's verdict on the item for her "
                          "palette and this occasion — statement codes",
                 "do not contradict \"verdict\"",
                 без="She has not shown or described any item yet."),
        _ЗП.Поле("photos", "which attached image (in order) shows which item: [{photo, item}]",
                 без="No image is attached: judge only by the item descriptions."),
        _ВИМ.поле("case", без="The occasion is not known yet."),
        # ВИБІР МІЖ РЕЧАМИ, ЯКІ ВОНА ХОЧЕ КУПИТИ (наряд Функція-купити-річ; дошка 14719): порядок і причина першої —
        # код (`суд_покупки.вибір`), модель їх лише каже
        _ЗП.Поле("choice", "which item to buy first and why, if the code proved it — statement codes",
                 "do not contradict it. Say only what `proven_over` names, each aspect only about its own item; if reasons is empty, do not infer why from "
                 "facts in individual verdicts and do not claim a risk was avoided. If the statement is "
                 "buy_order_not_established, none is advised first: give the order as shown, say what each "
                 "verdict established, that the choice is hers and only the reason `why` names"),
    ),
    правила=(
        ("Answer exactly what she asked about her look: whether the item suits her and this "
         "occasion, and what to wear it with."),
        # Без жодної її речі відповідь хвалила «цю куртку» й «Мінськ»,
        # «без пальта» — ні речі, ні міста, ні пальта в її словах і в `case` не було.
        "When she has shown or described no item, speak of no particular item.",
        _ВИМ.БЕЗ_КАТАЛОГУ,
        # «Two to four sentences» на п'ять речей причин про кожну не вміщало (проба 12.11, дошка 14723)
        "Two to four sentences per item; which to buy first, as \"choice\" says.",
        # На українське питання 4 з 11 відповідей — українською, одна на «ви».
        # З правилом «Write in the language…» — українською 3 з 3: межа «для_неї» вимагала від
        # англійського тексту «familiar singular» і «feminine grammatical gender». Мову й граматику тепер несе межа
        # `для_неї` за мовою тексту (договір `людський_вихід`, крок 3.6), своєї редакції задача не пише.
    ),
    вихід="LOOK_ANSWER",
    межі=("лише_вхід", "для_неї", "без_чисел_тіла", "без_шкал"),
    мова_промпту="en",
    відповідь_як="текст",
)


ПИТАННЯ_ПОКУПКИ = _ЗП.Оголошення(
    задача="питання_покупки",
    роль=_ВИМ.РОЛЬ_ЗАСТОСУНКУ + " Help her decide what to buy.",
    вхід=(
        _ВИМ.поле("question", треба=True),
        _ЗП.Поле("items", "every candidate, with its visible position, full description or available record, and findings for her",
                 "address every candidate separately, in order, by its name or position"),
        _ЗП.Поле("photos", "photo ids in the actual attachment order, with the ids of items in each photo"),
        _ЗП.Поле("own_items", "items she explicitly said she owns, in her words"),
        _ЗП.Поле("pairings", "catalogue items from the existing selection, and which candidate each may be worn with"),
        _ЗП.Поле("search", "catalogue search result and the requested codes"),
        _ЗП.Поле("unread", "photos or items for which the app could not obtain a record"),
        _ВИМ.поле("case"),
    ),
    правила=(
        "Give her a decision she can use. For each item, explain what the findings establish about "
        "how it will sit on her body, including the hem and waistband where applicable, "
        "and what its colour or shine does in her palette.",
        "Use the attached photos to identify the clothes. Keep each decision with its own item.",
        "When an item has a day_constraint, explain how that finding affects wearing it on the stated day.",
        "A colour finding alone never establishes fit. Distance from the face alone never establishes "
        "that the colour suits her. If a finding is withheld or missing, explain the reason and say "
        "what she can show or measure to resolve it. Never claim an exact size without the measurements.",
        "When she asks you to choose among items, pick one first only when you can name the decisive difference "
        "in the findings. Compare verified findings and keep missing or withheld findings unresolved. "
        "If the findings are equal, say in what they are equal. If there isn't enough to compare "
        "them, state what input would make a comparison possible.",
        "Suggest how to wear each item using her own things or the supplied catalogue pairing options. "
        "You can describe a general kind or colour of pairing. Only call a specific item hers or in the catalogue "
        "when it is given as such.",
        "When the search result says there are no results, say so in the first sentence. "
        "Don't substitute a near match or make an offer, price or link up.",
    ),
    вихід="LOOK_ANSWER",
    межі=("лише_вхід", "для_неї", "без_чисел_тіла", "без_шкал"),
    мова_промпту="en",
    відповідь_як="текст",
)


def _річ(р):
    """Її річ із паспорта → дріт англійськими ключами: повний опис кодами, без слота (модель сама
    знає, де річ в образі, — власник 24–25.09), колір — словом виміру, коли код міряв (свідок
    сильніший за перше слово моделі), вердикт коду — кодами заяв (означення — раз на виклик у
    `task.statement_codes`), ід і фото — латинкою (`ід_на_дріт`). Lab, hex
    і рамка не їдуть: модель говорить словами, числа — внутрішня шкала коду."""
    о = {"id": _РФ.ід_на_дріт(р["ід"])}
    if р.get("фото"):
        о["photo"] = _РФ.ід_на_дріт(р["фото"])
    if р.get("назва"):
        о["name"] = р["назва"]
    колір = (р.get("вимір") or {}).get("слово") or р.get("колір")
    if колір:
        о["color"] = _РФ.код_поля("color", колір) or колір
    for поле, ключ in (("cut", "крій"), ("length", "довжина"), ("fabric", "матеріал"),
                       ("pattern", "принт"), ("owner", "чия")):
        к = _РФ.код_поля(поле, р.get(ключ))
        if к:
            о[поле] = к
    if р.get("ошатність") is not None:
        о["formality"] = _Д.ошатність_словом(р["ошатність"])   # щабель, не число 1–10 (НГ-3)
    пов = (р.get("вердикт") or {}).get("повідомлення")
    if пов:
        о["verdict"] = {"statements": пов["statements"]}
    if р.get("закріплена") is not None:
        о["in_every_outfit"] = bool(р.get("закріплена"))
    return о


def _випадок(паспорт, сценарій=None):
    """Паспорт випадку → «case» кодами: той самий випадок, що в описі картки (`міст_опис`) і пакеті
    складання; «невідомо» не їде. Без паспорта — порожньо (рядок `без` каже, що нагоди не знаємо)."""
    if not isinstance(паспорт, dict) or not паспорт:
        return {}
    сц = _НП.з_показу(сценарій, паспорт)[0] if isinstance(сценарій, dict) else None
    в = _Д.випадок(_ПМ.випадок_для_пакета(паспорт, "", сценарій=сц))
    return {к: v for к, v in в.items() if v != _ВМ.UNKNOWN}


def промпт(питання, речі=None, паспорт=None, сценарій=None, фото_речей=None, мова_тексту=None):
    """Промпт моделі: її питання, її речі (коди й вердикт коду), випадок кодами паспорта, які фото
    прикріплено до яких речей. Фото без речі в паспорті не згадується."""
    речі = [р for р in речі or [] if isinstance(р, dict) and р.get("ід")]
    за_фото = {р.get("фото"): р.get("ід") for р in речі if р.get("фото")}
    кандидати = {_РФ.ід_на_дріт(р["ід"]): р.get("вердикт") for р in речі
                 if р.get("чия") == "хочу купити" and isinstance(р.get("вердикт"), dict)}
    дані = dict(question=str(питання or "").strip(),
                items=[_річ(р) for р in речі],
                choice=_СП.вибір(кандидати)["заяви"],
                photos=[dict(photo=_РФ.ід_на_дріт(ф), item=_РФ.ід_на_дріт(за_фото[ф]))
                        for ф in фото_речей or [] if ф in за_фото],
                case=_випадок(паспорт, сценарій))
    return _json.dumps(_ЗП.зібрати(ПИТАННЯ, дані, мова_тексту=мова_тексту), ensure_ascii=False)


def прийняти(відповідь, промпт=None):
    """Сира відповідь моделі → dict(відповідь, причина, обіцянка[, промпт_повтору]): уся відповідь — текст (форма «plain
    text»); JSON з полем `answer` (як доти) — текст цього поля, прочитаний реєстром (`ВІДПОВІДЬ_СТИЛІСТКИ`).
    Проза з дужками чи огорожею ``` — не відповідь: це уривок JSON, і жінці він не йде. `обіцянка` — запобіжник
    `міст_помічниця`. Не прочиталась, і є `промпт` — `промпт_повтору` для ОДНОГО повтору словами розбіжності."""
    сира = str(відповідь or "").strip()
    схема = _СВ.СХЕМИ_ВІДПОВІДІ["ВІДПОВІДЬ_СТИЛІСТКИ"]
    об, чому_не, _ = схема.прочитати(сира)          # проза — теж відповідь: правило прози тримає реєстр
    т = об.get("answer") if isinstance(об, dict) else None
    if isinstance(т, str) and т.strip():
        return dict(відповідь=т.strip(), причина=None, обіцянка=_МП.обіцяє(т))
    # ПРИЧИНА — КОДОМ: вона їде в запис виклику й діагноз звіту власника, не жінці
    причина = ("empty" if not сира else "no_answer_field" if isinstance(об, dict)
               else чому_не if str(чому_не).startswith("schema_mismatch") else "not_json_object: %s" % чому_не)
    return dict(відповідь="", причина=причина, обіцянка=False,
                **({"промпт_повтору": схема.промпт_повтору(промпт, причина)} if промпт else {}))


def стилістка(вхід):
    """Ендпойнт моста `стилістка` (два кроки, див. шапку модуля)."""
    d = _json.loads(вхід) if isinstance(вхід, str) else (вхід or {})
    if d.get("відповідь_моделі") is not None:
        return _json.dumps(прийняти(d["відповідь_моделі"], d.get("промпт")), ensure_ascii=False)
    if not str(d.get("питання") or "").strip():
        return _json.dumps(dict(помилка="нема питання"), ensure_ascii=False)
    if d.get("покупка") is not None:
        дані = {**d["покупка"], "question": str(d["питання"]).strip()}
        текст = _json.dumps(_ЗП.зібрати(ПИТАННЯ_ПОКУПКИ, дані, мова_тексту=d.get("мова_тексту")), ensure_ascii=False)
    else:
        текст = промпт(d["питання"], d.get("речі"), d.get("паспорт"), d.get("сценарій"),
                       d.get("фото_речей"), d.get("мова_тексту"))
    return _json.dumps(dict(промпт=текст), ensure_ascii=False)
