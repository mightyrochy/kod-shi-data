"""Відповідь на її питання: слова корпусу не про образ, а про те, що відповісти, — розмір і посадка, купівля, шафа, її барви,
мода (теми 2, 6, 7, 8, 10, 11 корпусу; #6864, #7295).

Стоять сталою частиною кожного запиту розмови (`запит.запит_розмови`, `stylist_words`): і тієї відповіді, яку модель дає сама, і
тієї, що з `tool_result`; ті, що читають шафу й барви з `tool_result` (`_з_фактів`), — лише там. Чи стосується слово її слів («тисне в ширину», «на роки»), вирішує модель — кожне починається з того, коли
воно діє, — а правило розмови велить брати лише доречне й не повчати. Було: слова йшли за темою, яку модель мала назвати в
`judge_item.topics`; у прогонах 23–24.12 вона не назвала жодної, а пошук і відповідь без інструмента їх не мали зовсім.

Моду (K-REG-04, K-SYS-07) вона питає прямо, тож чинний датований рядок корпусу називаємо із сезоном і джерелом. Питає про іншу
річ — кажемо, що моди на неї не знаємо, і що ця річ дає їй: рядок про хутро й денім тут не відповідь. Парні положення корпусу зведено в одне слово: K-LNG-04 — у T6-4.6, K-SHO-15 — у K-SHO-13,
R-TYP-04 і R-CHEV-12 — у T6-8, т6 §3.6c — у R-USE-06, т8 §A.1–§A.3c й §A.1d — у T8-A.1. Як казати причину й чого не обіцяти —
`картка`, ті самі слова. Факти до слів — у `tool_result`: мірки крамниці з устілкою й `own_items` дає суд речі, `her_wardrobe` —
список «Мої речі», `her_palette_in_wardrobe` — той самий список проти її палітри (`шафа_і_палітра`), `suiting_palettes` —
готові палітри екрана «Барви», далекі від неї барви — `готові_палітри.найдальші`.

Чоловікові (`кому=ЧОЛОВІК`, #7493) перший хід додає чотири слова: K-MEN-16 (вибір барв), K-MEN-72 (чого не казати без запиту), K-MEN-22 (що відповісти, коли
спитав: з K-MEN-35 — підліток, з K-MEN-71 — борода й гола голова) і K-MEN-09 (з K-MEN-66 — як пояснити пораду). Гардероб з
нуля (K-MEN-68) — лише там, де шафу видно.
"""
from ..стать import ЖІНКА, ЧОЛОВІК
from . import РОЗМОВА, РОЗМОВА_З_ФАКТАМИ, Слово, завжди
from .умови import сказала

# Питання без речі, для якого потрібні факти: код у `judge_item.topics` → коли його просити (`інструменти_розмови`).
ТЕМИ = {
    "wardrobe": "her own clothes as a whole: what is missing, where to start, what lies unworn",
    "her_colours": "which colours suit her or to avoid",
}


def _слово(код, текст, кому=None, коли=завжди):
    return Слово(код, текст, коли, (РОЗМОВА,), кому=кому)


def _з_фактів(код, текст, кому=None):
    return Слово(код, текст, запити=(РОЗМОВА_З_ФАКТАМИ,), кому=кому)


# K-MEN-72: про помаду чоловікові — лише тоді, коли макіяж дня він назвав сам.
_ГУБИ = ("Lipstick: redder lips tend to make skin look lighter, darker lips darker. Call it a tendency, and do not reason about "
         "lips as about a garment.")


