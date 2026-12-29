"""Барви: слова теми 2 корпусу, які залежать від дня, портрета чи її речі. Самі барви рахує `готові_палітри`, видимий колір
складу — `величини/`; тут — що з цим знанням робити, коли вирішує смак.

Біля обличчя веде R-COL-17 (вона діє на відстані розмови), а пора року (K-COND-05, «hint») добирає решту її кольорів —
далі від обличчя; коли схема дня має ролі, пору каже K-COMP-03 (`колір_образу`), тож окремо вона доходить за тональної
палітри з барвою: золотоволосій восени з її світло- й темно-жовтавобрунатного — темний. За жалоби пора мовчить: барви дня дає
K-OCC-01. R-CHEV-15 і K-COND-05 називають кольори палітри, взятої на день; нема кого назвати — слова нема: «її найкращий
колір» без імені стилістка вгадувала б. R-CHEV-15 ще й лише той колір, який серед речей запиту справді стоїть біля шиї: у
ремонті вітрини не видно, тож там його нема. Колір поза палітрою біля обличчя позначено в рядку речі (K-PAL-09), на її краю —
теж (K-PAL-16), як і те, чи дуже він забарвить обличчя (R-CHEV-13). Відтінок за
очима (R-COL-17), близькі кроки (K-CON-01) і тканина біля шиї (R-CHEV-15) у корпусі — підказки, тож і звучать підказками;
твердо сказано лише, що очі важать більше за шкіру. K-CON-01 мовчить лише в складанні, коли ту саму міру кроків каже K-COL-03 (`колір_образу`).

Чоловікові (`кому=ЧОЛОВІК`, #7493) контраст і очі — слабші підказки (K-MEN-15): першість очей перевірено на жіночих обличчях.
Слова про макіяж (K-MUA-01, R-MUA-04) позначки не мають: їхня умова справджується лише тоді, коли макіяж назвали самі."""
from ..величини import колір_дрес_коду
from ..величини.макіяж import є_річ_кольору_губ
from ..її_барви import помітний_макіяж, чорна_біля_обличчя, чорне_тримає
from ..стать import ЖІНКА, ЧОЛОВІК
from . import ВИБІР, ОПИС, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from ..відтінки import ВІДТІНКИ
from ..світлота import КРОК_СВІТЛОТИ
from .умови import (_значення, близькі_кроки, будь, взяті_кольори, жалоба, місце_дня, намір, не, ролі_схеми, своя, сказала,
                    усі, її_контраст)

# Її риса ясності, за якої приглушені барви — її (`колір_простір_риси`).
_М_ЯКА = "soft"
_БІЛЯ_ОБЛИЧЧЯ = ("верх", "сукня", "комплект", "верхній_шар")
_ДО_ОБЛИЧЧЯ = (*_БІЛЯ_ОБЛИЧЧЯ, "шарф")


def _вікна(д):
    """Вікна її палітри, коли глибина й ясність рис відомі."""
    from .. import її_барви

    вікна = її_барви.вікна_дня(д)
    return вікна if вікна is not None and вікна.відомі else None


def _вирок(річ, д):
    """Вирок вікон її палітри про колір, який у речі біля обличчя."""
    from .. import її_барви
    from ..барви_складу import біля_обличчя

    вікна = _вікна(д)
    return None if вікна is None else її_барви.вирок_вікон(біля_обличчя(річ), вікна)


def _поза_вікнами(річ, д):
    return _вирок(річ, д) == "ні"


def _є_за_вікнами(вирок, *місця):
    return lambda д, речі: any(р.слот in місця and _вирок(р, д) == вирок for р in речі)


def _бік_відомий(д, _речі):
    """Її палітра має один бік тепла; обидва — боку не знаємо (`palettes.боки_палітри`)."""
    вікна = _вікна(д)
    return вікна is not None and len(вікна.вікна["боки_сімей"]) == 1


def _хустка_її_кольору(д, речі):
    """Є шарф чи хустка, чия основна барва — з її палітри."""
    return any(р.слот == "шарф" and _вирок(р, д) == "так" for р in речі)


