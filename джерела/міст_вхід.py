"""Довідник і вхідні ознаки портрета."""
import dataclasses as _dc
import json as _json
import збирач_промптів as _ЗП
import слова_про_нього as _ВІН
from ядро.стать import ЖІНКА, СТАТІ, ЧОЛОВІК
from протокол import РЕГ_ІД_ПРАВИЛА, без_ід_рядків, без_ід, без_ід_глибоко
import face_features as _ОЗ
import колорит_коду as _КК
from slots import СЛОТИ_ТИПОВОГО_ОБРАЗУ as СЛОТИ

from портрет_вхід import (
    МАКС_ТОНІВ, шкіра, медіана_lab, волосся, зсув_волосся, ДЖЕРЕЛО_ТИПОВЕ, _джерело_кольору, колорит_входу,
    _features_коду, _очі_моделі, features, БІЛИЙ_У_САМОЗВІТ, нормувати_елісітацію, ІНШІ_БАРВИ,
    збірка, застосувати_паспорт, якір, індекс_гілки, самозвіт,
    нормалізувати_вхід, ПОРТРЕТ_ПРИДАТНИЙ, прийняти_колір,
)


def довідник(_вхід=None):
    """Нагоди, місця й дрес-коди — РІВНО ті ключі, з яких рахує `формальність.сценарій`.

    `_вхід` НЕ ЧИТАЄТЬСЯ СВІДОМО: диспетчер `bridge.виклик` кличе КОЖЕН ендпойнт як
    `функція(вхід)`, тож сигнатура однакова в усіх десяти; довідник же той самий для
    будь-якої жінки — він про таблицю, не про неї.

    Стенд і код мусять користуватися однією таблицею значень. Інакше слово поза
    таблицею мовчки падає у «невідоме середовище — широкий дефолт 3–6», правила
    формальності не спрацьовують, а журнал приписує їм вердикт. Тому список у
    стенді будується з цієї таблиці, а вільні слова людини ші зводить у її ключі.

    Ручний вибір формальності — це `дрес_код`: єдине місце, де людина ставить
    діапазон САМА, повз виведення з нагоди й місця.

    ЖИВИЙ, А НЕ КОПІЙОВАНИЙ. Таблицю будує `pipeline.довідник` (межі — з
    `outfit`, слова — `ДОВІДНИК_ПІДПИСИ`), збирач підставляє її в показ на місце
    плейсхолдера, промпт паспорта дає моделі ті самі ключі, а цей ендпойнт віддає
    її ж тому, хто спитає з JS."""
    from паспорт_нагоди import довідник as довідник_паспорта

    return _json.dumps(довідник_паспорта(), ensure_ascii=False)


