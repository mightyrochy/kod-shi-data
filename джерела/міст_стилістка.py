# -*- coding: utf-8 -*-
"""Міст `стилістка`: промпт відповіді про образ або покупку й читання відповіді.

Про образ передає її речі й паспорт. Про покупку передає оцінених кандидатів, прив'язки кадрів
і доступні речі до пари. Оцінки покупки читає за номерами варіантів, щоб кожна лягла на свою картку.
Якщо читач відхилив відповідь, він повертає промпт одного повтору.
"""
import json as _json

import схема_відповіді as _СВ
import збирач_промптів as _ЗП
import спільні_вимоги as _ВИМ
import річ_з_фото as _РФ
import brief as _БР  # щаблі ошатності кодами (НГ-3)
import дріт_моделі as _Д
import внутрішня_мова as _ВМ
import нагода_з_показу as _НП
import каталог_коди as _КК
import міст_помічниця as _МП  # запобіжник обіцянки — один на обох (Е2-межі-показу)
from ядро import читач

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
    "номери_покупки": "видимі номери кандидатів того самого виклику, до яких читач прив'язує оцінки",
    "номери_замін": "доступні номери схожих товарів з каталогу в цьому виклику",
    "alternatives": "оцінені речі того самого виду для необов’язкової заміни",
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
    ),
    правила=(
        "Continue the conversation without greeting or introduction. Answer exactly what she asked about the item. "
        "Discuss an occasion only when she asks for it and case supplies it.",
        "When she has shown or described no item, speak of no particular item.",
        _ВИМ.БЕЗ_КАТАЛОГУ,
    ),
    вихід="LOOK_ANSWER",
    межі=("лише_вхід", "для_неї", "без_чисел_тіла", "без_шкал"),
    мова_промпту="en",
    відповідь_як="текст",
)


ПИТАННЯ_ПОКУПКИ = _ЗП.Оголошення(
    задача="питання_покупки",
    роль=_ВИМ.РОЛЬ_ЗАСТОСУНКУ + " Answer her question about the item. If she asks about buying it, help her decide.",
    вхід=(
        _ВИМ.поле("question", треба=True),
        _ВИМ.поле("person"),
        _ЗП.Поле("items", "every candidate, with its visible position, full description or available record, and findings for her",
                 "give each candidate its own text under its id; findings and supports use statement_codes"),
        _ЗП.Поле("photos", "photo ids in the actual attachment order, with the ids of items in each photo"),
        _ЗП.Поле("own_items", "items she explicitly said she owns, in her words"),
        _ЗП.Поле("alternatives", "optional similar catalogue items assessed for the same person, separate from her photo"),
        _ЗП.Поле("pairings", "catalogue items from the existing selection, and which candidate each may be worn with"),
        _ЗП.Поле("search", "catalogue search result and the requested codes"),
        _ЗП.Поле("unread", "photos or items for which the app could not obtain a record"),
        _ВИМ.поле("case"),
    ),
    правила=(
        "Continue the conversation directly, without greeting, introduction or promise. Give the answer now. "
        "A shop model is not the wearer. Use her profile findings, not the pictured person's proportions. "
        "Without case, omit occasion, weather and their missing inputs. Do not ask for photos already supplied.",
        "Relate visible cut and colour to her body proportions and colouring in person. Distinguish likely visual "
        "effects from verified measurements. Explain only missing inputs relevant to her question.",
        "Give her a decision she can use. For each item, explain what the findings establish about "
        "how it will sit on her body, including the hem and waistband where applicable, "
        "and what its colour or shine does in her palette.",
        "Use the attached photos to identify the clothes. Keep each decision with its own item.",
        "For source=her_words, explain what can be said from her description "
        "and ask for the specific photo or measurement needed to judge fit or other unknowns.",
        "Explain what the findings and any day_limit establish for the stated day. A day_limit comes from its "
        "catalogue selection: bad_record or unsupported_kind means the item could not be checked there. "
        "When the same code occurs in both, explain it once. A recorded edge is a feature of the garment. "
        "Whether it stays visible when worn depends on styling. Treat an unjudged fit or outfit contour as unresolved.",
        "A colour finding alone never establishes fit. Distance from the face alone never establishes "
        "that the colour suits her. If a finding is withheld or missing, explain the reason and say "
        "what she can show or measure to resolve it. For missing item_slot, ask which kind or listed slot she means. "
        "For missing outfit, explain only what needs another piece and matters for her decision. "
        "Never claim an exact size without the measurements.",
        "If she asks whether or which item to buy, include «Перед покупкою звір свої мірки з таблицею розмірів крамниці.» once.",
        "When she asks you to choose among items, pick one first only when you can name the decisive difference "
        "in the findings. Compare verified findings and keep missing or withheld findings unresolved. "
        "If the findings are equal, say in what they are equal. If there isn't enough to compare "
        "them, state what input would make a comparison possible.",
        "Answer about her item first. Only if she wants a better option, you may select one from alternatives. "
        "Use its exact id and explain in reason the specific advantage for her over the photographed item. "
        "Omit alternative if none is demonstrably better, if evidence is missing or withheld, or if she only wants "
        "an assessment. Never include alternatives in items or mention an alternative in the main answer.",
        "When she asks for pairings, suggest how to wear each item using her own things or the supplied catalogue pairing options. "
        "You can describe a general kind or colour of pairing. Only call a specific item hers or in the catalogue "
        "when it is given as such.",
        "If unread lists a photo, tell her which photo you could not assess and ask for a clearer view of the item. "
        "Don't make an offer, price or link up.",
    ),
    вихід="PURCHASE_ANSWER",
    скелет={"answer": "Ukrainian reply to her question, including the comparison if she asked for one",
            "items": [{"id": "candidate id from items", "text": "Ukrainian assessment of this candidate only"}],
            "alternative": {"id": "one id from alternatives, omit this object if none", "reason": "specific advantage in Ukrainian"}},
    межі=("лише_вхід", "для_неї", "без_чисел_тіла", "без_шкал"),
    мова_промпту="en",
    скелет_наприкінці=True,
)


