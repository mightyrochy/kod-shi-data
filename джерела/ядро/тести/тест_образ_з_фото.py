"""Перелік речей з фото: складання з прочитаних записів, виправлення, вимір і носіння з кадру, слова й кружечки.

Вхід — записаний перелік моделі сцени 6б і відтворені кадри (`фікстури/часткова_оцінка_17782.json`), без моделі."""

import asyncio
import base64
import json
import zlib
from pathlib import Path
from unittest import TestCase

from річ_з_фото import ганяти, речі_образу_з_відповіді
from ядро import образ_з_фото, оцінка_фото
from ядро.річ import з_фото
from ядро.тести.записи_проб import збережений

ФІКСТУРА = json.loads((Path(__file__).resolve().parents[2] / "фікстури/часткова_оцінка_17782.json")
                      .read_text(encoding="utf-8"))


def _пікселі(кадр):
    вихід = {к: в for к, в in кадр.items() if к != "rgb_zlib"}
    вихід["дані"] = base64.urlsafe_b64encode(zlib.decompress(base64.b64decode(кадр["rgb_zlib"]))).decode()
    return вихід


def _записи():
    """Записана відповідь моделі як уже прочитані записи: `in_outfit` булевим чи None."""
    return [dict(о, in_outfit=образ_з_фото.в_образі(о["in_outfit"])) if "in_outfit" in о else dict(о)
            for о in ФІКСТУРА["речі_seed3_39"]["items"]]


# Колір речі переліку каже її запис за таблицею.
ЗАПИСИ = ("place top | kind shirt\nc base, main, olive, olive, dark, muted, neutral: olive",
          "place shoes | kind boots\nc base, main, burgundy, red, dark, muted, warm: burgundy",
          "place shoes | kind boots\nc base, main, beige, brown, light, muted, warm: beige")


def _перелік():
    вихід = образ_з_фото.скласти_речі(_записи(), ФІКСТУРА["фото"])
    for р, запис in zip(вихід["речі"], ЗАПИСИ, strict=True):
        р["запис"] = збережений(запис)
    return вихід


def _виміряти(речі):
    кадри = {р["ід"]: {фото: _пікселі(кадр) for фото, кадр in ряд.items()} for р, ряд in zip(речі, ФІКСТУРА["кадри"])}
    основні = {р["ід"]: кадри[р["ід"]][р["фото"]] for р in речі}
    return ганяти(образ_з_фото.виміряти_кроками(речі, основні, кадри, None))


