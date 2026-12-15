"""Вибір палітри дня наново (#6213): стилістка обирає схему, основу, сім'ю акценту, гаму й місце акценту за людиною й днем.

Двокрокова розмова, як доти: крок 1 — промпт (`промпт`), крок 2 — приймання відповіді (`прийняти`). Код тут не вибирає
й не ранжує: він дає стилістці факти й закриті переліки, а звіряє лише те, що можна точно перевірити.

ЛЮДИНА — відомі риси з джерелом і певністю: очі, волосся, шкіра (сім'я тону за визначенням `кольори_схеми`,
світлота, хрома), підтон, осі світлоти й ясності (R-MUN-05), метал (K-PAL-11: теплий — золото, холодний — срібло,
нейтральний — обидва; її слово перебиває — підтон уже читає його). Рівнів контрасту, «щілин» і вікон людини нема:
корпус лишає ці правила прогалинами. Сім'я очей іде першою кандидаткою на акцент (K-PAL-02, K-PAL-06) — як
порядок підказки, а не відсів.

ДЕНЬ — той самий `case` і `day`, що в запитах складання (`запит._випадок`, `запит._день`), з `not_said`.

СХЕМИ — п'ять схем K-COL-03 у порядку надійності корпусу (`кольори_схеми.СХЕМИ`), без рангу, ваги й нотаток коду.
ОСНОВИ — блоки словника відтінків (`дані/відтінки.json`): код блоку, українська назва, сім'я тону, світлота, гама й
позначка нейтралі (K-COL-06), без «fit» і рангу. СІМ'Ї АКЦЕНТУ — вісім сімей кола художника.

ЩО ВОНА САМА СКАЗАЛА — її: схема, основа, гама, сім'я акценту, місце акценту стоять у `fixed`, вибір цього не міняє.
ЩО СТИЛІСТКА НЕ ДАЛА — «не обрано» (`обрала = code_rank`: ні вона, ні стилістка). План дня бере лише відомі частини."""
import json

from колір_простір_перетворення import hx, lch

from ядро import кольори_схеми as кс
from ядро.відтінки import ВІДТІНКИ

ХТО_ВОНА, ХТО_СТИЛІСТКА, ХТО_КОД = "her", "stylist", "code_rank"
ЧАСТИНИ = ("scheme", "base", "saturation")

