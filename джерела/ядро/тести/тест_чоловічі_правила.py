"""Чоловічі версії правил у коді ядра (#6704, #7493): хто несе правило, відмінне для чоловіка, і що він чує. Без моделі."""
import json
from pathlib import Path
from unittest import TestCase

import ядро
from ядро import величини, правила_речі, під_день, ситуація
from ядро.поняття import Етап, Ситуація, Факт
from ядро.правила_речі.основа import НЕ
from ядро.стать import ЖІНКА, ЧОЛОВІК
from ядро.тести.записи_проб import день_прохання, річ_запису

_ТАБЛИЦЯ = json.loads((Path(ядро.__file__).parent / "дані" / "перемикач_статі.json").read_text(encoding="utf-8"))["правила"]
# Носії правил класу «інакше» чи «лише жінці» без позначки: чому однаковий носій правдивий для обох.
СПІЛЬНІ_НОСІЇ = {
    "K-KOH-07": "Рівень ошатності речі й нагоди порівнює одна драбина; хто носить, вона не питає.",
    "K-OUT-30": "Чи товстий светр лізе під верхній шар, судить запис обох речей, і піджак тут уже пораховано.",
    "outer_will_not_fit_over_bulky": "Місце під товстим светром міряють щаблі посадки запису, а не жіночий обхват грудей.",
    "outfit_saturated_hues_over_two": "Три яскраві барви — забагато для обох; чоловіча межа «одна» має свою заяву.",
    "outfit_dress_alone": "Річ, що сама тримає образ, у чоловіка — комбінезон, який він назвав сам.",
    "outfit_boot_shaft_at_widest_calf": "Край халяви на литці видно лише з високими чобітьми, які він обрав сам.",
    "outer_edges_nearly_coincide": "Подол і випущений верх під курткою судять однаково; край піджака каже чоловіча заява.",
    "large_item_repeats_makeup_colour": "Без макіяжу правило мовчить, а хто фарбується, тому факт той самий.",
    "outfit_gap_between_hem_and_shoes": "Відстань від краю низу до взуття — факт без оцінки.",
    "outfit_leg_line_high_vamp": "Де взуття ріже ногу, — факт про відкриту ногу, зокрема з шортами.",
    "outfit_leg_line_low_vamp": "Низький виріз є лише в туфель, які він обрав сам.",
    "outfit_leg_line_shoe_edge": "Де взуття ріже ногу, — факт про відкриту ногу, зокрема з шортами.",
    "print_no_lead": "Котрий рисунок головний, видно з рисунків, а не з людини.",
    "print_colour_echo": "Спільний колір двох рисунків видно з рисунків, а не з людини.",
    "print_different_scale": "Різний масштаб двох рисунків видно з рисунків, а не з людини.",
    "print_same_size": "Однаковий масштаб двох рисунків видно з рисунків, а не з людини.",
    "print_several_leads": "Котрий рисунок головний, видно з рисунків, а не з людини.",
    "print_mix_no_shared_colour": "Спільний колір двох рисунків видно з рисунків, а не з людини.",
    "item_colour_toward_eye_class": "Код каже це як підказку без ремонту — саме так, як правило слабшає для чоловіка.",
    "item_colour_away_from_eye_class": "Код каже це як підказку без ремонту — саме так, як правило слабшає для чоловіка.",
    "item_longer_than_her_body": "Річ, довша за тіло, порівняно з його власним зростом.",
    "outfit_vertical_creases": "Стрілка штанів дає лінію обом.",
    "outfit_open_layer_vertical_edges": "Розстебнутий шар дає лінію обом.",
    "outfit_visible_colour_column": "Один тон верху й низу дає лінію обом.",
    "outfit_leg_line_tonal_shoes": "Взуття в тон штанів продовжує ногу обом.",
}


def _носії():
    """(код правила, код заяви чи осі, позначка) кожного носія ядра."""
    for частина in правила_речі.ЧАСТИНИ.values():
        for код, правило in частина.ПРАВИЛА:
            yield код, код, getattr(частина, "КОМУ", {}).get(правило)
    for заява, код in величини.ПРАВИЛА.items():
        yield код, заява, величини.КОМУ.get(заява)


