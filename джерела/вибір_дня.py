"""Вибір палітри дня наново (#6213): стилістка обирає схему, основу, сім'ю акценту, гаму й місце акценту за людиною й днем.

Двокрокова розмова, як доти: крок 1 — промпт (`промпт`), крок 2 — приймання відповіді (`прийняти`). Код тут не вибирає
й не ранжує: він дає стилістці факти й закриті переліки, а звіряє лише те, що можна точно перевірити.

ЛЮДИНА — лише виміряні риси з джерелом і певністю: очі, волосся, шкіра (сім'я тону за визначенням `кольори_схеми`,
світлота, хрома), підтон, осі світлоти й ясності (R-MUN-05), метал (K-PAL-11: теплий — золото, холодний — срібло,
нейтральний — обидва; її слово перебиває — підтон уже читає його). Рівнів контрасту, «щілин» і вікон людини нема:
корпус лишає ці правила прогалинами. Сім'я очей іде першою кандидаткою на акцент (K-PAL-02, K-PAL-06) — як
порядок підказки, а не відсів.

ДЕНЬ — той самий `case` і `day`, що в запитах складання (`запит._випадок`, `запит._день`), з `not_said`.

СХЕМИ — п'ять схем K-COL-03 у порядку надійності корпусу (`кольори_схеми.СХЕМИ`), без рангу, ваги й нотаток коду.
ОСНОВИ — блоки словника відтінків (`дані/відтінки.json`): код блоку, українська назва, сім'я тону, світлота, гама й
позначка нейтралі (K-COL-06), без «fit» і рангу. СІМ'Ї АКЦЕНТУ — вісім сімей кола художника.

ЩО ВОНА САМА СКАЗАЛА — її: схема, основа, гама, сім'я акценту, місце акценту стоять у `fixed`, вибір цього не міняє.
ЩО СТИЛІСТКА НЕ ДАЛА — «не обрано» (`обрала = code_rank`: ні вона, ні стилістка), а не вгадка коду: суддя образу ставить
пункт «без входу» (`вибір_палітри.для_суду`), план дня — гілку без вибору."""
import json

from колір_простір_перетворення import hx, lch

from ядро import кольори_схеми as кс
from ядро.відтінки import ВІДТІНКИ

ХТО_ВОНА, ХТО_СТИЛІСТКА, ХТО_КОД = "her", "stylist", "code_rank"
ЧАСТИНИ = ("scheme", "base", "saturation")

# Причини — закритий перелік (аудит/ПРОДУКТ.md п.12). Нема причин «контраст обличчя» (контрасту обличчя корпус не дає) і «перша
# порада коду» (рангів нема). Кожна причина має звірку з фактом входу (`ЗВІРКА_ПРИЧИН`): знята — у `відхилено`.
ПРИЧИНИ = {
    "why_her_eyes": "repeats or sets off the colour family of her eyes",
    "why_her_undertone": "sits on the warm or cool side of her colouring",
    "why_her_hair": "works with the colour of her hair",
    "why_her_metal": "goes with the metal of her jewellery today or the metal that suits her face",
    "why_goal_flatter": "the look should flatter her",
    "why_goal_conceal": "the look draws the eye away from the zones in «goal_zones», or, without them, "
                        "does not draw attention",
    "why_goal_express": "the look should be noticed",
    "why_occasion": "fits the formality and mood of the occasion and the place",
    "why_weather": "fits the weather, season and light of the day",
    "why_her_words": "follows what she asked for",
}
_ПРИЧИН_МАКС = 3
ГАМИ = {"muted": "приглушені", "medium": "середні", "vivid": "насичені"}
_ГАМА_КОД = {v: k for k, v in ГАМИ.items()}
_МЕТАЛИ = {"warm": ("gold",), "cool": ("silver",), "neutral": ("gold", "silver")}
МЕТАЛИ_ПРИКРАС = ("gold", "silver")
_ТОНАЛЬНА = "тональна"
_НА_ДРОТІ = {"нейтрали+акцент": "neutrals_plus_accent", "тональна": "tonal", "аналогова": "analogous",
             "приглушена_комплементарна": "muted_complementary", "тріада": "triad"}
_З_ДРОТУ = {v: k for k, v in _НА_ДРОТІ.items()}
assert set(_НА_ДРОТІ) == set(кс.СХЕМИ)
_СІМ_Ї = tuple(sorted(кс._ЦЕНТР))      # вісім сімей кола художника