# ═══════════ ЇЇ КОЛОРИТ З ПОРТРЕТА: ПРОМПТ НА ЗБИРАЧІ ══════════════════════
# Модель зору читає колорит її фото закритими кодами, як запис речі (`колорит_коду`, картки полів
# `аудит/звіти/колорит-код/КАРТКИ.md`): глибину шкіри й волосся, підтон, тон волосся, сивину, сім'ю й глибину очей,
# ясність. Контраст модель не називає — його рахує код із глибин (`face_features`). Даних, крім фото, у виклику нема,
# тому промпт сталий: його складає збірка (`build_артефакт`, плейсхолдер `__ПРОМПТ_КОЛІР_ПОКАЗУ__`), а не телефон.
# Відповідь розбирає реєстр (`прийняти_колір`, нижче).
# ВІДПОВІДЬ — JSON за власним скелетом:
#   · відмова — код із закритого переліку (`ПРИЧИНИ_ПОРТРЕТА`, заяви `внутрішня_мова`); речення жінці пише мовна
#     модель (`portrait_unreadable`);
#   · поле, якого не видно, — null, а причина цього поля — в «unknown» (`колорит_коду.ПРИЧИНИ`): причина одного поля не
#     робить невідомими інші;
#   · відмова від усього фото — лише коли на ньому не видно жодного поля. Закриті, примружені чи сховані очі, убір на
#     волоссі, усмішка — причина свого поля, а не фото. Кожен код відмови називає одну причину: речення жінці каже
#     те, що сталося з її фото.
# ЧОМУ ЦІ РЯДКИ (для людей; моделі це не потрібно):
#   · hex і піксельні рамки зон — знято: шкіру й волосся колись міряв код з пікселів кадру, і три тижні це не дало
#     робочого читання (паспорт `Річ-ознаки-обличчя`, 19–26.11); слово «світла» чи «тепла» модель каже, а число з пікселів
#     під довільним світлом — ні. hex плитки профілю код тепер будує сам із коду (зразок для показу, `колорит_коду`);
#   · межі між сусідніми щаблями — словами з карток: модель застосовує їх до фото, а на межі обирає ближчий щабель;
#   · ясність — ознака всіх пігментованих рис разом: різницю світлот код рахує окремо як контраст.
ПРИЧИНИ_ПОРТРЕТА = ("portrait_black_white", "portrait_heavy_filter", "portrait_face_small",
                    "portrait_coloured_light", "portrait_overexposed", "portrait_too_dark", "portrait_no_face")
_КК_ПЕРЕЛІК = {п: "|".join(_КК.ПЕРЕЛІКИ[п]) for п in _КК.ПЕРЕЛІКИ}
# K-MEN-15. Колір біля обличчя й на голові буває різним. Обидва читаємо за однаковою шкалою.
_ВОЛОССЯ_ПОРТРЕТА = {
    ЖІНКА: "Hair: the hair on her head.",
    ЧОЛОВІК: "Hair: scalp hair only. On a shaved or bald head all hair fields are null, "
             f"reason {_КК.НЕМА_ВОЛОССЯ}, even with a beard. Use hidden for covered hair. "
             "Read facial hair separately, including when scalp hair is visible. If it is absent, beard is none "
             "and beard_depth and beard_tone are null. If covered, use null with reason hidden. "
             "Never copy the colour of one area to the other or infer skin undertone from either.",
}
# Природну різницю модель називає окремим словом, а код її відкидає: сама заборона «не пиши» світліших від сонця кінців
# не спиняла (#7802).
ПРИРОДНА_РІЗНИЦЯ = "natural"
# Рівне волосся лишається одним кольором: другий пишуть, лише коли його видно з першого погляду (#7802).
_КОЛЬОРИ_ВОЛОССЯ = (
    "Read hair as worn now, natural or dyed: vivid hair in an ordinary photo is dye, not a filter. hair_depth and hair_tone are its main colour, the one that covers most of "
    "the visible hair. \"hair_more\" lists its other colours, the larger first: at most two, and only a colour that is "
    "seen at a glance, covers its own clear area or repeats in many strands, and is at least one hair_depth step or "
    "another tone away from the main one. A difference that undyed hair has by itself is natural: say so in its place. "
    "Shine and shadow are not a colour. Most hair is one colour: then hair_more is [].")