# Кожна причина має звірку з фактом входу (`ЗВІРКА_ПРИЧИН`): знята — у `відхилено`.
ПРИЧИНИ = {
    "why_her_eyes": "echoes a colour family of her eyes in the base or accent",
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
ГАМИ = кс.ГАМИ
_ГАМА_КОД = кс.КОД_ГАМИ
_МЕТАЛИ = {"warm": ("gold",), "cool": ("silver",), "neutral": ("gold", "silver")}
МЕТАЛИ_ПРИКРАС = ("gold", "silver")
_НА_ДРОТІ = {"нейтрали+акцент": "neutrals_plus_accent", "тональна": "tonal", "аналогова": "analogous",
             "приглушена_комплементарна": "muted_complementary", "тріада": "triad"}
_З_ДРОТУ = {v: k for k, v in _НА_ДРОТІ.items()}
assert set(_НА_ДРОТІ) == set(кс.СХЕМИ)
_НЕМА = (None, "", [], {}, "unknown", "невідомо", "not_said")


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
        L, C, h = значення["L"], значення["C"], значення.get("h")
        сім_ї = кс.сім_ї_тону(h) if h is not None and C >= кс.ВОРОТА_ТОНУ else ()
        дріт.update(families=sorted(сім_ї), lightness=round(L), chroma=round(C))
    elif оцінка := ознака.get("оцінка"):
        сім_я = кс.сім_я_родини(оцінка["сім_я"])
        if сім_я in кс.СІМ_Ї or сім_я is None:
            дріт["families"] = [сім_я] if сім_я else []
    elif ознака.get("оцінка_hex"):
        дріт["families"] = list(_сім_ї_lab(hx(ознака["оцінка_hex"])))
    return дріт


def _спостереження(колорит, поле, вісь):
    """Походження належить окремому полю. Уточнення однієї риси не підтверджує сусідні."""
    from колорит_коду import ДОВІРА_ОСЕЙ

    значення = колорит["поля"].get(поле)
    if значення is None:
        return None
    її = поле in (колорит.get("слово") or ())
    return {"value": значення, "source": "self_report" if її else "model_code",
            "status": "self_report" if її else "estimate",
            "confidence": 1.0 if її else ДОВІРА_ОСЕЙ[вісь]}


def особа(F, самозвіт=None):
    """Один портрет для вибору палітри, складання, примірки й опису. Тема 2, П1.

    Зберігаємо глибину кожної риси окремо. Середнє за довільним набором доступних
    рис не встановлює класу жінки або сили контрасту.
    """
    from face_features import колорит, ознаки, підтон_палітри, походження_на_дріт
    from внутрішня_мова import МЕТАЛ, ТЕМПЕРАТУРА

    вих = {к: _риса(F, назва) for к, назва in (("eyes", "очі"), ("hair", "волосся"), ("skin", "шкіра"))}
    бік = ознаки(F)["бік_очей"]["бік"]
    вих["eyes"]["yellow_blue"] = "yellow" if бік > 0 else "blue" if бік < 0 else "none"
    підтон = підтон_палітри(F, самозвіт=самозвіт)
    клас = ТЕМПЕРАТУРА.get(підтон.get("клас"), "not_asserted")
    вих["undertone"] = {"class": клас, **походження_на_дріт(підтон)}
    if коди := колорит(F):
        if "skin_undertone" in коди["поля"] and not підтон["доступно"]:
            # Слабку оцінку коду зору не перетворюємо на hex-вимір чи нейтральний підтон.
            вих["undertone"]["source"] = "model_code"
        for риса, ключ in (("eyes", "eye_depth"), ("skin", "skin_depth"), ("hair", "hair_depth")):
            if запис := _спостереження(коди, ключ, "value"):
                вих[риса]["depth"] = запис
        if ясність := _спостереження(коди, "clarity", "chroma"):
            вих["clarity"] = ясність
    названий_метал = МЕТАЛ.get((самозвіт or {}).get("метал"))
    if названий_метал:
        вих["metal"] = list(МЕТАЛИ_ПРИКРАС) if названий_метал == "gold_and_silver" else [названий_метал]
    elif клас in _МЕТАЛИ and підтон.get("доступно"):
        вих["metal"] = list(_МЕТАЛИ[клас])
    return вих


def схеми():
    """П'ять схем K-COL-03 у порядку надійності корпусу — кодами, без рангу."""
    return [_НА_ДРОТІ[с] for с in кс.СХЕМИ]


def _гама_дротом(код):
    """Повертає слово гами зі словника або `any` для блоку без гами."""
    гама = кс.гама_коду(код)
    return "any" if гама is None else _ГАМА_КОД[гама]


def блок_дротом(код):
    """Блок словника → дріт основи: код (він і є англійською назвою блоку), сім'я (порожньо — тону нема), світлота, гама,
    нейтраль (K-COL-06); українська назва — у словнику, на дріт моделі не йде."""
    блок = ВІДТІНКИ[код]
    сім_ї = tuple(sorted(кс.тони_блоку(код)))
    return {"id": код, "families": list(сім_ї), "lightness": round(блок["lab"][0]),
            "saturation": _гама_дротом(код),
            "neutral": кс.нейтраль_коду(код).роль == "так"}


def _перешкода_основі(блок, схема, гама):
    """Роль у K-COL-03 і K-PAL-06 перевіряємо за тими ж ознаками блоку, які читає пул.

    Лише для основи, яку обирає стилістка. Її власний колір має окреме авторство
    й у схемі нейтралей може задавати акцент. Нейтраль K-COL-06 може мати тон.
    """
    if схема == кс.СХЕМА_АКЦЕНТ and not блок["neutral"]:
        return "accent_scheme_requires_neutral_base"
    if not блок["families"]:
        if not блок["neutral"]:
            return "base_without_hue"
        if схема and схема not in (кс.СХЕМА_АКЦЕНТ, "тональна"):
            return "neutral_base_outside_scheme"
    смуга = _ГАМА_КОД.get(гама)
    if смуга and not блок["neutral"] and блок["saturation"] != смуга:
        return "base_outside_saturation"
    return None


def основи(гама=None, схема=None):
    """До відповіді відомі лише ті частини плану, які задала жінка."""
    return [блок for код in ВІДТІНКИ if not _перешкода_основі(блок := блок_дротом(код), схема, гама)]


def _її(вхід):
    """Що обрала вона: схема, основа (hex), гама, сім'я акценту, місце акценту; решта — стилістці."""
    from ядро.палітра_дня import акцент_вибору, обраний_hex, основа_вибору

    from автор_палітри import чинний_вибір

    вк = чинний_вибір(вхід.get("вибір_кольору"))
    схема = str(вхід.get("схема") or "").strip() or None
    основа = обраний_hex(вк)
    барва = основа_вибору(вк) if основа not in _НЕМА else None
    акцент = акцент_вибору(вк, барва) if схема in _НЕМА or схема == кс.СХЕМА_АКЦЕНТ else ()
    гама = вк.get("насиченість")
    сім_я = вхід.get("сім_я_акценту")
    місце = вхід.get("місце_акценту")
    return {"схема": None if схема in _НЕМА else схема, "база_hex": None if основа in _НЕМА else основа,
            "база_назва": вк.get("база_назва"), "гама": None if гама in _НЕМА else гама,
            "сім_я_акценту": сім_я if сім_я in кс.СІМ_Ї else None, "місце_акценту": None if місце in _НЕМА else місце,
            "барва": барва, "акцент_чипа": акцент, "вк": вк, "автори": dict(вк.get("обрала") or {})}


def _що_лишила(її):
    """Які частини вона лишила стилістці: підмножина `ЧАСТИНИ`."""
    лишила = []
    if not її["схема"]:
        лишила.append("scheme")
    if not її["база_hex"]:
        лишила.append("base")
    if not її["гама"]:
        лишила.append("saturation")
    return лишила


def треба_обрати(вхід):
    """Чи лишила жінка вибір схеми, основи, гами або сім'ї єдиного акценту."""
    return _потрібен_вибір(_її(вхід))


def _потрібен_вибір(її):
    return bool(_що_лишила(її) or (її["схема"] == кс.СХЕМА_АКЦЕНТ
                                  and not (її["акцент_чипа"] or її["сім_я_акценту"])))


def _основа_її_дротом(її):
    """Для обраного блоку зберігає сім’ї та координати словника. Довільний колір вимірює за hex."""
    блок = її["барва"]["блок"]
    lab = ВІДТІНКИ[блок]["lab"] if блок else hx(її["база_hex"])
    сім_ї = sorted(кс.тони_блоку(блок)) if блок else list(_сім_ї_lab(lab))
    return {"colour": її["база_назва"] or її["база_hex"], "families": сім_ї,
            "lightness": round(lab[0]), "chroma": round(lch(tuple(lab))[1])}


def _значення_ядра(факти):
    """Знімає обгортку походження для звірки причин, зберігає лише відомі значення."""
    дані = {к: (ф.get("value", ф) if isinstance(ф, dict) else ф) for к, ф in факти.items()}
    return {к: ф for к, ф in дані.items() if ф not in _НЕМА}


def _випадок_і_день(вхід):
    """Повертає `case` і `day` з `Ситуації` з походженням і `not_said`."""
    контекст = вхід.get("контекст_ядра") or {}
    return tuple(контекст.get(к) or {} for к in ("case", "day"))


def _fixed(її):
    """Переносить названі нею частини вибору на дріт моделі."""
    фіксоване = {}
    if її["схема"] and її["схема"] in _НА_ДРОТІ:
        фіксоване["scheme"] = _НА_ДРОТІ[її["схема"]]
    if її["база_hex"]:
        колір = _основа_її_дротом(її)
        if not її["акцент_чипа"]:
            фіксоване["base"] = колір
        elif її["схема"] == кс.СХЕМА_АКЦЕНТ:
            фіксоване["accent_colour"] = колір
        else:
            фіксоване["colour"] = dict(колір, role_in_neutrals_plus_accent="accent")
    if її["гама"]:
        фіксоване["saturation"] = _ГАМА_КОД.get(її["гама"], її["гама"])
    if її["сім_я_акценту"] and not її["акцент_чипа"]:
        фіксоване["accent"] = її["сім_я_акценту"]
    if її["місце_акценту"]:
        фіксоване["accent_place"] = її["місце_акценту"]
    return фіксоване


def перелік(вхід):
    """Усе, з чого складено крок 1 і чим судить крок 2: людина, день, схеми, основи, її вже обране."""
    from ядро.палітра_дня import _колір_профілю
    from портрет_вхід import features, нормалізувати_вхід, самозвіт

    її = _її(вхід)
    д, повний = _колір_профілю({"колір": {**вхід, "кільце": вхід.get("очі_кільце")}})
    риси = features(д, неповний_портрет=not повний)[0]
    випадок, день = _випадок_і_день(вхід)
    портрет = особа(риси, самозвіт(нормалізувати_вхід(вхід)))
    очі = портрет["eyes"].get("families") or ()
    сім_ї = sorted(кс.СІМ_Ї, key=lambda сім_я: сім_я not in очі)
    return {"її": її, "особа": портрет, "випадок": випадок, "день": день, "схеми": схеми(),
            "основи": основи(її["гама"], її["схема"]), "сім_ї": сім_ї}


# ── КРОК 1: ПРОМПТ ──────────────────────────────────────────────────────────
def _оголошення():
    """Дає стилістці факти, корпусні підказки й форму її вибору."""
    import збирач_промптів as ЗП
    import спільні_вимоги as ВИМ
    from паспорт_поля import ПОЛЯ_ПАСПОРТА

    місця = ПОЛЯ_ПАСПОРТА["місце_акценту"]["значення"]
    return ЗП.Оголошення(
        задача="вибір_палітри",
        роль=ВИМ.РОЛЬ_ЗАСТОСУНКУ + " Choose the parts of today's palette she left to you.",
        вхід=(
            ЗП.Поле("person", "her colouring: for eyes, hair and skin — colour family (the families of the "
                              "artist's colour wheel; empty: no hue), lightness L* 0-100, chroma C*, source and "
                              "confidence. Withheld values are unknown. Estimates, including estimate_hex from vision, "
                              "carry their own source and confidence. The portrait also gives her undertone class, "
                              "reported depth of each feature, clarity, iris direction when known and suitable "
                              "metals",
                    треба=True),
            ЗП.Поле("case", "her words, wishes, refusals, intent, jewellery and makeup for today, with their sources. "
                            "For not_said, she left this to your judgment. Treat unknown facts as missing evidence"),
            ЗП.Поле("day", "the occasion and stages of her day, weather, season, light and dress code with their sources"),
            ЗП.Поле("schemes", "the five colour schemes, in the corpus order of reliability: the first is the most "
                               "reliable", треба=True),
            ЗП.Поле("bases", "base colours (the main colour of the look): id (the ISCC-NBS colour block, its English "
                             "name), families (the hue families of the wheel; empty: no hue), lightness L* 0-100, "
                             "saturation band from the block name (any: ungraded), \"neutral\" — true for the neutrals "
                             "of the corpus, including named neutrals with a hue family",
                    треба=True),
            ЗП.Поле("accent_families", "hue families for the accent of neutrals_plus_accent"),
            ЗП.Поле("fixed", "her choices of scheme, colour, saturation, accent family or accent place and their sources",
                    "keep; build around them",
                    без="No fixed constraints."),
            ЗП.Поле("reason_codes", "the only codes you may give as reasons, with their meaning", треба=True),
        ),
        правила=(
            "Choose only fields she left to you. Use one scheme from schemes, one base from bases, a saturation band, "
            "and a family from accent_families for neutrals_plus_accent. Give an accent place if you can decide it. "
            "Omit a field or use null when you leave it undecided. Keep every choice in fixed.",
            "Keep fixed.accent_colour as the single accent. For fixed.colour use its stated role in "
            "neutrals_plus_accent and use it as the base in any other scheme. The families of one fixed accent "
            "describe the same colour. Leave its family unchanged and keep the supporting colours neutral.",
            "Weigh her colouring along with the occasion, intent, weather, light and what she told you. Treat not_said "
            "as an invitation to decide from the rest of her day. Give why_her_words only for an actual request she made.",
            "Use the scheme order as guidance. Eyes can echo in an accent, hair in a neutral, and skin in her white. "
            "For neutrals_plus_accent choose a base marked neutral. Pick the single accent family separately. "
            "Consider the eye families first and keep the other families available.",
            "At conversational distance, lighter eyes point towards cooler, lighter and softer clothing colours. Darker "
            "eyes point towards warmer, deeper and more saturated colours. Treat these as directions, using only iris "
            "evidence she has. A tan changes surface colour and leaves her undertone unchanged. Use current hair "
            "colour after dye or greying. Achromatic grey can guide lightness and serve as a neutral.",
            "Consider the lightness of skin, hair and eyes together. Keep uncertain or incomplete contrast open. "
            "Use each feature with its own source and confidence. Leave missing traits open and use "
            "each portrait estimate with its stated certainty. Keep the palette free of personal colour seasons.",
            "For jewellery, warm colouring suggests gold, cool colouring suggests silver, and neutral supports either. "
            "Follow her stated choice of metal when she gave one. Use the makeup stated for the day; on a large garment "
            "avoid repeating the exact makeup colour unless it is a deliberate stylistic choice.",
            "Neutrals are available in every saturation band. Use a base with a hue family for an analogous, "
            "complementary or triadic scheme. A base without a hue family can be used with tonal or neutrals_plus_accent.",
            "Choose saturation for the day separately from the base block. Choose a base in the selected band when "
            "it is a coloured base and she left both choices open.",
        ),
        вихід="PALETTE_CHOICE",
        скелет={"scheme": "<code>", "scheme_reasons": ["<code>"], "base": "<id>", "base_reasons": ["<code>"],
                "accent": "<family>", "saturation": "muted|medium|vivid", "accent_place": "<code>"},
        поля_виходу={"scheme": "scheme code from \"schemes\"", "scheme_reasons": "reason code",
                     "base": "id from \"bases\"", "base_reasons": "reason code",
                     "accent": "family from \"accent_families\"; only with neutrals_plus_accent",
                     "saturation": "band of the look's colours",
                     "accent_place": "where the accent is: %s; omit if unsure" % ", ".join(місця)},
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
        for ключ in ("base", "colour", "accent_colour"):
            if ключ in фіксоване:
                автори[ключ] = автор_палітри(її["вк"], "base") or СТ.НЕВІДОМО
        фіксоване["sources"] = {к: походження_автора(автори.get(к, СТ.НЕВІДОМО)) for к in фіксоване}
    день = пер["день"] or None
    return dict(person=пер["особа"], case=пер["випадок"] or None, **({"day": день} if день else {}),
                schemes=пер["схеми"], bases=пер["основи"], accent_families=пер["сім_ї"], fixed=фіксоване,
                reason_codes=dict(ПРИЧИНИ))


def промпт(вхід):
    """Крок 1: {промпт, лишила} чи `нічого`, коли вона все обрала сама."""
    import збирач_промптів as ЗП

    її = _її(вхід)
    if not треба_обрати(вхід):
        return {"нічого": True, "лишила": []}
    пер = перелік(вхід)
    return {"промпт": json.dumps(ЗП.зібрати(_оголошення(), дані_промпта(пер)), ensure_ascii=False),
            "лишила": _що_лишила(її), "схем": len(пер["схеми"]), "основ": len(пер["основи"])}


# ── КРОК 2: СУДДЯ ───────────────────────────────────────────────────────────
def _назване_у(слова, *ключі):
    """Перевіряє, чи бодай одне з полів має названий факт."""
    return any((слова or {}).get(к) not in _НЕМА for к in ключі)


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
        _назване_у(пер.get("випадок"), "wishes", "refusals", "her_words", "wish_quotes", "field_quotes", "goal_words",
                  "intent_words"),
        "her_words=none"),
}
assert set(ЗВІРКА_ПРИЧИН) == set(ПРИЧИНИ)