def _сім_ї_lab(lab):
    """Сім'ї тону кольору за визначенням схеми: порожньо — тону нема (C* нижче воріт K-COL-11); стик — дві."""
    _, C, h = lch(tuple(lab))
    return () if C < кс.ВОРОТА_ТОНУ else tuple(sorted(кс.сім_ї_тону(h)))


def _риса(F, назва):
    """Очі, волосся чи шкіра на дріт: джерело й певність, сім'я тону, світлота, хрома; без виміру — лише оцінка зору."""
    from face_features import ознака_палітри, походження_на_дріт

    ознака = ознака_палітри(F, назва)
    дріт = походження_на_дріт(ознака)
    значення = ознака.get("значення")
    if ознака.get("доступно") and isinstance(значення, dict) and значення.get("L") is not None:
        from колір_простір_перетворення import lab_з_lch

        L, C, h = float(значення["L"]), float(значення["C"]), float(значення["h"])
        lab = lab_з_lch(L, C, h)
        дріт.update(families=list(_сім_ї_lab(lab)), lightness=round(L), chroma=round(C))
    elif ознака.get("оцінка_hex"):
        lab = hx(ознака["оцінка_hex"])
        дріт.update(families=list(_сім_ї_lab(lab)), lightness=round(lab[0]))
    return дріт


def особа(F, самозвіт=None):
    """Її колорит кодами й числами: очі, волосся, шкіра, підтон, осі, метал. Нічого, чого корпус не дає правилом."""
    from face_features import підтон_палітри, походження_на_дріт
    from palettes import осі

    from дріт_моделі import ТЕМПЕРАТУРА

    вих = {к: _риса(F, назва) for к, назва in (("eyes", "очі"), ("hair", "волосся"), ("skin", "шкіра"))}
    підтон = підтон_палітри(F, самозвіт=самозвіт)
    клас = ТЕМПЕРАТУРА.get(підтон.get("клас"), "not_asserted")
    вих["undertone"] = {"class": клас, **походження_на_дріт(підтон)}
    ос = осі(F, самозвіт=самозвіт)
    вих["axes"] = {"lightness": ос["коди"]["value"], "clarity": ос["коди"]["chroma"]}
    if ос.get("обидва_полюси_L"):
        вих["axes"]["both_lightness_ends"] = True
    if клас in _МЕТАЛИ and підтон.get("доступно"):
        вих["metal"] = list(_МЕТАЛИ[клас])
    return вих


def схеми():
    """П'ять схем K-COL-03 у порядку надійності корпусу — кодами, без рангу."""
    return [_НА_ДРОТІ[с] for с in кс.СХЕМИ]


def _гама_дротом(код):
    гама = кс.гама_коду(код)
    return "any" if гама is None else _ГАМА_КОД[гама]


def блок_дротом(код):
    """Блок словника → дріт основи: код (він і є англійською назвою блоку), сім'я (порожньо — тону нема), світлота, гама,
    нейтраль (K-COL-06); українська назва — у словнику, на дріт моделі не йде."""
    блок = ВІДТІНКИ[код]
    сім_ї = tuple(sorted(кс.тони_блоку(код)))
    return {"id": код, "families": list(сім_ї), "lightness": round(блок["lab"][0]),
            "saturation": _гама_дротом(код),
            "neutral": bool(кс.нейтральний_блок(код) or кс.нейтраль_за_назвою(код))}


def основи(гама=None):
    """Основи для вибору: блоки словника; коли гаму вона обрала сама, — лише її смуга й нейтралі без смуги."""
    вих = []
    for код in ВІДТІНКИ:
        блок = блок_дротом(код)
        if гама and блок["saturation"] not in ("any", _ГАМА_КОД[гама]):
            continue
        вих.append(блок)
    return вих


def _її(вхід):
    """Що обрала вона: схема, основа (hex), гама, сім'я акценту, місце акценту; решта — стилістці."""
    вк = dict(вхід.get("вибір_кольору") or {})
    схема = str(вхід.get("схема") or "").strip() or None
    гілка = None if вхід.get("гілка") is None else int(вхід["гілка"])
    автори = (вхід.get("вибір_кольору") or {}).get("обрала") or {}
    return {"схема": схема, "гілка": гілка, "база_hex": вк.get("база_hex") or None, "база_назва": вк.get("база_назва"),
            "гама": вк.get("насиченість") or None, "сім_я_акценту": вхід.get("сім_я_акценту") or None,
            "місце_акценту": вхід.get("місце_акценту") or None, "вк": вк, "автори": dict(автори)}


