"""Постать і силует: слова тем 1, 4, 6 і 10 корпусу про її мету й форму образу та позначки про край на її зріст, крок і
тримання. Що код вирішує сам — черга за її зоною, межа за її рухом — у `правила_речі/постать_і_силует.py`; що видно лише
на складеному — у `величини/`.

Одне правило — одне слово. K-SIL-01 — разом із K-SIL-03 (лінія за об'єму обох половин; сам запис `visible_line` велить
завдання, а суд бачить його відсутність). K-SIL-04, довша лінія, — із K-SIL-07, K-FIT-04, K-SHO-04 і т6 §3.1c. K-COL-08,
її зона, — із K-MAT-06 і половиною K-BOD-02 про деталь деінде; куди вона хоче, щоб дивились, каже K-COMP-02 (`нагода`);
решта K-BOD-02, K-BOD-05 і R-HELM-07 — як про це писати, тож лише там, де пишуть причину. K-SIL-10 складене за речами:
довжина й крій лише тих спідниць, що є. K-LEN-01 для речей без мірки крамниці знає тільки напрям: край на ній нижче чи
вище, ніж на моделі. K-SIL-09 у холод мовчить: верхній шар дня вже дає сукні третю річ (`величини/третя_річ`).

Чоловікові (`кому`): постаті, якої він не просив міняти, не виправляють (K-MEN-09), тож кожне слово про неї чекає його мети, а
вільне з вільним законне й без вузької деталі (K-MEN-07). K-LEN-01 веде ростовку — S, R чи L (K-MEN-28, K-MEN-31, K-MEN-32).
K-SIL-04 — разом із K-MEN-31, а K-MEN-34 розмови — з K-MEN-32 і K-MEN-33: мети «міцніший» чи «вужчі плечі» запис дня не має.
K-SIL-10 оживає, коли спідниця його або він її попросив (K-MEN-72). K-BOD-02 спільне: карт фігур воно не називає."""
from ..величини.обсяг_силуету import об_ємні_місця
from ..мірка_подолу import край_на_ній, край_оцінено, проти_моделі
from ..місце_речі import за_записом
from ..пам_запиту import раз
from ..питання_речі import ВИДИ, ШКАЛА
from ..правила_речі.основа import запис
from ..правила_речі.постать_і_силует import МІСЦЯ_КРАЮ, вузький_крок, сповзає
from ..придатність import ТЕПЛО_СМУГИ
from ..стать import ЖІНКА, ЧОЛОВІК
from . import ВИБІР, ОПИС, РЕМОНТ, РОЗМОВА, СКЛАДАННЯ, Позначка, Слово
from .верхній_шар import _піджаки
from .умови import будь, назвала_стиль, не, носії, погода, усі, є, є_пункт

_МІСЦЕ = {слово: номер for номер, слово in enumerate(ШКАЛА)}
_ПРИЧИНА = (ВИБІР, ОПИС)  # причину вибору картка бере фактом, тож межі її слів — і там


def _факти(д):
    return д.частини.get("постать_і_силует") or {}


def _куди_йде_око(д):
    """K-COL-08 в обидва боки: світле, яскраве й блискуче — туди, куди вона хоче, щоб дивились."""
    if _показати(д, ()):
        return "The area she wants to show: the lightest, brightest or shiniest piece goes there."
    return ("The area she wants to downplay: darker, matte, calm cloth that skims and does not cling. The lightest, brightest "
            "or shiniest piece, volume and detail go elsewhere.")


def _вище(д, _речі):
    return bool(_факти(д).get("вище"))


def _зона(д, _речі):
    return bool(_факти(д).get("зони"))


def _показати(д, _речі):
    return bool(_факти(д).get("показати"))


def _є(місця, ознака):
    """Серед речей на одному з місць є така, чий запис (чи запис речі комплекту) певно має ознаку."""
    def умова(д, речі):
        return any(раз(д.раз_на_день, (ознака, id(р)), р,
                       lambda р=р: any(за_записом(ч) in місця and ознака(ч) for ч in носії(р))) for р in речі)
    return умова


def _смуги(запис):
    return є_пункт(запис.рисунки, "stripe")


_ДОВЖИНИ = (("widest hips", "mid-thigh", "mini makes legs the focus"),
            ("below knee", "below calf", "midi ends at calf's narrowest, over bare ankle or slim boot"),
            ("ankle", "floor", "maxi needs height, lift, volume"))


