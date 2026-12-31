"""Вибір палітри дня наново (#6213): стилістка обирає схему, основу, сім'ю акценту, гаму й місце акценту за людиною й днем.

Двокрокова розмова, як доти: крок 1 — промпт (`промпт`), крок 2 — приймання відповіді (`прийняти`). Код тут не вибирає
й не ранжує: він дає стилістці факти й закриті переліки, а звіряє лише те, що можна точно перевірити.

ЛЮДИНА — відомі риси з джерелом і певністю: очі, волосся, шкіра (сім'я тону за визначенням `кольори_схеми`,
світлота, хрома), підтон, осі світлоти й ясності (`ядро/її_барви.колорит`), метал (K-PAL-11: теплий — золото, холодний — срібло,
нейтральний — обидва; її слово перебиває — підтон уже читає його). Рівнів контрасту, «щілин» і вікон людини нема:
корпус лишає ці правила прогалинами.

ГОТОВІ ПАЛІТРИ — ті самі, що й на її екрані (`ядро/готові_палітри`), з тими самими підставами кожного кольору. Стилістка
бере одну цілою за її ід або складає свою зі схем і основ. Що назвала вона, те лишається її й у взятій палітрі.

ДЕНЬ — той самий `case` і `day`, що в запитах складання (`запит._випадок`, `запит._день`), з `not_said`.

СХЕМИ — п'ять схем K-COL-03 у порядку надійності корпусу (`кольори_схеми.СХЕМИ`), без рангу, ваги й нотаток коду.
ОСНОВИ — перелік її кольорів (K-PAL-01, `ядро/її_кольори`), той самий, що на екрані «Барви»: кожна родина в її версії та
її нейтралі; готові палітри — приклади з нього. Решта блоків — самими кодами: лише коли їх просить вона чи її день
(K-PAL-08). Портрета не досить — усі блоки. Блок словника (`дані/відтінки.json`): код, сім'я тону, світлота, гама й
позначка нейтралі (K-COL-06), без рангу. СІМ'Ї АКЦЕНТУ — вісім сімей кола художника.

ЩО ВОНА САМА СКАЗАЛА — її: схема, основа, гама, сім'я акценту, місце акценту стоять у `fixed`, вибір цього не міняє.
ЩО СТИЛІСТКА НЕ ДАЛА — «не обрано» (`обрала = code_rank`: ні вона, ні стилістка). План дня бере лише відомі частини."""
import json

from ядро.вимір_кольору import hx, lch

from ядро import кольори_схеми as кс
from ядро.відтінки import ВІДТІНКИ, звична_назва
from ядро.її_кольори import ЇїКольори
from ядро.її_барви import колорит, МЕТАЛИ_ПРИКРАС, сім_ї_lab, її_риси

ХТО_ВОНА, ХТО_СТИЛІСТКА, ХТО_КОД = "her", "stylist", "code_rank"
ЧАСТИНИ = ("scheme", "base", "saturation")
# Ролі готової палітри поза схемою, основою й гамою: їх несе профіль поруч із вибором кольору.
РОЛІ_ПАЛІТРИ = ("темне", "світле", "акцент")
_РОЛЬ_ДРОТОМ = {"основа": "base", "темне": "dark", "світле": "light", "акцент": "accent"}