def що_лишила(її):
    """Які частини вона лишила стилістці: підмножина `ЧАСТИНИ`."""
    лишила = []
    if not її["схема"] and її["гілка"] is None:
        лишила.append("scheme")
    if not її["база_hex"]:
        лишила.append("base")
    if not її["гама"]:
        лишила.append("saturation")
    return лишила


def _основа_її_дротом(її):
    lab = hx(її["база_hex"])
    return {"colour": її["база_назва"] or її["база_hex"], "families": list(_сім_ї_lab(lab)),
            "lightness": round(lab[0]), "chroma": round(lch(tuple(lab))[1])}


def _значення_ядра(факти):
    """Знімає обгортку походження: відомі значення, без «unknown»."""
    дані = {к: (ф.get("value", ф) if isinstance(ф, dict) else ф) for к, ф in факти.items()}
    return {к: ф for к, ф in дані.items() if ф not in (None, "", "unknown")}


def _випадок_і_день(вхід):
    """(нагода, день) — `case` і `day` з `Ситуації` (`запит.контекст_палітри`); чого не казала — нема."""
    контекст = вхід.get("контекст_ядра") or {}
    return tuple(_значення_ядра(контекст.get(к) or {}) for к in ("case", "day"))


def _fixed(її):
    фіксоване = {}
    if її["схема"] and її["схема"] in _НА_ДРОТІ:
        фіксоване["scheme"] = _НА_ДРОТІ[її["схема"]]
    if її["база_hex"]:
        фіксоване["base"] = _основа_її_дротом(її)
    if її["гама"]:
        фіксоване["saturation"] = _ГАМА_КОД.get(її["гама"], її["гама"])
    if її["сім_я_акценту"]:
        фіксоване["accent"] = її["сім_я_акценту"]
    return фіксоване


def перелік(вхід):
    """Усе, з чого складено крок 1 і чим судить крок 2: людина, день, схеми, основи, її вже обране."""
    from портрет_вхід import збірка, самозвіт, застосувати_паспорт, нормалізувати_вхід

    її = _її(вхід)
    d = нормалізувати_вхід(застосувати_паспорт(dict(вхід or {})))
    F, _, _, _ = збірка(d, лише_палітра=True)
    випадок, день = _випадок_і_день(вхід)
    return {"її": її, "особа": особа(F, самозвіт(d)), "випадок": випадок, "день": день, "схеми": схеми(),
            "основи": основи(її["гама"]), "сім_ї": list(_СІМ_Ї)}