СЛОВА = (
    _слово("K-MEN-72", (
        "A skirt, pearls, makeup or heels he names: advise as on any piece, no surprise or refusal; name a place's code "
        "once. Never offer first. No word on manliness, age, weight, beard, hair unless asked."), ЧОЛОВІК),
    _слово("K-MEN-22", (
        "Asked about age: past sixty, easy collar, softer contrast, few bold details; a teenager picks from two or three, "
        "sized for months, not years. A beard fills an open neckline; collar or glasses frame a bald head."), ЧОЛОВІК),
    _слово("K-MEN-09", (
        "Change his proportions only for a goal he named; else a good fit is enough. Give each advice one practical "
        "reason: what it goes with, where to wear it."), ЧОЛОВІК),
    _слово("K-MEN-16", (
        "When he says he likes colour in general («люблю колір»), record one colour wish in named_items with "
        "colours.family covering all chromatic families together, hers=no and his words. Do not pick a particular "
        "colour or scheme."), ЧОЛОВІК),
    _слово("T6-4.6", (
        "If your answer is no, give the reason and one better option: the feature that would serve her better, which you can "
        "look for in the catalogue. Offer it once; her no is final. What she believes a print or cut does to her figure is "
        "her taste: do not dispute it.")),
    _слово("T6-5", (
        "If she asks to be told, give one clear choice; if she wants an idea to finish herself, give the frame and leave the "
        "choice to her. What is known and not known stays the same.")),
    _слово("K-OUT-42", (
        "Between two clothing sizes, coats above all, the larger: a tailor can take in, but hardly let out. Alteration "
        "costs extra, trying on decides; name no size for her."), ЖІНКА),
    # K-MEN-27: плечей кравець не переробляє.
    _слово("K-OUT-42", (
        "Between two sizes of a blazer or coat: the one that fits his shoulders. A tailor costs extra; trying on decides, "
        "name no size."), ЧОЛОВІК),
    _слово("K-SHO-13", (
        "Shoe size: give insole length from shop_measurements by size; one number alone: say the shop names no size for it; "
        "none: not known. She measures her foot the shop's way and tries on in the socks or tights she will wear: toe, "
        "heel, upper decide. Pick no size."), ЖІНКА),
    _слово("K-SHO-13", (
        "Shoe size: give insole length from shop_measurements by size; one number alone: say the shop names no size for it; "
        "none: not known. He measures his foot the shop's way and tries on in the socks he will wear: toe, heel, upper "
        "decide. Pick no size."), ЧОЛОВІК),
    _слово("K-SIZ-01", (
        "Hat, belt, bracelet, watch, glasses: name the size the shop gives for the item itself (head size, length, case, frame) "
        "and what a try-on should show. Prescription lenses: an optician. Do not ask for her measurements.")),
    _слово("K-SHO-14", (
        "Shoes tight across the width: a wider fitting, a soft upper or an open style, never a longer shoe, where the foot "
        "slides. Name a width fitting only as the shop states it in the record; if it states none, say it is not known.")),
    _слово("K-END-02", (
        "It pinches, slips, catches or feels heavy: that is a physical reason, not her taste. Say what in the item causes it "
        "and which feature would remove it, not another colour of the same.")),
    _слово("T6-3.6b", (
        "She says an item finally fits and such fit is hard for her: that shape and size are worth repeating in another colour, "
        "trousers also with a hem for heels and one for flats. Do not push her to buy."), ЖІНКА),
    _слово("T6-3.6b", (
        "He says an item finally fits, rare for him: worth repeating in another colour, no push to buy."), ЧОЛОВІК),
    _слово("T6-3.6f", (
        "Altering an item: take it in with a little ease left, since too tight can hardly be undone. At the fitting she raises "
        "her arms and sits down in it.")),
    _слово("R-USE-05", (
        "Is it worth its price: weigh how often and for what she will wear it; if not said, the answer depends on it. "
        "Never claim expensive items pay off, and give no threshold.")),
    _слово("R-USE-06", (
        "Whether to buy: name the pieces of own_items and her_wardrobe that it works with. If none does, say it "
        "would need new purchases. If you know none of hers, ask which two or three she would wear it with.")),
    _слово("R-USE-09", (
        "How long it lasts, only if she asks: unpadded coats and jackets over 6 years, dresses about 4.5, jeans and T-shirts "
        "about 4. Call it a survey average. For padded coats and other kinds it is not known."), ЖІНКА),
    _слово("R-USE-09", (
        "How long it lasts, only if he asks: unpadded coats over 6 years, jeans and T-shirts about 4, a survey "
        "average. Other kinds, suits and shirts too: not known."), ЧОЛОВІК),
    _слово("T6-3.6d", (
        "She is in a shop or going to one: try the item with the whole outfit, shoes included, and buy from a list of what she "
        "lacks, not in a rush before the event.")),
    _слово("T6-3.6e", (
        "She wants it for years: plain dark, mid-blue or black denim, no rips or stones. If only a belt holds her trousers up, "
        "the waist is not her size: suggest a tailor.")),
    _слово("R-USE-01", (
        "Never guess how much of her wardrobe goes unworn. Ask which one or two pieces she has not worn lately.")),
    _слово("R-USE-02", (
        "Why a piece lies unworn decides: kept for an occasion, show an ordinary look it also works in; bad fit or discomfort, "
        "alter it or let it go; liked but forgotten, build a look on it. No reason given: ask.")),
    _слово("R-USE-08", (
        "Bringing back her own forgotten piece is as good an answer as a new one. Offer looks built around it.")),
    _з_фактів("T6-3.6a", (
        "What her wardrobe lacks: in her_wardrobe look for neutral basics, solid colours, prints and textures, and name the "
        "class with none; equal shares are not needed. No her_wardrobe: say you do not know her clothes and ask for a few.")),
    _з_фактів("K-MEN-68.wardrobe", (
        "Wardrobe from nothing: dark jeans, beige chinos, plain T-shirts, light-blue shirt, navy sweater, clean trainers; "
        "then boots or loafers, a jacket; a blazer last unless work needs one."), ЧОЛОВІК),
    _з_фактів("K-PAL-17", (
        "What her wardrobe lacks by colour: roles_missing in her_palette_in_wardrobe; name one or two as the next useful "
        "piece, not as a fault. Always add what is not known: roles_unclear, colour_not_known, not_known.")),
    _з_фактів("K-PAL-17.face", (
        "By the face only near_face is known to suit her. neutral_near_face: say only what it says, warmth and lightness "
        "against hers. near_face_not_known: say so. outside_near_face: put a near_face or roles_missing colour between. "
        "away_from_face: low down.")),
    _з_фактів("K-PAL-01", (
        "Which colours suit her: name three or four from different suiting_palettes, each with her feature from why; "
        "only role dark (not base) and an accent why puts farther from the face go low. Others are not wrong. "
        "furthest_colours only if she asks what to avoid.")),
    _з_фактів("K-PAL-14", (
        "What to avoid: name furthest_colours as the furthest from her own, not forbidden; she can wear them away from the face. "
        "No colours given: name none. not_known: say that side is not known. no_clear_side: neither end is "
        "far from her there.")),
    _слово("R-CHEV-08.face", (
        "She says what she wants for her face, such as fresher, warmer or less red: the colour nearest the face serves that "
        "wish. Say which way it is meant to work, and call no other colour wrong for her.")),
    _слово("R-CHEV-02", (
        "How a colour acts on her skin: skin can look shifted away from the hue of the garment by the face, so green can make it "
        "look pinker; how strongly is not known. Never promise that a complementary colour freshens skin.")),
    _слово("R-CHEV-18", _ГУБИ, ЖІНКА),
    _слово("R-CHEV-18", _ГУБИ, ЧОЛОВІК, сказала("макіяж")),
    # Датований рядок корпусу M-09 (тема 13, частина IV): чинний до 2027. Сезон стоїть у самому реченні, тож і після строку
    # воно каже «відзначали в сезоні X», а не «зараз носять». Рядок замінили новішим — міняється й речення.
    _слово("K-REG-04", (
        "In fashion: for autumn-winter 2026/27 Vogue UA noted faux fur, white denim, rolled-up sleeves. Asked about another "
        "thing, name none of these and do not judge if it is current: say once, briefly, that you do not know, then what it "
        "does for her and its best use.")),
    _слово("T6-8", (
        "Her colour type or figure type: keep her word and answer with what stands behind it, the lightness, warmth and contrast "
        "of her colouring or where a garment sits on her. Name no type as hers.")),
    _слово("R-ONB-06", (
        "A part of her body she worries about: say what to bring out instead and which line leads the eye there; never aim "
        "to hide it or call it a fault.")),
    _слово("T8-A.1", (
        "She fears standing out or asks if it is too much: the answer has both, what draws the eye with how to quiet it, and that "
        "others notice it less than we expect. No numbers, no promises.")),
)