def _просила_чужий_колір(д, речі):
    """Річ біля обличчя, чий колір назвала вона сама, — поза її палітрою чи чорна, коли чорне не її. Колір без речі («усі в червоному») — не
    прохання про цю річ (`звірка.збіги`), тож його звіряємо прямо."""
    from ..вимоги import кольори, лише_колір
    from ..умови_речі import Збіг, звірити

    самі = [к for п in д.бажання if лише_колір(п) for к in кольори(п)]
    return any(any(кольори(д.бажання[і]) for і in д.звірка.збіги(р)) or
               any(звірити(р.запис, к) is Збіг.ТАК for к in самі)
               for р in речі if р.слот in _ДО_ОБЛИЧЧЯ
               and (_поза_вікнами(р, д) or чорна_біля_обличчя(р) and _чорне_не_її(д)))


def _чистоти(річ, *слова):
    """Кожна основна барва речі певно такої чистоти й не певна нейтраль: у ледь видної барви роль за словом невідома."""
    from ..барви_складу import барви_запису, основні_барви
    from ..кольори_схеми import нейтраль_барви

    барви = основні_барви(барви_запису(річ))
    return bool(барви) and all(б.чистота and set(б.чистота) <= set(слова) and нейтраль_барви(б).роль != "так"
                               for б in барви)


def _приглушена(річ, _д):
    """Певна приглушена барва; нейтраль не бляклою стає, а є."""
    return _чистоти(річ, "muted", "greyish")


def _блискуча_барва(_д, р):
    """R-CHEV-16: відблиск на шкірі дає блиск разом із насиченою барвою; глибокий виріз відводить його від обличчя. Два
    сусідні слова — річ між двома щаблями: судимо за гучнішим («faint / shiny» — атлас, що блищить)."""
    from ..барви_складу import барви_запису, біля_обличчя, основні_барви
    from ..її_барви import барвні_основні, дотик_до_обличчя
    from ..правила_речі.основа import запис

    if р.слот not in _ДО_ОБЛИЧЧЯ or not {"shiny", "mirror"}.intersection(запис(р)["shine.amount"].слова):
        return False
    там = біля_обличчя(р)
    барвні = барвні_основні(там)
    return (дотик_до_обличчя(р) != -1 and bool(барвні) and len(барвні) == len(основні_барви(барви_запису(там)))
            and all({"clear", "vivid"}.intersection(б.чистота) for б in барвні))


def _м_яка(д, _речі):
    from ..її_барви import колорит

    риси = д.ситуація.риси_портрета
    ясність = колорит(риси).get("clarity") if риси else None
    return isinstance(ясність, dict) and _М_ЯКА in ясність.values()


def _помітний_макіяж(д, _речі):
    return помітний_макіяж(д.ситуація)


def _колорит_відомий(д, _речі):
    return _вікна(д) is not None


def _колорит_невідомий(д, _речі):
    """K-IO-03: про її барви код не знає нічого. Невідома сама ясність — вікон палітри нема, але глибини рис і контраст
    обличчя є, і стилістка їх дістає: «невідомий колорит» їм суперечив би."""
    return _вікна(д) is None and not її_контраст(д)


def _контраст_певний(д, _речі):
    """K-CON-01 велить щось лише низькому й високому контрасту; середній і межа двох класів приймають обидва."""
    return її_контраст(д) in (["low"], ["high"])


def _губи_додають_крок(д):
    """K-CLR-03: помітні губи дня додають обличчю крок контрасту; нюдові — ні."""
    from face_contrast import ВАЖІЛЬ_МАКІЯЖУ_L, важіль_макіяжу

    from ..її_барви import _L_шкіри, макіяж_дня

    L, губи = _L_шкіри(д.ситуація.риси_портрета), (макіяж_дня(д.ситуація) or {}).get("губи")
    return L is not None and bool(губи) and важіль_макіяжу({"губи": губи}, L)[0] >= ВАЖІЛЬ_МАКІЯЖУ_L


def _контраст_образу(д):
    if її_контраст(д) == ["high"]:
        return ("Her hair, skin and eyes differ much in lightness: one clear light-dark meeting usually suits her, even if only "
                "jewellery or a scarf.")
    if _губи_додають_крок(д):
        return "Her hair, skin and eyes are close in lightness, but her lips today carry one stronger light-dark step near the face."
    return "Her hair, skin and eyes are close in lightness: soft, close light-dark steps usually suit her."


def _борода(д):
    from ..палітра_дня import портрет_для_стилістки

    риса = (портрет_для_стилістки(д.ситуація) or {}).get("facial_hair") or {}
    return (риса.get("style") or {}).get("value")


