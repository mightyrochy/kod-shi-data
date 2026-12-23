"""Довідник і вхідні ознаки портрета."""
import json as _json
import збирач_промптів as _ЗП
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
#     робить невідомими інші.
# ЧОМУ ЦІ РЯДКИ (для людей; моделі це не потрібно):
#   · hex і піксельні рамки зон — знято: шкіру й волосся колись міряв код з пікселів кадру, і три тижні це не дало
#     робочого читання (паспорт `Річ-ознаки-обличчя`, 19–26.11); слово «світла» чи «тепла» модель каже, а число з пікселів
#     під довільним світлом — ні. hex плитки профілю код тепер будує сам із коду (зразок для показу, `колорит_коду`);
#   · межі між сусідніми щаблями — словами з карток: модель застосовує їх до фото, а на межі обирає ближчий щабель;
#   · ясність — ознака всіх пігментованих рис разом: різницю світлот код рахує окремо як контраст.
ПРИЧИНИ_ПОРТРЕТА = ("portrait_black_white", "portrait_face_small", "portrait_eyes_hidden",
                    "portrait_coloured_light", "portrait_overexposed")
_КК_ПЕРЕЛІК = {п: "|".join(_КК.ПЕРЕЛІКИ[п]) for п in _КК.ПЕРЕЛІКИ}
ЧИТАННЯ_ПОРТРЕТА = _ЗП.Оголошення(
    задача="колір_портрета",
    роль="You read a woman's visible colouring from her portrait photo.",
    вхід=(_ЗП.Поле("photo_of_her", "her portrait photo, attached as an image", треба=True),),
    правила=(
        "She is an adult; the photo may be generated, not a real person. Judge only what is visible.",
        "If the photo is unusable — black-and-white or heavily filtered, the face so small that the colour of her "
        "skin or hair cannot be made out or the irises cannot be told from the rest of the eye, eyes hidden by "
        "glasses, hair or squinting, coloured light (stage, neon), skin blown white — give only the reason in "
        "\"photo\" and no codes. The share of the frame her face takes does not matter: while all three colours can "
        "be made out, the photo is usable.",
        "Skin: an evenly lit patch of cheek, forehead or jaw. Hair: the main mass near the face. Eyes: the iris body "
        "(not pupil, rim or glint). Take colours from her, not from the background or clothes.",
        "Pick the closest code at a boundary between two readable steps.",
        "Every value is one code from its list, or null when it cannot be told from this frame; then put the reason "
        "for that field in \"unknown\" (field name -> reason). Reasons: light (colour cast, shadow, blown or "
        "underexposed), filter (black-and-white or strong filter), makeup (foundation, blush, bronzer or coloured "
        "lenses hide the natural trait), dyed (visible dye hides natural depth, tone or grey and roots do not show "
        "them), grey (mostly grey hair hides the pigment needed for tone), hidden (out of frame, covered, too small).",
        "Do not output hex colours or any contrast value; contrast is computed elsewhere.",
    ),
    вихід="PORTRAIT_COLOURS",
    скелет={"photo": "|".join((ПОРТРЕТ_ПРИДАТНИЙ,) + ПРИЧИНИ_ПОРТРЕТА),
            "skin_depth": _КК_ПЕРЕЛІК["skin_depth"], "skin_undertone": _КК_ПЕРЕЛІК["skin_undertone"],
            "hair_depth": _КК_ПЕРЕЛІК["hair_depth"], "hair_tone": _КК_ПЕРЕЛІК["hair_tone"],
            "hair_grey": _КК_ПЕРЕЛІК["hair_grey"], "eye_family": "|".join(_ОЗ.КОДИ_ОЧЕЙ),
            "eye_depth": _КК_ПЕРЕЛІК["eye_depth"], "clarity": _КК_ПЕРЕЛІК["clarity"],
            "unknown": {"<field>": "|".join(_КК.ПРИЧИНИ)}},
    поля_виходу={
        "photo": "usable, or why it is not",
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
                     "(yellow or honey cast) / copper (orange or red cast, copper to red chestnut); null with reason "
                     "grey if the hair is entirely white",
        "hair_grey": "none / partial (grey and pigmented areas visible together) / full (grey or silver all over the "
                     "visible mass)",
        "eye_family": "the colour family of the iris body (grey-blue with blue prevailing is blue; grey-green with "
                      "green prevailing is green; olive is muted green-brown)",
        "eye_depth": "light (watery, light blue, green, grey or amber; easy to tell from the pupil) / mid_lightness "
                     "(medium lightness of any family) / deep (dark iris body, pupil edge hard to see)",
        "clarity": "soft (visible colours lean grey, smoky, muted) / mid_chroma (clear but moderate) / clear "
                   "(pigmented features show pure clear own colours)"},
    межі=("лише_вхід", "невідомо"),
    мова_промпту="en",
)


def промпт_кольору():
    """Промпт зчитування її кольорів із портрета — рядок JSON збирача. Сталий: даних, крім
    самого фото (його показ чіпляє картинкою), у виклику нема."""
    return _json.dumps(_ЗП.зібрати(ЧИТАННЯ_ПОРТРЕТА, {"photo_of_her": True}), ensure_ascii=False)
