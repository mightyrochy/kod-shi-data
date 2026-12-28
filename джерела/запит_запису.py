"""Запит, яким модель стилістки записує речі, і один повторний — про те, чого в записі бракує.

Запит має дві частини. Сталу — правила корпусу, питання й форму — однакову до знака для кожної речі й кожної жінки:
вона йде першою, і кеш моделі читає її вдесятеро дешевше, ніж бере наново. Свою — слова крамниці чи жінки й фото —
після неї. Повторний запит починається тією самою сталою частиною.

Для чоловічої речі стала частина своя (`Річ.стать`): до спільних розділів — чоловічі, і його таблиця питань. Речі одного
запиту — одній людині.

Запис зберігають як `{"редакція", "рядки", "доповнення"}` — слова моделі дослівно; річ із нього складає
`читання_запису.зі_збереженого`, а речі товару з кількома кольорами — `читання_товару.за_кольорами`. Річ гардероба має ще
`просить`: якого фото чи слова бракує моделі, її словами до людини; усе видно — поля нема.
"""
import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from читання_запису import зі_збереженого, розділити
from читання_товару import за_кольорами
from ядро import питання_речі as таблиця
from ядро.річ_таблиці import ДВІ_ВІДПОВІДІ, НЕ_ПРОЧИТАНО, ПРОПУЩЕНО
from ядро.стать import ЖІНКА, ЧОЛОВІК

ЗОВНІШНІ_ВХОДИ = {"вступ": "`ядро/дані/правила_запису.json`: слова перед розділами корпусу",
                  "без": "`ядро/дані/правила_запису_чоловік.json`: спільні розділи, яких у запиті про чоловічу річ нема"}
ФАЙЛИ_ПРАВИЛ = {ЖІНКА: "правила_запису.json", ЧОЛОВІК: "правила_запису_чоловік.json"}
_ПРАВИЛА = {стать: json.loads((Path(__file__).parent / "ядро/дані" / файл).read_text(encoding="utf-8"))
            for стать, файл in ФАЙЛИ_ПРАВИЛ.items()}
# Чия річ і хто про неї питає — словами запиту.
ЛЮДИНА = {ЖІНКА: {"person": "woman", "they": "she", "their": "her", "them": "her", "themself": "herself"},
          ЧОЛОВІК: {"person": "man", "they": "he", "their": "his", "them": "him", "themself": "himself"}}
_РОЗДІЛИТИ = "\n\n"
ЩЕ_РАЗ = ("You have already recorded these items. Look at the photos once more and write only what is missing: the line `=` with "
           "the number, then just these questions, each answered with the exact word from its list. No — \"none\", cannot be "
           "seen — \"?\". A list entry — a `d`, `c`, `material` or `pattern` line — write whole, with the same name. About an "
           "item of a set — after the line `+` with its number, about a colour of a product — after the line `~` with its "
           "word. A photo stands in the wrong place — write in full the `photos` lines of every colour where it should and "
           "should not be, and the line `other photos`. Do not repeat the rest.")

_ЇЇ_РІЧ = (
    "This item is from the {person}'s own wardrobe: there are no shop's words, {they} named it {themself}; what {they} says"
    " about it is true. If {their} photos do not show it, say so in the `photos show` line, then write what {their} words "
    "say about the item or directly imply.")
_ЇЇ_РІЧ_БЕЗ_НАЗВИ = (
    "This item is from the {person}'s own wardrobe: there are no shop's words, and {they} gave it no name. It is the thing the "
    "photo was taken for. If {they} is wearing a whole outfit, it is the garment that takes up most of the photo; record only "
    "that one. If the photo shows no thing to wear, say so in the `photos show` line.")
# Світло міняє колір, а складене, обрізане й розмите ховає річ: модель спершу каже, яке фото, тоді — яка річ.
_ДОМАШНЄ_ФОТО = (
    "The photos are taken by hand, not by a shop's photographer: light changes colours, and the way the item lies hides a "
    "part of it. So right after `photos show`, before everything else, comes one more line, not about the item itself: "
    "`photo:` and up to thirty words. The light: daylight, a warm lamp or a dim room, and what tells it — a wall, bed "
    "linen, a label, white thread; everything in the photo yellowish or brownish means a lamp, even when nothing white is "
    "there. How the item lies: whole, folded, turned under, cut off by the edge, covered, blurred, — and which part is not "
    "seen. The lower edge may be a fold, not the hem: a dress folded in half looks like a blouse, trousers like a skirt.\n"
    "Then answer by that line. The colour — the one the item has by a window in daylight: a lamp turns white into cream and"
    " grey into beige or brown, a dim room makes every colour darker and duller; unsure — both neighbouring words in the "
    "same `c` line. The part not seen — \"?\" to every question about it; the part seen fits two kinds — both.")