def _мапа_спідниць(запис):
    """K-SIL-10: що корпус каже про довжину й крій цієї спідниці чи сукні. Довжина до коліна застережень не має; крій —
    один, найпомітніший: складки, вузька пряма, м'яка тканина, що спадає, чи розширена донизу."""
    if not ("dress" in запис.місця or запис["kind"].є("skirt") is True):
        return ()
    край, донизу = запис["hem"], запис["toward hem"]
    довжина = tuple(слова for від, до, слова in _ДОВЖИНИ if край.від(від) is True and край.до(до) is True)
    крій = ("pleats add volume, movement" if є_пункт(запис.деталі, "pleats") else
            "pencil is strict" if запис["fit.hips"].є("fitted") is True and донизу.є("tapers", "even") is True else
            "drape flows" if запис["holds shape"].є("drapes") is True else
            "A-line is universal" if донизу.є("flares") is True else None)
    return довжина + ((крій,) if крій else ())


def _сам_обрав_спідницю(д, речі):
    """K-MEN-72: спідниця чи сукня — з його шафи або з його слова."""
    види = {*ВИДИ["dress"], "skirt", "skort"}
    return (any(види.intersection(п["her_wish"].get("kind") or ()) for п in д.бажання)
            or any(р.чия is not None and any(_мапа_спідниць(ч) for ч in носії(р)) for р in речі))


def _спідниці(д, речі):
    """Характер лише тих спідниць і суконь, що є серед речей."""
    є_слова = {слово for р in речі for ч in носії(р) if за_записом(ч) in ("низ", "сукня") for слово in
               раз(д.раз_на_день, (_мапа_спідниць, id(ч)), ч, lambda ч=ч: _мапа_спідниць(ч))}
    порядок = [слова for *_, слова in _ДОВЖИНИ] + sorted(є_слова.difference(с for *_, с in _ДОВЖИНИ))
    return f"Skirts: {'; '.join(с for с in порядок if с in є_слова)}."


_ШИРИНА = tuple(f"fit.{місце}" for місце in ("top", "waist", "hips"))


def _об_ємна(запис):
    """K-FIT-06: форму робить сама річ, а не тіло, хоч в одному місці; «між просторим і об'ємним» — теж вона."""
    return any("voluminous" in запис[ключ].слова for ключ in _ШИРИНА)


def _вільний_верх(запис):
    return запис["fit.top"].від("loose") is True


def _посадка_на_талії(запис):
    return запис["rise"].є("mid", "high") is True


def _об_ємна_пара(д, речі):
    місця = set()
    for р in речі:
        місця |= раз(д.раз_на_день, (об_ємні_місця, id(р)), р, lambda р=р: об_ємні_місця(р, д.раз_на_день))
        if місця >= {"верх", "низ"}:
            return True
    return False


# K-MEN-28: до цього зросту чоловікові шиють коротку ростовку S, від другого — довгу L.
_РОСТОВКА_S_ДО, _РОСТОВКА_L_ВІД = 173, 183


def _ростовка(д):
    """S, L чи None: звичайна ростовка або зросту нема."""
    зріст = д.профіль.get("зріст") if isinstance(д.профіль, dict) else None
    if not зріст:
        return None
    return "S" if зріст < _РОСТОВКА_S_ДО else "L" if зріст >= _РОСТОВКА_L_ВІД else None


def _за_ростовкою(д):
    """K-MEN-31, K-MEN-32: довжини на його зріст; у мороз довжину верхнього шару вирішує тепло (K-MEN-52)."""
    if _ростовка(д) == "L":
        return "At his height regular lengths run short: sleeves reach the wrist bone, trousers the shoe; prefer the long (L) length."
    пальто = "" if д.погода in ("frost", "deep_frost") else " and a coat no lower than the knee"
    return f"At his height regular lengths run long: take a blazer or jacket no lower than the seat{пальто}; prefer the short (S) length."


def _живіт(д, _речі):
    return "belly" in (_факти(д).get("зони") or ())


def _сорочка(запис):
    return запис["kind"].є("shirt") is True and запис["collar.type"].є("shirt") is True


def _класична_сорочка(запис):
    """Сорочка з коміром чи стійкою; вишиванку її крій дозволяє носити й навипуск (K-MEN-29)."""
    return (запис["kind"].є("shirt") is True and запис["collar.type"].є("shirt", "stand") is True
            and not any(р["what"].є("folk ornament") for р in запис.рисунки))


