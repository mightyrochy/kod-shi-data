# -*- coding: utf-8 -*-
"""приміряння.py — промпт картинки «вона в цьому образі» на збирачі, англійською (П-1).

Показ збирає зображення (її фото на повний зріст, крупний план її обличчя з того самого фото, фото речей крамниць
адресами, фото її речей байтами) і кличе міст `приміряння`: той віддає текст з оголошення задачі (`збирач_промптів`).

ЧОМУ ТАК:
  · лишається переліком те, що не міняється, а не забороною: промпт, що вимагав «денне світло, нейтральне тло»,
    перемальовував людину. Макіяж, коли вона його обрала, — другий стан тієї самої команди; невідомий не їде (K-IO-02);
  · обличчя на фото в повний зріст дрібне, і модель малює схоже, молодше й гладше — тож поруч крупний план з того
    самого фото (проба #5652, 42 кадри). Пікселі обличчя все одно повертає код
    (`показ/повернення.js`), і що ближче намальоване, то частіше це вдається;
  · колір речі дає лише її фото: слово кольору поруч — друге джерело, і модель тягне річ до слова;
  · край речі стоїть окремим полем: довжину модель губить найчастіше, бо на фото крамниці модель вища;
  · з фото речі — лише названа річ: крамниці знімають цілі образи; на ній — лише перелічене, бо модель домальовує своє;
  · річ без фото — словами запису (`ядро/вигляд_для_примірки.py`), ті самі речі, що в підписі кадру (Т-11);
  · один кадр у пропорціях фото 1; повтор — той самий промпт із полем «previous_picture».
Прозу опису образу сюди не шлють: вона писалась для жінки й конкурує з речами.
"""
import json as _json
import re as _re

import колір_річ as _КОЛІР
import збирач_промптів as _ЗП
import внутрішня_мова as _ВМ
import слова_про_нього as _ВІН
from ядро.вигляд_для_примірки import ВИДНЕ
from ядро.місце_речі import ЙОГО_СЛОТИ
from ядро.назва_речі import ВИДИ, МІСЦЯ
from ядро.питання_речі import УСІ_СЛОВА
from ядро.стать import ЖІНКА, ЧОЛОВІК, з_профілю as _стать

ЗОВНІШНІ_ВХОДИ = {
    "з_фото": "вхід із показу (`приміряти`): речі, чиї фото йдуть у виклик, у порядку зображень після її фото: "
              "{слот, назва, для_примірки, деталі, hex, власна}",
    "без_фото": "вхід із показу: речі образу без фото в запиті, тими самими полями; ті самі, що в підписі кадру",
    "для_примірки": "вхід із показу: вигляд речі з її запису (`ядро/вигляд_для_примірки.вигляд`); у вигаданої й у "
                    "давньої картки його нема",
    "макіяж": "вхід із показу: макіяж паспорта {рівень, губи}, коли вона його обрала",
    "як_носити": "вхід із показу: «Як це носити» картки",
    "обличчя": "вхід із показу: другим зображенням іде крупний план її обличчя з того самого фото",
    "sex": "вхід із показу: стать людини з профілю (`статьПрофіляП`); нема — жінка",
    "повтор": "вхід із показу: попередня картинка вийшла ширша за фото 1 (кілька кадрів поруч)",
}


# Лише коди таблиці. У вигляді, що вже лежить у бібліотеці, після крою йде вільна назва матеріалу,
# рисунка й деталей. Колір може назвати навіть ґудзик. Метал має відтінок, поверхня — рисунок.
_ВИДИ = frozenset((*УСІ_СЛОВА["kind"], *УСІ_СЛОВА["place"]))
_ФОРМИ = {форма for форми in (*ВИДИ.values(), *МІСЦЯ.values()) for форма in форми[1:]}
_КРІЙ = {назва + " " + слово for назва, ключ in ВИДНЕ if ключ not in ("metal", "surface")
         for слово in УСІ_СЛОВА[ключ]}