# ── КРОК 1: ПРОМПТ ──────────────────────────────────────────────────────────
def _оголошення():
    import збирач_промптів as ЗП
    import спільні_вимоги as ВИМ
    from паспорт_поля import ПОЛЯ_ПАСПОРТА

    місця = ПОЛЯ_ПАСПОРТА["місце_акценту"]["значення"]
    return ЗП.Оголошення(
        задача="вибір_палітри",
        роль=ВИМ.РОЛЬ_ЗАСТОСУНКУ + " She left the colour scheme, the base colour or the accent of today's outfits "
             "to you; you choose them.",
        вхід=(
            ЗП.Поле("person", "her colouring: for eyes, hair and skin — colour family (the families of the "
                              "artist's colour wheel; empty: no hue), lightness L* 0-100, chroma C*, source and "
                              "confidence; withheld = not measured; estimate_hex = uncalibrated vision estimate, not "
                              "measurement; undertone class and source; axes: lightness, clarity; suitable metal",
                    треба=True),
            ЗП.Поле("case", "today's occasion as codes, with her wishes, refusals, mood and words as the interpreter "
                            "passed them; a field she did not name is absent", без="The occasion is not known yet."),
            ЗП.Поле("day", "her day as facts: the season, the part of the day, the weather and precipitation, the "
                           "dress code and the level of dress; a fact she did not name is absent"),
            ЗП.Поле("schemes", "the five colour schemes, in the corpus order of reliability: the first is the most "
                               "reliable", треба=True),
            ЗП.Поле("bases", "base colours (the main colour of the look): id (the ISCC-NBS colour block, its English "
                             "name), families (the hue families of the wheel; empty: no hue), lightness L* 0-100, "
                             "saturation band (any: a neutral fits every band), \"neutral\" — true for the neutrals "
                             "of the corpus (black, white, greys, navy, camel, beige, brown, cream, olive, khaki)",
                    треба=True),
            ЗП.Поле("accent_families", "hue families for the accent of neutrals_plus_accent"),
            ЗП.Поле("fixed", "what she chose herself; sources", "keep; build around them",
                    без="No fixed constraints."),
            ЗП.Поле("reason_codes", "the only codes you may give as reasons, with their meaning", треба=True),
        ),
        правила=(
            "Choose what she left to you: one scheme from \"schemes\", one base from \"bases\" and, for "
            "neutrals_plus_accent, one accent family from \"accent_families\".",
            "Choose by her colouring and by her day: the occasion, the goal, the weather, the jewellery and her words "
            "are yours to weigh. The order of \"schemes\" is the corpus order of reliability, not a ruling: any "
            "scheme is allowed. The family of her eyes is the first candidate for the accent.",
            "A neutral base (\"neutral\": true) goes with neutrals_plus_accent and tonal only; every other scheme "
            "needs a base with a hue family.",
            "\"saturation\" is the band of the look's colours; a coloured base brings its own band, with a neutral "
            "base you choose it.",
        ),
        вихід="PALETTE_CHOICE",
        скелет={"scheme": "<code>", "scheme_reasons": ["<code>"], "base": "<id>", "base_reasons": ["<code>"],
                "accent": "<family>", "saturation": "muted|medium|vivid", "accent_place": "<code>"},
        поля_виходу={"scheme": "scheme code from \"schemes\"", "scheme_reasons": "reason code",
                     "base": "id from \"bases\"", "base_reasons": "reason code",
                     "accent": "family from \"accent_families\"; only with neutrals_plus_accent",
                     "saturation": "band of the look's colours",
                     "accent_place": "where the accent is: %s; jewellery when she named her jewellery or earrings "
                                     "for it; omit if unsure" % ", ".join(місця)},
        межі=("лише_вхід",),
        мова_промпту="en",
        скелет_наприкінці=True,
    )


def дані_промпта(пер):
    """Перелік → дані входу оголошення (коди й числа)."""
    її = пер["її"]
    фіксоване = _fixed(її)
    if фіксоване:
        from паспорт_поля import автор_палітри, походження_автора
        import statements as СТ

        автори = dict(її["автори"])
        if "base" in фіксоване:
            автори["base"] = автор_палітри(її["вк"], "base") or СТ.НЕВІДОМО
        фіксоване["sources"] = {к: походження_автора(автори.get(к, СТ.НЕВІДОМО)) for к in фіксоване}
    день = пер["день"] or None
    return dict(person=пер["особа"], case=пер["випадок"] or None, **({"day": день} if день else {}),
                schemes=пер["схеми"], bases=пер["основи"], accent_families=пер["сім_ї"], fixed=фіксоване,
                reason_codes=dict(ПРИЧИНИ))


def промпт(вхід):
    """Крок 1: {промпт, лишила} чи `нічого`, коли вона все обрала сама."""
    import збирач_промптів as ЗП

    її = _її(вхід)
    лишила = що_лишила(її)
    if not лишила and not _лишила_акцент(її):
        return {"нічого": True, "лишила": []}
    пер = перелік(вхід)
    return {"промпт": json.dumps(ЗП.зібрати(_оголошення(), дані_промпта(пер)), ensure_ascii=False),
            "лишила": лишила, "схем": len(пер["схеми"]), "основ": len(пер["основи"])}


def _лишила_акцент(її):
    """Сім'ю акценту лишила стилістці, коли схема — «нейтралі + акцент», а її сім'ї акценту нема."""
    return її["схема"] == "нейтрали+акцент" and not її["сім_я_акценту"]


# ── КРОК 2: СУДДЯ ───────────────────────────────────────────────────────────
def _назване_у(слова, *ключі):
    return any((слова or {}).get(к) not in (None, "", [], {}, "unknown") for к in ключі)


def _факт_особи(*назви):
    def перевірка(_ч, _обране, пер):
        for назва in назви:
            риса = пер["особа"].get(назва) or {}
            if назва == "undertone" and риса.get("class") in ("warm", "cool", "neutral", "olive"):
                return True, "person_undertone=asserted"
            if назва == "hair" and риса.get("available") is True and риса.get("families") is not None:
                return True, "person_hair=measured"
        return False, "person_%s=none" % "|".join(назви)
    return перевірка