def _причини(сирі, ч, обране, пер, відхилено):
    """Залишає унікальні коди причин, за якими стоїть факт входу."""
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
    return вих


def прийняти(вхід, відповідь=None, без_моделі=None, промпт_кроку_1=None):
    """Крок 2: відповідь моделі (або її брак) → вибір, який можна нести в пул, із вироком судді.

    Кожна частина судиться окремо: що обрала вона — її; що стилістка назвала з переліку — її; решта — «не обрано»
    (`code_rank`: ні вона, ні стилістка). `вибір.схема` / `вибір.вибір_кольору` — те, що показ кладе в `запити`."""
    import протокол as ПР
    import схема_відповіді as СВ

    її = _її(вхід)
    лишила = _що_лишила(її)
    if not _потрібен_вибір(її):
        вона = {ч: ХТО_ВОНА for ч in ЧАСТИНИ}
        сім_я = її["сім_я_акценту"]
        if акцент := її["акцент_чипа"]:
            вона["accent"] = ХТО_ВОНА
            сім_я = акцент[0] if len(акцент) == 1 else None
        return {"вибір": _вибір(її, її["схема"], None, сім_я, її["гама"], вона, {}, її["місце_акценту"]),
                "лишила": [], "знахідки": [],
                "відхилено": [], "без_моделі": None, "повідомлення": None}
    пер = перелік(вхід)
    пер["випадок"] = _значення_ядра(пер["випадок"])
    пер["день"] = _значення_ядра(пер["день"])
    відхилено = []
    чому_код = "no_model" if без_моделі is not None else None
    об = None
    if без_моделі is None:
        схема_відп = СВ.СХЕМИ_ВІДПОВІДІ["ВИБІР_ПАЛІТРИ"]
        об, чому_не, _ = схема_відп.прочитати(str(відповідь or ""))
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
    elif об.get("scheme"):
        код = _З_ДРОТУ.get(str(об.get("scheme") or "").strip())
        if код:
            схема, обрала["scheme"] = код, ХТО_СТИЛІСТКА
        else:
            відхилено.append("scheme_outside_list:%s · taken=none" % (об.get("scheme") or "none"))
    обрала.setdefault("scheme", ХТО_КОД)

    # ГАМА — окремий вибір жінки чи стилістки.
    гама = її["гама"]
    if гама:
        обрала["saturation"] = ХТО_ВОНА
    else:
        код = str(об.get("saturation") or "").strip()
        гама = ГАМИ.get(код)
        обрала["saturation"] = ХТО_СТИЛІСТКА if гама else ХТО_КОД
        if код and гама is None:
            відхилено.append("saturation_outside_list:%s · taken=none" % код)

    # ОСНОВА
    основа = None
    if "base" in лишила and об.get("base"):
        код = str(об.get("base") or "").strip()
        блок = next((о for о in пер["основи"] if о["id"] == код), None)
        if блок is None:
            відхилено.append("base_outside_list:%s · taken=none" % (код or "none"))
        elif причина := _перешкода_основі(блок, схема, гама):
            відхилено.append(f"{причина}:{код} · taken=none")
        else:
            основа = блок
            обрала["base"] = ХТО_СТИЛІСТКА
            причини["base"] = _причини(об.get("base_reasons"), "base", блок, пер, відхилено)
    обрала.setdefault("base", ХТО_ВОНА if "base" not in лишила else ХТО_КОД)

    # СІМ'Я АКЦЕНТУ (лише «нейтралі + акцент»)
    сім_я = її["сім_я_акценту"]
    if схема == кс.СХЕМА_АКЦЕНТ and (акцент := її["акцент_чипа"]):
        сім_я = акцент[0] if len(акцент) == 1 else None
        обрала["accent"] = ХТО_ВОНА
        if об.get("accent") and об["accent"] not in акцент:
            відхилено.append("accent_conflicts_with_choice:%s · taken=her" % об["accent"])
    elif схема == кс.СХЕМА_АКЦЕНТ and not сім_я and об.get("accent"):
        код = str(об.get("accent") or "").strip()
        if код in кс.СІМ_Ї:
            сім_я = код
            обрала["accent"] = ХТО_СТИЛІСТКА
        else:
            відхилено.append("accent_outside_list:%s · taken=none" % (код or "none"))
    elif сім_я:
        обрала["accent"] = ХТО_ВОНА

    # Причини схеми судяться за сім'ями, які вона несе: основи й акценту (K-PAL-02: очі — сім'я акценту чи основи)
    if обрала.get("scheme") == ХТО_СТИЛІСТКА:
        основа_схеми = основа or (_основа_її_дротом(її) if її["база_hex"] else {})
        несе = set(основа_схеми.get("families", ())) | ({сім_я} if сім_я else set())
        причини["scheme"] = _причини(об.get("scheme_reasons"), "scheme", {"families": sorted(несе)}, пер, відхилено)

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
            "повідомлення": повідомлення(схема, основа, гама, обрала, причини, лишила, чому_код,
                                         місце if not її["місце_акценту"] else None,
                                         (пер.get("випадок") or {}).get("jewelry"))}