# Кожна причина має звірку з фактом входу (`ЗВІРКА_ПРИЧИН`): знята — у `відхилено`.
ПРИЧИНИ = {
    "why_her_eyes": "echoes a colour family of her eyes in the base or accent",
    "why_her_undertone": "takes her established undertone into account",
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
_НА_ДРОТІ = {"нейтрали+акцент": "neutrals_plus_accent", "тональна": "tonal", "аналогова": "analogous",
             "приглушена_комплементарна": "muted_complementary", "тріада": "triad", кс.КОЛОР_БЛОК: "color_block"}
_З_ДРОТУ = {_НА_ДРОТІ[с]: с for с in кс.СХЕМИ}   # колор-блоку стилістка сама не обирає (K-PAL-07)
assert set(_НА_ДРОТІ) == set(кс.СХЕМИ_ПЛАНУ)
_НЕМА = (None, "", [], {}, "unknown", "невідомо", "not_said")


def _схемі_досить(схема, тон):
    """K-COL-03: аналогову, приглушену комплементарну й тріаду будують від тону основи; без нього вони кольорів не мають."""
    return схема in (кс.СХЕМА_АКЦЕНТ, "тональна") or bool(тон)


def схеми(її=None):
    """Схеми K-COL-03 у порядку надійності корпусу — кодами, без рангу. До основи, яку лишила вона, — лише ті, що
    на ній складаються; схему, названу нею, не чіпаємо."""
    барва = її["барва"] if її and not її["схема"] else None
    return [_НА_ДРОТІ[с] for с in кс.СХЕМИ if not барва or _схемі_досить(с, барва["тон"] is not None)]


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
        if схема and not _схемі_досить(схема, блок["families"]):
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
    автори = (вхід.get("автори") or {}).values()
    взято = схема not in _НЕМА and основа not in _НЕМА and any(хто in (ХТО_ВОНА, "conversation") for хто in автори)
    return {"взято": взято, "схема": None if схема in _НЕМА else схема, "база_hex": None if основа in _НЕМА else основа,
            "база_назва": вк.get("база_назва"), "гама": None if гама in _НЕМА else гама,
            "сім_я_акценту": сім_я if сім_я in кс.СІМ_Ї else None, "місце_акценту": None if місце in _НЕМА else місце,
            "барва": барва, "акцент_чипа": акцент, "вк": вк, "автори": dict(вк.get("обрала") or {})}


def _що_лишила(її):
    """Які частини вона лишила стилістці: підмножина `ЧАСТИНИ`. Взяла готову палітру — взяла цілою."""
    if її["взято"]:
        return []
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
    return bool(_що_лишила(її) or (not її["взято"] and її["схема"] == кс.СХЕМА_АКЦЕНТ
                                  and not (її["акцент_чипа"] or її["сім_я_акценту"])))


def _основа_її_дротом(її):
    """Для обраного блоку зберігає сім’ї та координати словника. Довільний колір вимірює за hex."""
    блок = її["барва"]["блок"]
    lab = ВІДТІНКИ[блок]["lab"] if блок else hx(її["база_hex"])
    сім_ї = sorted(кс.тони_блоку(блок)) if блок else list(сім_ї_lab(lab))
    return {"colour": її["база_назва"] or її["база_hex"], "families": сім_ї,
            "lightness": round(lab[0]), "chroma": round(lch(tuple(lab))[1])}


def _блок_її_основи(її):
    """Блок словника названої нею основи; довільний колір — найближчий блок; основи нема — None."""
    from ядро.готові_палітри import блок_кольору

    return її["барва"]["блок"] or блок_кольору(її["база_hex"]) if її["база_hex"] else None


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


def _готові_під(її, вхід):
    """Готові палітри, які не сперечаються з її схемою: під колор-блок їх не складають."""
    return [] if її["схема"] == кс.КОЛОР_БЛОК else вхід.get("готові") or []


def перелік(вхід):
    """Усе, з чого складено крок 1 і чим судить крок 2: людина, день, схеми, основи, її вже обране."""
    from ядро.її_барви import колір_профілю
    from портрет_вхід import features, нормалізувати_вхід, самозвіт

    її = _її(вхід)
    д, повний = колір_профілю({"колір": {**вхід, "кільце": вхід.get("очі_кільце")}})
    риси = features(д, неповний_портрет=not повний)[0]
    випадок, день = _випадок_і_день(вхід)
    слова = самозвіт(нормалізувати_вхід(вхід))
    портрет = колорит(риси, слова)
    без = frozenset(вхід.get("без_відтінків") or ())
    усі = [б for б in основи(її["гама"], її["схема"]) if б["id"] not in без]
    її_коди = frozenset(ЇїКольори(риси, слова).усі())
    # Її слово сильніше за вікна: у гамі, яку назвала вона, своїх барв нема — даємо всі барви цієї гами.
    барвні = [б for б in усі if not б["neutral"] and б["id"] in її_коди] or [б for б in усі if not б["neutral"]]
    свої = [б for б in усі if б["id"] in її_коди or б in барвні] if її_коди else усі
    return {"її": її, "готові": _готові_під(її, вхід), "особа": портрет, "випадок": випадок, "день": день, "схеми": схеми(її),
            "своє": вхід.get("своє") or [], "без_відтінків": без,
            "основи": свої, "інші_основи": [блок for блок in усі if блок not in свої], "вхід_вікон": (риси, слова),
            "сім_ї": [с for с in кс.СІМ_Ї if кс.можливий_акцент(с, її["гама"], без)]}


# ── КРОК 1: ПРОМПТ ──────────────────────────────────────────────────────────
def _оголошення(є_своє=False, його_основа=False):
    """Дає стилістці факти, корпусні підказки й форму її вибору. `є_своє` — у шафі є речі на цей день."""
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
                              "reported depth of each feature, clarity, iris direction when known, suitable "
                              "metals and suggested_white (the white that suits her): advice about her, not colours "
                              "of the palette. Hair marked re_measure (grey or dyed) changes with time: do not build on its "
                              "colour",
                    треба=True),
            ЗП.Поле("case", "her words, wishes, refusals, intent, jewellery and makeup for today, with their sources. "
                            "For not_said, she left this to your judgment. Treat unknown facts as missing evidence"),
            ЗП.Поле("day", "the occasion and stages of her day, weather, season, light and dress code with their sources"),
            ЗП.Поле("ready_palettes", "whole palettes already built from her colours for this day, as examples; "
                                      "she sees the same ones. For each: id, scheme, saturation, colours by role (base, "
                                      "dark, light, accent as ids of colour blocks) and why: "
                                      "which role comes from which of her traits or words, as a code from ready_reasons",
                    без="No palette could be built from what is known about her."),
            ЗП.Поле("ready_reasons", "meaning of the codes in ready_palettes"),
            ЗП.Поле("schemes", "the colour schemes open to you, in the corpus order of reliability: the first is the "
                               "most reliable", треба=True),
            ЗП.Поле("bases", "the colours that suit her, for the base (the main colour of the look): every colour family "
                             "in the version that shares her depth, clarity and undertone, and her neutrals. Without "
                             "other_bases her colouring is unknown and all colours are listed. For each: id (the ISCC-NBS colour block, its English "
                             "name), families (the hue families of the wheel; empty: no hue), lightness L* 0-100, "
                             "saturation band from the block name (any: ungraded), \"neutral\" — true for the neutrals "
                             "of the corpus, including named neutrals with a hue family",
                    треба=True),
            ЗП.Поле("other_bases", "ids of the remaining colour blocks: outside her own colouring",
                    без="Every colour is in bases."),
            ЗП.Поле("accent_families", "hue families for the accent of neutrals_plus_accent"),
            ЗП.Поле("fixed", "her choices of scheme, colour, saturation, accent family or accent place and their sources",
                    "keep; build around them",
                    без="No fixed constraints."),
            *((ЗП.Поле("her_wardrobe", "the clothes she already owns that fit this day: kind and main colours, as named in "
                                       "their photos"),) if є_своє else ()),
            ЗП.Поле("reason_codes", "the only codes you may give as reasons, with their meaning", треба=True),
        ),
        правила=(
            "Everything in bases suits her; ready_palettes are examples built from it. Weigh them against her day and her own "
            "words. When one gives this day its own mood, take it whole, not the safest one: give its id in palette, say in "
            "scheme_reasons and base_reasons why it fits, and leave scheme, base, saturation and accent null. When another "
            "of her colours serves the day better, leave palette null and build your own." if not його_основа else
            "Choose a whole ready palette by id for this day. Keep its quiet base and one accent. Leave the separate "
            "scheme, base, saturation and accent fields null.",
            *(("The looks of the day are built on her_wardrobe first. Among the palettes that suit her and this day, take the "
               "one in whose colours most of a whole look of hers already is, and order other_palettes the same way, "
               "keeping every one that suits the day. Her own words about colour come before her wardrobe.",) if є_своє else ()),
            "Take a base from other_bases only when her own words or the dress code ask for that colour. Take the accent from a "
            "family that has a coloured base in bases.",
            "In other_palettes list the ids of the other ready palettes that also suit this day, the best first. When she asks "
            "for outfits again for the same day, she gets the next one. Leave out a palette that goes against her day or words.",
            "Choose only fields she left to you. In a palette of your own use one scheme from schemes, one base, a saturation band, "
            "and a family from accent_families for neutrals_plus_accent. Give an accent place if you can decide it. "
            "Omit a field or use null when you leave it undecided. Keep every choice in fixed.",
            "Keep fixed.accent_colour as the single accent. For fixed.colour use its stated role in "
            "neutrals_plus_accent and use it as the base in any other scheme. The families of one fixed accent "
            "describe the same colour. Leave its family unchanged and keep the supporting colours neutral.",
            "Use why_her_undertone for a scheme only as context about an established undertone. In base_reasons, "
            "it requires a supported match between the base and her undertone side. Keep deliberate contrasts available.",
            "Weigh her colouring along with the occasion, intent, weather, light and what she told you. Treat not_said "
            "as an invitation to decide from the rest of her day. Give why_her_words only for an actual request she made.",
            "Use the scheme order as guidance. For neutrals_plus_accent choose a base marked neutral. Pick the single "
            "accent family separately.",
            "At conversational distance, lighter eyes point towards cooler, lighter and softer clothing colours. Darker "
            "eyes point towards warmer, deeper and more saturated colours. Treat these as directions, using only iris "
            "evidence she has. A tan changes surface colour and leaves her undertone unchanged. Use current hair "
            "colour after dye or greying. Achromatic grey can guide lightness and serve as a neutral.",
            "Consider the lightness of skin, hair and eyes together. Keep uncertain or incomplete contrast open. "
            "Use each feature with its own source and confidence. Leave missing traits open and use "
            "each portrait estimate with its stated certainty. Keep the palette free of personal colour seasons.",
            "Follow her stated choice of metal when she gave one. Use the makeup stated for the day; on a large garment "
            "avoid repeating the exact makeup colour unless it is a deliberate stylistic choice.",
            "Neutrals are available in every saturation band. Use a base with a hue family for an analogous, "
            "complementary or triadic scheme. A base without a hue family can be used with tonal or neutrals_plus_accent.",
            "Choose saturation for the day separately from the base block. Choose a base in the selected band when "
            "it is a coloured base and she left both choices open.",
        ),
        вихід="PALETTE_CHOICE",
        скелет={"palette": "<id>", "other_palettes": ["<id>"], "scheme": "<code>", "scheme_reasons": ["<code>"], "base": "<id>", "base_reasons": ["<code>"],
                "accent": "<family>", "saturation": "muted|medium|vivid", "accent_place": "<code>"},
        поля_виходу={"palette": "id from \"ready_palettes\" when you take one whole, otherwise null",
                     "other_palettes": "ids from \"ready_palettes\", without the one in palette; empty when no other suits the day",
                     "scheme": "scheme code from \"schemes\"", "scheme_reasons": "reason code",
                     "base": "id from \"bases\" or \"other_bases\"", "base_reasons": "reason code",
                     "accent": "family from \"accent_families\"; only with neutrals_plus_accent",
                     "saturation": "band of the look's colours",
                     "accent_place": "where the accent is: %s; omit if unsure" % ", ".join(місця)},
        межі=("лише_вхід",),
        мова_промпту="en",
        скелет_наприкінці=True,
    )