def _рядок(код):
    """Рядок таблиці: м'яка вісь правила («K-FIT-03-M») живе під його кодом."""
    return _ТАБЛИЦЯ.get(код) or _ТАБЛИЦЯ.get(код.removesuffix("-M"))


def _день(хто=ЧОЛОВІК, **сказала):
    поля = {п: в if п == "етапи" else Факт(в, "форма") for п, в in сказала.items()}
    return під_день.день(Ситуація(1, поля) if поля else ситуація.порожня("2026-12-27"), профіль={"sex": хто})


def _стиль(день, *стилі):
    return день_прохання(день, style=стилі)


_ОСІ = dict(правила_речі.ПРАВИЛА)


def _вісь(код, рядки, день):
    вирок = _ОСІ[код](річ_запису(рядки), день)
    return None if вирок is None or вирок[0] != НЕ else вирок[1]


def _склад(*рядки):
    return tuple(річ_запису(р, f"р{н}") for н, р in enumerate(рядки))


def _коди(день, *рядки, **вдягнено):
    """Коди причин складу; `вдягнено` — {"р0": рядок носіння}."""
    return set(величини._причини(_склад(*рядки), день, 0, вдягнено).рядки)


class Носії(TestCase):
    def test_відмінне_правило_каже_кому_або_чому_однаково(self):
        без_позначки = {заява for код, заява, кому in _носії() if кому is None
                        and (_рядок(код) or {}).get("клас") in ("лише жінці", "інакше")}
        self.assertEqual(без_позначки, set(СПІЛЬНІ_НОСІЇ))
        for заява, чому in СПІЛЬНІ_НОСІЇ.items():
            self.assertTrue(чому.endswith("."), заява)

    def test_чоловіче_правило_лише_чоловікові(self):
        чоловічі = [(заява, кому) for код, заява, кому in _носії() if (_рядок(код) or {}).get("клас") == "лише чоловікові"]
        self.assertTrue(чоловічі)
        self.assertEqual({кому for _, кому in чоловічі}, {ЧОЛОВІК})

    def test_спільного_правила_не_відбирають(self):
        """Жіночу позначку має лише правило, яке таблиця відрізняє."""
        for код, заява, кому in _носії():
            if кому == ЖІНКА:
                with self.subTest(заява=заява):
                    self.assertIn(_рядок(код)["клас"], ("лише жінці", "інакше"))

    def test_чоловіча_величина_жінці_мовчить(self):
        склад = ("place top | kind shirt | sleeve above elbow", "place accessory | kind necktie",
                 "place bottom | kind jeans", "place shoes | kind flat sandals", "place accessory | kind socks")
        self.assertTrue(_коди(_день(), *склад) & {к for к, кому in величини.КОМУ.items() if кому == ЧОЛОВІК})
        self.assertFalse({к for к in _коди(_день(ЖІНКА), *склад) if величини.КОМУ.get(к) == ЧОЛОВІК})


