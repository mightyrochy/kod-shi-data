"""Верхній шар: як його обирати за її зоною чи морозом і як носити (тема 11, тема 12 про жакет, K-WEA-02).

Що рахує код, тут не повторюють: краї, місце для светра й об'єм — `величини/{краї_шарів,шар_під_шаром}`, стан піл —
`величини/носіння_верхнього_шару`, черга за її зоною й примірка — `правила_речі/верхній_одяг`. Слова про носіння йдуть
туди, де образ уже складено (ремонт, вибір, опис): там видно, чи є в ньому саме така річ, а запит складання не росте.
"""
from сценарій import МОРОЗНІ_СМУГИ, СИЛЬНИЙ_ВІТЕР

from .. import придатність
from ..величини.носіння_верхнього_шару import є_пояс
from ..мета_дня import мета_дня
from ..правила_речі.основа import певно, положення, розгорнути
from . import ВИБІР, ОПИС, РЕМОНТ, СКЛАДАННЯ, Слово
from .умови import погода, усі

_НОСІННЯ = (ВИБІР, ОПИС)
_ШАР = "верхній_шар"
# Поли розводять, коли тепла вистачає й так (K-OUT-01, K-OUT-32: «не мороз»; холод — застібнуто, `стан_піл`).
_М_ЯКО = погода("cool", "mild", "warm")
_ВІДКЛАДНИЙ = ("lapels", "shirt_collar", "open_collar")
_ПИШНИЙ_РУКАВ = ("puff", "lantern")
# «Довге» пальто — певно нижче коліна: межу K-OUT-10 корпус словом «довге» лишає без числа.
_КОРОТКЕ = frozenset({"bust", "underbust", "waist"})
_ДОВГЕ = frozenset({"below_knee", "mid_calf", "low_calf", "ankle", "foot", "floor"})


def _факт(д, поле):
    ситуація = д.ситуація
    факт = ситуація.сказала.get(поле) or ситуація.виведено.get(поле)
    return () if факт is None else розгорнути(факт.значення)


def _вітер(д):
    return СИЛЬНИЙ_ВІТЕР in _факт(д, "смуга_вітру")


def _вітер_чи_холод(д, _речі):
    return _вітер(д) or д.погода in (*МОРОЗНІ_СМУГИ, "cold")


def _прохолодно_чи_вітер(д, _речі):
    return д.погода == "cool" or д.погода == "mild" and _вітер(д)


def _тихо(д, _речі):
    return not _вітер(д)


def _зони(д):
    """Зони, від яких вона просила відвести погляд."""
    return мета_дня(д.ситуація).зони


def _просить_стегна(д, _речі):
    """K-OUT-39 для стегон додає ширини вгорі, тож мовчить, коли вона відводить погляд і від плечей."""
    return "hips" in _зони(д) and "shoulders" not in _зони(д)


def _хоче_лінії_талії(д, _речі):
    """Окремого слова «покажи талію» розмова не має: мета «лестити» — найближче, що вона каже сама."""
    return мета_дня(д.ситуація).мета == "flatter" and "belly" not in _зони(д)


def _шар(вимога):
    return lambda _д, речі: any(р.слот == _ШАР and вимога(р) for р in речі)


def _на(місця, вимога):
    return lambda _д, речі: any(р.слот in місця and вимога(р) for р in речі)


def _однобортне(річ):
    return певно(річ, "front_closure", ("single_breasted",))


def _довге_гладке(річ):
    """K-OUT-10: довге однобортне пальто без рисунка й пояса — одне суцільне полотно."""
    рівні = положення(річ, "length")
    return (певно(річ, "kind", ("coat",)) and _однобортне(річ) and певно(річ, "print", ("none",))
            and є_пояс(річ) is False and bool(рівні) and _ДОВГЕ.issuperset(рівні))


def _плащ_із_поясом(річ):
    return є_пояс(річ) is True and (певно(річ, "nickname", ("trench",)) or придатність.лише_захист(річ))


def _двобортне_з_поясом(річ):
    return певно(річ, "front_closure", ("double_breasted",)) and є_пояс(річ) is True


def _прямий_стьобаний(річ):
    return (певно(річ, "surface", ("quilted",)) and певно(річ, "silhouette", ("straight",)) and є_пояс(річ) is False)


def _вузький_шар(річ):
    return певно(річ, "fit", ("tight",)) and певно(річ, "sleeve_shape", ("slim", "straight"))


def _накинути_можна(річ):
    """K-OUT-33: плече тримає лише вшивний рукав із лацканами."""
    return певно(річ, "armhole", ("set_in",)) and певно(річ, "collar", ("lapels",))


def _жакет(річ):
    return певно(річ, "kind", ("jacket",)) and певно(річ, "collar", ("lapels",))