def _готові_дротом(готові):
    """Готові палітри й значення їхніх підстав для стилістки: коди, ід блоків і речення `ЗАЯВИ` — один раз на код."""
    import внутрішня_мова as ВМ

    from ядро.готові_палітри import підстави as підстави_набору

    вихід, підстави = [], {}
    for п in готові:
        вибір, заяви = п["вибір"], підстави_набору(п)
        підстави.update((з["code"], ВМ.ЗАЯВИ[з["code"]].replace("values.", "")) for з in заяви)
        гама = {"saturation": _ГАМА_КОД[вибір["гама"]]} if вибір.get("гама") else {}
        вихід.append({"id": п["ід"], "scheme": _НА_ДРОТІ[вибір["схема"]], **гама,
                      **{_РОЛЬ_ДРОТОМ[к["роль"]]: к["ключ"] for к in п["кольори"]},
                      "why": [{"code": з["code"], **{к: v for к, v in з["values"].items() if v}} for з in заяви]})
    return вихід, підстави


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
    from ядро.палітра_дня import білі_дротом

    день = пер["день"] or None
    готові, підстави = _готові_дротом(пер["готові"])
    білий = білі_дротом(*пер["вхід_вікон"], пер["без_відтінків"])
    return dict(ready_palettes=готові or None, ready_reasons=підстави or None, person={**пер["особа"], **білий}, case=пер["випадок"] or None, **({"day": день} if день else {}),
                schemes=пер["схеми"], bases=пер["основи"], other_bases=[блок["id"] for блок in пер["інші_основи"]] or None, accent_families=пер["сім_ї"], fixed=фіксоване,
                **({"her_wardrobe": пер["своє"]} if пер["своє"] else {}),
                reason_codes=dict(ПРИЧИНИ))