def _комір(д):
    форма = _борода(д)
    комір = ("A long beard may hide the neckline, tie knot or bow tie. " if форма == "long" else "")
    if форма in ("long", "full"):
        комір += "If a high collar rubs, try a lower or softer one. A turtleneck can contrast with his beard. "
    return комір + "Discuss facial hair only if asked. Never suggest shaving, growing or dyeing it."


def _його_контраст(д):
    if _борода(д):
        крок = ("A clear light-dark step, such as a dark jacket over a white shirt" if її_контраст(д) == ["high"]
                else "Soft steps in middle tones, such as a light-blue shirt")
        return крок + " can echo the contrast of his features. Only a hint, his taste wins."

    if її_контраст(д) == ["high"]:
        return ("His hair, skin and eyes differ much in lightness: dark over a white shirt suits him; only a hint, his taste "
                "wins.")
    if _губи_додають_крок(д):
        return "His hair, skin and eyes are close in lightness, but his lips today carry one stronger light-dark step."
    return "His hair, skin and eyes are close in lightness: middle tones, a light-blue shirt; only a hint, his taste wins."


# K-MEN-15, BREAKS: вечірній код сам каже чорне й біле, а прощання — темне з білою сорочкою (K-OCC-01).
_не_сказано_інше = не(будь(жалоба, сказала("письмовий_код", "black_tie_optional", "black_tie", "creative_black_tie",
                                           "white_tie")))


def _чорне_не_її(д):
    """Чорне, якого просить вона чи жалоба, не її, коли його не тримає обличчя й нема в її палітрі."""
    return not чорне_тримає(_глибина_очей(д), її_контраст(д)) and "black" not in взяті_кольори(д).values()


def _жалоба_не_її(д, речі):
    return жалоба(д, речі) and _чорне_не_її(д)


def _не_її_колір(д):
    """K-PAL-08; за жалоби — без білого й блиску біля обличчя, яких не хоче K-OCC-01."""
    if жалоба(д, ()):
        return ("Mourning colours are not hers: keep them from her face with an open neckline or a dark scarf in her colour "
                "(near_face); keep the look's contrast close to her face's.")
    return ("The day calls for a colour that is not hers: keep it from her face, or break it there with her own white, metal "
            "or scarf (near_face); keep the look's contrast close to her face's.")


def _не_його_колір(д):
    """K-PAL-08 чоловікові: на прощанні біля обличчя вже біла сорочка з темною краваткою (K-OCC-01)."""
    if жалоба(д, ()):
        return "Mourning colours are not his: the white shirt keeps them from his face, and nothing else is needed for that."
    return ("The day calls for a colour that is not his: keep it from his face, or break it there with his own white, metal "
            "or scarf (near_face); keep the look's contrast close to his face's.")


def _помітність(д):
    """K-PAL-12: м'які барви роблять помітними не кольором; за низького контрасту обличчя — і не чорним на білому."""
    чим, без = (("rich texture, big scale and shine", "bright colour or black on white") if її_контраст(д) == ["low"] else
                ("light-dark contrast, rich texture and shine", "bright saturated colour"))
    return f"She wants impact but her colouring is soft: create drama with {чим}, not with {без}."


def _глибина_очей(д):
    """`light`, `deep` чи середина; None — не знаємо. З того самого місця її читає `величини/річ_проти_колориту`."""
    особа = (getattr(д.ситуація, "план_палітри", None) or {}).get("особа") or {}
    return ((особа.get("eyes") or {}).get("depth") or {}).get("value")


def _світлота_блоку(код):
    return ВІДТІНКИ[код]["lab"][0]


def _кольори_біля_шиї(д):
    """Кольори взятої палітри біля її обличчя, кращий — перший: акцент, бо він повторює її очі, основа, далі решта палітри,
    світліша чи темніша за очима. Того, від якого відводять очі (R-COL-17), тут нема; чорний — лише коли його тримають
    високий контраст обличчя чи темні очі. За жалоби акценту біля обличчя не радимо."""
    from ..величини.річ_проти_колориту import напрям_коду

    if "біля_шиї" not in д.раз_на_день:
        взяті, очі = взяті_кольори(д), _глибина_очей(д)
        решта = sorted((к for роль, к in взяті.items() if роль not in ("accent", "base")), key=_світлота_блоку,
                       reverse=очі != "deep")
        перші = [взяті.get(роль) for роль in ("accent", "base") if роль == "base" or not жалоба(д, ())]
        без_чорного = not чорне_тримає(очі, її_контраст(д))
        д.раз_на_день["біля_шиї"] = tuple(к for к in (*перші, *решта) if к and напрям_коду(к, д) != "проти"
                                          and not (к == "black" and без_чорного))
    return д.раз_на_день["біля_шиї"]