def _вибір(її, схема, основа, сім_я, гама, обрала, причини, місце):
    """Вкладає прочитані частини у вибір, який читають план і показ."""
    вк = dict(її["вк"])
    if основа is not None:
        вк.pop("типова_основа", None)
        вк.pop("база_за_замовчуванням", None)
        вк.update(база=основа["id"], база_hex=ВІДТІНКИ[основа["id"]]["hex"], база_назва=ВІДТІНКИ[основа["id"]]["uk"],
                  база_тип="нейтраль" if основа["neutral"] else "колір", база_стилістки=True)
    if обрала.get("saturation") == ХТО_СТИЛІСТКА and гама:
        вк["насиченість"] = гама
        вк["обрала"] = {**її["автори"], "saturation": ХТО_СТИЛІСТКА}
    return {"схема": схема or її["схема"], "вибір_кольору": вк or None, "гама": гама, "обрала": обрала,
            "причини": причини, "місце_акценту": місце, "сім_я_акценту": сім_я}


def повідомлення(схема, основа, гама, обрала, причини, лишила, чому_код=None, місце=None, метал_прикрас=None):
    """Рядок на екрані «Палітра» заявами про те, що вона лишила стилістці: що обрала стилістка й чому; чого не
    обрала — чесно. Речення пише мовна модель із заяв; без заяв рядка нема."""
    import внутрішня_мова as ВМ

    заяви = []
    чому = {"why": чому_код} if чому_код else {}
    if "scheme" in лишила:
        if обрала.get("scheme") == ХТО_СТИЛІСТКА:
            заяви += [ВМ.заява("stylist_chose_scheme", scheme=_НА_ДРОТІ[схема], part="scheme")] + \
                     [ВМ.заява(к, part="scheme", choice="stylist", source="model") for к in причини.get("scheme") or []]
        else:
            заяви.append(ВМ.заява("stylist_did_not_choose", part="scheme", **чому))
    if "base" in лишила:
        if обрала.get("base") == ХТО_СТИЛІСТКА and основа is not None:
            заяви += [ВМ.заява("stylist_chose_base", part="base", base=ВІДТІНКИ[основа["id"]]["uk"])] + \
                     [ВМ.заява(к, part="base", choice="stylist", source="model") for к in причини.get("base") or []]
        else:
            заяви.append(ВМ.заява("stylist_did_not_choose", part="base", **чому))
    if "saturation" in лишила:
        if обрала.get("saturation") == ХТО_СТИЛІСТКА:
            заяви.append(ВМ.заява("stylist_chose_saturation", part="saturation", saturation=_ГАМА_КОД[гама]))
        else:
            заяви.append(ВМ.заява("stylist_did_not_choose", part="saturation", **чому))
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