def промпт(вхід):
    """Крок 1: {промпт, лишила} чи `нічого`, коли вона все обрала сама."""
    import збирач_промптів as ЗП

    її = _її(вхід)
    if not треба_обрати(вхід):
        return {"нічого": True, "лишила": []}
    пер = перелік(вхід)
    return {"промпт": json.dumps(ЗП.зібрати(_оголошення(bool(пер["своє"]), вхід.get("його_основа")), дані_промпта(пер)), ensure_ascii=False),
            "лишила": _що_лишила(її), "схем": len(пер["схеми"]), "основ": len(пер["основи"]) + len(пер["інші_основи"])}


# ── КРОК 2: СУДДЯ ───────────────────────────────────────────────────────────
def _назване_у(слова, *ключі):
    """Перевіряє, чи бодай одне з полів має названий факт."""
    return any((слова or {}).get(к) not in _НЕМА for к in ключі)


def _факт_особи(*назви):
    def перевірка(_ч, _обране, пер):
        for назва in назви:
            риса = пер["особа"].get(назва) or {}
            if назва == "hair" and риса.get("available") is True and риса.get("families") is not None:
                return True, "person_hair=measured"
        return False, "person_%s=none" % "|".join(назви)
    return перевірка


def _очі(ч, обране, пер):
    """Причина «очі» (K-PAL-02): барва основи чи акценту повторює її очі за тим самим визначенням, що в готовій палітрі й
    на картці, — `кс.повторює_рису`. Акцент, названий лише сім'єю, барви не має: очі повторює сім'я з їхньою назвою."""
    назва, сім_ї = її_риси(пер["особа"]).get("eyes") or (None, frozenset())
    коди = [к for к in (обране.get("id"), обране.get("accent")) if к]
    сім_я = None if обране.get("accent") else обране.get("accent_family")
    так = bool(сім_ї) and (any(кс.повторює_рису(к, назва, сім_ї) for к in коди)
                           or сім_я is not None and (сім_я == назва if назва else сім_я in сім_ї))
    return так, "%s_colours=%s · eyes=%s" % (ч, ",".join([*коди, *([сім_я] if сім_я else [])]) or "none",
                                            назва or ",".join(sorted(сім_ї)) or "none")


