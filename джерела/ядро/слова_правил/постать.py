"""Постать і силует: слова тем 1, 4, 6 і 10 корпусу про її мету й форму образу та позначки про край на її зріст, крок і
тримання. Що код вирішує сам — черга за її зоною, межа за її рухом — у `правила_речі/постать_і_силует.py`; що видно лише
на складеному — у `величини/`."""
from ..величини.обсяг_силуету import об_ємні_місця
from ..запис import ШКАЛИ
from ..мірка_подолу import край_на_ній
from ..пам_запиту import раз
from ..правила_речі.основа import кандидати, певно, положення
from ..правила_речі.постать_і_силует import МІСЦЯ_КРАЮ, вузький_крок, сповзає
from ..річ import носії
from . import ВИБІР, ОПИС, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .умови import будь, є, усі

_МІСЦЕ = {код: номер for номер, код in enumerate(ШКАЛИ["тіло"])}
_УСІ = (СКЛАДАННЯ, РЕМОНТ, ВИБІР, ОПИС)


def _факти(д):
    return д.частини.get("постать_і_силует") or {}


def _вище(д, _речі):
    return bool(_факти(д).get("вище"))


def _зона(д, _речі):
    return bool(_факти(д).get("зони"))


def _є(місця, ознака):
    """Серед речей на одному з місць є така, чий запис (чи запис частини комплекту) певно має ознаку."""
    def умова(д, речі):
        return any(раз(д.раз_на_день, (ознака, id(р)), р,
                       lambda р=р: any(ч.слот in місця and ознака(ч) for ч in носії(р))) for р in речі)
    return умова


def _смуги(річ):
    return "stripes" in кандидати(річ, "print", "motif")


def _край_спідниці(річ):
    """Спідниця чи сукня міні, міді або максі: довжина до коліна застережень корпусу не має."""
    край = положення(річ, "length")
    return певно(річ, "kind", ("skirt", "dress")) and bool(край) and "knee" not in край and "above_knee" not in край


def _укорочені_штани(річ):
    край = положення(річ, "length")
    return певно(річ, "kind", ("trousers",)) and bool(край) and _МІСЦЕ[край[-1]] <= _МІСЦЕ["low_calf"]


def _поведінка(річ):
    from ..форма_виробу import з_виробу

    форма = з_виробу(річ)
    return форма is not None and форма.поведінка is not None


def _об_ємна_пара(д, речі):
    місця = set()
    for р in речі:
        місця |= раз(д.раз_на_день, (об_ємні_місця, id(р)), р, lambda р=р: об_ємні_місця(р, д.раз_на_день))
        if місця >= {"верх", "низ"}:
            return True
    return False