class ОбразЗФото(TestCase):
    def test_записи_стають_переліком_з_ідами_коду(self):
        вихід = образ_з_фото.скласти_речі(_записи(), ФІКСТУРА["фото"])
        self.assertEqual((вихід["причина"], вихід["без_речей"], вихід["незнайомі"]), (None, [], []))
        self.assertEqual([(р["ід"], р["слот"], р["вид"], р["в_образі"]) for р in вихід["речі"]],
                         [("ф1", "верх", None, True), ("ф2", "взуття", "boots", True),
                          ("ф2·2", "взуття", "boots", False)])
        # колір, тканину, крій, довжину, рисунок і ошатність каже запис речі за таблицею, а не перелік
        for р in вихід["речі"]:
            self.assertFalse({"колір", "матеріал", "крій", "довжина", "принт", "ошатність"} & р.keys())

    def test_дві_фото_без_номера_в_записах_це_вада_форми(self):
        записи = [{к: в for к, в in о.items() if к != "photo"} for о in _записи()]
        вихід = образ_з_фото.скласти_речі(записи, ФІКСТУРА["фото"])
        self.assertEqual((вихід["речі"], вихід["причина"]), ([], образ_з_фото.ФОТО_НЕ_НАЗВАНО))

    def test_інше_вбрання_на_іншому_фото_в_перелік_не_йде(self):
        def перелік(*речі):
            відповідь = json.dumps({"items": [
                {"photo": ф, "description": "A plain item.", "name": вид, "slot": слот, "kind": вид, "in_outfit": на_ній}
                for ф, слот, вид, на_ній in речі]})
            в = речі_образу_з_відповіді(відповідь, ФІКСТУРА["фото"])
            return [(р["ід"], р["в_образі"]) for р in в["речі"]], в["інші_вбрання"], в["без_речей"]
        перше = (("ф1", "top", "shirt", True), ("ф1", "bottom", "jeans", True))
        друге = (("ф2", "dress", "dress_generic", "other_outfit"), ("ф2", "bag", "bag", "other_outfit"))
        свої = [("ф1", True), ("ф1·2", True)]
        self.assertEqual(перелік(*перше, *друге), (свої, ["ф2"], []))
        # ті самі туфлі на обох фото, а видно їх краще на другому: річ у переліку, вбрання другого фото — ні
        self.assertEqual(перелік(*перше, ("ф2", "shoes", "pumps", True), *друге), ([*свої, ("ф2", True)], ["ф2"], []))
        # сумнівні позначки жодної речі мовчки не забирають: про неї спитають
        self.assertEqual(перелік(*перше, ("ф1", "bag", "bag", "other_outfit")), ([*свої, ("ф1·3", None)], [], ["ф2"]))
        self.assertEqual(перелік(*друге), ([("ф2", None), ("ф2·2", None)], [], ["ф1"]))

    def test_виправлення_рукою_і_слова_для_перекладача(self):
        речі = _перелік()["речі"]
        вихід = образ_з_фото.виправити_речі(речі, [
            {"op": "set", "item": "p1", "color": "blue", "in_outfit": "unknown"},
            {"op": "remove", "item": "p2-2"},
            {"op": "add", "slot": "bag", "color": "black"}])
        self.assertEqual([р["ід"] for р in вихід["речі"]], ["ф1", "ф2", "н1"])
        self.assertEqual(вихід["незнайомі"], [])
        self.assertEqual((вихід["речі"][0]["колір"], вихід["речі"][0]["в_образі"]), ("синій", None))
        self.assertEqual(вихід["речі"][2]["джерело"], образ_з_фото.ДЖЕРЕЛО_ЇЇ)
        слова = образ_з_фото.речі_для_слів(вихід["речі"])
        self.assertEqual([(с["id"], с["color_name"], с["in_outfit"]) for с in слова],
                         [("p1", "blue", "unknown"), ("p2", "burgundy", True), ("h1", "black", True)])

    def test_вимір_і_носіння_з_кадрів(self):
        речі = _перелік()["речі"]
        виміряні = _виміряти(речі)
        self.assertEqual(виміряні[0]["вимір"]["причина"], "item_region_color_dispute")
        self.assertIsNone(виміряні[0]["вимір"]["lab"])
        self.assertEqual([р["біля_обличчя"] for р in виміряні], [None, False, False])
        self.assertEqual(образ_з_фото.носіння_з_кадру(виміряні, {"ф1", "ф2"}),
                         ({"item": "ф2", "near_face": "no"}, {"item": "ф2·2", "near_face": "no"}))

    def test_чужа_барва_кадру_кольором_речі_не_стає(self):
        """#1571: рамка сорочки лягла на блакитне тло. Запис каже оливкове — вимір названо спором, а не кольором речі."""
        сорочка = _виміряти(_перелік()["речі"])[0]
        self.assertEqual(сорочка["вимір"]["ненадійний"]["hex"], "#a0cede")
        річ = з_фото(сорочка)
        self.assertNotIn("color_hex", річ.підпис_її)
        self.assertEqual([б["plain name"].слова for б in річ.запис.кольори], [("olive",)])

    def test_суд_віддає_сторінці_колір_запису(self):
        """Вимір живого кадру часто непридатний (складки, тінь): кружечок речі тоді бере колір її запису."""
        вихід = asyncio.run(оцінка_фото.суд_без_блоку({"речі": _перелік()["речі"], "пікселі": {}}))
        self.assertEqual(вихід["кружечки"], {"ф1": "#313223", "ф2": "#643337", "ф2·2": "#b2927a"})

    def test_кружечок_запису_має_світлоту_слова(self):
        """Темно-бірюзовий кардиган живого проходу малювався світлим, а графітові черевики — без кольору."""
        for рядки, hex in (("c base, main, turquoise, turquoise, dark, muted, cool: teal", "#003942"),
                           ("c base, main, charcoal, grey, very dark, , neutral: charcoal", "#2c2c2c"),
                           ("c base, main, charcoal, grey, dark, , neutral: charcoal", "#525252"),
                           ("c base, main, ?, ?, ?, ?, ?: ?", None)):
            with self.subTest(рядки):
                р = {"ід": "ф1", "слот": "верх", "запис": збережений(f"place top | kind shirt\n{рядки}")}
                self.assertEqual(образ_з_фото.перелік([р]), {"ф1": hex})

    def test_відкинутий_вимір_кружечком_не_стає(self):
        """Живий прохід: рамка оправи міряла шкіру (#90646d), запис каже «чорна»."""
        def окуляри(lab, hex):
            річ = {"ід": "ф1", "слот": "окуляри", "вид": "glasses", "вимір": {"lab": lab, "hex": hex, "слово": None},
                   "запис": збережений("place glasses | kind glasses\nc frame, main, black, black, very dark, , neutral: black")}
            self.assertEqual(образ_з_фото._слово(річ), "чорний")
            return образ_з_фото.кружечки_суду([річ])["ф1"]
        self.assertEqual(окуляри([46.0, 18.0, 4.0], "#90646d"), "#212121")
        self.assertEqual(окуляри([10.0, 0.0, 0.0], "#1c1c1c"), "#1c1c1c")

    def test_вимір_звіряє_лише_певний_колір_запису(self):
        for рядки, слово in (("c base, main, light blue, blue, light, muted, cool: sky", "блакитний"),
                             ("c base, main, navy / black, blue, very dark, muted, cool: ink", None),
                             ("c base, main, navy, blue, dark, muted, cool: navy\n"
                              "c base, main, white, white, very light, , neutral: white", None),
                             ("c base, main, other: ink stain, blue, dark, muted, cool: ink", None),
                             ("c base, main, ?, blue, dark, muted, cool: ?", None)):
            with self.subTest(рядки):
                р = {"ід": "ф1", "слот": "верх", "запис": збережений(f"place top | kind shirt\n{рядки}")}
                self.assertEqual(образ_з_фото._слово(р), слово)
                self.assertEqual(образ_з_фото._слово({**р, "колір": "синій", "колір_її": True}), "синій")

    def test_річ_із_рамкою_на_чужому_фото_вертається_на_своє(self):
        """Рамка влучила в річ, а ід фото названо чужий: колір запису знаходить те фото, на якому річ справді є."""
        def кадр(*барва):
            точки = b"".join(bytes(барва if 6 <= x < 34 and 6 <= y < 34 else (225, 222, 214)) for y in range(40) for x in range(40))
            return {"ширина": 40, "висота": 40, "дані": base64.urlsafe_b64encode(точки).decode()}
        річ = {"ід": "ф2", "фото": "ф2", "слот": "низ", "рамка": [0.2, 0.2, 0.8, 0.8],
               "запис": збережений("place bottom | kind skirt\nc base, main, burgundy, red, dark, muted, warm: burgundy")}
        чорний, бордовий = кадр(20, 20, 20), кадр(96, 24, 40)
        перенесена, = ганяти(образ_з_фото.виміряти_кроками([річ], {"ф2": чорний}, {"ф2": {"ф1": бордовий}}, None))
        self.assertEqual((перенесена["фото"], перенесена["фото_моделі"]), ("ф1", "ф2"))

    def test_кружечки_й_довідник(self):
        її = [{**р, "колір": к, "колір_її": True}
              for р, к in zip(_перелік()["речі"], ("оливковий", "бордовий", "бежевий"), strict=True)]
        self.assertEqual(образ_з_фото.перелік(її),
                         {"ф1": "#81805e", "ф2": "#5c1f27", "ф2·2": "#c5a295"})
        довідник = образ_з_фото.довідник_виправлень()
        self.assertEqual(len(довідник["слоти"]), 10)
        self.assertEqual(sum(к["часто"] for к in довідник["кольори"]), len(образ_з_фото.ЧАСТІ_КОЛЬОРИ))