def _прийняти_покупку(сира, номери, промпт, заміни=()):
    """Звіряє, що кожна оцінка належить видимому кандидатові цього виклику."""
    текст = {"type": "string", "minLength": 1}
    оцінка = {"type": "object", "required": ["id", "text"],
              "properties": {"id": {"type": "integer", "enum": номери}, "text": текст}}
    схема = {"type": "object", "required": ["answer"], "properties": {
        "answer": текст, "items": {"type": "array", "items": оцінка}}}
    поля = {"answer": читач.ЦІЛЕ, "items": читач.Елементи("id")}
    if заміни:
        схема["properties"]["alternative"] = {"type": "object", "required": ["id", "reason"], "properties": {
            "id": {"type": "integer", "enum": заміни}, "reason": текст}}
        поля["alternative"] = читач.ЦІЛЕ
    межа = читач.Межа("purchase_answer", схема, поля)
    прочитане = читач.читати(сира, межа)
    відповідь = прочитане.прийняті.get("answer", "").strip()
    оцінки = {в["id"]: в["text"].strip() for в in прочитане.прийняті.values()
             if isinstance(в, dict) and "text" in в and в["id"] in номери and not _МП.обіцяє(в["text"])}
    відсутні = sorted(set(номери) - оцінки.keys())
    помилки = [f"{в.поле}: {в.чому}" for в in прочитане.відкинуті if в.ключ != "alternative"]
    if відсутні:
        помилки.append("missing assessments for candidates " + ", ".join(map(str, відсутні)))
    if відповідь and _МП.обіцяє(відповідь):
        відповідь = ""
        помилки.append("answer must answer the question now")
    if any(р.startswith("duplicate_record:") for р in прочитане.журнал):
        помилки.append("give exactly one assessment for each candidate")
    причина = "; ".join(помилки) or None
    вихід = {"відповідь": відповідь, "оцінки": оцінки, "причина": причина, "журнал": прочитане.журнал}
    заміна = прочитане.прийняті.get("alternative")
    if заміна and заміна["reason"].strip() and not _МП.обіцяє(заміна["reason"]):
        вихід["заміна"] = {"номер": заміна["id"], "перевага": заміна["reason"].strip()}
    if причина and промпт:
        форма = _СВ.СхемаВідповіді(ід="purchase_answer", назва=ПИТАННЯ_ПОКУПКИ.вихід)
        вихід["промпт_повтору"] = форма.промпт_повтору(промпт, причина)
    return вихід


def _річ(р):
    """Передає паспортну річ кодами й повними заявами. Виміряний колір має перевагу над словом."""
    о = {"id": _РФ.ід_на_дріт(р["ід"])}
    if р.get("фото"):
        о["photo"] = _РФ.ід_на_дріт(р["фото"])
    if р.get("назва"):
        о["name"] = р["назва"]
    if (довжина := _РФ._довжина_см(р.get("довжина_см"))) is not None:
        о["garment_length_cm"] = довжина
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
    в = _Д.випадок(_КК.випадок_для_пакета(паспорт, "", сценарій=сц))
    return {к: v for к, v in в.items() if v != _ВМ.UNKNOWN}


def промпт(питання, речі=None, паспорт=None, сценарій=None, фото_речей=None, мова_тексту=None):
    """Промпт моделі: її питання, її речі (коди й вердикт коду), випадок кодами паспорта, які фото
    прикріплено до яких речей. Фото без речі в паспорті не згадується."""
    речі = [р for р in речі or [] if isinstance(р, dict) and р.get("ід")]
    за_фото = {р.get("фото"): р.get("ід") for р in речі if р.get("фото")}
    дані = dict(question=str(питання or "").strip(),
                items=[_річ(р) for р in речі],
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
        відповідь, джерело = d["відповідь_моделі"], d.get("промпт")
        результат = (_прийняти_покупку(відповідь, d["номери_покупки"], джерело, d.get("номери_замін")) if "номери_покупки" in d
                     else прийняти(відповідь, джерело))
        return _json.dumps(результат, ensure_ascii=False)
    if not str(d.get("питання") or "").strip():
        return _json.dumps(dict(помилка="нема питання"), ensure_ascii=False)
    if d.get("покупка") is not None:
        дані = {**d["покупка"], "question": str(d["питання"]).strip()}
        текст = _json.dumps(_ЗП.зібрати(ПИТАННЯ_ПОКУПКИ, дані, мова_тексту=d.get("мова_тексту")), ensure_ascii=False)
    else:
        текст = промпт(d["питання"], d.get("речі"), d.get("паспорт"), d.get("сценарій"),
                       d.get("фото_речей"), d.get("мова_тексту"))
    return _json.dumps(dict(промпт=текст), ensure_ascii=False)