def _при_шиї(д, речі):
    """R-CHEV-15: (колір, речі) — найкращий її колір, який несе тканина при шиї серед цих речей; None — жодного."""
    from ..барви_складу import біля_обличчя
    from ..кольори_схеми import взяте_речі, колір_для_схеми
    from ..її_барви import дотик_до_обличчя

    кольори = _кольори_біля_шиї(д)
    при_шиї = [(р, взяте_речі({"взяті": {к: к for к in кольори}}, колір_для_схеми(біля_обличчя(р)))) for р in речі
               if кольори and р.слот in _ДО_ОБЛИЧЧЯ and дотик_до_обличчя(р) == 1]
    return next(((к, несуть) for к in кольори if (несуть := [р for р, її in при_шиї if к in її])), None)


def _біля_шиї(д, речі):
    колір, несуть = _при_шиї(д, речі)
    де = " or ".join(назва for назва, шарф in (("scarf", True), ("high collar", False))
                     if any((р.слот == "шарф") is шарф for р in несуть))
    return f"Colour acts strongest where cloth touches her neck: a {де} in {колір} would work well there."


def за_порою(д):
    """K-COND-05: котрі з її кольорів ведуть цієї пори року; за жалоби — жодні."""
    if жалоба(д, ()):
        return None
    return "deeper, warmer" if {"autumn", "winter"}.intersection(_пора(д)) else "lighter" if _пора(д) else None


def _барви_палітри(д):
    """Кольори взятої палітри, що мають тон: чорне, біле й сірі ні теплішими, ні її порою року не бувають."""
    return [к for к in dict.fromkeys(взяті_кольори(д).values()) if ВІДТІНКИ[к]["родина"] != "achromatic"]


def _барви_пори(д):
    """K-COND-05: її кольори, що ведуть цієї пори, — глибші за найсвітліший чи світліші за найтемніший на видимий крок і по
    той самий бік середнього сірого: блідо-блакитна глибшою не є. З одного кольору вести нема чого."""
    пора = за_порою(д)
    if пора is None or not (барви := _барви_палітри(д)):
        return []
    знак = 1 if пора == "lighter" else -1
    край, середина = min(знак * _світлота_блоку(к) for к in барви), знак * _світлота_блоку("medium_gray")
    return sorted((к for к in барви if (бік := знак * _світлота_блоку(к)) > середина and бік - край >= КРОК_СВІТЛОТИ),
                  key=_світлота_блоку, reverse=пора == "lighter")


def _пору_сказано(д, речі):
    """Чи пору вже каже слово про ролі схеми (K-COMP-03): у довге вона не вміщається."""
    from .колір_образу import _ролі

    return ролі_схеми(д, речі) and за_порою(д) in _ролі(д, речі)


def _є_що_сказати_про_пору(д, речі):
    """Є котрий із її кольорів назвати, або ролі схеми сказано, а порі в тому слові забракло місця."""
    return bool(_барви_пори(д)) or bool(ролі_схеми(д, речі) and за_порою(д))


def _за_порою(д):
    назви = ", ".join(_барви_пори(д))
    return f"Away from her face, her {за_порою(д)} colours lead this season{назви and f': {назви}'}."


def _пора(д):
    return _значення(д.ситуація.виведено["пора_року"])


def _є_за_очима(д, речі):
    return any(_до_очей(р, д) for р in речі)


def _до_очей(річ, д):
    """«за» / «проти» — куди веде колір речі біля обличчя за її очима (R-COL-17); None — нікуди чи невідомо."""
    from ..величини.річ_проти_колориту import напрям_за_очима
    from ..барви_складу import барви_запису, біля_обличчя

    if річ.слот not in _ДО_ОБЛИЧЧЯ:
        return None
    ключ = ("за_очима", барви_запису(біля_обличчя(річ)))
    if ключ not in д.раз_на_день:
        д.раз_на_день[ключ] = напрям_за_очима(річ, д)
    return д.раз_на_день[ключ]