class Осі(TestCase):
    def _пари(self, код, день, *рядки):
        """[(запис, причина чи None)] — для чоловіка; жінці жодна з цих причин не звучить."""
        for запис, причина in рядки:
            with self.subTest(код=код, запис=запис):
                self.assertEqual(_вісь(код, запис, день), причина)

    def test_письмовий_код(self):
        ні = "outside_written_dress_code_row"
        self._пари("K-KOH-05", _день(письмовий_код="cocktail"),
                   ("place bottom | kind jeans", ні), ("place bottom | kind trousers", None),
                   ("place top | kind t-shirt", ні), ("place top | kind shirt", None), ("place top | kind polo shirt", None),
                   ("place shoes | kind sneakers", ні), ("place shoes | kind oxfords | toes closed", None),
                   ("place shoes | kind loafers | toes open", ні), ("place bottom | kind jeans / trousers", None))
        self._пари("K-KOH-05", _день(письмовий_код="smart_casual"),
                   ("place bottom | kind jeans", None), ("place bottom | kind shorts", ні))
        self._пари("K-KOH-05", _день(письмовий_код="casual"), ("place shoes | kind sneakers", None))
        назвав = день_прохання(_день(письмовий_код="cocktail"), kind=("sneakers",))
        self.assertIsNone(_вісь("K-KOH-05", "place shoes | kind sneakers", назвав))

    def test_ділова_норма(self):
        self._пари("K-KOH-05", _день(подія="work"), ("place shoes | kind sneakers", None),
                   ("place top | kind tank top", "outside_written_dress_code_row"),
                   ("place shoes | kind slides", "outside_written_dress_code_row"))

    def test_біла_сорочка_на_прощання(self):
        біла = "place top | kind shirt\nc base, main, white, white, very light, greyish: біла"
        д = _день(подія="mourning")
        self.assertIsNone(_вісь("K-OCC-01", біла, д))
        self.assertIsNotNone(_вісь("K-OCC-01", біла, _день(ЖІНКА, подія="mourning")))
        self.assertIsNotNone(_вісь("K-OCC-01", біла.replace("kind shirt", "kind t-shirt"), д))

    def test_живіт(self):
        д = _день(мета="conceal", мета_зони=("belly",))
        self._пари("K-FIT-03-M", д, ("place outer layer | kind bomber | hem waist", "jacket_ends_on_belly"),
                   ("place outer layer | kind blazer | hem widest hips", None),
                   ("place outer layer | kind bomber | hem waist / hip bones", None),
                   ("place outer layer | kind bomber | hem hip bones\nd elastic at bottom edge, at once: резинка",
                    "jacket_ends_on_belly"))
        self._пари("K-FIT-04", д, ("place bottom | kind jeans | rise low", "low_rise_under_belly"),
                   ("place bottom | kind jeans | rise mid", None), ("place bottom | kind jeans", None))
        self._пари("K-MEN-30", д, ("place bottom | kind trousers | fit hips fitted | toward hem tapers", "narrow_leg_under_belly"),
                   ("place bottom | kind trousers | fit hips fitted", None))
        self.assertIsNone(_вісь("K-MEN-30", "place bottom | kind trousers | fit hips fitted | toward hem tapers", _день()))

    def test_плечі(self):
        реглан, плечики = ("place outer layer | kind coat | shoulder " + с for с in ("raglan", "padded"))
        назвав = _день(мета="conceal", мета_зони=("shoulders",))
        self.assertEqual(_вісь("K-OUT-39", реглан, назвав), "outer_layer_narrows_shoulders")
        self.assertIsNone(_вісь("K-OUT-39", плечики, назвав))
        self.assertIsNone(_вісь("K-OUT-39", реглан, _день()))

    def test_піджак_і_костюм(self):
        self._пари("K-MEN-03", _день(), ("place outer layer | kind blazer | hem hip bones", "blazer_leaves_seat_uncovered"),
                   ("place outer layer | kind blazer | hem hip bones / widest hips", None),
                   ("place outer layer | kind bomber | hem hip bones", None))
        чорний = ("place outer layer | kind blazer | material wool suiting; where outside\n"
                  "c base, main, black, black, very dark, greyish: чорний")
        for д, причина in ((_день(подія="work"), "black_suit_by_day"), (_день(подія="mourning"), None), (_день(), None),
                           (_день(подія="work", письмовий_код="black_tie"), None),
                           (_день(етапи=(Етап("е", подія="wedding_guest", частина_дня="day"),)), "black_suit_by_day"),
                           (_день(етапи=(Етап("е", подія="wedding_guest", частина_дня="evening"),)), None)):
            with self.subTest(день=д.ситуація.сказала):
                self.assertEqual(_вісь("K-MEN-13", чорний, д), причина)
        self.assertIsNone(_вісь("K-MEN-13", чорний.replace("wool suiting", "tweed"), _день(подія="work")))

    def test_джинси_шорти_джогери(self):
        рвані = "place bottom | kind jeans\nd ripped at knee, at once: діри"
        self._пари("K-MEN-42", _день(), (рвані, "ripped_jeans"), ("place bottom | kind jeans", None))
        self.assertIsNone(_вісь("K-MEN-42", рвані, _стиль(_день(), "rock")))
        карго = "place bottom | kind shorts\nd cargo pocket at thigh, at once: кишені"
        self._пари("K-MEN-44", _день(), (карго, "cargo_pockets_on_shorts"), ("place bottom | kind shorts", None))
        self._пари("K-MEN-44", _день(подія="theatre"), ("place bottom | kind shorts", "shorts_out_of_place"))
        self._пари("K-MEN-47", _день(подія="date"), ("place bottom | kind joggers", "joggers_out_of_place"))
        self._пари("K-MEN-47", _день(подія="walk"), ("place bottom | kind joggers", None),
                   ("place full outfit | kind tracksuit", "tracksuit_not_asked_for"))
        self._пари("K-MEN-47", _день(подія="sport"), ("place full outfit | kind tracksuit", None))

    def test_гладка_підошва(self):
        гладка = "place shoes | kind oxfords | sole smooth"
        self.assertEqual(_вісь("K-MEN-53", гладка, _день(опади="rain")), "smooth_sole_in_rain")
        self.assertIsNone(_вісь("K-MEN-53", гладка, _день(опади="none")))
        self.assertIsNone(_вісь("K-MEN-53", гладка.replace("smooth", "light tread"), _день(опади="rain")))

    def test_чоловічі_осі_лише_відсувають(self):
        коди = {код for код, _ in правила_речі.ЧАСТИНИ["чоловічі"].ПРАВИЛА} | {"K-FIT-03-M", "K-FIT-04", "K-OUT-39", "K-KOH-05"}
        self.assertLessEqual(коди, правила_речі.М_ЯКІ)


