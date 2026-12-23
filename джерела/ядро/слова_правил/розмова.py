"""Відповідь на її питання: слова корпусу не про образ, а про те, що відповісти, — розмір і посадка, купівля, шафа, її барви
(теми 2, 6, 7, 8, 10, 11 корпусу; #6864).

Про що питання, каже модель розмови кодом теми в `judge_item.topics`; слова теми йдуть лише в другий запит ходу, той, що з
`tool_result` (`запит.запит_розмови`). Не питала — слів нема, і її ніхто не повчає. Чи стосується речення саме її слів («тисне в
ширину», «на роки»), теж вирішує модель: кожне речення починається з того, коли воно діє.

Тон (T8-A.1) окремою темою не є: іде з кожною. T6-4.6 і T6-5 теми не чекають: «ні» і «скажи, що взяти» бувають у
будь-якому питанні про річ. Моду (K-REG-04, K-SYS-07) вона питає прямо, тож чинний датований рядок
корпусу називаємо із сезоном і джерелом, а про решту кажемо, що датованого слова нема. Парні
положення корпусу зведено в одне слово: K-LNG-04 — у T6-4.6, K-SHO-15 — у K-SHO-13, R-TYP-04 — у T6-8, т6 §3.6c — у R-USE-06,
т8 §A.1–§A.3c й §A.1d — у T8-A.1. Факти до слів — у `tool_result`: мірки крамниці з устілкою й `own_items` дає суд речі, `her_wardrobe` —
список «Мої речі», `her_palette_in_wardrobe` — той самий список проти її палітри (`шафа_і_палітра`), далекі від неї барви —
`готові_палітри.найдальші`.
"""
from . import РОЗМОВА, Слово, завжди

# Код теми → що про неї каже моделі опис аргументу `topics`.
ТЕМИ = {
    "size_fit": "sizes, fit, alteration, what pinches or slips",
    "buying": "whether to buy, worth its price, how long it lasts, shopping",
    "wardrobe": "her own clothes: where to start, what lies unworn, what is missing",
    "her_colours": "colours to avoid, colour by her face, lipstick, too bright or noticeable",
    "fashion": "what is in or out of fashion now, not her age",
}


def _слово(код, *теми, текст):
    return Слово(код, текст, завжди, (РОЗМОВА,), теми)