def _за_очима(д, речі):
    from ..величини.річ_проти_колориту import тепло_за_очима

    бік = {1: "warmer, deeper", -1: "cooler, lighter"}.get(тепло_за_очима(д)) or (
        "deeper, richer" if _глибина_очей(д) == "deep" else "lighter, softer")
    підказка = (f"A {бік} colour, noted \"leans with her eyes\", may suit her" if any(_до_очей(р, д) == "за" for р in речі)
                else "One noted \"leans away from her eyes\" may sit better lower")
    return f"Near her face her eyes lead over her skin. {підказка}. Her stated taste wins."


def _за_його_рисами(д, речі):
    як = "leans with" if any(_до_очей(р, д) == "за" for р in речі) else "leans away from"
    return (f"His eyes, hair and skin count alike near his face: a colour noted \"{як} his eyes\" is only a hint. His taste "
            "wins.")


def _лише_вдома(д, _речі):
    return {е.місце for е in _значення(д.ситуація.сказала["етапи"])} == {"home"}


# K-COND-04: її видно здалеку, коли виступає вона — і не з дому: по відео її бачать зблизька.
_виступає_не_з_дому = усі(будь(сказала("роль", "speaker"), усі(місце_дня("presentation"), не(сказала("роль", "guest")))),
                          не(_лише_вдома))


# K-PAL-08: колір, якого вимагає нагода чи просить вона сама, а не її палітра.
_чужий_колір_дня = усі(_колорит_відомий, будь(_жалоба_не_її, _просила_чужий_колір))