def _очі(ч, обране, пер):
    """Причина «очі»: сім'я основи чи акценту — серед сімей очей (K-PAL-02)."""
    очі = set((пер["особа"].get("eyes") or {}).get("families") or ())
    свої = set((обране or {}).get("families") or ())
    return bool(очі & свої), "%s_families=%s · eyes=%s" % (ч, ",".join(sorted(свої)) or "none", ",".join(sorted(очі)) or "none")


def _мета(код):
    return lambda ч, о, пер: ((пер.get("випадок") or {}).get("goal") == код,
                              "goal=%s" % ((пер.get("випадок") or {}).get("goal") or "none"))


def _метал(ч, о, пер):
    прикраси = (пер.get("випадок") or {}).get("jewelry")
    if прикраси in МЕТАЛИ_ПРИКРАС:
        return True, "jewelry=%s" % прикраси
    return bool(пер["особа"].get("metal")), "metal=none · jewelry=%s" % (прикраси or "none")


ЗВІРКА_ПРИЧИН = {
    "why_her_eyes": _очі,
    "why_her_undertone": _факт_особи("undertone"),
    "why_her_hair": _факт_особи("hair"),
    "why_her_metal": _метал,
    "why_goal_flatter": _мета("flatter"),
    "why_goal_conceal": _мета("conceal"),
    "why_goal_express": _мета("express"),
    "why_occasion": lambda ч, о, пер: (
        _назване_у(пер.get("випадок"), "occasion", "event", "place", "setting", "mood", "formality", "dress_code")
        or _назване_у(пер.get("день"), "occasion", "place", "setting", "dress_code", "formality"), "occasion=none"),
    "why_weather": lambda ч, о, пер: (
        _назване_у(пер.get("день"), "weather", "weather_band", "precipitation", "season", "part_of_day"),
        "day_weather=none"),
    "why_her_words": lambda ч, о, пер: (
        any((пер.get("випадок") or {}).get(к) for к in ("wishes", "refusals", "her_words", "wish_quotes",
                                                       "field_quotes", "goal_words", "intent_words")),
        "her_words=none"),
}
assert set(ЗВІРКА_ПРИЧИН) == set(ПРИЧИНИ)


def _причини(сирі, ч, обране, пер, відхилено):
    """Коди причин моделі → лише з `ПРИЧИНИ`, без повторів, не більше `_ПРИЧИН_МАКС`, за якими стоїть факт входу."""
    вих = []
    for к in (сирі if isinstance(сирі, list) else []):
        к = str(к).strip()
        if к not in ПРИЧИНИ:
            if к:
                відхилено.append("reason_outside_list:%s · taken=none" % к)
            continue
        if к in вих:
            continue
        правда, факт = ЗВІРКА_ПРИЧИН[к](ч, обране, пер)
        if правда:
            вих.append(к)
        else:
            відхилено.append("reason_not_in_data:%s · %s · taken=none" % (к, факт))
    return вих[:_ПРИЧИН_МАКС]


def _відтінок(L):
    return "light" if L >= 68 else ("dark" if L <= 32 else None)


