# -*- coding: utf-8 -*-
"""міст_вхід.py — вхід і паспорт: риси з фото, збірка тіла, елісітація й самозвіт,
   паспорт випадку, довідник, сторож ID правил у виході.

`bridge.py` — фасад, який реекспортує кожне ім'я звідси; цей модуль `bridge` не імпортує.
"""
import json as _json
# Зонд збирача включає цей модуль у вантаж Pyodide для першого виклику 0 з фото.
# У `паспорт_нагоди` імпорт лінивий через коло `silhouette` → `outfit`.
import річ_з_фото as _РФ  # noqa: F401 — якір вантажу, див. вище
import збирач_промптів as _ЗП
from протокол import РЕГ_ІД_ПРАВИЛА, без_ід_рядків, без_ід, без_ід_глибоко
import face_features as _ОЗ
import колорит_коду as _КК
from slots import СЛОТИ_ТИПОВОГО_ОБРАЗУ as СЛОТИ

from портрет_вхід import (
    МАКС_ТОНІВ, шкіра, медіана_lab, волосся, зсув_волосся, ДЖЕРЕЛО_ТИПОВЕ, _джерело_кольору, колорит_входу,
    _features_коду, _очі_моделі, _похибки, features, БІЛИЙ_У_САМОЗВІТ, нормувати_елісітацію, ІНШІ_БАРВИ,
    збірка, збірка_речі, _з_місцем_акценту, застосувати_паспорт, якір, індекс_гілки, самозвіт,
    нормалізувати_вхід, ПОРТРЕТ_ПРИДАТНИЙ, прийняти_колір,
)


def паспорт(вхід):
    """Виклик 0 показу. {сценарій, вимоги, профіль_текст?, історія?, паспорт?} → {промпт, схема};
    {json_моделі, сценарій, вимоги, вето?} → {паспорт, випадок, помилка_формату}.

    `історія` — стрічка чату екрана нагоди (`[{"хто": "людина|ші", "текст": …}]`),
    `паспорт` — поточний, частковий: обидва йдуть у промпт, і модель повертає
    паспорт ПОВНІСТЮ (Т-08 крок 1). Розбір — той самий `паспорт_з_json`, що й для
    одного повідомлення: чат — інший спосіб заповнити той самий паспорт.

    `вето` — чипи з екрана нагоди (`{"зони": [...]}`). Вони їдуть у розбір, а не
    повз нього: межу, яку людина поставила руками, не має права зняти ні мовчання
    моделі, ні валідний JSON без поля `вето` (Т-09). `помилка_формату` — причина
    невдалого розбору окремим полем: показ вкладає її в другу спробу (Н-V07-022) і
    називає жінці те, що сталось, замість мовчазного дефолта.

    `фото_речей` — фото речей нової репліки ([{ід, ширина, висота}]); самі
    зображення показ кладе в той самий виклик моделі. Їх читають і промпт (абзац про
    річ), і розбір (`речі_з_фото` паспорта).
    """
    import паспорт_нагоди as _ПН

    d = _json.loads(вхід) if isinstance(вхід, str) else вхід
    if d.get("json_моделі") is not None:
        from руки_без_коду import паспорт_рядком
        # ПАСПОРТ ЇДЕ І В РОЗБІР: показ шле його в обидва виклики того самого
        # ендпойнта (`паспортПоРозмовіП.база`). Так відповіді про драпіровку
        # зберігаються між ходами, а плитка, змінена рукою, переважає здогад моделі.
        # Обидва рішення — в одному парсері.
        п = _ПН.паспорт_з_json(d.get("json_моделі"), d.get("сценарій") or {}, d.get("вимоги") or "",
                               d.get("вето"),
                               паспорт_досі=(d.get("паспорт") if isinstance(d.get("паспорт"), dict) else None),
                               драп=(d.get("драп_сирий") or d.get("драп") or None),
                               фото=(d.get("фото_речей") or None))
        # ДВА РЯДКИ ВИПАДКУ МАЮТЬ РІЗНИХ ЧИТАЧІВ: `випадок` — коди для моделі й
        # звіту власника, `випадок_людині` — зрозумілий жінці текст над картками.
        return _json.dumps(dict(паспорт=п, випадок=паспорт_рядком(п),
                                випадок_людині=_ПН.паспорт_рядком_людині(п),
                                # ШМАТКИ З КЛЮЧАМИ — поруч із рядком (Л-9): показ вішає
                                # піктограму на ключ поля, а не на позицію шматка (п.12).
                                випадок_шматки=_ПН.паспорт_шматками_людині(п),
                                помилка_формату=(п.get("помилка_формату") or "")),
                           ensure_ascii=False, default=str)
    return _json.dumps(dict(промпт=_ПН.промпт_паспорта(d.get("сценарій") or {}, d.get("вимоги") or "",
                                                       d.get("профіль_текст") or "",
                                                       історія=(d.get("історія") or None),
                                                       паспорт=(d.get("паспорт")
                                                                if isinstance(d.get("паспорт"), dict) else None),
                                                       драп=(d.get("драп_сирий") or d.get("драп") or None),
                                                       фото=(d.get("фото_речей") or None)),
                            схема=_ПН.СХЕМА_ПАСПОРТА,
                            # ВИБІРКА ПОРУЧ ІЗ ПРОМПТОМ, ЯК У МОВНОГО ШАРУ (М-6):
                            # чим семплити виклик 0, вирішує ОГОЛОШЕННЯ задачі
                            # (`збирач_промптів.ВИБІРКИ`), а не те, що стоїть у провайдера.
                            вибірка=_ЗП.вибірка(_ПН.ПАСПОРТ)), ensure_ascii=False)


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
        "If the photo is unusable — black-and-white or heavily filtered, the face under a quarter of the frame, "
        "eyes hidden by glasses, hair or squinting, coloured light (stage, neon), skin blown white — give only "
        "the reason in \"photo\" and no codes.",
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