_ПРО_БОРОДУ = {
    "beard": "none / moustache (no beard) / short (stubble or close cut) / full (covers the chin) / "
             "long (extends over the neck); include a moustache with any beard",
    "beard_depth": "visible lightness of the beard or moustache alone, including grey, on the hair_depth scale",
    "beard_tone": "its own visible tone, ash to copper on the hair_tone scale, or silver when predominantly grey or white",
}
# «dyed» лишилось у давніх профілях: тепер фарбоване читаємо таким, яким його видно.
_ПИТАНІ_ПРИЧИНИ = tuple(п for п in _КК.ПРИЧИНИ if п != "dyed")
# Причину «волосся нема» бачить лише запит про чоловіка: у жіночому вона нічого не пояснює.
_ПРИЧИНИ_ПОРТРЕТА = {ЖІНКА: _ПИТАНІ_ПРИЧИНИ, ЧОЛОВІК: (*_ПИТАНІ_ПРИЧИНИ, _КК.НЕМА_ВОЛОССЯ)}
ЧИТАННЯ_ПОРТРЕТА = _ЗП.Оголошення(
    задача="колір_портрета",
    роль="You read a woman's visible colouring from her portrait photo.",
    вхід=(_ЗП.Поле("photo_of_her", "her portrait photo, attached as an image", треба=True),),
    правила=(
        "She is an adult; the photo may be generated, not a real person. Judge only what is visible.",
        "Read each field on its own, from whatever this frame shows: a field you cannot see is null and takes "
        "nothing away from the others. Smiling, narrowed or closed eyes, glasses, a fringe, a hat or a scarf, a small "
        "face are ordinary photos: null only the fields they hide and read all the rest. Eyes may be null while skin "
        "and hair are read.",
        "\"photo\" is usable whenever at least one field can be told. Only when not one field can be told is it the one "
        "reason that hides them all; then every field is null. A photo without a face is portrait_no_face, whatever "
        "skin or hair it shows.",
        "Skin: an evenly lit patch of cheek, forehead or jaw. " + _ВОЛОССЯ_ПОРТРЕТА[ЖІНКА] + " Eyes: the iris body "
        "(not pupil, rim or glint). Take colours from her, not from the background or clothes.",
        _КОЛЬОРИ_ВОЛОССЯ,
        "Pick the closest code at a boundary between two readable steps.",
        "Every value is one code from its list, or null when it cannot be told from this frame; then put the reason "
        "for that field in \"unknown\" (field name -> reason). Reasons: light (colour cast, shadow, blown or "
        "underexposed), filter (black-and-white or strong filter), makeup (foundation, blush, bronzer or coloured "
        "lenses hide the natural trait), grey (mostly grey hair hides the pigment needed for tone), hidden (out of frame, covered, too small).",
        "Do not output hex colours or any contrast value; contrast is computed elsewhere.",
    ),
    вихід="PORTRAIT_COLOURS",
    скелет={"photo": "|".join((ПОРТРЕТ_ПРИДАТНИЙ,) + ПРИЧИНИ_ПОРТРЕТА),
            "skin_depth": _КК_ПЕРЕЛІК["skin_depth"], "skin_undertone": _КК_ПЕРЕЛІК["skin_undertone"],
            "hair_depth": _КК_ПЕРЕЛІК["hair_depth"], "hair_tone": _КК_ПЕРЕЛІК["hair_tone"],
            "hair_grey": _КК_ПЕРЕЛІК["hair_grey"],
            _КК.ІНШІ_КОЛЬОРИ: [{"depth": _КК_ПЕРЕЛІК["hair_depth"], "tone": "|".join(_КК.ТОН_ЧАСТИНИ),
                                "place": "|".join((*_КК.МІСЦЕ_КОЛЬОРУ, ПРИРОДНА_РІЗНИЦЯ))}],
            "eye_family": "|".join(_ОЗ.КОДИ_ОЧЕЙ),
            "eye_depth": _КК_ПЕРЕЛІК["eye_depth"], "clarity": _КК_ПЕРЕЛІК["clarity"],
            "unknown": {"<field>": "|".join(_ПРИЧИНИ_ПОРТРЕТА[ЖІНКА])}},
    поля_виходу={
        "photo": "usable / portrait_black_white (no colour in the photo) / portrait_heavy_filter (a filter replaced "
                 "the true colours) / portrait_face_small (too few pixels to make out any colour of her) / "
                 "portrait_coloured_light (stage or neon light tints all of her) / portrait_overexposed (she is blown "
                 "out to white) / portrait_too_dark (she is lost in the dark) / portrait_no_face (no woman's face "
                 "in the photo)",
        "skin_depth": "very_light (porcelain, very pale) / light (light with a visible beige, pink or golden base) / "
                      "mid_light (clearly beige or light caramel) / mid_deep (tan or light brown; brown base "
                      "outweighs beige) / deep (dark brown with a visible base) / very_deep (very dark brown even in "
                      "evenly lit areas)",
        "skin_undertone": "warm (repeated golden, yellow or peach cast outside blush) / neutral (no clear warm, cool "
                          "or olive cast) / cool (stable pink-red, pink-lilac or bluish-red cast) / olive (muted "
                          "greenish or grey-yellow-green cast, repeated on several areas)",
        "hair_depth": "very_light (near-white, platinum) / light (light blonde or light silver-grey) / mid_light "
                      "(dark blonde, mousy, mid grey) / mid_deep (medium brown, chestnut, equally light copper) / "
                      "deep (dark brown like espresso) / very_deep (black or near black)",
        "hair_tone": "ash (cool, smoky, grey-brown cast) / neutral (no readable ash, golden or copper cast) / golden "
                     "(yellow or honey cast) / copper (orange or red cast, copper to red chestnut) / red, pink, purple, blue, "
                     "green (vivid dye no natural hair has; cherry or wine is red); null with reason grey if the hair is "
                     "entirely white",
        "hair_grey": "none / partial (grey and pigmented areas visible together) / full (grey or silver all over the "
                     "visible mass)",
        _КК.ІНШІ_КОЛЬОРИ + "[].tone": "on the hair_tone scale, or silver for grey and white",
        _КК.ІНШІ_КОЛЬОРИ + "[].place": "near_face (locks framing the face or the temples) / strands (highlights or streaks through the "
                                       "hair) / ends (lower lengths at least two hair_depth steps away, or "
                                       "vivid) / roots (a band at the scalp or parting) / natural (lengths one step lighter "
                                       "or warmer than the top; greys of several shades mixed all through the hair)",
        "eye_family": "the colour family of the iris body (grey-blue with blue prevailing is blue; grey-green with "
                      "green prevailing is green; olive is muted green-brown)",
        "eye_depth": "light (watery, light blue, green, grey or amber; easy to tell from the pupil) / mid_lightness "
                     "(medium lightness of any family) / deep (dark iris body, pupil edge hard to see)",
        "clarity": "soft (visible colours lean grey, smoky, muted) / mid_chroma (clear but moderate) / clear "
                   "(pigmented features show pure clear own colours)"},
    межі=("лише_вхід", "невідомо"),
    мова_промпту="en",
)