def _види(текст):
    """Вид речі без вільних уточнень моделі."""
    return " / ".join(в for в in текст.split(" / ") if в in _ВИДИ)


def _з_таблиці(текст, край):
    """Край або крій з переліку відповідей таблиці. У комплекту кожна частина має свій вид."""
    фрази = []
    for частина in текст.split(" | "):
        вид, _, опис = частина.rpartition(": ") if край else частина.partition(". ")[0].rpartition(": ")
        if вид and not (вид := _види(вид)):
            continue
        if край:
            слова = " / ".join(с for с in опис.split(" / ") if с in УСІ_СЛОВА["hem"])
        else:
            слова = ", ".join(с for с in _re.split(r", (?!cm )", опис) if с in _КРІЙ)
        if слова:
            фрази.append(f"{вид}: {слова}" if вид else слова)
    return " | ".join(фрази)


# Як носити — поради стилістки, сучасні українською й давні англійською. Дії, їхнє заперечення, предмети
# та положення на тілі мають скінченний словник. Переліку всіх відтінків і рисунків у вільній мові немає.
_ДІЇ = frozenset("""
заправ заправити заправляти заправляй заправлено заправлена заправлений заправленою навипуск випусти випустити випущеною
розстебни розстібни розстебнути розстібай розстібнуто розстебнуто розстебнутий розстебнута розстебнутим розстебнутою розстебнутому
застебни застібни застебнути застібай застебнуто застебнутий застебнута застебнутим застебнутою застебнутому
підкоти підкотити підкочено підкочені підкочуй закоти закотити закочені підгорни підверни підвернути
розстібати застібати підкочувати
підніми підняти оберни обгорни обмотай склади зав'яжи зав'язати затягни накинь натягни відкритим відкритою
open unbutton unbuttoned undone button buttoned zip zipped unzip unzipped fasten fastened unfastened closed
tuck tucking tucked untucked half-tucked roll rolling rolled rolled-up pushed push fold folded cuffed tie tied knot knotted
wrap wrapped belt belted drape draped sling slung buttoning unbuttoning zipping unzipping
""".split())
_МІЖ_ДІЯМИ = frozenset("""
й і та а але проте чи або натомість замість радше ніж не ні ані ніколи без уникай
and or but rather than instead versus not no never without avoid
don't can't won't shouldn't couldn't wouldn't mustn't isn't aren't doesn't
""".split())
_ЗВʼЯЗКИ = frozenset("""
в у під за на до крізь через поверх усередину його її них нього неї один два раз рази спереду лише
носи залиш того щоб варто треба можна
частково повністю доверху трохи назовні верхній нижній верхні верхнього нижнього ґудзик ґудзики ґудзика
рукав рукави рукавів манжети манжет комір коміра кінці ліктя ліктів талії плечі плеча вузлом
the a it in on up to over into under around through at with of do only once twice front half fully
partly out off leave keep top bottom buttons sleeve sleeves cuff cuffs collar elbow elbows waist shoulder
""".split()) | {с for ф in (*_ФОРМИ, *_ВИДИ) for с in ф.split()}
_СЛОВА_ПОРАДИ = _ДІЇ | _МІЖ_ДІЯМИ | _ЗВʼЯЗКИ


def _як_носити(поради):
    """До картинки доходять лише дії зі словника, без пояснення, навіщо так носити."""
    for порада in поради or ():
        for фраза in _re.split(r"[.;!?]", str(порада or "").lower().replace("’", "'").replace("ʼ", "'")):
            фраза = " ".join(фраза.replace(",", " ").split())
            дія = _re.split(r"(?<!замість того) (?:щоб|тоді|бо|because|so)\b", фраза, maxsplit=1)[0]
            слова = _re.findall(r"[\w'-]+", дія)
            дії = [і for і, с in enumerate(слова) if с in _ДІЇ]
            # Невідомий зворот між діями може заперечувати одну з них. Без зв’язки їх не склеюємо.
            між = (слова[а + 1:б] for а, б in zip(дії, дії[1:]))
            if not дії or any(not ч or (_МІЖ_ДІЯМИ.isdisjoint(ч) and not _СЛОВА_ПОРАДИ.issuperset(ч))
                              for ч in між):
                continue
            yield " ".join(с for с in слова if с in _СЛОВА_ПОРАДИ)