_ЧОРНІ, _БРУНАТНІ = ("\nc base, main, black, black, very dark, greyish: чорний",
                     "\nc base, main, brown, brown, dark, muted: коричневий")
_СОРОЧКА = "place top | kind shirt | sleeve wrist | collar type shirt | surface smooth"
_ШТАНИ = "place bottom | kind trousers | hem foot | material wool suiting; where outside"
_ПІДЖАК = "place outer layer | kind blazer | hem widest hips | sleeve wrist | material wool suiting; where outside"
_ТУФЛІ = "place shoes | kind oxfords | toes closed"


class Величини(TestCase):
    def _є(self, код, день, *рядки, **вдягнено):
        self.assertIn(код, _коди(день, *рядки, **вдягнено))

    def _нема(self, код, день, *рядки, **вдягнено):
        self.assertNotIn(код, _коди(день, *рядки, **вдягнено))

    def test_піджак_під_курткою(self):
        код, довгий = "blazer_not_covered_by_outer_layer", _ПІДЖАК.replace("widest hips", "mid-thigh")
        коротка = "place outer layer | kind jacket | hem hip bones | sleeve wrist"
        self._є(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, довгий, коротка)
        self._нема(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, довгий, коротка.replace("jacket", "coat")
                   .replace("hip bones", "knee"))
        self._нема(код, _день(смуга_погоди="frost"), _СОРОЧКА, _ШТАНИ, довгий, коротка.replace("jacket", "puffer"))
        self.assertIn(код, величини.З_РЕМОНТОМ)
        жінці = _коди(_день(ЖІНКА, смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, довгий, коротка)
        self.assertIn("jacket_peeks_under_coat", жінці)
        self.assertNotIn(код, жінці)

    def test_куртка_на_піджаку(self):
        бомбер = "place outer layer | kind bomber | hem hip bones"
        коди = _коди(_день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, _ПІДЖАК, бомбер)
        self.assertIn("casual_jacket_over_blazer", коди)
        self.assertNotIn("blazer_not_covered_by_outer_layer", коди, "про одну пару — одна заява")
        self._нема("casual_jacket_over_blazer", _день(), _СОРОЧКА, _ШТАНИ, _ПІДЖАК, бомбер.replace("bomber", "coat"))

    def test_краї_верхніх_шарів_врівень(self):
        код, кардиган = "outer_layers_end_level", "place outer layer | kind cardigan | hem mid-thigh | sleeve wrist"
        пальто = "place outer layer | kind coat | hem mid-thigh | sleeve wrist | closure front single-breasted"
        self._є(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, кардиган, пальто, р3={"unbuttoned": "yes"})
        self._нема(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, кардиган, пальто, р3={"unbuttoned": "no"})
        self._нема(код, _день(смуга_погоди="cool"), _СОРОЧКА, _ШТАНИ, кардиган, пальто.replace("mid-thigh", "knee"),
                   р3={"unbuttoned": "yes"})

    def test_низька_посадка_під_піджаком(self):
        код, джинси = "low_rise_under_closed_blazer", "place bottom | kind jeans | rise low"
        self._є(код, _день(), _СОРОЧКА, джинси, _ПІДЖАК, р2={"unbuttoned": "no"})
        self._нема(код, _день(), _СОРОЧКА, джинси, _ПІДЖАК, р2={"unbuttoned": "yes"})
        self._нема(код, _день(), "place top | kind sweater", джинси, _ПІДЖАК, р2={"unbuttoned": "no"})

    def test_взуття_до_костюма(self):
        код, кеди = "sport_shoes_with_smooth_suit", "place shoes | kind sneakers | sole thickness medium"
        self._є(код, _день(), _СОРОЧКА, _ШТАНИ, _ПІДЖАК, кеди)
        self._нема(код, _день(), _СОРОЧКА, _ШТАНИ, _ПІДЖАК, _ТУФЛІ)
        self._нема(код, _день(), _СОРОЧКА, _ШТАНИ.replace("wool suiting", "linen"), _ПІДЖАК.replace("wool suiting", "linen"), кеди)
        масивні = кеди.replace("medium", "thick")
        self._є("chunky_sneakers_with_tailored_trousers", _день(), _СОРОЧКА, _ШТАНИ, масивні)
        self._нема("chunky_sneakers_with_tailored_trousers", _день(), _СОРОЧКА, "place bottom | kind jeans", масивні)

    def test_ремінь_і_туфлі(self):
        код, ремінь = "belt_and_dress_shoes_black_against_brown", "place belt | kind buckle belt"
        заправлена = {"р0": {"hem_visible": "no"}}
        self._є(код, _день(), _СОРОЧКА, _ШТАНИ, ремінь + _ЧОРНІ, _ТУФЛІ + _БРУНАТНІ, **заправлена)
        self._нема(код, _день(), _СОРОЧКА, _ШТАНИ, ремінь + _ЧОРНІ, _ТУФЛІ + _ЧОРНІ, **заправлена)
        self._нема(код, _день(), _СОРОЧКА, "place bottom | kind jeans", ремінь + _ЧОРНІ, _ТУФЛІ + _БРУНАТНІ, **заправлена)
        self._нема(код, _день(), _СОРОЧКА, _ШТАНИ, ремінь, _ТУФЛІ + _БРУНАТНІ, **заправлена)

    def test_прикраси_до_костюма(self):
        код, костюм = "several_jewellery_pieces_with_suit", (_СОРОЧКА, _ШТАНИ, _ПІДЖАК)
        каблучка, браслет, годинник = (f"place {м} | kind {в}" for м, в in (
            ("ring", "ring"), ("bracelet", "bangle"), ("bracelet", "watch")))
        self._є(код, _день(), *костюм, каблучка, браслет)
        self._нема(код, _день(), *костюм, каблучка, годинник)
        self._нема(код, _день(), _СОРОЧКА, "place bottom | kind jeans", каблучка, браслет)

    def test_сорочка_краватка_джинси(self):
        краватка, коротка = "place scarf | kind necktie", _СОРОЧКА.replace("sleeve wrist", "sleeve above elbow")
        self._є("short_sleeve_with_tie_or_suit", _день(), коротка, _ШТАНИ, краватка)
        self._є("short_sleeve_with_tie_or_suit", _день(), коротка, _ШТАНИ, _ПІДЖАК)
        self._нема("short_sleeve_with_tie_or_suit", _день(), _СОРОЧКА, _ШТАНИ, краватка)
        self._нема("short_sleeve_with_tie_or_suit", _день(), коротка, "place bottom | kind trousers")
        джинси = "place bottom | kind jeans"
        self._є("necktie_with_jeans", _день(), _СОРОЧКА, джинси, краватка)
        синій = "\nc base, main, blue, blue, very dark, muted: темно-синій"
        self._є("smooth_suit_jacket_with_jeans", _день(), _СОРОЧКА, джинси, _ПІДЖАК + _ЧОРНІ)
        self._нема("smooth_suit_jacket_with_jeans", _день(), _СОРОЧКА, джинси, _ПІДЖАК + синій)
        self._нема("smooth_suit_jacket_with_jeans", _день(), _СОРОЧКА, джинси, _ПІДЖАК.replace("wool suiting", "tweed") + _ЧОРНІ)
        обидві = день_прохання(_день(), kind=("jeans", "necktie"))
        self._нема("necktie_with_jeans", обидві, _СОРОЧКА, джинси, краватка)

    def test_шкарпетки(self):
        білі = "place accessory | kind socks\nc base, main, white, white, very light, greyish: білі"
        сандалі = "place shoes | kind flat sandals"
        self._є("socks_with_sandals", _день(), _СОРОЧКА, "place bottom | kind shorts", сандалі, білі)
        self._є("white_socks_with_dress_shoes", _день(), _СОРОЧКА, _ШТАНИ, _ТУФЛІ, білі)
        self._нема("white_socks_with_dress_shoes", _стиль(_день(), "preppy"), _СОРОЧКА, _ШТАНИ,
                   "place shoes | kind loafers", білі)

    def test_третя_річ_чоловіка_шар(self):
        код, футболка = "outfit_plain_top_without_layer", "place top | kind t-shirt | collar type none | surface smooth"
        прохолодно = _день(смуга_погоди="cool")
        self._є(код, прохолодно, футболка, _ШТАНИ, _ТУФЛІ)
        for день, верх, інше in ((_день(смуга_погоди="hot"), футболка, ()), (прохолодно, _СОРОЧКА, ()),
                                 (прохолодно, футболка, (_ПІДЖАК,)), (_стиль(прохолодно, "minimalism"), футболка, ())):
            self._нема(код, день, верх, _ШТАНИ, _ТУФЛІ, *інше)
        self.assertNotIn("outfit_no_third_piece", _коди(прохолодно, _СОРОЧКА, _ШТАНИ, _ТУФЛІ))

    def test_ноги_без_колготок(self):
        д = _день(смуга_погоди="cold")
        self._є("legs_need_long_warm_socks", д, _СОРОЧКА, "place bottom | kind shorts | hem above knee",
                "place shoes | kind oxfords | shoe top ends at foot")
        self.assertNotIn("legs_without_own_layer", _коди(д, _СОРОЧКА, "place bottom | kind shorts | hem above knee",
                                                       "place shoes | kind oxfords | shoe top ends at foot"))
        for код in ("legs_need_long_warm_socks", "no_thermal_layer_under_trousers_in_frost"):
            self.assertNotIn("колгот", величини.СЛОВА[код]["дія"])

    def test_яскраве_й_рисунки(self):
        яскраве, код = "\nc base, main, red, red, medium, vivid: червоний", "outfit_two_saturated_items"
        синє = "\nc base, main, blue, blue, medium, vivid: синій"
        верх, сумка = "place top | kind sweater", "place bag | kind tote"
        self._є(код, _день(), верх + яскраве, _ШТАНИ + _ЧОРНІ, сумка + синє)
        self._нема(код, _день(), верх + яскраве, _ШТАНИ + _ЧОРНІ, сумка + _ЧОРНІ)
        for обрав in (_стиль(_день(), "streetwear"), _день(схема="triad")):
            self._нема(код, обрав, верх + яскраве, _ШТАНИ + _ЧОРНІ, сумка + синє)
        рисунок = " | pattern what check; size large; contrast sharp; where all over"
        три = [р + рисунок for р in ("place top | kind shirt", "place bottom | kind trousers", "place scarf | kind long scarf")]
        self._є("outfit_three_patterned_items", _день(), *три)
        self._нема("outfit_three_patterned_items", _день(), *три[:2], "place scarf | kind long scarf")