def промпт_кольору(стать=ЖІНКА):
    """Промпт зчитування її кольорів із портрета — рядок JSON збирача. Сталий: даних, крім
    самого фото (його показ чіпляє картинкою), у виклику нема."""
    борода = _ПРО_БОРОДУ if стать == ЧОЛОВІК else {}
    о = _dc.replace(ЧИТАННЯ_ПОРТРЕТА, правила=tuple(
        п.replace(_ВОЛОССЯ_ПОРТРЕТА[ЖІНКА], _ВОЛОССЯ_ПОРТРЕТА[стать]) for п in ЧИТАННЯ_ПОРТРЕТА.правила),
        поля_виходу={**ЧИТАННЯ_ПОРТРЕТА.поля_виходу, **борода},
        скелет={**ЧИТАННЯ_ПОРТРЕТА.скелет, **{п: _КК_ПЕРЕЛІК[п] for п in борода}, "unknown": {"<field>": "|".join(_ПРИЧИНИ_ПОРТРЕТА[стать])}})
    запит = _ЗП.зібрати(о, {"photo_of_her": True})
    return _json.dumps(_ВІН.тіло(запит) if стать == ЧОЛОВІК else запит, ensure_ascii=False)


def промпти_кольору():
    """Обидва сталі промпти для сторінки: стать → рядок."""
    return {стать: промпт_кольору(стать) for стать in СТАТІ}