СЛОВА = (
    # Її власне «хочу зелене» сюди не йде: зелена річ із білим рисунком їй годиться.
    Слово("K-IO-04",
          "The dress code names a colour: an item counts as in it only when all its noticeable colours do: print, trim, "
          "contrast parts, not just the background.",
          lambda д, _речі: bool(колір_дрес_коду.названо(д)), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-CON-01",
          _контраст_образу, усі(_контраст_певний, не(близькі_кроки)), (СКЛАДАННЯ,), кому=ЖІНКА),
    Слово("K-CON-01",
          _його_контраст, усі(_контраст_певний, не(близькі_кроки), _не_сказано_інше), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-CON-01.repair",
          _контраст_образу, _контраст_певний, (РЕМОНТ,), кому=ЖІНКА),
    Слово("K-CON-01.repair",
          _його_контраст, усі(_контраст_певний, _не_сказано_інше), (РЕМОНТ,), кому=ЧОЛОВІК),
    Слово("K-MEN-71", _комір, lambda д, _речі: bool(_борода(д)),
          (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС), кому=ЧОЛОВІК),
    Слово("R-COL-17",
          _за_очима,
          _є_за_очима, (СКЛАДАННЯ, РЕМОНТ), з_речей=True, кому=ЖІНКА),
    Слово("R-COL-17",
          _за_його_рисами,
          _є_за_очима, (СКЛАДАННЯ, РЕМОНТ), з_речей=True, кому=ЧОЛОВІК),
    Слово("R-CHEV-15",
          _біля_шиї, усі(_колорит_відомий, lambda д, речі: _при_шиї(д, речі) is not None), (СКЛАДАННЯ,), з_речей=True),
    Слово("K-COND-05",
          _за_порою, усі(_колорит_відомий, _є_що_сказати_про_пору, не(_пору_сказано)), (СКЛАДАННЯ,)),
    Слово("K-IO-03",
          "Her colouring is unknown: let shape, texture and cloth that skims lead, with a quiet colour near her face unless she "
          "named it.",
          _колорит_невідомий, (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-IO-03-CARD",
          "Her colouring is unknown: say so where colour is the reason, and never claim a colour flatters her.",
          _колорит_невідомий, (ВИБІР, ОПИС)),
    Слово("K-ACC-07",
          "A garment outside her colours passes with a scarf in one of hers at the neck; set near_face on the scarf.",
          усі(_є_за_вікнами("ні", *_БІЛЯ_ОБЛИЧЧЯ), _хустка_її_кольору, не(_чужий_колір_дня)), (СКЛАДАННЯ,)),
    Слово("K-COND-04",
          "She will be seen from a distance on stage: let the whole silhouette and one large clear colour carry the look; small "
          "echoes of her eye colour will not read.",
          _виступає_не_з_дому),
    Слово("K-MUA-01",
          "Do not repeat her exact lip colour on a large garment; use a neighbouring shade or a small echo, unless a "
          "head-to-lips monochrome is the deliberate idea.",
          є_річ_кольору_губ, (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-PAL-08",
          _не_її_колір, _чужий_колір_дня, кому=ЖІНКА),
    Слово("K-PAL-08",
          _не_його_колір, _чужий_колір_дня, кому=ЧОЛОВІК),
    Слово("K-PAL-12",
          _помітність,
          усі(намір("statement"), _м_яка)),
    Слово("K-PAL-16",
          "A colour noted \"borderline\" becomes hers beside muted pieces on her own warm or cool side; do not surround it with "
          "the opposite side.",
          усі(_бік_відомий, _є_за_вікнами("межа", *_ДО_ОБЛИЧЧЯ))),
    Слово("R-CHEV-11",
          "Her own piece is a muted colour: if it looks faded, revive it with a clearly contrasting neighbour in hue or "
          "lightness rather than replacing it.",
          своя(_БІЛЯ_ОБЛИЧЧЯ + ("низ",), _приглушена), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("R-CHEV-16",
          "Glossy saturated fabric under the face casts its colour on chin and neck: if unwelcome, go matte or open the neckline.",
          lambda д, речі: any(_блискуча_барва(д, р) for р in речі), (РЕМОНТ, ВИБІР)),
    Слово("R-MUA-04",
          "Her makeup is already the loud accent: keep clothes and jewellery near the face quieter; interest comes from cut or "
          "texture, not one more accent, unless she asked for bold all over.",
          _помітний_макіяж),
)


def _забарвлює(дія):
    """Барвна річ біля обличчя, яка забарвить його саме так (R-CHEV-13, R-CHEV-15, R-CHEV-19)."""
    def умова(д, річ):
        from ..барви_складу import біля_обличчя
        from ..її_барви import забарвлює_обличчя

        return річ.слот in _ДО_ОБЛИЧЧЯ and забарвлює_обличчя(біля_обличчя(річ), д.ситуація.риси_портрета) == дія
    return умова


def _безбарвна_біля_обличчя(проти_шкіри):
    """Чорне, біле чи сіре біля обличчя, світлота якого проти її шкіри саме така (R-CHEV-04)."""
    def умова(д, річ):
        from ..барви_складу import барви_запису, біля_обличчя
        from ..її_барви import світлота_проти_шкіри

        if річ.слот not in _ДО_ОБЛИЧЧЯ:
            return False
        річ = біля_обличчя(річ)
        ключ = ("проти_шкіри", барви_запису(річ))
        if ключ not in д.раз_на_день:
            д.раз_на_день[ключ] = світлота_проти_шкіри(річ, д.ситуація.риси_портрета)
        return д.раз_на_день[ключ] == проти_шкіри
    return умова


ПОЗНАЧКИ = (
    Позначка("R-CHEV-04", "no tint, darker than her skin", _безбарвна_біля_обличчя("темніша")),
    Позначка("R-CHEV-04", "no tint, lighter than her skin", _безбарвна_біля_обличчя("світліша")),
    Позначка("R-CHEV-04", "no tint, as light as her skin", _безбарвна_біля_обличчя("близька")),
    *(Позначка("R-COL-17", f"leans {куди} {чиї} eyes", lambda д, річ, бік=бік: _до_очей(річ, д) == бік, кому=кому)
      for чиї, кому in (("her", ЖІНКА), ("his", ЧОЛОВІК)) for куди, бік in (("with", "за"), ("away from", "проти"))),
    Позначка("R-CHEV-16", "glossy, saturated: tints chin and neck", _блискуча_барва),
    Позначка("R-CHEV-13", "tints her face more", _забарвлює("дужче")),
    Позначка("R-CHEV-13", "vivid tint, partly softened", _забарвлює("пригашено")),
    Позначка("K-PAL-09", "outside her palette",
             lambda д, річ: річ.слот in _ДО_ОБЛИЧЧЯ and _поза_вікнами(річ, д)),
    Позначка("K-PAL-09", "tints her face less", lambda д, річ: _поза_вікнами(річ, д) and _забарвлює("м'якше")(д, річ)),
    Позначка("K-PAL-16", "borderline",
             lambda д, річ: річ.слот in _ДО_ОБЛИЧЧЯ and _бік_відомий(д, ()) and _вирок(річ, д) == "межа"),
)