def прийняти(вхід, відповідь=None, без_моделі=None, промпт_кроку_1=None):
    """Крок 2: відповідь моделі (або її брак) → вибір, який можна нести в пул, із вироком судді.

    Кожна частина судиться окремо: що обрала вона — її; що стилістка назвала з переліку — її; решта — «не обрано»
    (`code_rank`: ні вона, ні стилістка). `вибір.схема` / `вибір.вибір_кольору` — те, що показ кладе в `запити`."""
    import протокол as ПР
    import схема_відповіді as СВ

    її = _її(вхід)
    лишила = що_лишила(її)
    потрібен_акцент = _лишила_акцент(її)
    if not лишила and not потрібен_акцент:
        вона = {ч: ХТО_ВОНА for ч in ЧАСТИНИ}
        return {"вибір": _вибір(її, її["схема"], None, її["сім_я_акценту"], її["гама"], вона, {}, її["місце_акценту"]),
                "лишила": [], "знахідки": [],
                "відхилено": [], "без_моделі": None, "повідомлення": None}
    пер = перелік(вхід)
    відхилено = []
    чому_код = "no_model" if без_моделі is not None else None
    об = None
    if без_моделі is None:
        схема_відп = СВ.СХЕМИ_ВІДПОВІДІ["ВИБІР_ПАЛІТРИ"]
        об, чому_не, _ = схема_відп.прочитати(str(відповідь or ""), треба=tuple(ч for ч in лишила if ч in ("scheme", "base")))
        if not isinstance(об, dict) and промпт_кроку_1:
            return {"промпт_повтору": схема_відп.промпт_повтору(промпт_кроку_1, чому_не), "причина": чому_не}
        if not isinstance(об, dict):
            без_моделі, чому_код = "unreadable(%s)" % (чому_не or ПР.ПРИЧИНА_НЕМАЄ_JSON), "unreadable"
    об = об if isinstance(об, dict) else {}
    обрала, причини = {}, {}

    # СХЕМА
    схема = її["схема"] if її["схема"] in _НА_ДРОТІ else None
    if "scheme" not in лишила:
        обрала["scheme"] = ХТО_ВОНА
    elif без_моделі is None:
        код = _З_ДРОТУ.get(str(об.get("scheme") or "").strip())
        if код:
            схема, обрала["scheme"] = код, ХТО_СТИЛІСТКА
        else:
            відхилено.append("scheme_outside_list:%s · taken=none" % (об.get("scheme") or "none"))
    обрала.setdefault("scheme", ХТО_КОД)

    # ОСНОВА
    основа = None
    if "base" in лишила and без_моделі is None:
        код = str(об.get("base") or "").strip()
        блок = next((о for о in пер["основи"] if о["id"] == код), None)
        if блок is None:
            відхилено.append("base_outside_list:%s · taken=none" % (код or "none"))
        elif (блок["neutral"] and схема not in (None, "нейтрали+акцент", _ТОНАЛЬНА)):
            відхилено.append("neutral_base_outside_scheme:%s · %s · taken=none" % (код, _НА_ДРОТІ[схема]))
        elif not блок["neutral"] and not блок["families"]:
            відхилено.append("base_without_hue:%s · taken=none" % код)
        else:
            основа = блок
            обрала["base"] = ХТО_СТИЛІСТКА
            причини["base"] = _причини(об.get("base_reasons"), "base", блок, пер, відхилено)
    обрала.setdefault("base", ХТО_ВОНА if "base" not in лишила else ХТО_КОД)

    # СІМ'Я АКЦЕНТУ (лише «нейтралі + акцент»)
    сім_я = її["сім_я_акценту"]
    if схема == "нейтрали+акцент" and not сім_я and без_моделі is None:
        код = str(об.get("accent") or "").strip()
        if код in _СІМ_Ї:
            сім_я = код
            обрала["accent"] = ХТО_СТИЛІСТКА
        else:
            відхилено.append("accent_outside_list:%s · taken=none" % (код or "none"))
    elif сім_я:
        обрала["accent"] = ХТО_ВОНА

    # Причини схеми судяться за сім'ями, які вона несе: основи й акценту (K-PAL-02: очі — сім'я акценту чи основи)
    if обрала.get("scheme") == ХТО_СТИЛІСТКА:
        несе = set(основа["families"] if основа else ()) | ({сім_я} if сім_я else set())
        причини["scheme"] = _причини(об.get("scheme_reasons"), "scheme", {"families": sorted(несе)}, пер, відхилено)

    # ГАМА: колір основи несе свою смугу; нейтраль лишає гаму стилістці; без вибору — «не обрано»
    гама = її["гама"]
    if гама:
        обрала["saturation"] = ХТО_ВОНА
    elif основа is not None and основа["saturation"] != "any":
        гама, обрала["saturation"] = ГАМИ[основа["saturation"]], ХТО_СТИЛІСТКА
    elif "saturation" in лишила and без_моделі is None and ГАМИ.get(str(об.get("saturation") or "").strip()):
        гама, обрала["saturation"] = ГАМИ[str(об["saturation"]).strip()], ХТО_СТИЛІСТКА
    else:
        обрала["saturation"] = ХТО_КОД

    місце = її["місце_акценту"]
    if без_моделі is None and not місце and str(об.get("accent_place") or "").strip():
        з_відповіді = str(об["accent_place"]).strip()
        from паспорт_поля import ПОЛЯ_ПАСПОРТА
        if з_відповіді in ПОЛЯ_ПАСПОРТА["місце_акценту"]["значення"]:
            місце = з_відповіді
        else:
            відхилено.append("accent_place_outside_list:%s · taken=none" % з_відповіді)
    вибір = _вибір(її, схема, основа, сім_я, гама, обрала, причини, місце)
    return {"вибір": вибір, "лишила": лишила, "знахідки": [], "відхилено": відхилено, "без_моделі": без_моделі,
            "повідомлення": повідомлення(схема, основа, гама, обрала, причини, лишила, сім_я,
                                         чому_код or ("outside_list" if відхилено else None), місце,
                                         (пер.get("випадок") or {}).get("jewelry"))}


