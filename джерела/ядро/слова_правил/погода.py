"""Тепло й погода: слова й позначки, які потрібні стилістці, бо код цього не вирішує (теми 4, 10, 11). Саму придатність
речі до погоди судить `правила_речі/погода.py`, тепло складеного — `величини/тепло.py`.

- K-WEA-03 — «garment L* below ~55 and fit class cling», «same colour, looser cut … first and lighter colour, same cut
  second». Число 55 корпус сам зве неперевіреним (T4), тож воно лише ставить позначку й нічого не знімає. Чи буде жінка на
  прямому сонці, каже етап її дня (`Етап.сонце`): у затінку правило мовчить, а де вона не сказала, слово віддає це
  стилістці.
- K-WEA-07 — «панчішне під штанами може зігрівати незалежно від того, чи його видно»: у мороз під штани, яких запис не
  засвідчує теплими, — теплі колготки чи термобілизна. Свій шар ніг — не те саме, що захист застебнутого пальта.
- K-WEA-08 — «шовкова хустка взимку під пальтом цілком носиться — вона просто не виконує теплової функції».
- K-OUT-01 — у мороз довжину й стан верхнього шару вирішує тепло, а не пропорції; складене перевіряє `величини/тепло.py`.
- K-OUT-16 — тепло речі не обіцяє, що тепло буде їй.
- K-OUT-20 — плащова оболонка захищає, а не гріє: «теплий шар під неї або тепле пальто». Котре з двох, вирішує той
  самий перелік, за яким читач і суд приймають склад (`Виконання.групи`): тренч закриває верхній шар дня, лише коли він її
  власний чи названий нею або теплого верхнього в пулі нема. Інакше склад із самим тренчем відхилять, і слово радить пальто.
- K-OUT-24 — «у дублянки шкіра стримує вітер, а утеплювач гріє»: слово — лише про дублянку, за сильного вітру в холод, і
  без обіцянки захисту від дощу чи мокрого снігу, якого тип речі не засвідчує."""
from ..відтінки import ВІДТІНКИ
from ..місце_речі import СЛОТИ
from ..правила_речі.погода import прикраса_шиї
from ..придатність import ПІД_ВЕРХНІМ, ТЕПЛО_СМУГИ, лише_захист
from . import ВИБІР, РЕМОНТ, СКЛАДАННЯ, Позначка, Слово
from .умови import погода, сказала, усі, є

ТЕМНЕ_НА_СОНЦІ = 55   # K-WEA-03, L*
_МОРОЗ = погода("frost", "deep_frost")


def _світлота(річ):
    """L* основного кольору речі; None — запис кольору не певний."""
    колір = річ.поля["колір"].значення if "колір" in річ.поля else None
    if not isinstance(колір, dict):
        return None
    точка = колір.get("lab") or ВІДТІНКИ.get(колір.get("color"), {}).get("lab")
    return точка[0] if точка else None


def _сонце_можливе(д):
    """Спека, і вона сказала про пряме сонце або не сказала, що сонця не буде: затінок на кожному денному етапі надворі чи
    надворі лише ввечері й уночі. Частини дня не сказала — сонце можливе. У тепло сонця не припускаємо: лише її слово."""
    if д.погода not in ("hot", "warm"):
        return False
    етапи = д.ситуація.сказала["етапи"] if д.ситуація is not None else ()
    етапи = етапи if isinstance(етапи, tuple) else ()
    if д.погода == "warm":
        return any(е.сонце == "direct_sun" and е.надворі is not False for е in етапи)
    надворі = [е for е in етапи if е.надворі is not False]
    return (not надворі or any(е.сонце == "direct_sun" for е in етапи)
            or any(е.частина_дня not in ("evening", "night") and е.сонце != "shade" for е in надворі))


def _гріє_на_сонці(д, річ):
    крій = річ.код.get("fit")
    if not (річ.слот in ПІД_ВЕРХНІМ and крій is not None and крій.значення == "tight") or not _сонце_можливе(д):
        return False
    світлота = _світлота(річ)
    return світлота is not None and світлота < ТЕМНЕ_НА_СОНЦІ


def _лише_прикраса(д, річ):
    return д.погода in ТЕПЛО_СМУГИ and прикраса_шиї(річ, д.погода)


def _вкриває_ноги_в_холод(д, річ):
    return д.погода in ТЕПЛО_СМУГИ and річ.слот in ("низ", "сукня", "комплект")


def _оболонка(д, річ):
    return д.погода in ТЕПЛО_СМУГИ and річ.слот == "верхній_шар" and лише_захист(річ)


def _закриває_верхній(д, річ):
    """Чи приймуть цього дня склад, де ця річ — єдиний верхній шар; у холод — поверх теплого шару.
    Без пулу цього не знаємо — ні."""
    if д.виконання is None:
        return False
    if д.виконання.плащ_над_теплим:
        return True
    групи = д.виконання.групи.get(СЛОТИ["верхній_шар"], ())
    return not групи or any(річ.ід in група for група in групи)


def _оболонка_закриває(д, речі):
    return any(_оболонка(д, р) and _закриває_верхній(д, р) for р in речі)


def _оболонка_не_закриває(д, речі):
    return any(_оболонка(д, р) for р in речі) and not _оболонка_закриває(д, речі)


def _серед(ознака):
    return lambda д, речі: any(ознака(д, р) for р in речі)


ПОЗНАЧКИ = (
    Позначка("K-WEA-03", "hot in direct sun", _гріє_на_сонці),
    Позначка("K-WEA-08", "decorative, not warm", _лише_прикраса),
)
СЛОВА = (
    Слово("K-WEA-03",
          "Only if her words or the sun of a stage put her in direct sun: instead of a piece noted hot in direct sun take the "
          "same dark colour in a looser cut, or a lighter colour in the close cut.",
          _серед(_гріє_на_сонці)),
    Слово("K-WEA-08",
          "In the cold a light scarf only decorates, under the coat; where her neck needs cover, choose a warm one.",
          _серед(_лише_прикраса), (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-WEA-07",
          "A closed coat is not a leg layer: in frost, under trousers not recorded as warm, name warm tights or thermal "
          "leggings in additions.",
          _серед(_вкриває_ноги_в_холод), (СКЛАДАННЯ, РЕМОНТ, ВИБІР)),
    Слово("K-OUT-01",
          "In frost warmth, not proportion, sets coat length; keep it closed, and do not call an oversized coat warmer.",
          усі(_МОРОЗ, є("верхній_шар")), (СКЛАДАННЯ,)),
    Слово("K-OUT-16",
          "Say what each layer adds. Never promise that she will be warm or name a temperature a piece is good for.",
          _МОРОЗ, (ВИБІР,)),
    # У ремонті тренч без пальта, якого день вимагає, не стоїть: такий склад відхиляє читач складання.
    Слово("K-OUT-20",
          "A trench or raincoat blocks rain and wind but does not warm, so today it cannot be the only outer layer: take a warm "
          "coat.",
          _оболонка_не_закриває, (СКЛАДАННЯ,)),
    Слово("K-OUT-20.under",
          "The trench or raincoat may be the outer layer today, but it blocks rain and wind and does not warm: put a layer "
          "whose row says warm beneath it.",
          _оболонка_закриває, (СКЛАДАННЯ, РЕМОНТ)),
    Слово("K-OUT-24",
          "A shearling suits this wind: its leather side stops the wind, its wool warms; do not promise it keeps rain or wet "
          "snow out.",
          усі(погода(*ТЕПЛО_СМУГИ), сказала("смуга_вітру", "strong"), є("верхній_шар", "material", "shearling"))),
)