def опис_речі(р, *, з_фото=False):
    """Річ картки → що про неї знає модель картинки. Колір і рисунок словами — лише речі без фото."""
    вид = р.get("для_примірки")
    if not isinstance(вид, dict):
        вид = {}
    if з_фото:
        о = {}
        if назва := _види(вид.get("kind") or ""):
            о["kind"] = назва
        elif (р.get("назва") or "").lower() in _ФОРМИ:
            о["name"] = р["назва"]
        for ключ in ("ends_at", "looks"):
            if опис := _з_таблиці(вид.get(ключ) or "", ключ == "ends_at"):
                о[ключ] = опис
    elif вид.get("kind"):
        о = {к: вид[к] for к in ("kind", "ends_at", "looks", "colors") if вид.get(к)}
    else:
        о = {"name": р.get("назва") or _ВМ.UNKNOWN}
        if р.get("деталі"):
            о["details"] = р["деталі"]
        if колір := _КОЛІР.hex_кольору(р):
            о["color_hex"] = колір
    if "kind" not in о:
        слот = р.get("слот")
        о["slot"] = _ВМ.код("slot", слот) or ЙОГО_СЛОТИ.get(слот) or _ВМ.UNKNOWN
    if р.get("власна"):
        о["hers"] = True
    return о


# Що на голові й обличчі лишається з фото: чоловікові модель картинки домальовує щетину або голить.
_ВОЛОССЯ = {ЖІНКА: "hair", ЧОЛОВІК: "hair, beard or clean-shaven chin"}
_ЛИШАЄТЬСЯ = ("Change only the clothes on photo 1: her face, body, pose, hands, {волосся}, light, background, "
              "framing and angle stay exactly as on photo 1.")
_ЛИШАЄТЬСЯ_З_МАКІЯЖЕМ = ("Change the clothes and the makeup on photo 1: her facial features, face shape, "
                         "expression and angle stay exactly as on photo 1, and so "
                         "do her body, pose, hands, {волосся}, light, background and framing.")
_ЛИШЕ_ПЕРЕЛІЧЕНЕ = ("She wears every listed item, and the clothes, shoes, bag, headwear and jewelry in the picture are "
                    "only the listed ones. From photo 1 stay her glasses, her rings, and what covers a part of the "
                    "body for which nothing is listed. Her hands change only to hold a listed bag or umbrella or to "
                    "wear listed gloves.")
# Порада «застебни» лишається словами картки, а картинка показує весь образ (слово власника 24.12: «розкрити верхній одяг, бо
# під ним не видно половину образу»).
_ВИДНО_ВСЕ = ("An outer layer over other listed clothes is always open on the picture, its fronts apart and the "
              "clothes under it seen, even where \"how_to_wear\" says to fasten, belt or wrap it; a hood is down.")
