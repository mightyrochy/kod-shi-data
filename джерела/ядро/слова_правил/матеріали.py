"""Матеріали, фактури й рисунки: чого код не вирішує, доходить до стилістки словом, а факт про рисунок — у рядку речі.

Що рахується кодом, тут не повторюють: перегук рисунків і тло — `величини`, рельєф одного тону — `величини/блиск`."""
from .. import під_день, фактура
from ..величини.схема import вхід_схеми
from ..драбина import НОМЕР
from ..запис import _основа
from ..палітра_рисунка import _НА_ВИДУ_ПЛОЩІ, домінанта, колір_її, контраст_її, м_якший_за_неї, різкіший_за_неї
from ..правила_речі import основа
from ..рисунок import Рисунок, спостереження
from ..річ import носії
from . import ВИБІР, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово, умови
from .умови import усі

# Тканини, які читаються зимовими (K-MAT-03); літня — льон.
_ЗИМОВІ = ("tweed", "velvet", "flannel", "chunky_knit")


def _тканина(річ):
    return основа.код(річ, "fabric_type")


def _волокна(річ):
    """(волокно, частка) лицьової тканини."""
    return _основа({"fiber": основа.код(річ, "fiber") or []})


def _з_льону(річ):
    """Лляна тканина чи склад, у якому є лише льон."""
    волокна = _волокна(річ)
    return _тканина(річ) == "linen" or bool(волокна) and all(волокно == "linen" for волокно, _ in волокна)


def _чужа_пора(д, речі):
    """K-MAT-03: спека поруч із зимовою тканиною чи мороз поруч із льоном."""
    if д.погода in ("hot", "warm"):
        return any(_тканина(р) in _ЗИМОВІ for р in речі)
    if д.погода in ("frost", "deep_frost"):
        return any(map(_з_льону, речі))
    return False


def _вовняне_пальто(річ):
    """Пальто з вовною в основі й названою часткою (K-OUT-18)."""
    if річ.слот != "верхній_шар" or основа.код(річ, "kind") != "coat":
        return False
    return any(волокно == "wool" and частка is not None for волокно, частка in _волокна(річ))


def _два_пальта(д, речі):
    """Пальто обирають: їх щонайменше два, і день не теплий (без погоди — купівля)."""
    return д.погода not in ("mild", "warm", "hot") and sum(map(_вовняне_пальто, речі)) >= 2


def _ошатний_чи_робочий(д, речі):
    """Робота чи співбесіда, стиль «тихої розкоші» або хоч один етап дня, що вимагає `smart` і вище."""
    if умови.нагода("work", "job_interview")(д, речі) or умови.назвала_стиль("quiet_luxury")(д, речі):
        return True
    return any(основа.щаблі(смуга)[0] >= НОМЕР["smart"] for _, смуга in під_день.смуги_нагоди(д))


def _великі_деталі(_д, речі):
    """K-SIL-06: серед речей є груба фактура чи великий рисунок — є що порівняти з рештою деталей."""
    return any(фактура.рельєф(ч) == "рельєфне" or "large" in основа.кандидати(ч, "print", "scale")
               for р in речі for ч in носії(р))


def _тональна(д, _речі):
    схема = вхід_схеми(д.ситуація).схема
    return схема is not None and схема.код == "tonal"


# K-COMP-06: «in a conservative context» — стриманий день, тихий намір чи стиль, або одноколірна схема.
_тихий_день = умови.будь(_тональна, умови.тихо, умови.нагода("work", "job_interview", "mourning"),
                         умови.назвала_стиль("minimalism", "quiet_luxury"))


def _гладке_й_рельєфне(_д, речі):
    return {"гладке", "рельєфне"} <= {фактура.рельєф(р) for р in речі}


def _відмовилась_від_рисунка(д, _речі):
    """т6 §3.4a: вона відмовила речі, названій самим рисунком."""
    відмови = д.відмови if isinstance(д.відмови, dict) else {}
    return any(set(запис) == {"print"} for запис in відмови.get("речі") or ())


def _її_барви(д):
    """(вікна палітри, контраст обличчя) — раз на день: вони не залежать від речі."""
    if "її_рисунок" not in д.раз_на_день:
        from ..її_барви import вікна_ситуації

        д.раз_на_день["її_рисунок"] = (вікна_ситуації(д.ситуація), контраст_її(д.ситуація))
    return д.раз_на_день["її_рисунок"]


def _рисунки_на_виду(річ):
    """Суцільні рисунки речі біля обличчя чи на великій площі."""
    if річ.слот not in _НА_ВИДУ_ПЛОЩІ:
        return ()
    записи = спостереження(річ) or ()
    return tuple(Рисунок(річ.ід, річ, з, "так", None, len(записи) == 1) for з in записи)


def _чужий_колір(д, річ):
    """Вирок вікон залежить лише від головної барви — раз на барву за день (рядків тисячі)."""
    вироки = д.раз_на_день.setdefault("барва_рисунка", {})
    for р in _рисунки_на_виду(річ):
        барва = домінанта(р)
        if барва is None:
            continue
        if барва not in вироки:
            вироки[барва] = колір_її(р, _її_барви(д)[0])
        if вироки[барва] == "ні":
            return True
    return False


def _різкий_рисунок(д, річ):
    рисунки = _рисунки_на_виду(річ)
    return bool(рисунки) and any(різкіший_за_неї(р, _її_барви(д)[1]) == "так" for р in рисунки)


def _тихий_рисунок(д, річ):
    """Рисунок гучніший бодай в одному місці речі тихим її не робить."""
    рисунки = _рисунки_на_виду(річ)
    return bool(рисунки) and all(м_якший_за_неї(р, _її_барви(д)[1]) for р in рисунки)


СЛОВА = (
    Слово("K-MAT-03",
          "Linen and seersucker read summer; tweed, velvet, flannel, chunky knit read cold: off season a mistake even if "
          "warm enough, except in climate-controlled rooms.", _чужа_пора,
          (СКЛАДАННЯ, РЕМОНТ, ВИБІР)),
    Слово("K-OUT-18",
          "Similar wool coats: about 60-70% wool or more is usually warmer and keeps shape better. A hint, not a cutoff.",
          _два_пальта),
    Слово("T3-17",
          "Prefer clean finish, matte or deep surface, a complex shade, simple construction; shoes and bag equally cared "
          "for. Never call a piece expensive or cheap.", _ошатний_чи_робочий),
    # K-SIL-06 з K-SYS-08, п.16: рисунок, вага аксесуара й грубість фактури — проти решти видимих деталей.
    Слово("K-SIL-06",
          "Print size, bag or jewellery mass, coarse knit, pile, quilting: in scale together, or one leads on purpose.",
          _великі_деталі),
    Слово("K-COMP-06",
          "A quiet look short of interest: texture first, smooth against raised, before another colour or print.",
          усі(_тихий_день, _гладке_й_рельєфне), (СКЛАДАННЯ,)),
    Слово("T6-3.4a", "She refused a print: for interest use two or three solid colour blocks from her palette "
          "instead, not a quieter version of that print.", _відмовилась_від_рисунка),
)

ПОЗНАЧКИ = (
    Позначка("K-PAL-10", "off-palette print", _чужий_колір),
    Позначка("K-PAL-10", "print contrast above hers", _різкий_рисунок),
    Позначка("K-PAL-10", "print softer than her contrast", _тихий_рисунок),
)