def підстава_підтону(частина, код, особа, риси, слова):
    """Схема може врахувати відомий підтон. Для основи потрібен певний збіг її боку."""
    from колір_тон import у_боках_палітри
    from ядро.її_барви import вікна

    підтон = особа.get("undertone") or {}
    клас = підтон.get("class")
    if підтон.get("available") is not True or клас not in ("warm", "cool", "neutral", "olive"):
        return False, "person_undertone=unconfirmed"
    if частина == "scheme":
        return True, f"person_undertone={клас}"

    if код not in ВІДТІНКИ or кс.нейтраль_коду(код).роль != "ні":
        return False, f"base={код} · neutral_role"
    бік = {"warm": "тепла", "cool": "холодна"}.get(клас)
    if бік is None:
        return False, f"person_undertone={клас} · no_single_side"
    палітра = вікна(риси, слова)
    боки = tuple(палітра.вікна.get("боки_сімей") or ()) if палітра else ()
    if боки != (бік,):
        return False, "palette_undertone_side=unconfirmed"
    протилежний = "холодна" if бік == "тепла" else "тепла"
    lab = hx(ВІДТІНКИ[код]["hex"])
    свій = у_боках_палітри(lab, боки)
    інший = у_боках_палітри(lab, (протилежний,))
    return свій == "так" and інший == "ні", f"base={код} · palette_side={свій} · opposite_side={інший}"