_ЇЇ_РІЧ = "draw exactly this one"
_КРАЙ = ("where the lower edge of the item is on the body", "end the item exactly there on her")
ПРИМІРЯННЯ = _ЗП.Оголошення(
    задача="приміряння",
    роль="Photo 1 is a woman. Dress her in the outfit below.",
    вхід=(
        _ЗП.Поле("face_photo", "the number of the photo with a close-up of her face, cut from photo 1",
                 як="the face in the picture is this very face: the same age, skin with its lines and marks, "
                    "features, brows, lips and face width"),
        _ЗП.Поле("item_photos", "the outfit items on the attached photos, with their photo numbers",
                 як="take from each photo only the item named for it: the photo may show a whole outfit on "
                    "a model. The photo alone decides the color and pattern: keep their exact hue, undertone, "
                    "depth, motif and scale. Draw the cut, length, fabric and details as "
                    "on the photo; shoes keep their heel height, toe and sole"),
        _ЗП.Поле("items_without_photo", "the outfit items that have no photo, with all that is known about them",
                 як="she wears them too: draw them from this description"),
        _ЗП.Поле("makeup", "the makeup she chose for this outfit: level and lip color",
                 як="paint exactly this makeup on her face"),
        _ЗП.Поле("how_to_wear", "how the items are worn", як="follow it"),
        _ЗП.Поле("previous_picture", "what was wrong with the previous picture", як="draw it again"),
        _ЗП.Поле("item_photos[].ends_at", *_КРАЙ),
        _ЗП.Поле("items_without_photo[].ends_at", *_КРАЙ),
        _ЗП.Поле("item_photos[].hers", "her own item", як=_ЇЇ_РІЧ),
        _ЗП.Поле("items_without_photo[].hers", "her own item", як=_ЇЇ_РІЧ),
    ),
    правила=(
        _ЛИШАЄТЬСЯ.format(волосся=_ВОЛОССЯ[ЖІНКА]),
        _ЛИШЕ_ПЕРЕЛІЧЕНЕ,
        _ВИДНО_ВСЕ,
        "One image with one frame: the same single woman filling the frame, in the proportions of photo 1.",
    ),
    вихід="TRY_ON_IMAGE",
    межі=("лише_вхід",),
    мова_промпту="en",
    відповідь_як="картинка",
)
# Рівні, які показ малює плиткою (`МАКІЯЖ`): «невідомо» й «хай обере стилістка» — не рівень.
_РІВНІ = tuple(_ВМ.ТАБЛИЦЯ["makeup_level"].values())


def промпт(з_фото=(), без_фото=(), макіяж=None, як_носити=(), повтор=False, обличчя=False, стать=ЖІНКА):
    """Промпт приміряння рядком JSON. `з_фото` — у порядку зображень після її фото й крупного плану обличчя."""
    import dataclasses as _dc
    мк = None
    if isinstance(макіяж, dict) and макіяж.get("рівень") in _РІВНІ:
        мк = {"level": _ВМ.код("makeup_level", макіяж["рівень"])}
        губи = str(макіяж.get("губи") or "").strip().lower()
        if макіяж["рівень"] != "нюд" and len(губи) == 7 and губи.startswith("#"):
            мк["lips_hex"] = губи
    дані = dict(face_photo=2 if обличчя else None,
                item_photos=[dict({"photo": н}, **опис_речі(р, з_фото=True))
                             for н, р in enumerate(з_фото or (), 3 if обличчя else 2)],
                items_without_photo=[опис_речі(р) for р in (без_фото or ())],
                makeup=мк, how_to_wear=list(_як_носити(як_носити)),
                previous_picture=("wider than photo 1: several frames side by side" if повтор else None))
    лишається = (_ЛИШАЄТЬСЯ_З_МАКІЯЖЕМ if мк else _ЛИШАЄТЬСЯ).format(волосся=_ВОЛОССЯ[стать])
    запит = _ЗП.зібрати(_dc.replace(ПРИМІРЯННЯ, правила=(лишається,) + ПРИМІРЯННЯ.правила[1:]), дані)
    return _json.dumps(_ВІН.тіло(запит) if стать == ЧОЛОВІК else запит, ensure_ascii=False)


def приміряння(вхід):
    """Ендпойнт мосту: {з_фото, без_фото, макіяж?, як_носити?, обличчя?, повтор?, sex?} → {промпт}."""
    d = _json.loads(вхід) if isinstance(вхід, str) else (вхід or {})
    return _json.dumps(dict(промпт=промпт(d.get("з_фото"), d.get("без_фото"), d.get("макіяж"),
                                          d.get("як_носити"), bool(d.get("повтор")),
                                          bool(d.get("обличчя")), _стать(d))), ensure_ascii=False)