def _навипуск_чи_заправити(д, речі):
    """K-MEN-29: ткана сорочка й низ, у який її заправляють; під піджаком довжини поли не питають."""
    return _є(("верх",), _класична_сорочка)(д, речі) and є(("низ", "комплект"))(д, речі)


def _заправити(_д, речі):
    return ("Under a blazer his shirt is always tucked in." if _піджаки(речі) else
            "His shirt hangs out when its record says \"to wear out\" and it ends at mid-seat; one \"to tuck in\", longer or with "
            "deep tails is tucked in.")


def _штанина_гармошкою(запис):
    """K-MEN-05: прямі чи вузькі штани, чий край на фото певно лежить на підлозі."""
    return (запис["kind"].є("trousers", "jeans") is True and запис["hem"].від("floor") is True
            and запис["fit.hips"].до("straight") is True and запис["toward hem"].є("tapers", "even") is True)



def _футболка_сама(_д, речі):
    """K-MEN-37: футболка — весь верх; вільна сидить за власним правилом (K-MEN-07)."""
    верхи = [ч for р in речі if р.слот in ("верх", "верхній_шар") for ч in носії(р)]
    return bool(верхи) and all(ч["kind"].є("t-shirt") is True and ч["fit.top"].від("loose") is not True for ч in верхи)


def _розстебнутий_комір(_д, речі):
    """K-MEN-50: під коміром сорочки щось видно, лише коли його не закривають светр і краватка."""
    верхи = [ч for р in речі if р.слот == "верх" for ч in носії(р)]
    return (any(_сорочка(ч) for ч in верхи) and all(ч["kind"].є("shirt") is True for ч in верхи)
            and not є(None, "kind", "necktie")(_д, речі))