# Просить модель раз, за першим фото: на друге відповідає вже записом.
_ПРОХАННЯ = (
    "The last line of the item, after `more`, is `ask:` — one short request to {them} in Ukrainian, addressing {them} as "
    "«ти», without gendered forms for {them} or yourself: what to show in one more photo and how, or what to tell in a word. Ask when this photo "
    "could make you dress {them} wrongly: \"?\" or two kinds because of how the item lies; a lamp or a dim room, and the item"
    " is white, beige, grey, brown, blue or nearly black — such a colour is always in doubt then; several things in the "
    "photo fit {their} words; the item is not there. The item laid flat is enough: do not ask {them} to put it on. "
    "Otherwise `ask: none`: the back, the composition, the size, the hardware, the texture and a neighbouring shade are no "
    "reason to trouble {them}.")
_ПРО_ФОТО, _ПРОСИТЬ = "photo:", "ask:"
_БЕЗ_ФОТО = "There are no photos. Write what the words say about the item or directly imply, and \"?\" for the other questions."


class ПравилаЗмінились(ValueError):
    """Розділ корпусу вже не той, із яким запит перевірено: номери рядків у `ФАЙЛИ_ПРАВИЛ` треба звірити."""


@dataclass(frozen=True)
class Річ:
    """Що модель дістає про річ. `стать` — чия вона чи для кого. `кадри` — блоки зображень виклику; `слова` — що каже крамниця, а про річ гардероба
    (`її`) — жінка; назви вона може й не дати. `кольори` — товар, чиї фото всіх кольорів лежать разом: слова крамниці про кожен."""
    номер: str
    назва: str
    кадри: tuple
    слова: str = ""
    параметри: object = None
    її: bool = False
    кольори: tuple = ()
    стать: str = ЖІНКА

    @property
    def звати(self):
        return f"{'Product' if self.кольори else 'Item'} {self.номер}"


@lru_cache(maxsize=len(ФАЙЛИ_ПРАВИЛ))
def стала_частина(стать=ЖІНКА):
    """Правила корпусу, питання й форма — перший блок кожного запиту; межу кешу ставлять у його кінці."""
    вступ, розділи = _правила(стать)
    return _РОЗДІЛИТИ.join([*вступ, *(_розділ(*р) for р in розділи), таблиця.текст(стать)])


def _правила(стать):
    """(вступ, розділи): спільні, а для чоловіка — без жіночих і з його власними."""
    спільні, свої = _ПРАВИЛА[ЖІНКА], _ПРАВИЛА[стать]
    if свої is спільні:
        return [спільні["вступ"]], спільні["розділи"]
    без = [р[:4] for р in свої["без"]]
    лишаються = [р for р in спільні["розділи"] if р[:4] not in без]
    if len(лишаються) != len(спільні["розділи"]) - len(без):
        raise ПравилаЗмінились(f"{ФАЙЛИ_ПРАВИЛ[стать]}, «без»: такого спільного розділу вже нема")
    return [спільні["вступ"], свої["вступ"]], [*лишаються, *свої["розділи"]]


def правила_для_вантажу(стать=ЖІНКА):
    """Файл правил із текстом кожного розділу: тем корпусу у зібраній сторінці нема."""
    розділи = [[*р[:4], _розділ(*р)] for р in _ПРАВИЛА[стать]["розділи"]]
    return json.dumps({**_ПРАВИЛА[стать], "розділи": розділи}, ensure_ascii=False).encode()


def _розділ(тема, від, до, відбиток, текст=None):
    if текст is None:
        рядки = Path(__file__).with_name(f"{тема}.md").read_text(encoding="utf-8").splitlines()
        текст = "\n".join(рядки[від - 1:до])
    if hashlib.sha256(текст.encode()).hexdigest()[:12] != відбиток:
        raise ПравилаЗмінились(f"{тема}, рядки {від}–{до}")
    return текст


def текст(слова):
    return {"type": "text", "text": слова}


def зі_сталою(блоки, стать=ЖІНКА):
    """Увесь запит: стала частина першим блоком, межа кешу — в його кінці: вона однакова для кожної речі й кожної жінки."""
    return [{**текст(стала_частина(стать)), "cache_control": {"type": "ephemeral", "ttl": "1h"}}, *блоки]


def лише_правила(стать=ЖІНКА):
    """Запит, що лише кладе сталу частину в кеш: далі кілька порцій водночас читають її звідти."""
    return зі_сталою([текст("There are no items yet. Answer with one word: ready.")], стать)


def підписані(кадри, чиї=""):
    """Кожне фото під своїм номером: на лічбі фото самою чергою модель збивається."""
    return [блок for н, кадр in enumerate(кадри, 1) for блок in (текст(f"{чиї}, photo {н}:" if чиї else f"Photo {н}:"), кадр)]