def _підтон(частина, обране, пер):
    return підстава_підтону(частина, (обране or {}).get("id"), пер["особа"],
                            *пер.get("вхід_вікон", (None, None)))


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
    "why_her_undertone": _підтон,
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


def _взяти_готову(об, пер, відхилено):
    """(готова палітра, відповідь із її частинами): взято цілою, тож власні схема, основа, гама й акцент відповіді поруч
    із нею не діють. Гаму палітра без акценту не називає — тоді лишається гама відповіді."""
    ід = str(об.get("palette") or "").strip()
    if not ід:
        return None, об
    готова = next((п for п in пер["готові"] if п["ід"] == ід), None)
    if готова is None:
        відхилено.append("palette_outside_list:%s · taken=none" % ід)
        return None, об
    вибір = готова["вибір"]
    частини = {"scheme": _НА_ДРОТІ[вибір["схема"]], "base": вибір["база"], "accent": вибір.get("сім_я_акценту"),
               "saturation": _ГАМА_КОД[вибір["гама"]] if вибір.get("гама") else об.get("saturation")}
    відхилено.extend("part_beside_whole_palette:%s=%s · taken=palette" % (к, об[к]) for к, є in частини.items()
                     if об.get(к) and об[к] != є)
    return готова, {**об, **частини}


def прийняти(вхід, відповідь=None, без_моделі=None, промпт_кроку_1=None):
    """Крок 2: рішення на цей збір (`_рішення`) і `далі` — решта готових палітр, які стилістка назвала для цього дня, за
    її порядком: кожна — таке саме рішення. Їх беруть наступні збори (`палітра_дня.ще_не_показана`)."""
    р, решта = _рішення(вхід, відповідь, без_моделі, промпт_кроку_1)
    if решта:
        р["далі"] = [{к: інше[к] for к in ("вибір", "повідомлення")}
                     for ід in решта for інше in (_рішення(вхід, json.dumps({"palette": ід}))[0],)]
    return р


def _решта_готових(об, взята, пер, відхилено):
    """Іди готових палітр, які стилістка назвала поруч зі взятою, без повторів і без тих, яких їй не давали."""
    є, іди = {п["ід"] for п in пер["готові"]}, []
    for ід in об.get("other_palettes") or ():
        if ід not in є:
            відхилено.append("palette_outside_list:%s · taken=none" % ід)
        elif ід not in іди and ід != (взята or {}).get("ід"):
            іди.append(ід)
    return іди