СЛОВА = (
    Слово("K-SIL-01",
          "One clear shape: wide over narrow, narrow over wide, straight, waisted or cocoon; mix two only to deconstruct.",
          _об_ємна_пара),
    Слово("K-SIL-03",
          "Volume on both halves wants one line: waist, fitted piece, bare wrist, ankle or neck; record it in visible_line.",
          _об_ємна_пара),
    Слово("K-MAT-02",
          "Structured cloth holds shape (A, V, sharp waist), fluid cloth falls (column, soft waist, bias): never swap. Set "
          "material_role on the shaping piece.",
          _є(("верх", "низ", "сукня", "верхній_шар"), _поведінка), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-SIL-10",
          "Midi ends at the calf's narrowest, ankle bare or slim boot to the hem, never a shaft mid-calf. Mini: legs are "
          "the focus. Maxi: add height, lift or volume.",
          _є(("низ", "сукня"), _край_спідниці)),
    Слово("K-SIL-09",
          "A dress or jumpsuit alone looks dressed, not styled: add a layer, structured accessory or hem-toned shoes.",
          є("сукня"), (СКЛАДАННЯ,)),
    Слово("K-FIT-06",
          "Oversized is a choice, not a misfit. One clearer line, such as a slim piece, a bare wrist or ankle, or a waist, can "
          "make it look intended. None is required: keep her comfort and coverage.",
          є(("верх", "низ", "сукня", "верхній_шар"), "fit", "oversized"), (РЕМОНТ, ВИБІР, ОПИС)),
    Слово("т6 §3.1a",
          "A loose top over a mid- or high-rise bottom may be tucked at the front only: it shows the waist and keeps the drape. "
          "Do not promise longer legs.",
          усі(є("верх", "fit", "relaxed", "oversized"), є("низ", "rise", "mid", "high")), (РЕМОНТ, ВИБІР)),
    # Її зона.
    Слово("K-BOD-02",
          "Work from her measurements and stated aim, never a body-type label. For the area she named choose one route: volume "
          "or detail elsewhere, or a clean line there. Never call it a flaw.",
          _зона, _УСІ),
    Слово("K-MAT-06",
          "Over the area she wants to downplay, choose cloth that skims or falls free, not cloth that clings.",
          усі(_зона, є(None, "fit", "tight"))),
    Слово("K-COL-08",
          "The eye goes to the lightest, brightest and shiniest piece: put it away from the area she wants to downplay, and "
          "keep that area darker, matte and calm.",
          _зона, (СКЛАДАННЯ, РЕМОНТ, ВИБІР)),
    Слово("R-HELM-07",
          "Do not claim that vertical stripes slim or horizontal ones widen. Judge their direction, spacing and contrast "
          "against the ground, and promise no effect on her shape.",
          усі(будь(_зона, _вище), _є(("верх", "низ", "сукня", "верхній_шар"), _смуги)), _УСІ),
    # Довша лінія.
    Слово("K-BOD-05",
          "For a longer line, name where the vertical starts and where it breaks in this outfit, using the known rise, hem and "
          "shoe tone. Never cite an ideal leg proportion.",
          _вище, _УСІ),
    Слово("K-SIL-04",
          "For a longer line, build one vertical: an open long layer, a placket, pressed creases, or top and bottom in one tone.",
          _вище),
    Слово("K-SIL-07",
          "For the longer line she asked for, remove breaks: shoes close in tone to the hem, tights or skin, a low vamp, a "
          "pointed toe, trousers that do not crumple on the shoe, a slit where the leg is narrowest. One alone does little.",
          усі(_вище, є("взуття"))),
    Слово("K-FIT-04",
          "For the longer line she asked for, let the high or mid waistband show: tuck the top or take one that "
          "ends at the waist.",
          усі(_вище, є("низ", "rise", "high", "mid"))),
    Слово("K-ACC-02",
          "Belt only over a fitted or tucked line. Short torso or undefined waist: scarf, layer or jewellery first unless "
          "she wants a belt. On the hips it shortens the leg; for a longer line match it to the garment.",
          є("пояс"), (РЕМОНТ, ВИБІР)),
    Слово("т6 §3.1c",
          "Full-length trousers that fall to the shoe keep her line unbroken; a cropped leg interrupts it, so choose it only on "
          "purpose.",
          усі(_вище, _є(("низ",), _укорочені_штани))),
)


# Відтинки тіла між орієнтирами, висоту яких код знає (`мірка_подолу`), і слова про край на ній.
_ВІДТИНКИ = (("waist", "hip", "on her the hem falls waist to hip"), ("hip", "knee", "on her the hem falls hip to knee"),
             ("knee", "mid_calf", "on her the hem falls knee to calf"), ("mid_calf", "floor", "on her the hem falls below the calf"))
_НИЖЧЕ, _ВИЩЕ = "hem lower on her than on the model", "hem higher on her than on the model"


def _край_на_ній(д, річ):
    """Слова про край на ній, коли сантиметри крамниці й її зріст певно ведуть його не туди, куди каже запис; інакше None."""
    на_ній = край_на_ній(річ, д.профіль) if річ.слот in МІСЦЯ_КРАЮ else None
    записаний = положення(річ, "length") if на_ній else ()
    if not записаний or set(записаний) & set(на_ній):
        return None
    for від, до, слова in _ВІДТИНКИ:
        відтинок = range(_МІСЦЕ[від], _МІСЦЕ[до] + 1)
        if _МІСЦЕ[на_ній[0]] in відтинок and _МІСЦЕ[на_ній[-1]] in відтинок:
            # Запис на самій межі відтинка (коліно, найширше литки) — уже інше місце; підлога — ще той самий.
            if not all(_МІСЦЕ[від] < _МІСЦЕ[к] and (_МІСЦЕ[к] < _МІСЦЕ[до] or к == "floor") for к in записаний):
                return слова
            break
    return _НИЖЧЕ if _МІСЦЕ[на_ній[0]] > _МІСЦЕ[записаний[-1]] else _ВИЩЕ


def _каже(слова):
    return lambda д, річ: раз(д.раз_на_день, ("край_на_ній", id(річ)), річ, lambda: _край_на_ній(д, річ)) == слова


def _у_русі(вада):
    """Вада кроку чи тримання; день, про який вона сказала, що лише сидітиме, про неї не питає."""
    return lambda д, річ: _факти(д).get("сидить") is not True and any(вада(ч) is True for ч in носії(річ))


ПОЗНАЧКИ = (
    *(Позначка("K-LEN-01", слова, _каже(слова)) for слова in (*(с for *_, с in _ВІДТИНКИ), _НИЖЧЕ, _ВИЩЕ)),
    Позначка("K-P0-01", "narrow hem shortens her step", _у_русі(вузький_крок)),
    Позначка("K-P0-01", "may slip when she moves", _у_русі(сповзає)),
)