class ЗаписРечіНаФото(TestCase):
    """Ошатність речі її образу каже запис за таблицею; її виправлення старше за нього."""

    @staticmethod
    def _ошатність(*дії):
        """Ошатність, яку запит оцінки каже про сорочку, після дій `дії` над переліком."""
        речі = [{"ід": "ф1", "фото": "ф1", "слот": "верх", "вид": "shirt", "назва": "shirt", "в_образі": True,
                 "запис": збережений("place top | kind shirt | dressiness smart")},
                {"ід": "ф2", "фото": "ф1", "слот": "низ", "в_образі": True}]
        речі = образ_з_фото.виправити_речі(речі, дії)["речі"]
        факти = оцінка_фото.Факти(оцінка_фото.суд({"речі": речі}))
        м = факти.межа
        return м.факти[м.реєстр["ф1"]].get("dressiness"), м.факти[м.реєстр["ф2"]].get("dressiness")

    def test_каже_запис_а_без_нього_не_знаємо(self):
        self.assertEqual(self._ошатність(), ("Ошатне", None))

    def test_інша_річ_старого_запису_не_бере(self):
        for дія in ({"kind": "sweater"}, {"slot": "outerwear"}):
            with self.subTest(дія=дія):
                self.assertEqual(self._ошатність({"op": "set", "item": "ф1", **дія}), (None, None))

    def test_інший_колір_решти_запису_не_стирає(self):
        self.assertEqual(self._ошатність({"op": "set", "item": "ф1", "color": "blue"}), ("Ошатне", None))