def _про_річ(річ, ще=""):
    """Слова про річ і її фото. Чого не сказано, того рядка нема."""
    чиї = ЛЮДИНА[річ.стать]
    рядки = [f"{річ.звати}. {річ.назва}".rstrip(), річ.її and (_ЇЇ_РІЧ if річ.назва else _ЇЇ_РІЧ_БЕЗ_НАЗВИ).format(**чиї),
             річ.її and річ.кадри and _ДОМАШНЄ_ФОТО,
             річ.її and len(річ.кадри) == 1 and not ще and _ПРОХАННЯ.format(**чиї),
             річ.кольори and f"Colours of the product: {json.dumps(річ.кольори, ensure_ascii=False)}",
             річ.слова and (f"{чиї['their'].capitalize()} words: " if річ.її else "The shop's words: ") + річ.слова,
             річ.параметри and f"Parameters: {json.dumps(річ.параметри, ensure_ascii=False)}", ще,
             not річ.кадри and _БЕЗ_ФОТО]
    return [текст("\n".join(filter(None, рядки))), *підписані(річ.кадри, річ.звати)]


def запит(речі):
    """Своя частина запиту на порцію речей: блоки виклику після сталої частини."""
    блоки = [блок for річ in речі for блок in _про_річ(річ)]
    return [*блоки, текст(f"Record all the items: {', '.join(р.номер for р in речі)}.")]


def прийняти(відповідь, речі):
    """Відповідь моделі → {номер: запис для зберігання}; речі, про яку модель змовчала, тут нема."""
    рядки = розділити(відповідь)
    return {р.номер: {"редакція": таблиця.для(р.стать).РЕДАКЦІЯ, **_без_слів_про_фото(рядки[р.номер])}
            for р in речі if рядки.get(р.номер)}


def _без_слів_про_фото(рядки):
    """Рядки `photo:` і `ask:` — не про річ, тож у запис не йдуть. Прохання до людини лежить поруч, `просить`."""
    усі = рядки.split("\n")
    прохання = [р[len(_ПРОСИТЬ):].strip() for р in усі if р.startswith(_ПРОСИТЬ)]
    чого = next((п for п in прохання if п and п.rstrip(".").lower() != "none"), "")
    лишаються = "\n".join(р for р in усі if not р.startswith((_ПРО_ФОТО, _ПРОСИТЬ))).strip()
    return {"рядки": лишаються, **({"просить": чого} if чого else {})}


def бракує(річ, запис):
    """Чого бракує — словами для моделі; порожньо — питати нема про що."""
    if річ.кольори:
        return "; ".join(_бракує_товару(за_кольорами(запис, річ.кольори, len(річ.кадри))))
    прочитане = зі_збереженого(запис)
    зайві = [н for н in прочитане.номери_фото if not 1 <= н <= len(річ.кадри)]
    return "; ".join([*_вади_словами(прочитане.вади),
                      *(f"`photos show` — this item has no photo {н}" for н in зайві)])


def _бракує_товару(товар):
    """Розкладка фото, далі чого бракує всім кольорам — раз, далі чого бракує одному."""
    вади = {слово: _вади_словами(зі_збереженого(к.запис).вади) for слово, к in товар.кольори.items() if к.запис}
    спільні = [в for в in next(iter(вади.values()), ()) if all(в in свої for свої in вади.values())]
    свої = [f"colour «{слово}»: {в}" for слово, чого in вади.items() for в in чого if в not in спільні]
    return [*товар.вади, *спільні, *свої]


def _вади_словами(вади):
    чого = []
    for вада in вади:
        if not вада.ключ:  # рядок не за формою: про що він, невідомо, а решту питань перевірено окремо
            continue
        де = f"item {вада.річ} of the set, " if вада.річ else ""
        питання = f"{де}`{вада.ключ.replace('.', ' ')}`"
        if вада.чому == ПРОПУЩЕНО:
            чого.append(f"{питання}{вада.слово and f' of «{вада.слово}»'} — no answer")
        elif вада.чому == НЕ_ПРОЧИТАНО:
            чого.append(f"{питання} — «{вада.слово}» does not follow the form")
        elif вада.чому == ДВІ_ВІДПОВІДІ:
            чого.append(f"{питання} — two different answers: {вада.слово}")
        else:
            чого.append(f"{питання} — the word «{вада.слово}» is not in the list")
    return чого


def повторний_запит(речі, записи):
    """Блоки другого, останнього запиту: лише речі з фото, у записі яких чогось бракує. None — питати нема про що."""
    блоки = [блок for річ in речі if річ.кадри and річ.номер in записи and (чого := бракує(річ, записи[річ.номер]))
             for блок in _про_річ(річ, f"Your record:\n{записи[річ.номер]['рядки']}\nMissing: {чого}")]
    return [*блоки, текст(ЩЕ_РАЗ)] if блоки else None


def доповнити(записи, відповідь):
    """Відповідь на повторний запит стає `доповнення` — поруч із рядками, а не замість них."""
    ще = розділити(відповідь)
    return {номер: {**запис, "доповнення": _без_слів_про_фото(ще[номер])["рядки"]} if ще.get(номер) else запис
            for номер, запис in записи.items()}


def записати(речі, спитати):
    """Порція речей → {номер: запис}. `спитати(стала частина, блоки) → текст` — виклик моделі; їх один або два."""
    стать, = {р.стать for р in речі}
    записи = прийняти(спитати(стала_частина(стать), запит(речі)), речі)
    ще = повторний_запит(речі, записи)
    return доповнити(записи, спитати(стала_частина(стать), ще)) if ще else записи