СЛОВА = (
    Слово("K-SIL-01",
          "One clear shape: wide with narrow, straight, waisted, cocoon. Both halves full: show waist, a fitted piece, wrist, "
          "ankle or neck.",
          _об_ємна_пара, кому=ЖІНКА),
    Слово("K-SIL-01",
          "A loose top with loose trousers is complete on him: no waist or slim piece, only a mid or high rise and hems off the "
          "ground.",
          _об_ємна_пара, (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-SIL-10",
          _спідниці, _є(("низ", "сукня"), _мапа_спідниць), (СКЛАДАННЯ, РЕМОНТ), з_речей=True, кому=ЖІНКА),
    Слово("K-SIL-10",
          _спідниці, усі(_сам_обрав_спідницю, _є(("низ", "сукня"), _мапа_спідниць)), (СКЛАДАННЯ, РЕМОНТ), з_речей=True,
          кому=ЧОЛОВІК),
    Слово("K-LEN-01",
          lambda д: ("Hems are recorded as on the model; on her they fall lower, as a row notes by her height: a model's midi can be her maxi. "
                     if проти_моделі(д.профіль) < 0 else
                     "Hems are recorded as on the model; on her they fall higher, as a row notes by her height: a model's maxi can be her midi. ")
          + "Choose lengths by where they fall on her.",
          усі(lambda д, _речі: bool(проти_моделі(д.профіль)), _є(МІСЦЯ_КРАЮ, lambda запис: запис["hem"].знаємо)),
          (СКЛАДАННЯ,), кому=ЖІНКА),
    Слово("K-LEN-01", _за_ростовкою, lambda д, _речі: _ростовка(д) is not None, (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-SIL-09",
          "A dress or jumpsuit alone looks unstyled: add a layer or structured accessory.",
          усі(є("сукня"), не(погода(*ТЕПЛО_СМУГИ))), (СКЛАДАННЯ,), кому=ЖІНКА),
    Слово("K-SIL-09",
          "A one-piece alone looks unstyled on him: add an overshirt, blazer or cardigan.",
          усі(є("сукня"), не(погода(*ТЕПЛО_СМУГИ))), (СКЛАДАННЯ,), кому=ЧОЛОВІК),
    Слово("K-FIT-06",
          "Oversized is a choice, not a misfit. One clearer line, such as a slim piece, a bare wrist or ankle, or a waist, can "
          "make it look intended. None is required: keep her comfort and coverage.",
          _є(("верх", "низ", "сукня", "верхній_шар"), _об_ємна), (РЕМОНТ, ВИБІР, ОПИС), кому=ЖІНКА),
    Слово("K-FIT-06",
          "A wide cut is a choice, not a misfit, and needs no slim piece beside it: his own size, collar close, cuffs at the wrist, "
          "shoulder seam at most just past the bone.",
          _є(("верх", "низ", "сукня", "верхній_шар"), _об_ємна), (РЕМОНТ, ВИБІР, ОПИС), кому=ЧОЛОВІК),
    Слово("т6 §3.1a",
          "A loose top over a mid- or high-rise bottom may be tucked at the front only: it shows the waist and keeps the drape. "
          "Do not promise longer legs.",
          усі(_є(("верх",), _вільний_верх), _є(("низ",), _посадка_на_талії)), (РЕМОНТ,), кому=ЖІНКА),
    Слово("K-MEN-29", _заправити, _навипуск_чи_заправити, (РЕМОНТ,), з_речей=True, кому=ЧОЛОВІК),
    Слово("K-MEN-05",
          "On the photo these trousers pile up on the shoe: advise him to have them hemmed so that they just touch it, one light "
          "break at most.",
          усі(_є(("низ",), _штанина_гармошкою), не(назвала_стиль("streetwear", "dramatic"))), (ОПИС,), кому=ЧОЛОВІК),
    Слово("K-MEN-37",
          "What to check on him: the T-shirt's shoulder seam on the bone, sleeve to mid-biceps, hem at mid-fly.",
          _футболка_сама, (ОПИС,), кому=ЧОЛОВІК),
    Слово("K-MEN-50",
          "Under his open collar no undershirt shows: a deep V, thin, grey or skin-toned.",
          _розстебнутий_комір, (ОПИС,), кому=ЧОЛОВІК),
    # Її зона.
    Слово("K-BOD-02",
          "Work from her measurements and stated aim, never a body-type label. For the area she named choose one route: volume "
          "or detail elsewhere, or a clean line there. Never call it a flaw.",
          _зона, _ПРИЧИНА),
    Слово("K-COL-08",
          _куди_йде_око, будь(_зона, _показати)),
    Слово("K-MEN-30",
          "He wants less focus on his belly: the waistband at his waist, not under it, mid or high rise, straight legs, an open "
          "overshirt, cardigan or blazer on top; no short or elastic-hem jacket, skinny jeans, clinging tee or big print.",
          _живіт, (СКЛАДАННЯ, РЕМОНТ), кому=ЧОЛОВІК),
    Слово("R-HELM-07",
          "Do not claim that vertical stripes slim or horizontal ones widen. Judge their direction, spacing and contrast "
          "against the ground, and promise no effect on her shape.",
          усі(будь(_зона, _показати, _вище), _є(("верх", "низ", "сукня", "верхній_шар"), _смуги)), _ПРИЧИНА),
    # Довша лінія.
    Слово("K-BOD-05",
          "For a longer line, name where the vertical starts and where it breaks in this outfit, using the known rise, hem and "
          "shoe tone. Never cite an ideal leg proportion.",
          _вище, (ОПИС,)),
    Слово("K-SIL-04",
          "For a longer line: one vertical (open long layer, placket, crease, one tone), mid/high waistband showing, full-length "
          "trousers, no break; slit at leg's narrowest; shoes close in tone to the hem, tights or skin; low vamp, pointed toe, "
          "no ankle strap.",
          _вище, кому=ЖІНКА),
    Слово("K-SIL-04",
          "He wants to look taller: top and trousers close in lightness, mid or high rise, trousers without a break, shoes in the tone "
          "of the trousers, an open long layer; one or two of these are enough.",
          _вище, кому=ЧОЛОВІК),
    Слово("K-ACC-02",
          "Belt only over a fitted or tucked line. Short torso with an undefined waist: scarf, layer or jewellery first unless "
          "she wants a belt. On the hips it shortens the leg; for a longer line match it to the garment.",
          є("пояс"), (РЕМОНТ,), кому=ЖІНКА),
    Слово("K-ACC-02",
          "His belt goes through trouser loops under a tucked top: with dress shoes a smooth narrow one in their colour family, with "
          "jeans a wider matte one. With a waistcoat, braces or an untucked shirt leave it off.",
          є("пояс"), (РЕМОНТ,), кому=ЧОЛОВІК),
    Слово("K-MEN-34",
          "Asked about his build: tall and slim, layers, thick cloth, not a bigger size; athletic, fit the widest place, take in "
          "the waist; narrow shoulders, light padding; short neck, low collar.",
          запити=(РОЗМОВА,), кому=ЧОЛОВІК),
)


# Відтинки тіла між орієнтирами, висоту яких код знає (`мірка_подолу`), і слова про край на людині.
_ВІДТИНКИ = (("waist", "widest hips", "on {} the hem falls waist to hip"),
             ("widest hips", "knee", "on {} the hem falls hip to knee"),
             ("knee", "widest calf", "on {} the hem falls knee to calf"),
             ("foot", "floor", "on {} the hem reaches the floor"),
             ("ankle", "floor", "on {} the hem reaches the ankle"),
             ("below calf", "floor", "on {} the hem falls below the calf"),
             ("widest calf", "below calf", "on {} the hem hits calf or just below"))
_НИЖЧЕ, _ВИЩЕ = "hem lower on {} than on the model", "hem higher on {} than on the model"


def _край_на_ній(д, річ):
    """Слова про край на ній, коли сантиметри крамниці й її зріст певно ведуть його не туди, куди каже запис; інакше None."""
    на_ній = край_на_ній(річ, д.профіль) if річ.слот in МІСЦЯ_КРАЮ else None
    записаний = запис(річ)["hem"].слова if на_ній else ()
    if not записаний:
        return None
    # Певно зсунувся край, у якого зсунулись обидва кінці: «між литкою і нижче» на моделі — «нижче чи щиколотка» на ній.
    тут, там = sorted(_МІСЦЕ[к] for к in на_ній), sorted(_МІСЦЕ[к] for к in записаний)
    нижче, вище = тут[0] > там[0] and (тут[-1] > там[-1] or там[-1] == _МІСЦЕ["floor"]), тут[0] < там[0] and тут[-1] < там[-1]
    if not (нижче or вище):
        return None
    for від, до, слова in _ВІДТИНКИ:
        відтинок = range(_МІСЦЕ[від], _МІСЦЕ[до] + 1)
        if _МІСЦЕ[на_ній[0]] in відтинок and _МІСЦЕ[на_ній[-1]] in відтинок:
            # Запис на самій межі відтинка (коліно, найширше литки) — уже інше місце; підлога — ще той самий.
            if not all(_МІСЦЕ[від] < _МІСЦЕ[к] and (_МІСЦЕ[к] < _МІСЦЕ[до] or к == "floor") for к in записаний):
                return слова
            break
    return _НИЖЧЕ if нижче else _ВИЩЕ


def _каже_йому(слова):
    """Лише сантиметри крамниці: оцінка з фото рахує від зросту жіночих моделей."""
    каже = _каже(слова)
    return lambda д, річ: каже(д, річ) and not край_оцінено(річ, д.профіль)


def _каже(слова):
    return lambda д, річ: раз(д.раз_на_день, ("край_на_ній", id(річ)), річ, lambda: _край_на_ній(д, річ)) == слова


def _у_русі(вада):
    """Вада кроку чи тримання; день, про який вона сказала, що лише сидітиме, про неї не питає."""
    return lambda д, річ: _факти(д).get("сидить") is not True and вада(річ) is True


def _крок(д, річ):
    """Вузький крок у день, про сходи й коліна якого вона не казала."""
    return not _факти(д).get("сходи_коліна") and _у_русі(вузький_крок)(д, річ)


def _сходи_чи_коліна(д, річ):
    """Вузький крок, коли вона сказала про сходи чи що ставатиме на коліна, — навіть якщо решту дня сидітиме."""
    return _факти(д).get("сходи_коліна") is True and вузький_крок(річ) is True


ПОЗНАЧКИ = (
    *(Позначка("K-LEN-01", слова.format(кого), умова(слова), кому=кому)
      for кому, кого, умова in ((ЖІНКА, "her", _каже), (ЧОЛОВІК, "him", _каже_йому))
      for слова in (*(с for *_, с in _ВІДТИНКИ), _НИЖЧЕ, _ВИЩЕ)),
    Позначка("K-P0-01", "narrow hem shortens her step", _крок),
    Позначка("K-P0-01", "narrow hem: hard for her stairs or knees", _сходи_чи_коліна),
    Позначка("K-P0-01", "may slip when she moves", _у_русі(сповзає)),
)