def _вибір(її, схема, основа, сім_я, гама, обрала, причини, місце):
    вк = dict(її["вк"])
    if основа is not None:
        вк.update(база=основа["id"], база_hex=ВІДТІНКИ[основа["id"]]["hex"], база_назва=ВІДТІНКИ[основа["id"]]["uk"],
                  база_тип="нейтраль" if основа["neutral"] else "колір", база_стилістки=True)
    if обрала.get("saturation") == ХТО_СТИЛІСТКА and гама:
        вк["насиченість"] = гама
    return {"схема": схема or її["схема"], "вибір_кольору": вк or None, "гама": гама, "обрала": обрала,
            "причини": причини, "місце_акценту": місце, "сім_я_акценту": сім_я}


def повідомлення(схема, основа, гама, обрала, причини, лишила, сім_я=None, чому_код=None, місце=None, метал_прикрас=None):
    """Рядок на екрані «Палітра» заявами про те, що вона лишила стилістці: що обрала стилістка й чому; чого не
    обрала — чесно. Речення пише мовна модель із заяв; без заяв рядка нема."""
    import внутрішня_мова as ВМ

    назва = str(схема or "").replace("_", " ")
    заяви = []
    if "scheme" in лишила:
        if обрала.get("scheme") == ХТО_СТИЛІСТКА:
            заяви += [ВМ.заява("stylist_chose_scheme", scheme=_НА_ДРОТІ.get(схема, назва), part="scheme")] + \
                     [ВМ.заява(к, part="scheme", choice="stylist", source="model") for к in причини.get("scheme") or []]
        else:
            заяви.append(ВМ.заява("stylist_did_not_choose", part="scheme", why=(чому_код or "no_model")))
    if "base" in лишила:
        if обрала.get("base") == ХТО_СТИЛІСТКА and основа is not None:
            з = {"base": ВІДТІНКИ[основа["id"]]["uk"]}
            if _відтінок(основа["lightness"]):
                з["shade"] = _відтінок(основа["lightness"])
            заяви += [ВМ.заява("stylist_chose_base", part="base", **з)] + \
                     [ВМ.заява(к, part="base", choice="stylist", source="model") for к in причини.get("base") or []]
        else:
            заяви.append(ВМ.заява("stylist_did_not_choose", part="base", why=(чому_код or "no_model")))
    if "saturation" in лишила and обрала.get("saturation") == ХТО_СТИЛІСТКА and (основа is None or основа["neutral"]):
        заяви.append(ВМ.заява("stylist_chose_saturation", part="saturation", saturation=_ГАМА_КОД.get(гама, гама)))
    from паспорт_поля import ПОЛЯ_ПАСПОРТА
    місця = ПОЛЯ_ПАСПОРТА["місце_акценту"]["значення"]
    if заяви and місце in місця and ХТО_СТИЛІСТКА in обрала.values():
        значення = {"accent_in": місце}
        if місце == "jewellery" and метал_прикрас in МЕТАЛИ_ПРИКРАС:
            значення["jewellery_metal"] = str(метал_прикрас)
        заяви.append(ВМ.заява("stylist_accent_place", part="scheme", **значення))
    if not заяви:
        return None
    вид = "palette_stylist_choice" if ХТО_СТИЛІСТКА in обрала.values() else "palette_default_scheme"
    return ВМ.повідомлення(вид, *(заяви + [ВМ.заява("choose_another_if_wants")]))


def вибір_палітри(вхід):
    """Ендпойнт: без відповіді — крок 1, з `відповідь_моделі`/`без_моделі` — крок 2."""
    d = json.loads(вхід) if isinstance(вхід, str) else (вхід or {})
    if d.get("відповідь_моделі") is not None or d.get("без_моделі") is not None:
        return прийняти(d, d.get("відповідь_моделі"), d.get("без_моделі"), d.get("промпт"))
    return промпт(d)