def _короткий_жакет(річ):
    """K-MEN-02: про куці пропорції є що сказати, коли жакет певно не довший за талію, або він її власний."""
    рівні = положення(річ, "length")
    return _жакет(річ) and (річ.чия is not None or bool(рівні) and _КОРОТКЕ.issuperset(рівні))


def _сорочка_з_довгим_рукавом(річ):
    return певно(річ, "collar", ("shirt_collar",)) and певно(річ, "sleeve_length", ("wrist", "hand"))


_ПИШНИЙ_ПІД_ВУЗЬКИМ = усі(_на(("верх", "сукня"), lambda р: певно(р, "sleeve_shape", _ПИШНИЙ_РУКАВ)), _шар(_вузький_шар))

СЛОВА = (
    Слово("K-WEA-02", "In frost the coat is the outfit: choose coat, hat, scarf and boots first.",
          усі(погода(*МОРОЗНІ_СМУГИ), _шар(lambda р: True)), (СКЛАДАННЯ,)),
    Слово("K-OUT-39", "She wants less focus on her hips: outerwear with defined shoulders, a wide collar or fur trim at the "
          "neck balances them.",
          усі(_просить_стегна, _шар(lambda р: True))),
    Слово("K-OUT-10", "A long plain single-breasted coat worn closed can look like one heavy block: break it with a scarf, a "
          "visible collar or an open front.", усі(_М_ЯКО, _шар(_довге_гладке)), (РЕМОНТ, *_НОСІННЯ)),
    Слово("K-OUT-11", "Her own coat may clash with the hem or volume beneath it. Before replacing anything, change how it is "
          "worn: open it or belt it.",
          усі(_М_ЯКО, _шар(lambda р: р.чия is not None), _на(("сукня", "низ"), lambda р: True)), (РЕМОНТ,)),
    Слово("K-OUT-13", "The high collar of this outer layer already shields the neck: close it to the top, and skip the scarf "
          "or keep it thin.",
          усі(_вітер_чи_холод, _шар(lambda р: певно(р, "collar", ("turtleneck",)))), (РЕМОНТ, *_НОСІННЯ)),
    Слово("K-OUT-19", "Knot the trench belt rather than buckling it neatly; when the trench is worn open, tie the belt at "
          "the back.", усі(_М_ЯКО, _шар(_плащ_із_поясом)), _НОСІННЯ),
    Слово("K-OUT-26", "This straight puffer regains a waist with a belt over it, if the padding is thin or medium; skip it "
          "on a very thick one.",
          усі(_хоче_лінії_талії, _шар(_прямий_стьобаний)), (РЕМОНТ, *_НОСІННЯ)),
    Слово("K-OUT-29", "Optional styling: turn the coat collar up for a livelier line and some neck cover.",
          усі(_прохолодно_чи_вітер, _шар(lambda р: певно(р, "kind", ("coat",)) and певно(р, "collar", _ВІДКЛАДНИЙ))),
          _НОСІННЯ),
    Слово("K-OUT-32", "Puffy sleeves do not fit into this slim outer layer: take a roomier one or a cape.",
          _ПИШНИЙ_ПІД_ВУЗЬКИМ, (РЕМОНТ, *_НОСІННЯ)),
    Слово("K-OUT-33", "Its set-in shoulders and lapels let this coat be draped over the shoulders, only for a short, mild "
          "transfer.", усі(_М_ЯКО, _ПИШНИЙ_ПІД_ВУЗЬКИМ, _шар(_накинути_можна)), _НОСІННЯ),
    Слово("K-OUT-35", "This double-breasted coat can be worn open only with its belt taken off; otherwise fasten it.",
          усі(_М_ЯКО, _тихо, _шар(_двобортне_з_поясом)), _НОСІННЯ),
    Слово("K-MEN-02", "Judge a short blazer, high button and short lapels as one fault, not three, and no fault if cropped by "
          "design; a stiff suit build on a casual blazer looks borrowed.",
          _шар(_короткий_жакет), (РЕМОНТ, *_НОСІННЯ)),
    # K-MEN-06 — про манжет: рукав сорочки тримає застебнутий на зап'ясті манжет.
    Слово("K-MEN-04", "Under the blazer show a narrow strip of shirt cuff, buttoned to hold at the wrist; end the jacket sleeve "
          "at the wrist bone or push it up; tuck collar points under the lapels unless worn over on purpose.",
          усі(_шар(_жакет), _на(("верх",), _сорочка_з_довгим_рукавом)), _НОСІННЯ),
    Слово("K-MEN-08", "Buttoned, a blazer needs a mid or high waistband that meets its button; with a low rise wear it open.",
          усі(_шар(_жакет), _на(("низ",), lambda р: певно(р, "rise", ("low",)))),
          (СКЛАДАННЯ, РЕМОНТ, *_НОСІННЯ)),
)