def _рішення(вхід, відповідь=None, без_моделі=None, промпт_кроку_1=None):
    """(вибір, який можна нести в пул, із вироком судді; іди решти названих готових палітр).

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
                "відхилено": [], "без_моделі": None, "повідомлення": None}, ()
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
            return {"промпт_повтору": схема_відп.промпт_повтору(промпт_кроку_1, чому_не), "причина": чому_не}, ()
        if not isinstance(об, dict):
            без_моделі, чому_код = "unreadable(%s)" % (чому_не or ПР.ПРИЧИНА_НЕМАЄ_JSON), "unreadable"
    готова, об = _взяти_готову(об if isinstance(об, dict) else {}, пер, відхилено)
    if not готова and вхід.get("його_основа") and пер["готові"] and без_моделі is None:
        # K-MEN-16: зі свідомим вибором це поле не приходить. Окремі частини не підміняють його готову пару.
        ід = пер["готові"][0]["ід"]
        відхилено.append(f"whole_palette_required:K-MEN-16 · taken={ід}")
        готова, об = _взяти_готову({"palette": ід}, пер, відхилено)
    решта = _решта_готових(об, готова, пер, відхилено)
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
        блок = блок_дротом(код) if готова else next((о for о in (*пер["основи"], *пер["інші_основи"]) if о["id"] == код), None)
        if блок is None:
            відхилено.append("base_outside_list:%s · taken=none" % (код or "none"))
        elif причина := None if готова else _перешкода_основі(блок, схема, гама):   # готову перевірило ядро
            відхилено.append(f"{причина}:{код} · taken=none")
        else:
            основа = блок
            обрала["base"] = ХТО_СТИЛІСТКА
            причини["base"] = _причини(об.get("base_reasons"), "base", блок, пер, відхилено)
    обрала.setdefault("base", ХТО_ВОНА if "base" not in лишила else ХТО_КОД)
    if обрала["scheme"] == ХТО_СТИЛІСТКА and not готова:
        тон = (її["барва"] or {}).get("тон") is not None if "base" not in лишила else (основа or {}).get("families")
        if not _схемі_досить(схема, тон):
            відхилено.append("scheme_requires_base_hue:%s · taken=none" % _НА_ДРОТІ[схема])
            схема, обрала["scheme"] = None, ХТО_КОД

    # СІМ'Я АКЦЕНТУ (лише «нейтралі + акцент»)
    сім_я = її["сім_я_акценту"]
    if схема == кс.СХЕМА_АКЦЕНТ and (акцент := її["акцент_чипа"]):
        сім_я = акцент[0] if len(акцент) == 1 else None
        обрала["accent"] = ХТО_ВОНА
        if об.get("accent") and об["accent"] not in акцент:
            відхилено.append("accent_conflicts_with_choice:%s · taken=her" % об["accent"])
    elif схема == кс.СХЕМА_АКЦЕНТ and not сім_я and об.get("accent"):
        код = str(об.get("accent") or "").strip()
        if код in пер["сім_ї"] and кс.можливий_акцент(код, гама, пер["без_відтінків"]):
            сім_я = код
            обрала["accent"] = ХТО_СТИЛІСТКА
        else:
            відхилено.append("accent_outside_list:%s · taken=none" % (код or "none"))
    elif сім_я:
        обрала["accent"] = ХТО_ВОНА

    # Причини схеми судяться за барвами, які вона несе: основи й акценту (K-PAL-02: очі повторює акцент чи основа)
    if обрала.get("scheme") == ХТО_СТИЛІСТКА:
        несе = {"id": основа["id"] if основа else _блок_її_основи(її), "accent_family": сім_я,
                "accent": готова["вибір"].get("акцент") if готова else None}
        причини["scheme"] = _причини(об.get("scheme_reasons"), "scheme", несе, пер, відхилено)

    місце = її["місце_акценту"]
    if без_моделі is None and not місце and str(об.get("accent_place") or "").strip():
        з_відповіді = str(об["accent_place"]).strip()
        from паспорт_поля import ПОЛЯ_ПАСПОРТА
        if з_відповіді in ПОЛЯ_ПАСПОРТА["місце_акценту"]["значення"]:
            місце = з_відповіді
        else:
            відхилено.append("accent_place_outside_list:%s · taken=none" % з_відповіді)
    вибір = _вибір(її, схема, основа, сім_я, гама, обрала, причини, місце)
    if готова:
        вибір.update(ід_палітри=готова["ід"], палітра={р: готова["вибір"][р] for р in РОЛІ_ПАЛІТРИ if р in готова["вибір"]})
        # Колір, який назвала вона, тут акцент. Основу дала стилістка разом із палітрою, і вона йде поруч.
        if основа is None and схема == кс.СХЕМА_АКЦЕНТ and її["акцент_чипа"]:
            вибір["палітра"]["основа"] = готова["вибір"]["база"]
            обрала["base"] = ХТО_СТИЛІСТКА
    elif ХТО_СТИЛІСТКА in обрала.values():   # склала свою: за цим ідом наступний збір знає, що її вже показано
        вибір["ід_палітри"] = "-".join(["own", *(ч for ч in (_НА_ДРОТІ.get(схема), (основа or {}).get("id"), сім_я) if ч)])
    return {"вибір": вибір, "лишила": лишила, "знахідки": [], "відхилено": відхилено, "без_моделі": без_моделі,
            "повідомлення": повідомлення(схема, основа, гама, обрала, причини, лишила, чому_код,
                                         місце if not її["місце_акценту"] else None,
                                         (пер.get("випадок") or {}).get("jewelry"), готова)}, решта


def _вибір(її, схема, основа, сім_я, гама, обрала, причини, місце):
    """Вкладає прочитані частини у вибір, який читають план і показ."""
    вк = dict(її["вк"])
    if основа is not None:
        вк.pop("типова_основа", None)
        вк.pop("база_за_замовчуванням", None)
        вк.update(база=основа["id"], база_hex=ВІДТІНКИ[основа["id"]]["hex"], база_назва=звична_назва(основа["id"]),
                  база_тип="нейтраль" if основа["neutral"] else "колір", база_стилістки=True)
    if обрала.get("saturation") == ХТО_СТИЛІСТКА and гама:
        вк["насиченість"] = гама
        вк["обрала"] = {**її["автори"], "saturation": ХТО_СТИЛІСТКА}
    return {"схема": схема or її["схема"], "вибір_кольору": вк or None, "гама": гама, "обрала": обрала,
            "причини": причини, "місце_акценту": місце, "сім_я_акценту": сім_я}


def повідомлення(схема, основа, гама, обрала, причини, лишила, чому_код=None, місце=None, метал_прикрас=None,
                 готова=None):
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
            заяви += [ВМ.заява("stylist_chose_base", part="base", base=звична_назва(основа["id"]))] + \
                     [ВМ.заява(к, part="base", choice="stylist", source="model") for к in причини.get("base") or []]
        else:
            заяви.append(ВМ.заява("stylist_did_not_choose", part="base", **чому))
    if "saturation" in лишила:
        if обрала.get("saturation") == ХТО_СТИЛІСТКА:
            заяви.append(ВМ.заява("stylist_chose_saturation", part="saturation", saturation=_ГАМА_КОД[гама]))
        elif not готова:   # у взятій палітрі без акценту гами обирати нема для чого
            заяви.append(ВМ.заява("stylist_did_not_choose", part="saturation", **чому))
    from ядро.готові_палітри import підстави
    if готова and заяви:   # взяла цілою: чому саме ці основа й акцент — її риси, як і на картці палітри
        заяви += [з for з in підстави(готова) if з["values"].get("role") in ("base", "accent")]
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