СЛОВА = (
    Слово("T6-4.6",
          "If your answer is no, give the reason and one better option: the feature that would serve her better, which you can "
          "look for in the catalogue. Offer it once; her no is final. What she believes a print or cut does to her figure is "
          "her taste: do not dispute it.",
          запити=(РОЗМОВА,)),
    Слово("T6-5",
          "If she asks to be told, give one clear choice; if she wants an idea to finish herself, give the frame and leave the "
          "choice to her. What is known and not known stays the same.",
          запити=(РОЗМОВА,)),
    _слово("K-OUT-42", "size_fit", текст=(
        "Between two clothing sizes, coats above all, the larger: a tailor can take in, but hardly let out. Say that "
        "alteration costs extra and that trying on decides; name no size for her.")),
    _слово("K-SHO-13", "size_fit", текст=(
        "Shoe size: give the insole length from shop_measurements, by size if stated, else say it is not known. She measures her "
        "foot the way this shop says and tries on: toe shape, heel hold and upper decide, not the number. Pick no size for her.")),
    _слово("K-SIZ-01", "size_fit", текст=(
        "Hat, belt, bracelet, watch, glasses: name the size the shop gives for the item itself (head size, length, case, frame) "
        "and what a try-on should show. Prescription lenses: an optician. Do not ask for her measurements.")),
    _слово("K-SHO-14", "size_fit", текст=(
        "Shoes tight across the width: a wider fitting, a soft upper or an open style, never a longer shoe, where the foot "
        "slides. Name a width fitting only as the shop states it in the record; if it states none, say it is not known.")),
    _слово("K-END-02", "size_fit", текст=(
        "It pinches, slips, catches or feels heavy: that is a physical reason, not her taste. Say what in the item causes it "
        "and which feature would remove it, not another colour of the same.")),
    _слово("T6-3.6b", "size_fit", текст=(
        "She says an item finally fits and such fit is hard for her: that shape and size are worth repeating in another colour, "
        "trousers also with a hem for heels and one for flats. Do not push her to buy.")),
    _слово("T6-3.6f", "size_fit", текст=(
        "Altering an item: take it in with a little ease left, since too tight can hardly be undone. At the fitting she raises "
        "her arms and sits down in it.")),
    _слово("R-USE-05", "buying", текст=(
        "Is it worth its price: weigh how often and for what she will wear it; if she has not said, the answer depends on that. "
        "Never claim that expensive items pay off, and give no threshold.")),
    _слово("R-USE-06", "buying", текст=(
        "Whether to buy: name the pieces of own_items and her_wardrobe that it works with. If none does, say plainly that it "
        "would need new purchases. If you know none of hers, ask which two or three she would wear it with.")),
    _слово("R-USE-09", "buying", текст=(
        "How long it lasts, only if she asks: unpadded coats and jackets over 6 years, dresses about 4.5, jeans and T-shirts "
        "about 4. Call it a survey average, a rough guide. For padded coats and other kinds it is not known.")),
    _слово("T6-3.6d", "buying", текст=(
        "She is in a shop or going to one: try the item with the whole outfit, shoes included, and buy from a list of what she "
        "lacks, not in a rush before the event.")),
    _слово("T6-3.6e", "buying", "size_fit", текст=(
        "She wants it for years: plain dark, mid-blue or black denim, no rips or stones. If only a belt holds her trousers up, "
        "the waist is not her size: suggest a tailor.")),
    _слово("R-USE-01", "wardrobe", текст=(
        "Never guess how much of her wardrobe goes unworn. Ask which one or two pieces she has not worn lately.")),
    _слово("R-USE-02", "wardrobe", текст=(
        "Why a piece lies unworn decides: kept for an occasion, show an ordinary look it also works in; bad fit or discomfort, "
        "alter it or let it go; liked but forgotten, build a look on it. If she gave no reason, ask for it.")),
    _слово("R-USE-08", "wardrobe", текст=(
        "Bringing back her own forgotten piece is as good an answer as a new one. Offer to build looks around a piece of "
        "her_wardrobe or one she names.")),
    _слово("T6-3.6a", "wardrobe", текст=(
        "What her wardrobe lacks: in her_wardrobe look for neutral basics, solid colours, prints and textures, and name the "
        "class with none; equal shares are not needed. No her_wardrobe: say you do not know her clothes and ask for a few.")),
    _слово("K-PAL-17", "wardrobe", текст=(
        "What her wardrobe lacks by colour: roles_missing in her_palette_in_wardrobe; name one or two as the next useful "
        "piece, not as a fault. Always add what is not known: roles_unclear, colour_not_known, not_known.")),
    _слово("K-PAL-17.face", "wardrobe", текст=(
        "By the face only near_face pieces are known to suit her. near_face_not_known: say it is not known, never that they "
        "suit. outside_near_face: put a near_face or roles_missing colour between it and her face. away_from_face: fine low "
        "down.")),
    _слово("K-PAL-14", "her_colours", текст=(
        "What to avoid: name furthest_colours as the furthest from her own, not forbidden; she can wear them away from the face, "
        "in a skirt or shoes. No colours given: name none. not_known: say that side is not known. no_clear_side: neither end is "
        "far from her there.")),
    _слово("R-CHEV-08.face", "her_colours", текст=(
        "She says what she wants for her face, such as fresher, warmer or less red: the colour nearest the face serves that "
        "wish. Say which way it is meant to work, and call no other colour wrong for her.")),
    _слово("R-CHEV-02", "her_colours", текст=(
        "How a colour acts on her skin: skin can look shifted away from the hue of the garment by the face, so green can make it "
        "look pinker; how strongly is not known. Never promise that a complementary colour freshens skin.")),
    _слово("R-CHEV-18", "her_colours", текст=(
        "Lipstick: redder lips tend to make skin look lighter, darker lips darker. Call it a tendency, and do not reason about "
        "lips as about a garment.")),
    # Датований рядок корпусу M-09 (тема 13, частина IV): чинний до 2027. Сезон стоїть у самому реченні, тож і після строку
    # воно каже «відзначали в сезоні X», а не «зараз носять». Рядок замінили новішим — міняється й речення.
    _слово("K-REG-04", "fashion", текст=(
        "Fashion: say once, with its source and season, the one dated note you have: for autumn-winter 2026/27 Vogue UA noted "
        "faux fur, white denim and rolled-up sleeves. It is a note, not a rule: go on to what would serve her, one of these or "
        "another cut, colour or item, why it suits her or her day and what to wear it with. On anything else she asks about, say "
        "you have no dated word; call nothing current, popular, timeless or outdated.")),
    _слово("T6-8", "her_colours", "size_fit", текст=(
        "She asks for her colour type or figure type: keep her word and answer with what stands behind it, the lightness, warmth "
        "and contrast of her colouring or where a garment sits on her. Name no type as hers.")),
    _слово("T8-A.1", *ТЕМИ, текст=(
        "She fears standing out or asks if it is too much: name what draws the eye and how to quiet it, and add that we usually "
        "overrate how much others notice. No numbers, no promises.")),
)
