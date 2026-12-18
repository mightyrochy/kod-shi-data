"""Запис речі кодом (корінь `Річ-запис-речі`, наряд `Запис-речі-код-виконання`): модуль `ядро/запис.py`.

Моделей тест не кличе: відповідь моделі — записаний текст. Перевіряє визначення (`дані/мітки_речі.json`), спільний
запит з усіма полями, розбір відповіді, виведені поля, рядок кандидата стилістці й читання запису в Річ.
"""
import json
import unittest
from pathlib import Path

from ядро import запис, запит, річ
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ, Факт


def _вісь(річ_, ситуація, вісь):
    """(вирок, причина) однієї осі `під_день` на речі цього дня; вісь не судить — None."""
    from ядро import під_день

    return next(((в, п) for назва, в, п in під_день.судити(річ_, під_день.день(ситуація)).осі if назва == вісь), None)

# Записана відповідь моделі на пару черевиків: одне значення поза переліком (kind «moon_boots»), одне поле не для
# взуття (sleeve_length), одне виведене кодом (nickname) — у запис не входить жодне з них.
ВІДПОВІДЬ_ЧЕРЕВИКИ = json.dumps({
    "code": {"kind": "ankle_boots", "colour": [{"shade": "black", "share": 1}], "material": "leather", "surface": "short_pile",
             "heel_cm": {"uncertain": [4, 6]}, "heel_shape": "block", "tread": "lug", "sole_thickness": "thick",
             "fastening": [{"means": "elastic_gores", "where": "side", "visibility": "visible"}],
             "insulation": {"degree": "warm", "filling": "unknown"}, "water_resistance": "unknown",
             "dressiness": "everyday–neat", "toe_shape": {"uncertain": ["round", "almond"]},
             "sleeve_length": "wrist", "nickname": "chelsea", "shoe_height": "ankle"},
    "from_shop": ["material", "insulation"],
    "shop_says": {"heel_shape": "stiletto"},
    "description": "Чорні замшеві черевики з еластичними вставками з боків."}, ensure_ascii=False)
ВІДПОВІДЬ_БИТА = json.dumps({"code": {"kind": "moon_boots", "tread": "deep", "dressiness": "neat–home",
                                       "heel_cm": -2}}, ensure_ascii=False)


class Визначення(unittest.TestCase):
    def test_кожне_поле_моделі_має_англійські_межі_значень(self):
        for поле, о in запис.ПОЛЯ.items():
            if поле in запис.ВИВЕДЕНІ:
                continue
            сп = о["значення"]
            for частина in (сп.get("частини") or {"": сп}).values():
                for з in (частина.get("за_місцем") or {"": частина}).values():
                    for код in з.get("коди", ()):
                        with self.subTest(поле=поле, код=код):
                            self.assertTrue(з["межі"].get(код))
                            self.assertRegex(код, r"^[a-z0-9_]+$")

    def test_місце_кожного_виду_одне_крім_ланцюжків(self):
        види = {}
        for місце, з in запис.ПОЛЯ["kind"]["значення"]["за_місцем"].items():
            for вид in з["коди"]:
                види.setdefault(вид, []).append(місце)
        двічі = {в: м for в, м in види.items() if len(м) > 1}
        self.assertTrue(all(set(м) == {"кольє", "браслет"} for м in двічі.values()), двічі)


class Підказка(unittest.TestCase):
    def test_картка_містить_усі_поля_моделі(self):
        виклики = []
        запис.записати("взуття", "Черевики челсі", ("a.jpg",), lambda *а: виклики.append(а) or ВІДПОВІДЬ_ЧЕРЕВИКИ)
        (текст, _, _), = виклики
        поля = tuple(р.split()[1] for р in текст.splitlines() if р.startswith("### "))
        self.assertEqual(поля, tuple(п for п in запис.ПОЛЯ if п not in запис.ВИВЕДЕНІ))
        self.assertIn("the photo wins", текст)
        self.assertNotIn("Only for:", текст)

    def test_один_запит_для_різних_місць_і_речі_без_місця(self):
        виклики = []

        def модель(системний, текст, фото):
            виклики.append((системний, текст, фото))
            return ВІДПОВІДЬ_ЧЕРЕВИКИ

        for місце in ("верх", "сумка", "взуття", None):
            запис.записати(місце, "Черевики челсі", ("a.jpg",), модель)
        self.assertEqual(len(виклики), 4)
        self.assertEqual(len(set(виклики)), 1)

    def test_картка_просить_оцінки_моделі_і_відкритий_запис(self):
        виклики = []
        запис.записати(None, "Черевики челсі", ("a.jpg",), lambda *а: виклики.append(а) or ВІДПОВІДЬ_ЧЕРЕВИКИ)
        (текст, _, _), = виклики
        for поле in ("warmth", "water_protection", "purpose", "other_observations"):
            with self.subTest(поле=поле):
                self.assertIn(f"### {поле} (", текст)
        self.assertIn("If no code covers it, use your own words", текст)
        відкрите = текст.split("### other_observations (", 1)[1].split("\n### ", 1)[0]
        self.assertIn("every further observable or stated fact about this item that no other field captures", відкрите)
        види = текст.split("### kind (", 1)[1].split("\n### ", 1)[0]
        коди = {р.split(":", 1)[0][2:] for р in види.splitlines() if р.startswith("- ")}
        за_місцем = запис.ПОЛЯ["kind"]["значення"]["за_місцем"]
        self.assertEqual(коди, {к for група in за_місцем.values() for к in група["коди"]})


class БезМісця(unittest.TestCase):
    """Місце речі без вхідного місця береться з виду, визначеного моделлю."""

    def test_місце_з_виду_одним_викликом(self):
        виклики = []

        def модель(системний, користувацький, фото):
            виклики.append(системний)
            return ВІДПОВІДЬ_ЧЕРЕВИКИ
        р = запис.записати(None, "Черевики челсі", ("a.jpg",), модель)
        self.assertEqual((len(виклики), р["викликів"]), (1, 1))
        self.assertEqual(виклики[0], запис.підказка(True))
        self.assertEqual((р["місце"], р["джерело_місця"]), ("взуття", "код"))
        за_місцем = запис.записати("взуття", "Черевики челсі", ("a.jpg",), lambda с, к, ф: ВІДПОВІДЬ_ЧЕРЕВИКИ)
        self.assertEqual(р["код"], за_місцем["код"])
        self.assertEqual(р["код"]["sleeve_length"], "wrist")

    def test_вид_двох_місць_не_певний_а_без_виду_невідомо(self):
        for код, місце in (({"kind": "chain"}, {НЕ_ПЕВНИЙ: ["кольє", "браслет"]}),
                           ({"kind": "chain", "drop": "collarbone"}, "кольє"),
                           ({"kind": {"uncertain": ["boots", "ankle_boots"]}}, "взуття"),
                           ({"kind": {"uncertain": ["pullover", "cardigan"]}}, {НЕ_ПЕВНИЙ: ["верх", "верхній_шар"]}),
                           ({"kind": "unknown"}, НЕВІДОМО), ({}, НЕВІДОМО)):
            with self.subTest(код=код):
                р = запис.записати(None, "Річ", ("a.jpg",), lambda с, к, ф, код=код: json.dumps({"code": код}))
                self.assertEqual((р["місце"], р["джерело_місця"]), (місце, "код"))

    def test_без_виду_лишаються_поля_всіх_місць(self):
        """Невідоме місце не заважає зберегти поля, заповнені моделлю."""
        код = {"kind": "unknown", "material": "leather", "colour": {"shade": "black"}, "heel_shape": "stiletto"}
        р = запис.записати(None, "Річ", ("a.jpg",), lambda с, к, ф: json.dumps({"code": код}))
        self.assertEqual(р["місце"], НЕВІДОМО)
        self.assertEqual(р["код"]["material"], "leather")
        self.assertIn("colour", р["код"])
        self.assertEqual(р["код"]["heel_shape"], "stiletto")
        self.assertEqual(р["збої"], [])


class Розбір(unittest.TestCase):
    def test_записана_відповідь_в_огорожі(self):
        текст = ВІДПОВІДЬ_ЧЕРЕВИКИ
        self.assertEqual(запис.розібрати(f"```json\n{текст}\n```", "взуття"), запис.розібрати(текст, "взуття"))

    def test_слово_поза_переліком_лишається_в_записі(self):
        р = запис.розібрати(ВІДПОВІДЬ_БИТА, "взуття")
        self.assertEqual(р["код"], {"kind": "moon_boots", "tread": "deep", "dressiness": НЕВІДОМО, "heel_cm": НЕВІДОМО})
        self.assertEqual(sorted(з.split(":")[0] for з in р["збої"]), ["dressiness", "heel_cm"])

    def test_слово_що_не_лягло_у_форму_поля_лишається_в_записі_слів(self):
        """Крок 6 #5657: код каже «невідомо», а слово моделі не губиться: у `слова` — слова поля, що не лягли у форму
        (код), слова крамниці у відповіді моделі й слова частин; «unknown» і порожні об'єкти — не слова."""
        р = запис.розібрати(ВІДПОВІДЬ_БИТА, "взуття")
        self.assertEqual(р["слова"], {"code": {"dressiness": "neat–home", "heel_cm": -2}})
        текст = json.dumps({"code": {"kind": "ankle_boots", "heel_cm": "not applicable: flat boots", "tread": "unknown",
                                     "details": [{"what": "unknown", "where": "unknown"}],
                                     "insulation": {"degree": "unknown", "filling": "unknown"}},
                            "shop_says": {"dressiness": "neat–home", "fit": "unknown"}}, ensure_ascii=False)
        р = запис.розібрати(текст, "взуття")
        self.assertEqual(р["слова"], {"code": {"heel_cm": "not applicable: flat boots"}, "shop_says": {"dressiness": "neat–home"}})
        # виведене поле модель не пише — що написала, лишається словом, а код його виводить сам
        self.assertEqual(запис.розібрати(ВІДПОВІДЬ_ЧЕРЕВИКИ, "взуття")["слова"], {"code": {"nickname": "chelsea"}})
        self.assertNotIn("слова", запис.розібрати(json.dumps({"code": {"kind": "ankle_boots", "tread": "lug"}}), "взуття"))

    def test_слова_висоти_підбора_в_коді(self):
        """Число й межі зі слів кроку 6 читаються як вимір у сантиметрах."""
        for слово, код in (
            ("5", 5), ("0", 0), ("3.5", 3.5),
            ("4–6", {НЕ_ПЕВНИЙ: [4, 6]}), ("uncertain: 4–6", {НЕ_ПЕВНИЙ: [4, 6]}),
            ("uncertain: [0.5, 2]", {НЕ_ПЕВНИЙ: [0.5, 2]}),
            ({"uncertain": [4, 6]}, {НЕ_ПЕВНИЙ: [4, 6]}),
            ("uncertain", НЕВІДОМО), ("not applicable", НЕВІДОМО),
            (-2, НЕВІДОМО), (True, НЕВІДОМО), ("6–4", НЕВІДОМО), ("4–4", НЕВІДОМО),
            ("up to 4", НЕВІДОМО), ("4 cm or flat", НЕВІДОМО),
        ):
            with self.subTest(слово=слово):
                р = запис.розібрати(json.dumps({"code": {"heel_cm": слово}}), "взуття")
                self.assertEqual(р["код"]["heel_cm"], код)
                self.assertEqual(bool(р.get("слова")), код == НЕВІДОМО)

    def test_слова_частини_комплекту_йдуть_у_слова_набору_за_номером(self):
        набір = json.dumps({"code": {"kind": "set", "parts": [{"kind": "jacket", "slot": "верхній_шар"},
                                                              {"kind": "trousers", "slot": "низ"}]}})
        частини = {"jacket": {"kind": "jacket", "dressiness": "neat–home"}, "trousers": {"kind": "trousers", "fit": "relaxed"}}

        def модель(системний, текст, фото):
            for вид, код in частини.items():
                if f'a "{вид}"' in текст:
                    return json.dumps({"code": код, "shop_says": {"fit": "loose"} if вид == "trousers" else {}})
            return набір
        р = запис.записати(None, "Костюм", ("a.jpg",), модель)
        self.assertEqual(р["слова"], {"parts": {"1": {"code": {"dressiness": "neat–home"}}}})
        self.assertEqual(р["частини_запису"][1]["крамниця_каже"], {"fit": "loose"})  # слово крамниці частини не губиться

    def test_вид_поза_переліком_дістає_код_від_назви_і_місце_від_слова(self):
        """Крок 6 #5657: `pants` — той самий код, що `trousers`; `necklace` — місце кольє без коду виду."""
        for слово, код, місце in (("pants", "trousers", "низ"), ("bomber_jacket", "outer_jacket", "верхній_шар"),
                                  ("sundress", "dress", "сукня"), ("necklace", "necklace", "кольє"),
                                  ("earrings", "earrings", "сережки"), ("bracelet", "bracelet", "браслет")):
            with self.subTest(слово=слово):
                р = запис.записати(None, "Річ", ("a.jpg",), lambda с, к, ф, слово=слово: json.dumps({"code": {"kind": слово}}))
                self.assertEqual((р["код"]["kind"], р["місце"]), (код, місце))
                self.assertEqual(р["збої"], [])
        self.assertEqual(запис.місця_виду("bottoms"), ())  # неоднозначне слово місцем не стає

    def test_причина_невідомого_й_none_в_записі(self):
        """Крок 4а #5657: про поле без значення модель каже, що дивилась і чому нічого не знайшла (`why`); причина
        стосується лише поля, що є в коді, і лише рядком."""
        текст = json.dumps({"code": {"kind": "ankle_boots", "hood": "none", "exposure": "unknown", "tread": "lug"},
                            "why": {"hood": "boots have no hood", "exposure": "closed upper, shop silent",
                                    "tread": 5, "dress_code": "не в коді"}, "description": "Черевики."}, ensure_ascii=False)
        р = запис.розібрати(текст, "взуття")
        self.assertEqual(р["причини"], {"hood": "boots have no hood", "exposure": "closed upper, shop silent"})
        self.assertNotIn("причини", запис.розібрати(ВІДПОВІДЬ_ЧЕРЕВИКИ, "взуття"))

    def test_перелік_полів_у_повідомленні_кожне_поле_моделі_раз_і_вид_першим(self):
        """Крок 4а #5657: повідомлення про річ несе перелік усіх полів моделі (без виведених), вид — першим, щоб модель
        не пропускала поле мовчки."""
        повідомлення = запис.повідомлення("слова", 2)
        перелік = повідомлення.split("=== CHECKLIST ===")[1].strip().splitlines()[-1].split(", ")
        self.assertEqual(перелік[0], "kind")
        self.assertEqual(sorted(перелік), sorted(запис.поля_моделі(None)))
        self.assertEqual(len(перелік), len(set(перелік)))
        self.assertIn('"why"', запис.підказка(True))
        self.assertNotIn('"why"', запис.підказка())

    def test_комплект_читають_частинами_кожну_раз_і_поля_частини_лише_з_її_читання(self):
        """Крок 4а #5657 (рішення менеджера 10.12): перше читання дає набір і частини (вид, місце), кожну частину — окремий
        виклик тим самим запитом; поля частини беруться з її читання, а не з рівня набору."""
        набір = json.dumps({"code": {"kind": "set", "warmth": "light", "colour": [{"shade": "black", "share": 1}],
                                     "parts": [{"kind": "jacket", "slot": "верхній_шар", "warmth": "warm"},
                                               {"kind": "trousers", "slot": "низ"}]},
                            "description": "Чорний костюм з жакета й штанів."}, ensure_ascii=False)
        частина = {"jacket": {"kind": "jacket", "warmth": "light", "dressiness": "neat", "water_protection": "not_protected",
                              "exposure": "none", "fit": "relaxed"},
                   "trousers": {"kind": "trousers", "warmth": "medium", "dressiness": "everyday–neat",
                                "water_protection": "unknown", "exposure": "none", "fit": "relaxed"}}
        виклики = []

        def модель(системний, текст, фото):
            виклики.append((системний, текст))
            for вид, код in частина.items():
                if f'a "{вид}"' in текст:
                    return json.dumps({"code": код, "why": {"water_protection": "fabric not stated"},
                                       "description": f"Частина {вид}, окремо прочитана."}, ensure_ascii=False)
            return набір
        р = запис.записати(None, "Костюм", ("a.jpg",), модель)
        self.assertEqual(р["викликів"], 3)
        self.assertEqual(len(виклики), 3)
        self.assertEqual({в[0] for в in виклики}, {запис.підказка(True)})
        self.assertNotIn("=== THIS ITEM ===", виклики[0][1])
        self.assertIn("part 2 of 2", виклики[2][1])
        жакет, штани = р["код"]["parts"]
        self.assertEqual((жакет["slot"], жакет["warmth"], жакет["dressiness"]), ("верхній_шар", "light", "neat"))
        self.assertEqual((штани["slot"], штани["warmth"]), ("низ", "medium"))
        self.assertNotIn("colour", жакет)  # колір набору в частину не переноситься
        self.assertEqual(р["частини_запису"][1]["причини"], {"water_protection": "fabric not stated"})
        self.assertEqual(р["код"]["warmth"], "light")

    def test_частина_що_не_прочиталась_лишає_вид_і_місце_а_збій_пишеться(self):
        набір = json.dumps({"code": {"kind": "set", "parts": [{"kind": "jacket", "slot": "верхній_шар"}]},
                            "description": "Костюм."}, ensure_ascii=False)
        відповіді = iter([набір, "не JSON", "ще не JSON"])
        р = запис.записати(None, "Костюм", ("a.jpg",), lambda *а: next(відповіді))
        self.assertEqual(р["код"]["parts"], [{"kind": "jacket", "slot": "верхній_шар"}])
        self.assertEqual(р["викликів"], 3)  # набір і дві спроби частини
        self.assertTrue(any(з.startswith("parts[1]: частину не прочитано") for з in р["збої"]))

    def test_поле_іншого_місця_зберігається_а_виведене_відкинуто(self):
        р = запис.розібрати(ВІДПОВІДЬ_ЧЕРЕВИКИ, "взуття")
        self.assertEqual(р["код"]["sleeve_length"], "wrist")
        self.assertNotIn("nickname", р["код"])
        self.assertEqual([з.split(":")[0] for з in р["збої"]], ["nickname"])

    def test_стани_діапазони_й_джерела(self):
        р = запис.розібрати(ВІДПОВІДЬ_ЧЕРЕВИКИ, "взуття")
        к = р["код"]
        self.assertEqual(к["heel_cm"], {НЕ_ПЕВНИЙ: [4.0, 6.0]})
        self.assertEqual(к["toe_shape"], {НЕ_ПЕВНИЙ: ["round", "almond"]})
        self.assertEqual(к["dressiness"], "everyday–neat")
        self.assertEqual(к["insulation"], {"degree": "warm", "filling": НЕВІДОМО})
        self.assertEqual(к["water_resistance"], НЕВІДОМО)
        self.assertEqual(р["крамниця"], ["material", "insulation", "water_resistance"])
        self.assertEqual(р["крамниця_каже"], {"heel_shape": "stiletto"})
        self.assertTrue(р["опис"].startswith("Чорні"))

    def test_none_для_переліку_один_обʼєкт_списком_і_обʼєкт_без_відомої_частини(self):
        # Записане з проходу 40 речей: «немає ремінців» — none простого поля «кілька»; утеплення одним об'єктом
        # у списку; принт, чиї частини всі «невідомо», і порожній перелік — не значення (поле невідоме, збій видно).
        р = запис.розібрати(json.dumps({"code": {
            "kind": "ankle_boots", "shoe_straps": "none", "insulation": [{"degree": "warm", "filling": "unknown"}],
            "print": [{"motif": "unknown"}], "details": ["unknown"],
            "fastening": [{"means": "none"}], "metal_tone": "none"}}), "взуття")
        к = р["код"]
        self.assertEqual(к["shoe_straps"], "none")
        self.assertEqual(к["insulation"], {"degree": "warm", "filling": НЕВІДОМО})
        self.assertEqual(к.get("print", НЕВІДОМО), НЕВІДОМО)
        self.assertEqual([з.split(":")[0] for з in р["збої"] if з.startswith("print")], ["print"])
        self.assertEqual(к["details"], НЕВІДОМО)  # ["unknown"] — той самий стан, без збою
        self.assertEqual(к["fastening"], "none")  # головна частина «нема» — поле «нема»
        self.assertEqual(к["metal_tone"], "none")
        # «none» поля з частинами доходить і до виведених полів (прізвисько читає утеплення й частини комплекту)
        пальто = json.dumps({"code": {"kind": "coat", "insulation": "none", "fastening": "none"}})
        self.assertEqual(запис.записати("верхній_шар", {}, [], lambda *а: пальто)["код"]["insulation"], "none")
        діапазон = json.dumps({"code": {"dressiness": {"from": "neat", "to": "smart"}}})
        self.assertEqual(запис.розібрати(діапазон, "верх")["код"]["dressiness"], "neat–smart")
        бахрома = [{"what": "fringe", "where": "hem", "motif": "none"}]  # частина «нема» — бахрома без мотиву
        self.assertEqual(запис.розібрати(json.dumps({"code": {"details": бахрома}}), "верх")["код"]["details"], бахрома)
        self.assertEqual(sorted(з.split(":")[0] for з in р["збої"]), ["print"])

    def test_не_json_нічого_не_вгадує(self):
        р = запис.розібрати("вибачте, не можу", "верх")
        self.assertEqual((р["код"], р["опис"]), ({}, НЕВІДОМО))
        self.assertTrue(р["збої"])


class ВиведенняЙРядокКандидата(unittest.TestCase):
    def test_прізвисько_й_місце_з_коду_а_кандидат_несе_опис_і_щаблі(self):
        """Кандидат стилістці — опис запису й лише те, чого опис не каже: тепло й ошатність щаблями шкал запису
        назвою (тепло взуття без шкали — ступенем утеплення), клас кольору для схеми дня (наряд Запис-речі-читачі-кодів, «Запит стилістці — опис речі»). Колонок
        кодів, їхніх джерел і стислого рядка нема: жоден факт про річ не йде стилістці двічі."""
        р = запис.записати("взуття", "Черевики челсі", ("a.jpg",), lambda с, к, ф: ВІДПОВІДЬ_ЧЕРЕВИКИ)
        к = р["код"]
        self.assertEqual((к["slot"], к["nickname"], р["місце"], р["джерело_місця"]),
                         ("взуття", "chelsea", "взуття", "код"))
        self.assertNotIn("рядок", р)
        р_ = річ.читати({"id": "ж-тест-1", "слот": "взуття", "назва": "Черевики", "ціна": 3000, "фото": ["a.jpg"],
                         "мітки_речі": р})
        рядок = запит._рядок("#1·01", р_, {"за": None, "факти_рангу": {"колір": "схема", "щабель": 0}})
        self.assertEqual(tuple(рядок), запит._КОЛОНКИ)
        self.assertEqual((рядок["n"], рядок["price"], рядок["kind"], рядок["description"]),
                         ("#1·01", 3000, "shoes", р["опис"]))
        self.assertEqual((рядок["warmth"], рядок["dressiness"], рядок["scheme_colour"]),
                         ("warm insulation", "everyday–neat", "scheme"))
        невизначена = річ.читати({"id": "ж-тест-2", "слот": "верх", "ціна": 900, "фото": ["b.jpg"], "мітки_речі": {
            "код": {"kind": "pullover", "warmth": {"uncertain": ["medium", "warm"]}}, "опис": "A wool pullover."}})
        self.assertEqual(запит._рядок("#1·02", невизначена, {"за": None})["warmth"], "medium or warm")

    def test_одне_читання_один_виклик_і_вид_іншого_місця_не_кличе_удруге(self):
        виклики = []

        def модель(системний, користувацький, фото):
            виклики.append(системний)
            return json.dumps({"code": {"kind": "cardigan"}})
        р = запис.записати("верх", "Кардиган", ("a.jpg",), модель)
        self.assertEqual((len(виклики), р["викликів"]), (1, 1))
        self.assertEqual((р["місце"], р["джерело_місця"]), ("верх", "каталог"))

    def test_розтяжність_і_як_носять(self):
        self.assertEqual(запис.розтяжність({"construction": "woven", "material": "textile",
                                            "fiber": [{"fiber": "cotton", "share": 97}, {"fiber": "elastane", "share": 3}]}),
                         "stretch")
        self.assertEqual(запис.розтяжність({"construction": "woven", "fiber": [{"fiber": "cotton"}]}), "no_stretch")
        self.assertEqual(запис.як_носять({"kind": "bag", "handles": [{"kind": "top_handle"}, {"kind": "chain"}]}),
                         ["in_hand", "on_shoulder", "crossbody"])


class ЧитанняВРіч(unittest.TestCase):
    РЯДОК = {"id": "ж-тест-1", "слот": "взуття", "назва": "Черевики", "ціна": 3000}

    def test_код_запису_стає_фактами_з_джерелом(self):
        р = запис.записати("взуття", "Черевики челсі", ("a.jpg",), lambda с, к, ф: ВІДПОВІДЬ_ЧЕРЕВИКИ)
        р_ = річ.читати(dict(self.РЯДОК, мітки_речі=р))
        self.assertEqual(р_.код["material"], Факт("leather", "крамниця"))
        self.assertEqual(р_.код["tread"], Факт("lug", "фото"))
        self.assertEqual(р_.код["nickname"], Факт("chelsea", "код", з_чого=("kind",)))
        self.assertEqual(р_.код["toe_shape"], Факт(НЕ_ПЕВНИЙ, "фото", межі=("round", "almond")))
        self.assertEqual(р_.поля["колір"].значення["color"], "black")
        self.assertEqual(р["код"]["sleeve_length"], "wrist")
        self.assertNotIn("sleeve_length", р_.код)
        self.assertEqual(р_.збої, ())

    def test_кілька_кодів_у_полі_одного_значення_доходять_кандидатами(self):
        # ж53-e7a09a48a0502d1a5fc2@andretan.ua, ж-03900@likeangel.com.ua, ж-00664@alot.com.ua: повний запис список
        # зберігав, а добір діставав «нічого»
        код = {"kind": "dress", "fabric_type": ["crepe", "satin"], "construction": ["jersey", "knit"],
               "surface": ["short_pile", "textured"], "neckline": {"shape": ["v", "round"], "depth": "bust"},
               "fit": ["regular", "regular"], "shine": ["silky", "not_a_code"]}
        р = річ.читати({"id": "ж-тест-2", "слот": "сукня", "мітки_речі": {"місце": "сукня", "код": код,
                                                                           "повний_запис": True}})
        self.assertEqual(р.код["fabric_type"].межі, ("crepe", "satin"))
        self.assertEqual(р.код["construction"].межі, ("jersey", "knit"))
        self.assertEqual(р.код["surface"].межі, ("short_pile", "textured"))
        self.assertEqual(р.код["neckline"].значення, {"shape": {НЕ_ПЕВНИЙ: ["v", "round"]}, "depth": "bust"})
        self.assertEqual(р.код["fit"].значення, "regular")
        self.assertNotIn("shine", р.код)  # код поза словником серед кандидатів — поле невідоме, як і було

    def test_кандидати_списку_добір_знімає_суд_мовчить(self):
        """Умова #5652 до #6060: її відмова знімає річ, коли зону відкриває хоч один кандидат, а суд образу (K-PC-08)
        на «хоч один кандидат» зауваження не дає — лише на певно відкриту зону."""
        from types import SimpleNamespace

        from ядро import під_день
        from ядро.величини import покриття

        def сукня(форма):
            код = {"kind": "dress", "neckline": {"shape": форма, "depth": "collarbone"}, "sleeve_length": "wrist",
                   "sheerness": "opaque"}
            return річ.читати({"id": "ж-тест-3", "слот": "сукня", "мітки_речі": {"місце": "сукня", "код": код,
                                                                                  "повний_запис": True}})

        день = SimpleNamespace(відмови={"зона": ["shoulders"]})
        список = сукня(["round", "off_shoulder"])
        self.assertEqual(під_день.відмова(список, день.відмови), "зона")
        self.assertEqual(покриття.причини([список], день), ((), {"item_opens_vetoed_zone"}))
        певна = сукня("off_shoulder")
        self.assertEqual(покриття.причини([певна], день)[0][0][1], {"zones": ["shoulders"], "zone": "shoulders"})

    def test_збережене_значення_поза_переліком_не_доходить_до_речі(self):
        деталі = [{"what": "pleats"}, {"what": "laser-cut perforations"}]
        відповідь = json.dumps({"code": {"kind": "ankle_boots", "tread": "deep", "details": деталі}})
        р = запис.записати("взуття", "Черевики", ("a.jpg",), lambda *_: відповідь)
        self.assertEqual(р["код"]["tread"], "deep")
        self.assertEqual(р["код"]["details"], деталі)
        нова = річ.читати(dict(self.РЯДОК, мітки_речі=р))
        self.assertNotIn("tread", нова.код)
        self.assertEqual(нова.код["details"], Факт([{"what": "pleats"}], "фото"))
        self.assertEqual(нова.збої, ())
        архівний = {"місце": р["місце"], "код": {"kind": "ankle_boots", "tread": "deep", "colour": ["not_a_shade"]}}
        р_ = річ.читати(dict(self.РЯДОК, мітки_речі=архівний))
        self.assertNotIn("tread", р_.код)
        self.assertNotIn("colour", р_.код)
        self.assertEqual(sorted(з.поле for з in р_.збої), ["мітки_речі.код.colour", "мітки_речі.код.tread"])
        self.assertNotIn("deep", json.dumps(запит._рядок("n", р_, {"за": None}), ensure_ascii=False))


class КолірЗапису(unittest.TestCase):
    """Колір — коди відтінку моделі зору (`відтінки.py`): читач зводить ясну форму до визначення, хибне відкидає."""

    def test_keep_all_print_shades_in_source_order(self):
        from ядро import відтінки
        в = [{"код": "black", "частка": 0.3}, {"код": "strong_orange_yellow", "частка": 0.25},
             {"код": "strong_red", "частка": 0.1}, {"код": "moderate_purplish_pink", "частка": 0.2},
             {"код": "moderate_green", "частка": 0.15}]
        мітка, збій = відтінки.перевірити({"в": в, "принт": True}, "фото")
        self.assertIsNone(збій)
        self.assertEqual(мітка["значення"], в)

    def test_floral_dress_from_catalog_to_palette(self):
        from ядро import барви_складу, річ
        shades = [{"shade": "very_light_blue", "share": 0.6}, {"shade": "vivid_pink", "share": 0.1},
                  {"shade": "white", "share": 0.1}, {"shade": "vivid_yellow", "share": 0.05},
                  {"shade": "vivid_green", "share": 0.15}]
        record = {"місце": "сукня", "код": {"kind": "dress", "colour": shades}}
        dress = річ.читати({"id": "ж53-e9b42663beaeed223056@yulashop.com.ua", "слот": "сукня", "мітки_речі": record})
        self.assertEqual(dress.код["colour"].в_json()["значення"], shades)
        self.assertEqual(барви_складу.кольори(dress), tuple(барви_складу.відтінок(s["shade"]) for s in shades))

    def test_total_includes_small_accents(self):
        from ядро import відтінки
        shades = [{"код": shade, "частка": 0.24}
                  for shade in ("black", "white", "strong_red", "moderate_green", "vivid_yellow")]
        value, error = відтінки.перевірити({"в": shades}, "фото")
        self.assertIsNone(value)
        self.assertEqual(error, "сума часток понад 1")

    def test_один_код_уся_річ(self):
        from ядро import відтінки
        мітка, збій = відтінки.перевірити({"в": [{"код": "vivid_red", "частка": 0.0}]}, "фото")
        self.assertIsNone(збій)
        self.assertEqual(мітка["значення"], [{"код": "vivid_red", "частка": 1}])

    def test_вигаданий_код_і_нульовий_основний_збій(self):
        from ядро import відтінки
        for в in ([{"код": "vivid_red", "частка": 0.9}, {"код": "metal_placeholder", "частка": 0.1}],
                  [{"код": "vivid_red", "частка": 0}, {"код": "black", "частка": 1}],
                  [{"код": "vivid_red", "частка": None}, {"код": "black", "частка": 0.5}]):
            мітка, збій = відтінки.перевірити({"в": в}, "фото")
            self.assertIsNone(мітка)
            self.assertTrue(збій)


class ВкластиЗаписиТест(unittest.TestCase):
    """Місце запису стає слотом рядка каталогу."""

    def test_мірка_підбора_зі_свідчення_зберігає_межі_і_розмір(self):
        from copy import deepcopy
        from ядро.записи_речей import вкласти

        устілка = {"value": 24, "unit": "cm", "source": "крамниця"}
        точка_фіду = {"value": 6, "unit": "cm", "source": "крамниця"}
        мірки = {"каблук": точка_фіду, "устілка": устілка}
        каталог = [{"id": "пара", "слот": "взуття", "мірки_крамниці": мірки}]
        вилка = {"value": [5, 6], "unit": "cm", "source": "крамниця", "size": "37"}
        пара = {"місце": "взуття", "код": {"kind": "shoes", "heel_cm": {НЕ_ПЕВНИЙ: [5, 6]}},
                "свідчення": {"heel_cm": {"параметри": [[2, "~Висота підбору (37р.)", "5-6 см"]],
                                          "вимір": вилка}}}
        сирі_дані = deepcopy((каталог, пара))

        рядок, = вкласти(каталог, {"пара": пара})

        self.assertEqual(рядок["мірки_крамниці"], {"каблук": вилка, "устілка": устілка})
        факт = річ.читати(рядок).поля["мірки_крамниці"]
        self.assertEqual(факт.джерело, "крамниця")
        self.assertEqual(факт.значення["каблук"], вилка)
        self.assertEqual((каталог, пара), сирі_дані)

        каталог[0]["мірки_крамниці"] = {"каблук": вилка}
        пара["свідчення"]["heel_cm"]["вимір"] = точка_фіду
        рядок, = вкласти(каталог, {"пара": пара})
        self.assertEqual(рядок["мірки_крамниці"], {"каблук": вилка})

    def test_мірка_підбора_лише_з_підтвердженого_параметра(self):
        from ядро.записи_речей import вкласти

        каталог = [{"id": "пара", "слот": "взуття"}]
        пара = {"місце": "взуття", "код": {"kind": "shoes", "heel_cm": 0},
                "свідчення": {"heel_cm": {"параметри": [[1, "~Висота підборів", "до 4 см (або без підборів)"]]}}}
        рядок, = вкласти(каталог, {"пара": пара})
        self.assertNotIn("мірки_крамниці", рядок)

        число = {"value": 7.5, "unit": "cm", "source": "крамниця"}
        пара["свідчення"]["heel_cm"]["вимір"] = число
        рядок, = вкласти(каталог, {"пара": пара})
        self.assertEqual(рядок["мірки_крамниці"], {"каблук": число})

    def test_вкласти_лише_речі_із_записом(self):
        from ядро.записи_речей import вкласти
        записи = {"ж-1@к": {"місце": "взуття", "джерело_місця": "код", "код": {"kind": "boots"}, "опис": "Опис."}}
        каталог = [{"id": "ж-1@к", "слот": "взуття", "назва": "А", "ціна": 1},
                   {"id": "ж-2@к", "слот": "взуття", "назва": "Б", "ціна": 2}]
        вихід = вкласти(каталог, записи)
        self.assertEqual(вихід[0]["мітки_речі"]["опис"], "Опис.")
        self.assertNotIn("мітки_речі", вихід[1])
        self.assertNotIn("мітки_речі", каталог[0])

    def test_річ_без_запису_не_йде_в_добір(self):
        """Річ без запису позначено `без_показу` в одному місці поєднання, і каталог добору її не має (дошка 17659,
        паспорт Річ-запис-речі, п.25); причина фіду, коли вона є, лишається своєю."""
        from ядро.записи_речей import БЕЗ_ЗАПИСУ, вкласти
        from ядро.протокол import _каталог
        запис = {"місце": "взуття", "джерело_місця": "код", "код": {"kind": "boots"}}
        каталог = [{"id": "ж-1@к", "слот": "взуття", "назва": "А", "ціна": 1},
                   {"id": "ж-2@к", "слот": "взуття", "назва": "Б", "ціна": 2},
                   {"id": "ж-3@к", "слот": "взуття", "назва": "В", "ціна": 3, "без_показу": "без фото"}]
        вихід = вкласти(каталог, {"ж-1@к": запис})
        self.assertEqual([р.get("без_показу") for р in вихід], [None, БЕЗ_ЗАПИСУ, "без фото"])
        self.assertEqual(len(вихід), len(каталог))
        добір = _каталог({"каталог": [dict(каталог[0], мітки_речі=запис), *каталог[1:]]})
        self.assertEqual([р["id"] for р in добір], ["ж-1@к"])

    def test_річ_із_військовими_знаками_не_йде_в_каталог(self):
        """Річ, яку запис позначив `military_insignia` чи `military_issue` у будь-якому полі, у каталог продукту не йде
        зовсім, а цивільний камуфляж іде (ПРОДУКТ, «Каталог і розбір»; власник 10.12). Позначка — поверх причини фіду:
        за нею річ відкидає й сторінка пошуку речей. Вхід — справжні записи чотирьох речей."""
        from pathlib import Path

        from ядро import записи_речей as З
        from ядро.протокол import _каталог
        тека = Path(__file__).parent
        записи = json.loads((тека / "фікстури" / "сторож_військових_знаків-1012.json").read_text("utf-8"))["записи"]
        купальник, сукня = "ж53-8d3a306d0070a30d0693@pitaya.ua", "ж53-165873ee0a684ff85415@pitaya.ua"
        хустка, сумка = "ж53-5f852f5178adc8acf90f@vilni.store", "ж53-09b219c8670d6a1b30f7@theoriginals.com.ua"
        каталог = [{"id": ід, "слот": записи[ід]["місце"], "назва": ід, "ціна": 1} for ід in записи]
        каталог[0]["без_показу"] = "no_photo_feed_gave_none"
        вихід = {р["id"]: р.get("без_показу") for р in З.вкласти(каталог, записи)}
        self.assertEqual(вихід, {купальник: З.ВІЙСЬКОВІ_ЗНАКИ, сукня: None, хустка: З.ВІЙСЬКОВІ_ЗНАКИ,
                                 сумка: З.ВІЙСЬКОВІ_ЗНАКИ})
        із_записами = [dict(р, мітки_речі=записи[р["id"]]) for р in каталог]
        self.assertEqual([р["id"] for р in _каталог({"каталог": із_записами})], [сукня])
        словник = json.dumps(json.loads((тека.parent / "дані" / "мітки_речі.json").read_text("utf-8")))
        self.assertEqual([к for к in З._ВІЙСЬКОВІ_КОДИ if '"%s"' % к not in словник], [],
                         "код сторожа, якого нема в словнику запису")

    def test_сторінка_пошуку_не_бере_речі_з_військовими_знаками(self):
        """Сторінка пошуку речей бере всі офери фіду, а рядок готової бази з `без_показу` лишає лише без фото; рядок із
        позначкою сторожа «військові знаки» в індекс не йде зовсім (ПРОДУКТ, «Каталог і розбір»; власник 10.12)."""
        import contextlib
        import gzip
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        import індекс_пошуку
        import таблиця_каталогу
        import фід_розбір
        from ядро.записи_речей import ВІЙСЬКОВІ_ЗНАКИ

        офери = [{"id": ід, "назва": ід, "параметри": {}, "магазин": "к", "ціна": 100, "url": "https://example.org/" + ід,
                  "фото": ["https://example.org/%s.jpg" % ід]} for ід in ("сукня", "купальник", "без-фото")]
        готові = [{"id": "сукня"}, {"id": "купальник", "без_показу": ВІЙСЬКОВІ_ЗНАКИ},
                  {"id": "без-фото", "без_показу": "no_photo_feed_gave_none"}]

        def розпакувати(_, тека):
            (тека / "каталог_brief.xml").write_text("<offers/>", encoding="utf-8")
            for ім in ("каталог_таблиця.json.gz", "каталог_службові_кадри.json.gz"):
                with gzip.open(тека / ім, "wt", encoding="utf-8") as файл:
                    json.dump({}, файл)

        with (TemporaryDirectory() as тека,
              patch.object(індекс_пошуку, "load_modules", lambda _: contextlib.nullcontext()),
              patch.object(індекс_пошуку, "extract_runtime", розпакувати),
              patch.object(фід_розбір, "офери_фіду", lambda _: офери),
              patch.object(таблиця_каталогу, "відновити", lambda *_: {"каталог": готові}),
              contextlib.redirect_stdout(None)):
            збірка, вихід = Path(тека) / "index.html", Path(тека) / "catalog.json.gz"
            збірка.write_text("", encoding="utf-8")
            індекс_пошуку.build(збірка, вихід)
            рядки = json.loads(gzip.decompress(вихід.read_bytes()))["rows"]
        self.assertEqual(sorted((р[0], len(р[9])) for р in рядки), [("без-фото", 0), ("сукня", 1)])

    def test_місце_запису_замінює_слот_каталогу(self):
        from ядро.записи_речей import вкласти
        записи = {"ж-1@к": {"місце": "низ", "джерело_місця": "код", "код": {"kind": "trousers"}}}
        каталог = [{"id": "ж-1@к", "слот": "комплект", "назва": "А", "ціна": 1}]
        вихід = вкласти(каталог, записи)
        self.assertEqual((вихід[0]["слот"], вихід[0]["джерело_слота"]), ("низ", "код"))
        self.assertEqual(каталог[0]["слот"], "комплект")

    def test_готова_таблиця_зберігає_місце_запису_і_його_джерело(self):
        """Готова база зберігає місце запису без читання джерельного збагачення."""
        import gzip
        from hashlib import md5
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch

        import фід_каталог as фід
        import таблиця_каталогу as таблиця
        from ядро.записи_речей import БЕЗ_ЗАПИСУ, ФІД_ВАНТАЖУ, вкласти, файл_оферів

        офери = [{"id": "ж-1@к", "слот": "комплект", "джерело_слота": "каталог"},
                 {"id": "ж-2@к", "слот": "взуття", "джерело_слота": "каталог"}]
        основа = dict(версія=таблиця.ВЕРСІЯ, записи=[0, 1], імена=list(офери[0]), поля={}, кортежі={},
                      порядки=[[0, 1, 2]], порядок=[0, 0], лічильники={}, тип_кеш=[],
                      кортежі_лічильників={}, порядок_бази=["каталог"])
        рядки = таблиця.відновити(основа, офери)["каталог"]
        приєднані = вкласти(рядки, {"ж-1@к": {"місце": "низ", "код": {"kind": "trousers"}}})
        with TemporaryDirectory() as тека:
            шлях_фіду = Path(тека) / ФІД_ВАНТАЖУ
            шлях_фіду.write_text("<offers/>", encoding="utf-8")
            with gzip.open(файл_оферів(шлях_фіду), "wt", encoding="utf-8") as файл:
                for офер in офери:
                    файл.write(json.dumps(офер) + "\n")
            основа["ключ"] = {"фід": md5(шлях_фіду.read_bytes()).hexdigest()}
            шлях_таблиці = Path(тека) / таблиця.ІМ
            таблиця.записати(таблиця.із_записами_речей(основа, рядки, приєднані), шлях_таблиці)
            with gzip.open(шлях_таблиці, "rt", encoding="utf-8") as stream:
                record = json.load(stream)["зміни_записів"][0]["мітки_речі"]
            self.assertEqual(record, {"slot": "bottom", "code": {"kind": "trousers"}})
            with (patch.object(таблиця, "_таблиця_поруч", return_value=шлях_таблиці),
                  patch.object(фід, "читати_збагачення") as збагачення):
                відновлені = фід.база_прогону(шлях_фіду, 0, Path(тека) / "кеш.json", кешувати=False)["каталог"]
            збагачення.assert_not_called()
        self.assertEqual(відновлені, приєднані)
        self.assertEqual((відновлені[0]["слот"], відновлені[0]["джерело_слота"]), ("низ", "код"))
        self.assertEqual(річ.читати(відновлені[0]).слот, "низ")
        # Рядок без запису готова база несе з позначкою показу, і фільтр `протокол._каталог` його відкидає (п.25).
        self.assertEqual(відновлені[1], {**офери[1], "без_показу": БЕЗ_ЗАПИСУ})

    def test_старі_параметри_завжди_читають_готову_базу(self):
        from ядро.протокол import ПЕРЕМИКАЧІ, _перемикачі
        self.assertNotIn("записи_речі", ПЕРЕМИКАЧІ)
        for давній in ("без", "нові"):
            self.assertEqual(_перемикачі({"записи_речі": давній}), _перемикачі(None))

    def test_відсутня_готова_база_зупиняє_читачів_вантажу(self):
        from unittest.mock import patch
        import фід_каталог
        import фід_розбір
        import таблиця_каталогу
        from ядро.записи_речей import ФІД_ВАНТАЖУ

        with patch('sys.platform', 'emscripten'), patch.object(таблиця_каталогу, '_таблиця_поруч', return_value=None):
            with self.assertRaisesRegex(ValueError, 'готова база каталогу недоступна'):
                фід_каталог.база_прогону(ФІД_ВАНТАЖУ, 0, кешувати=False)
            with self.assertRaises(FileNotFoundError):
                фід_розбір.офери_фіду(ФІД_ВАНТАЖУ)


class СилуетЗапису(unittest.TestCase):
    def test_крій_і_край_мають_одне_джерело_а_мірка_лишається_окремою(self):
        from ядро.тести.порівняння_записів import старий_запис
        from ядро import знання

        каталог = {"id": "coat", "слот": "верхній_шар", "фото": "https://example.org/coat.jpg", "крій": "straight",
                   "довжина_рівень": "максі", "довжина_виробу_см": 104, "довжина_виробу_точка": "лінія_плеча",
                   "мітки_речі": {"місце": "верхній_шар", "опис": "Пальто з поясом і краєм посеред литки.",
                                  "код": {"silhouette": "fitted", "length": "mid_calf"}}}
        з_фото = річ.читати(каталог)
        self.assertEqual(з_фото.поля["крій"], Факт("fitted", "фото"))
        self.assertEqual(з_фото.поля["довжина"], Факт("міді", "фото"))
        для_суду = старий_запис(з_фото)
        self.assertEqual((для_суду["довжина_рівень"], для_суду["довжина_джерело"]), ("міді", "фото"))
        self.assertNotIn("довжина_рівень_крамниці", для_суду)
        self.assertEqual(для_суду["довжина_виробу_см"], 104)
        без_фото = річ.читати(dict(каталог, фото=[]))
        self.assertEqual(без_фото.поля["крій"], Факт("straight", "крамниця"))
        self.assertEqual(без_фото.поля["довжина"], Факт("максі", "крамниця"))
        self.assertEqual(без_фото.опис, НЕВІДОМО)


class ЗамшаДвомаСпособами(unittest.TestCase):
    """Замшу запис каже двома способами — шкірою з ворсом (`leather`, `faux_leather` + `surface` short_pile, записи до
    кодів #5602) і кодом `material` `suede`; так само її відмова, бажання й названа річ. Обидва способи судять ту саму
    річ однаково, явні `suede` і `nubuck` — різні, гладка шкіра — не замша (`правила_речі.основа.збіг`; ЗНАХІДКА
    диспетчера 07.12, тред P2 #5602). Вхід — відповідь моделі запису (`ВІДПОВІДЬ_ЧЕРЕВИКИ`) через `запис.записати` і
    `річ.читати`; міняються лише матеріал і поверхня."""

    РЕЧІ = {
        "шкіра з ворсом": ("leather", "short_pile"),
        "екошкіра з ворсом": ("faux_leather", "short_pile"),
        "замша": ("suede", "short_pile"),
        "замша, поверхні не видно": ("suede", "unknown"),
        "нубук": ("nubuck", "short_pile"),
        "шкіра чи замша з ворсом": ({"uncertain": ["leather", "suede"]}, "short_pile"),
        "гладка шкіра": ("leather", "smooth"),
        "лакована шкіра": ("patent_leather", "smooth"),
    }
    З_ВОРСОМ = {"шкіра з ворсом", "екошкіра з ворсом", "замша", "замша, поверхні не видно", "нубук",
                "шкіра чи замша з ворсом"}
    # Частковий запис → речі, які він описує.
    ОЧІКУВАНО = (
        ("без замші, як досі", {"material": ["leather", "faux_leather"], "surface": ["short_pile"]}, З_ВОРСОМ),
        ("без замші, новим кодом", {"material": ["suede"]}, З_ВОРСОМ - {"нубук"}),
        ("без нубуку", {"material": ["nubuck"]}, {"шкіра з ворсом", "екошкіра з ворсом", "нубук"}),
        ("без лакованої", {"material": ["patent_leather"]}, {"лакована шкіра"}),
        ("без шкіри", {"material": ["leather"]}, set(РЕЧІ) - {"екошкіра з ворсом"}),
        ("без ворсу", {"surface": ["short_pile"]}, З_ВОРСОМ),
    )

    @classmethod
    def setUpClass(cls):
        cls.речі = {}
        for назва, (матеріал, поверхня) in cls.РЕЧІ.items():
            відповідь = json.loads(ВІДПОВІДЬ_ЧЕРЕВИКИ)
            відповідь["code"].update(material=матеріал, surface=поверхня)
            р = запис.записати("взуття", "Чоботи", ("a.jpg",), lambda с, к, ф, в=json.dumps(відповідь): в)
            cls.речі[назва] = річ.читати({"id": назва, "слот": "взуття", "назва": "Чоботи", "ціна": 3000,
                                         "фото": ["a.jpg"], "мітки_речі": р})

    def test_запис_читається_без_збою(self):
        for назва, р in self.речі.items():
            with self.subTest(річ=назва):
                self.assertEqual(р.збої, ())

    def test_відмова_знімає_замшу_обох_способів_і_не_гладку_шкіру(self):
        from ядро import під_день

        for слова, частковий, очікувано in self.ОЧІКУВАНО:
            with self.subTest(відмова=слова):
                знято = {н for н, р in self.речі.items() if під_день.відмова(р, {"речі": (частковий,)}) == "запис"}
                self.assertEqual(знято, очікувано)

    def test_бажання_й_названа_річ_беруть_ту_саму_замшу(self):
        from ядро import під_день

        for звідки in ("wishes", "named_items"):
            for слова, частковий, очікувано in self.ОЧІКУВАНО:
                with self.subTest(звідки=звідки, бажання=слова):
                    д = під_день.День(бажання=((звідки, частковий, None),))
                    self.assertEqual({н for н, р in self.речі.items() if під_день.бажана(р, д)}, очікувано)

    def test_замша_в_зливу_не_під_день_доки_вона_не_просила_ворсу(self):
        """Збіг її слів про ворс не доводить вразливість синтетичної поверхні."""
        from ядро import під_день

        для_догляду = self.З_ВОРСОМ - {"екошкіра з ворсом"}
        шкіряні = ("шкіряні", {"material": ["leather"]}, set())
        for слова, частковий, очікувано in (("без прохання", {}, set()), *self.ОЧІКУВАНО[:2], шкіряні):
            for назва in sorted(self.З_ВОРСОМ):
                with self.subTest(бажання=слова, річ=назва):
                    бажання = (("wishes", частковий, None),) if частковий else ()
                    д = під_день.День(опади="downpour", непогода="downpour", бажання=бажання)
                    в = під_день.судити(self.речі[назва], д).свідчення["K-WEA-05"]
                    if назва in для_догляду:
                        вирок = під_день.ТАК if назва in очікувано else під_день.НЕ
                        self.assertEqual(в, (вирок, "pile_on_wet_road", {"precipitation": "downpour"}))
                    else:
                        self.assertEqual(в[:2], (під_день.ТАК, None))


class ВідмоваЙБажанняЗапису(unittest.TestCase):
    """Відмова й бажання — частковий запис: поле запису → коди (наряд Запис-речі-читачі-кодів, «Ціль»). Вхід — записи
    проходу каталогу (`записи_речей.записи()`), взуття й верхній одяг; очікуване рахує тест прямо із записаних кодів."""

    ЗАМША = {"material": ("leather", "faux_leather"), "surface": ("short_pile",)}

    @classmethod
    def setUpClass(cls):
        from ядро import пул
        from ядро.записи_речей import записи

        cls.записи = {ід: з for ід, з in записи().items() if з.get("місце") in ("взуття", "верхній_шар")}
        cls.каталог = [{"id": ід, "слот": з["місце"], "назва": ід, "ціна": 1000, "фото": ["https://example.org/x.jpg"],
                        "мітки_речі": з} for ід, з in cls.записи.items()]
        cls.битих = {р["ід"] for р in cls._пул().відкинуто if р["причина"] == "bad_record"}
        cls.пул = пул

    @classmethod
    def _пул(cls, каталог=None, **сказала):
        from ядро import пул
        from ядро.поняття import Ситуація

        return пул.зібрати(Ситуація(1, сказала), 1, 17, cls.каталог if каталог is None else каталог)

    def _певно(self, частковий):
        """Речі, чий записаний код певно збігається з частковим записом — без `Річ` і без пулу."""
        def так(в, коди, поле, код):
            if isinstance(в, dict) and "не_певний" in в:
                # Кожен кандидат може бути підвидом, зокрема замша або нубук є шкірою.
                return all(так(к, коди, поле, код) for к in в["не_певний"])
            if isinstance(в, list):
                # Кілька значень поля (запис з фото: поверхня `["short_pile", "quilted"]`) — певно, лише коли певне
                # кожне; ворс замші певний з матеріалу, хоч би які ще поверхні назвала модель (як читач).
                return all(так(к, коди, поле, код) for к in в) or (
                    поле == "surface" and код.get("material") in ("suede", "nubuck") and "short_pile" in коди)
            if not isinstance(в, str):
                return False
            # Замша, нубук і лакована — шкіра; замша й нубук — ворс, і де поверхня інша (як читач: `основа.каже_й`).
            шкіра = поле == "material" and в in ("suede", "nubuck", "patent_leather") and "leather" in коди
            ворс = (поле == "surface" and код.get("material") in ("suede", "nubuck") and "short_pile" in коди)
            return в in коди or шкіра or ворс
        return {ід for ід, з in self.записи.items()
                if all(так((з.get("код") or {}).get(поле), коди, поле, з.get("код") or {})
                       for поле, коди in частковий.items())} - self.битих

    def test_відмова_знімає_кожну_річ_запису_і_лише_її(self):
        for слова, частковий in (("без замші", self.ЗАМША), ("без чобіт", {"kind": ("boots",)})):
            with self.subTest(слова=слова):
                очікувано = self._певно(частковий)
                self.assertGreater(len(очікувано), 100)
                добір = self._пул(відмови=Факт({"речі": (частковий,)}, "її_слова", слова))
                знято = {р["ід"] for р in добір.відкинуто if р["межа"] == "її_відмова"}
                self.assertEqual(знято, очікувано)
                self.assertEqual({р["причина"] for р in добір.відкинуто if р["межа"] == "її_відмова"}, {"запис"})
                self.assertFalse(очікувано & {р["ід"] for р in добір.речі})

    def test_норма_місця_знімає_відкритий_носок_будь_якого_виду(self):
        """ФАКТИ-ДНЯ п.11 (Т5-1): «хрестини в монастирі, туди лише в спідниці нижче колін, з покритою головою і в
        закритому взутті» — норма місця, яку вона мусить дотриматись, тобто межа. Носок (`toe_shape`) є полем запису
        речі в договорі розмови, тож межа — частковий запис без виду: `{"toe_shape": ["open"]}`, як у відповіді Sonnet
        ПІСЛЯ (проба у PR). Читач приймає її, а пул знімає кожну пару з відкритим носком — мюлі, сабо, черевики. До
        цього Sonnet писав відмову видами `sandals`, `flip_flops`, і пари інших видів лишались. Вхід — записи проходу
        каталогу; очікуване тест рахує прямо із записаних кодів."""
        from ядро import договір_розмови
        from ядро.тести import ситуації

        self.assertIn("toe_shape", договір_розмови.ЧАСТИНИ_ЗАПИСУ)
        текст = "хрестини в монастирі, туди лише в спідниці нижче колін, з покритою головою і в закритому взутті"
        відповідь = ситуації._в({"occasion": ситуації._ф("church", "хрестини в монастирі")}, refusals=[
            {"kind": "zone", "value": "legs", "quote": "лише в спідниці нижче колін"},
            {"kind": "item", "record": {"kind": ["trousers"]}, "quote": "лише в спідниці"},
            {"kind": "item", "record": {"toe_shape": ["open"]}, "quote": "в закритому взутті"}])
        с, збій, _ = ситуації.прогнати([{"хто": "вона", "текст": текст}], [{"текст": відповідь}])
        self.assertIsNone(збій)
        відмови = с.сказала["відмови"].значення
        self.assertEqual(відмови["зона"], ["legs"])
        self.assertIn({"toe_shape": ("open",)}, відмови["речі"])

        відкритий = {"toe_shape": ("open",)}
        очікувано = self._певно(відкритий)
        видами = self._певно({"kind": ("sandals", "flip_flops")})
        self.assertGreater(len(очікувано - видами), 30)  # мюлі й інші пари, яких відмова видами не знімала (39 на записах кроку 6)
        добір = self._пул(відмови=Факт({"речі": (відкритий,)}, "її_слова", "в закритому взутті"))
        знято = {р["ід"] for р in добір.відкинуто if р["межа"] == "її_відмова"}
        self.assertEqual(знято, очікувано)
        self.assertFalse(очікувано & {р["ід"] for р in добір.речі})

    def test_бажання_піднімає_свої_речі(self):
        for слова, частковий in (("хочу в чоботях", {"kind": ("boots",)}), ("хочу челсі", {"nickname": ("chelsea",)}),
                                 ("хочу тренч", {"nickname": ("trench",)})):
            with self.subTest(слова=слова):
                очікувано = self._певно(частковий)
                self.assertTrue(очікувано)
                добір = self._пул(бажання=Факт((частковий,), "її_слова", слова))
                піднято = {р["ід"] for р in добір.речі if р["за"]}
                self.assertEqual(піднято, очікувано & {р["ід"] for р in добір.речі})
                self.assertTrue(піднято)
                слот = self.записи[next(iter(піднято))]["місце"]
                ряд = [р["ід"] for р in добір.речі if добір.записи[р["н"]].слот == слот]
                self.assertEqual(set(ряд[:len(піднято)]), піднято)

    def test_складене_поле_збігається_частиною_складової(self):
        """Рецензія Codex #5393: волокно й принт запис каже переліком складових (`[{"fiber": "wool", "share": 50}, …]`),
        а частковий запис — кодами частини (`fiber`, `motif`). «Без вовни» знімає суміш із вовною, «без смужки» —
        смугасту, «хочу віскозу» піднімає обидві; річ без цього коду лишається. Вхід — дві речі записів каталогу."""
        from ядро.записи_речей import записи

        вовна, смужка = "ж-00013@rito.ua", "ж-00004@vmma.com.ua"
        з = записи()
        каталог = [{"id": ід, "слот": з[ід]["місце"], "назва": ід, "ціна": 1000,
                    "фото": ["https://example.org/x.jpg"], "мітки_речі": з[ід]} for ід in (вовна, смужка)]
        for слова, частковий, знято in (("без вовни", {"fiber": ("wool",)}, {вовна}),
                                        ("без смужки", {"print": ("stripes",)}, {смужка}),
                                        ("без льону", {"fiber": ("linen",)}, set())):
            with self.subTest(слова=слова):
                добір = self._пул(каталог, відмови=Факт({"речі": (частковий,)}, "її_слова", слова))
                self.assertEqual({р["ід"] for р in добір.відкинуто if р["межа"] == "її_відмова"}, знято)
        добір = self._пул(каталог, бажання=Факт(({"fiber": ("viscose",)},), "її_слова", "хочу віскозу"))
        self.assertEqual({р["ід"] for р in добір.речі if р["за"]}, {вовна, смужка})

    def test_підбор_до_см_знімає_вищий_каблук(self):
        from ядро.тести.тест_н2 import _запис

        каталог = [_запис(ід, "взуття", мітки_речі={"місце": "взуття", "крамниця": ["heel_cm"],
                                                  "повний_запис": True, "код": {"heel_cm": висота}})
                   for ід, висота in (("низький", 3), ("високий", 7), ("невідомий", "unknown"))]
        добір = self._пул(каталог, відмови=Факт({"підбор_до_см": 5}, "її_слова", "підбор до 5 см"))
        self.assertEqual({(р["ід"], р["причина"]) for р in добір.відкинуто}, {("високий", "каблук")})

    def test_підбор_із_запису_й_без_підборів_за_формою_запису(self):
        """Відмови читають форму й висоту v2. Мірка крамниці переважає фото, непевна межа лишає пару."""
        from ядро.тести.тест_н2 import _запис

        def пара(ід, мірка_см=None, **код):
            рядок = _запис(ід, "взуття", мітки_речі={"місце": "взуття", "повний_запис": True,
                                                    "код": {"kind": "loafers", **код}})
            if мірка_см is not None:
                рядок["мірки_крамниці"] = {"каблук": {"value": мірка_см, "unit": "cm", "source": "крамниця"}}
            return рядок

        каталог = [пара("запис-7", heel_cm=7), пара("запис-3", heel_cm=3), пара("мірка-7", мірка_см=7),
                   пара("фото-4-мірка-7", мірка_см=7, heel_cm=4), пара("фото-6-8", heel_cm={"uncertain": [6, 8]}),
                   пара("фото-4-6", heel_cm={"uncertain": [4, 6]}), пара("мовчить"),
                   dict(пара("стара-колонка-7"), каблук_см=7)]
        добір = self._пул(каталог, відмови=Факт({"підбор_до_см": 5}, "її_слова", "підбор до 5 см"))
        self.assertEqual({р["ід"] for р in добір.відкинуто if р["межа"] == "її_відмова"},
                         {"запис-7", "мірка-7", "фото-4-мірка-7", "фото-6-8"})
        self.assertIn("стара-колонка-7", {р["ід"] for р in добір.речі})

        каталог = [пара("лофери-блок-2", heel_cm=2, heel_shape="block"), пара("кеди-пласкі-3", heel_cm=3, heel_shape="none"),
                   пара("форма-не-певна", heel_cm=2, heel_shape={"uncertain": ["none", "block"]}),
                   пара("форма-мовчить-2", heel_cm=2), пара("форма-мовчить-1", heel_cm=1), пара("мовчить")]
        добір = self._пул(каталог, відмови=Факт({"без_підборів": True}, "її_слова", "без підборів"))
        self.assertEqual({р["ід"] for р in добір.відкинуто if р["межа"] == "її_відмова"},
                         {"лофери-блок-2", "форма-мовчить-2"})


    def _знято(self, каталог, відмови):
        добір = self._пул(каталог, відмови=Факт(відмови, "її_слова", "не відкриваю"))
        return {р["ід"]: р["причина"] for р in добір.відкинуто if р["межа"] == "її_відмова"}

    def test_зона_знімає_річ_чий_запис_її_допускає(self):
        """Вада 10 області, крок 2: зону, яку вона не відкриває (її слова й плитки вето форми), добір читає з запису
        речі. Відмова — межа: річ знімається, коли означення коду запису допускає голу зону (діапазон чи «не певний»,
        що сягає відкритого боку, — теж), і лишається, коли вкриває (рішення менеджера 07.12). Виріз — від лінії
        грудей, V на ключицях лишається; плечі — без рукава й спущені; руки — до рукава-ковпачка, до ліктя лишається;
        ноги — поділ на коліні й вище; живіт — верх під груди, до талії лишається; спина — `exposure.back_depth` від грудей, до ключиць лишається, поля
        нема (закрита спина) — лишається."""
        from ядро.тести.тест_н2 import _запис

        def річ_(ід, слот, **код):
            вид = {"верх": "top", "низ": "skirt", "сукня": "dress"}[слот]
            return _запис(ід, слот, мітки_речі={"місце": слот, "код": {"kind": вид, **код}})

        каталог = [
            річ_("v-ключиці", "верх", neckline={"shape": "v", "depth": "collarbone"}, sleeve_length="wrist"),
            річ_("v-груди", "верх", neckline={"shape": "v", "depth": "bust"}, sleeve_length="wrist"),
            річ_("виріз-ключиці-груди", "сукня", neckline={"shape": "round", "depth": "collarbone–bust"}),
            річ_("виріз-не-певний", "сукня", neckline={"shape": "v", "depth": {"uncertain": ["collarbone", "bust"]}}),
            річ_("без-рукава", "верх", sleeve_length="sleeveless"),
            річ_("ковпачок", "верх", sleeve_length="shoulder"),
            річ_("до-ліктя", "верх", sleeve_length="elbow"),
            річ_("рукав-не-певний", "верх", sleeve_length={"uncertain": ["shoulder", "elbow"]}),
            річ_("спущені-плечі", "верх", neckline={"shape": "off_shoulder", "depth": "collarbone"},
                 sleeve_length="wrist"),
            річ_("поділ-коліно", "низ", length="knee"),
            річ_("поділ-коліно-литка", "низ", length="knee–mid_calf"),
            річ_("поділ-нижче-коліна", "низ", length="below_knee"),
            річ_("кроп", "верх", length="underbust"),
            річ_("до-талії", "верх", length="waist"),
            річ_("мовчить", "верх"), річ_("низ-мовчить", "низ"),
            річ_("спина-талія", "верх", exposure={"back_depth": "waist"}, sleeve_length="wrist"),
            річ_("спина-груди", "сукня", exposure={"back_depth": "bust"}),
            річ_("спина-ключиці", "верх", exposure={"back_depth": "collarbone"}, sleeve_length="wrist"),
            річ_("спина-ключиці-груди", "верх", exposure={"back_depth": "collarbone–bust"}, sleeve_length="wrist"),
            річ_("спина-не-певна", "сукня", exposure={"back_depth": {"uncertain": ["collarbone", "waist"]}}),
            річ_("спина-закрита", "верх", exposure={"open_shoulders": "none"}, sleeve_length="wrist"),
        ]
        очікувано = {
            "neckline": {"v-груди", "виріз-ключиці-груди", "виріз-не-певний"},
            "shoulders": {"без-рукава", "спущені-плечі"},
            "arms": {"без-рукава", "ковпачок", "рукав-не-певний"},
            "legs": {"поділ-коліно", "поділ-коліно-литка"},
            "belly": {"кроп"},
            "back": {"спина-талія", "спина-груди", "спина-ключиці-груди", "спина-не-певна"},
        }
        for зона, знято in очікувано.items():
            for ключ in ("зона", "зона_форми"):
                with self.subTest(зона=зона, ключ=ключ):
                    вийшло = self._знято(каталог, {ключ: (зона,)})
                    self.assertEqual(set(вийшло), знято)
                    self.assertEqual(set(вийшло.values()) - {"зона"}, set())

    def test_великий_принт_знімає_річ_чий_запис_його_допускає(self):
        """Ознака large_print: складова `print` зі `scale` large («wider than a palm, over ~8 cm») — і кандидатом
        «не певного», масштабу чи всього переліку складових (рецензія Codex #5630); дрібний принт і річ без принта
        лишаються."""
        from ядро.тести.тест_н2 import _запис

        def верх(ід, *принт, перелік=None):
            return _запис(ід, "верх", мітки_речі={"місце": "верх", "код": {"kind": "top", **(
                {"print": перелік or list(принт)} if принт or перелік else {})}})

        каталог = [верх("великий", {"motif": "floral", "scale": "large"}),
                   верх("перелік-не-певний", перелік={"uncertain": [[{"motif": "floral", "scale": "small"}],
                                                                    [{"motif": "floral", "scale": "large"}]]}),
                   верх("великий-другим", {"motif": "stripes", "scale": "small"}, {"motif": "floral", "scale": "large"}),
                   верх("не-певний", {"motif": "floral", "scale": {"uncertain": ["medium", "large"]}}),
                   верх("дрібний", {"motif": "polka_dots", "scale": "small"}), верх("без-принта")]
        self.assertEqual(self._знято(каталог, {"ознака": ("large_print",)}),
                         {"великий": "принт", "великий-другим": "принт", "не-певний": "принт",
                          "перелік-не-певний": "принт"})

    def test_колір_знімає_річ_цього_основного_кольору(self):
        """Колір її відмови (`color_name`) знімає річ, чий основний відтінок запису — у певному вікні вжитку слова коду
        (чорний), а де вікна нема — серед значних сімей точки (помаранчевий); «не певний» — кожним кандидатом.
        Основний — найбільша частка, хоч би й не першим у записі, рівні — кожен; колір меншою часткою лишає річ; код
        без вікна й без сім'ї (м'ятний) мовчить (рішення менеджера 07.12 і 07.12 (2))."""
        from ядро.тести.тест_н2 import _запис

        def верх(ід, *відтінки):
            код = {"kind": "top"}
            if відтінки and isinstance(відтінки[0], dict):
                код["colour"] = відтінки[0]
            elif відтінки:
                код["colour"] = [{"shade": к, "share": ч} for к, ч in відтінки]
            return _запис(ід, "верх", мітки_речі={"місце": "верх", "код": код})

        каталог = [верх("чорна", ("black", 1)), верх("біла-з-чорним", ("white", 0.7), ("black", 0.3)),
                   верх("чорного-більше-хоч-другим", ("white", 0.4), ("black", 0.6)),
                   верх("навпіл", ("white", 0.5), ("black", 0.5)),
                   верх("чорна-чи-біла", {"uncertain": ["black", "white"]}), верх("біла", ("white", 1)),
                   верх("помаранчева", ("strong_orange", 1)), верх("мовчить")]
        for код, знято in (("black", {"чорна", "чорного-більше-хоч-другим", "навпіл", "чорна-чи-біла"}),
                           ("orange", {"помаранчева"}), ("mint", set())):
            with self.subTest(код=код):
                вийшло = self._знято(каталог, {"колір": (код,)})
                self.assertEqual(set(вийшло), знято)
                self.assertEqual(set(вийшло.values()) - {"колір"}, set())

    def test_комплект_судять_частинами(self):
        """Комплект (`parts`: «each coded as a separate item with its own kind and fields») знімає частина, як окрему
        річ: шорти комплекту — поділ вище коліна, топ — рукав до плеча (і «не певним»), кроп — живіт, частина з
        великим принтом, частина цього основного кольору; загальних полів у такого запису може не бути (рецензія Codex
        #5630, `ж-01966@emmeliedelage.com`). Частина, що вкриває, і менша частка кольору комплект лишають."""
        from ядро.тести.тест_н2 import _запис

        def комплект(ід, *частини):
            return _запис(ід, "комплект", мітки_речі={"місце": "комплект", "код": {"kind": "set", "parts": [
                {"slot": слот, "kind": вид, **поля} for слот, вид, поля in частини]}})

        сорочка = ("верх", "shirt", {"sleeve_length": "wrist", "colour": [{"shade": "white", "share": 1}]})
        штани = ("низ", "trousers", {"length": "ankle", "colour": [{"shade": "white", "share": 1}]})
        каталог = [комплект("з-шортами", сорочка, ("низ", "shorts", {"length": "mid_thigh"})),
                   комплект("топ-не-певний", ("верх", "top", {"sleeve_length": {"uncertain": ["shoulder", "elbow"]}}),
                            штани),
                   комплект("з-кропом", ("верх", "top", {"length": "underbust", "sleeve_length": "wrist"}), штани),
                   комплект("великий-принт", сорочка, ("низ", "skirt", {
                       "length": "ankle", "print": [{"motif": "floral", "scale": "large"}]})),
                   комплект("чорний-верх", ("верх", "top", {"sleeve_length": "wrist", "colour": [
                       {"shade": "white", "share": 0.3}, {"shade": "black", "share": 0.7}]}), штани),
                   комплект("чорна-облямівка", ("верх", "top", {"sleeve_length": "wrist", "colour": [
                       {"shade": "white", "share": 0.8}, {"shade": "black", "share": 0.2}]}), штани),
                   комплект("вкриває", сорочка, штани)]
        for відмови, знято in (({"зона": ("legs",)}, {"з-шортами": "зона"}),
                               ({"зона": ("arms",)}, {"топ-не-певний": "зона"}),
                               ({"зона": ("belly",)}, {"з-кропом": "зона"}),
                               ({"ознака": ("large_print",)}, {"великий-принт": "принт"}),
                               ({"колір": ("black",)}, {"чорний-верх": "колір"})):
            with self.subTest(відмови=відмови):
                self.assertEqual(self._знято(каталог, відмови), знято)

    def test_відмови_зоною_кольором_і_принтом_доходять_з_розмови(self):
        """Шлях Ситуації: відповідь розмови з її відмовами (`refusals`: зона, колір, ознака) — читач Ч1 — пул. Ті самі
        межі, що в її словах, знімають ті самі речі: ДО цього кроку `під_день.відмова` їх не читала, і відкрита річ,
        чорна річ і великий принт ішли стилістці."""
        from ядро import пул
        from ядро.тести import ситуації
        from ядро.тести.тест_н2 import _запис

        def верх(ід, **код):
            return _запис(ід, "верх", мітки_речі={"місце": "верх", "код": {"kind": "top", **код}})

        каталог = [верх("відкрита", sleeve_length="sleeveless", colour=[{"shade": "white", "share": 1}]),
                   верх("чорна", sleeve_length="wrist", colour=[{"shade": "black", "share": 1}]),
                   верх("великий-принт", sleeve_length="wrist", colour=[{"shade": "white", "share": 1}],
                        print=[{"motif": "floral", "scale": "large"}]),
                   верх("лишається", sleeve_length="wrist", colour=[{"shade": "white", "share": 1}])]
        текст = "на роботу; руки не відкриваю, не чорне, без великого принту"
        відповідь = ситуації._в({"occasion": ситуації._ф("work", "на роботу")}, refusals=[
            {"kind": "zone", "value": "arms", "quote": "руки не відкриваю"},
            {"kind": "color_name", "value": "black", "quote": "не чорне"},
            {"kind": "feature", "value": "large_print", "quote": "без великого принту"}])
        с, збій, _ = ситуації.прогнати([{"хто": "вона", "текст": текст}], [{"текст": відповідь}])
        self.assertIsNone(збій)
        добір = пул.зібрати(с, 1, 17, каталог)
        self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто if р["межа"] == "її_відмова"},
                         {"відкрита": "зона", "чорна": "колір", "великий-принт": "принт"})
        self.assertIn("лишається", {р["ід"] for р in добір.речі})

class ОшатністьЗапису(unittest.TestCase):
    """Ошатність речі — шкала `dressiness` її запису, зведена до смуги драбини (паспорт Річ-запис-речі, п.15, п.17)."""

    РЯДОК = {"id": "ж-тест-2", "слот": "сукня", "назва": "Сукня", "ціна": 2000, "тип": "сукня", "формальність": 9}

    def test_щабель_діапазон_і_не_певний_із_запису_а_без_запису_невідомо(self):
        for ошатність, смуга in (("everyday", (3, 4)), ("everyday–neat", (3, 6)),
                                 ("everyday–formal", (3, 8)), ("smart–smart", (7, 7)),
                                 ({"uncertain": ["neat", "smart"]}, (5, 7)), ("ceremonial", (10, 10))):
            with self.subTest(ошатність=ошатність):
                підстава = "Smooth fabric, a precise cut and sparse embroidery."
                відповідь = json.dumps({"code": {"kind": "dress", "dressiness": ошатність, "dressiness_basis": підстава}})
                р = запис.записати("сукня", "Сукня міді", ("a.jpg",), lambda с, к, ф, в=відповідь: в)
                прочитане = річ.читати(dict(self.РЯДОК, мітки_речі=р))
                факт = прочитане.поля["ошатність"]
                self.assertEqual((факт.значення, факт.з_чого), (смуга, ("dressiness",)))
                self.assertEqual(прочитане.код["dressiness_basis"], Факт(підстава, "фото"))
        # ДО: поле каталогу «формальність» і тип давали смугу; ПІСЛЯ: запис ошатності не каже чи запису нема — невідомо
        self.assertEqual(річ.читати(self.РЯДОК).поля["ошатність"], Факт())
        без_ошатності = {"місце": "сукня", "код": {"kind": "dress"}}
        self.assertEqual(річ.читати(dict(self.РЯДОК, мітки_речі=без_ошатності)).поля["ошатність"], Факт())

    def test_щабель_речі_й_щабель_нагоди_одна_драбина(self):
        """Пп.17 і 28: щаблі й норми спільні з нагодою, означення в записі без речей-прикладів."""
        from ядро.драбина import ДРАБИНА, ЩАБЛІ

        сп = запис.ПОЛЯ["dressiness"]["значення"]
        self.assertEqual(сп["коди"], list(ЩАБЛІ))
        self.assertEqual(запис.ШКАЛИ["ошатність"], list(ЩАБЛІ))
        шлях = Path(запис.__file__).with_name("дані") / "мітки_речі.json"
        ознаки = json.loads(шлях.read_text(encoding="utf-8"))["поля"]["dressiness"]["значення"]["межі"]
        for щ in ДРАБИНА:
            with self.subTest(щабель=щ.код):
                норми = [f"{н.гілка} — {н.опис}" if н.гілка else н.опис for н in щ.норми]
                self.assertEqual(сп["межі"][щ.код], f"Occasion standard: {'; '.join(норми)}. Item cues: {ознаки[щ.код]}")
        картка = запис._картка_поля("dressiness")
        текст_норм = " ".join(н.опис for щ in ДРАБИНА for н in щ.норми)
        for приклад in ("a cocktail dress", "an evening gown", "pyjamas", "a hoodie", "an evening bag", "a train", "a corset",
                        "a workout", "a walk in the park", "a job interview", "a reception with protocol"):
            with self.subTest(приклад=приклад):
                self.assertNotIn(приклад, текст_норм)
                self.assertNotIn(приклад, картка)


class ВерхнійШарЗапису(unittest.TestCase):
    def test_тепло_верхнього_шару_не_залежить_від_типу_крамниці(self):
        from ядро import пул, суд
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        for смуга, вид, вирок_осі in (
            ("cold", None, ("так", None)),
            ("deep_frost", None, ("мовчить", "type_unknown")),
            ("deep_frost", {"не_певний": ["coat", "cardigan"]}, ("мовчить", "type_unknown")),
            ("deep_frost", "coat", ("так", None)),
        ):
            with self.subTest(смуга=смуга, вид=вид):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "форма")})
                код = {"warmth": "warm", "front_closure": "single_breasted"}
                if вид is not None:
                    код["kind"] = вид
                для_суду = [] if вирок_осі[1] is None else [(вирок_осі[1], "утримано")]
                for тип in ("пальто", "блейзер"):
                    with self.subTest(тип=тип):
                        рядок = _запис("річ", "верхній_шар", тип=тип,
                                       мітки_речі={"місце": "верхній_шар", "код": код})
                        добір = пул.зібрати(день, 1, 17, [рядок])
                        self.assertEqual([р["ід"] for р in добір.речі], ["річ"])
                        self.assertEqual(добір.осі_речей["річ"]["K-WEA-04"][:2], вирок_осі)
                        вирок = суд.судити_річ(річ.читати(рядок), день, {})
                        self.assertEqual([(з.код, з.значення["регістр"]) for з in вирок.заяви
                                          if з.правило == "K-WEA-04"], для_суду)

    def test_у_мороз_добір_читає_вид_і_тепло_із_запису(self):
        """У мороз закритий верхній одяг визначає вид запису разом із теплом. Пальто, про тепло якого запис мовчить
        (ж-05296), іде в пул лише тому, що під день речей місця менше за підлогу, — після засвідченого, і це видно в
        сліді збору (наряд Добір-наново, «Будова», п.2, п.5)."""
        from pathlib import Path

        from ядро import пул
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "тепло_верхнього_два_проходи.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        коди = {з["ід"]: json.loads(з["відповіді"][0])["code"] for з in вхід["речі"]}
        випадки = (
            ("ж-16780", "кардиган", коди["ж-16780"]["warmth"]),
            ("ж-04764", "пальто", коди["ж-04764"]["warmth"]),
            ("ж-05296", "пальто", НЕВІДОМО),
        )
        каталог = [
            _запис(ід, "верхній_шар", тип=тип, фото=["https://example.org/coat.jpg"],
                   мітки_речі={"місце": "верхній_шар", "код": {"kind": коди[ід]["kind"], "warmth": тепло}})
            for ід, тип, тепло in випадки
        ]
        for смуга in ("frost", "deep_frost"):
            with self.subTest(смуга=смуга):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", "мороз")})
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual(добір.обовʼязкові, ("outerwear",))
                self.assertEqual([р["ід"] for р in добір.речі], ["ж-16780", "ж-05296"])
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто}, {"ж-04764": "outerwear_not_closed"})
                слід = добір.слід["верхній_шар"]
                self.assertEqual((слід["було"], слід["знято"], слід["під_день"], слід["мовчить"], слід["у_пулі"]),
                                 (3, {"K-WEA-04": 1}, 1, {"було": 1, "допущено": 1}, {"під_день": 1, "мовчить": 1}))

    def test_у_мороз_пальто_з_відкритим_передом_не_закриває_вид(self):
        """Пальто з теплом warm, чиї поли не сходяться (`front_closure` open), мороз не закриває; з полами, що сходяться,
        — закриває (коло запису 06.12: «кардиган-пальто» ж-04892 — трикотаж із відкритим передом, запис — `coat`)."""
        from ядро import пул
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        каталог = [
            _запис(ід, "верхній_шар", тип="пальто", фото=["https://example.org/coat.jpg"],
                   мітки_речі={"місце": "верхній_шар", "код": {"kind": "coat", "warmth": {"не_певний": ["medium", "warm"]},
                                                              "front_closure": перед}})
            for ід, перед in (("ж-04892", "open"), ("ж-04893", "single_breasted"), ("ж-04894", "wrap"))
        ]
        for смуга in ("frost", "deep_frost"):
            with self.subTest(смуга=смуга):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", "мороз")})
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual(sorted(р["ід"] for р in добір.речі), ["ж-04893", "ж-04894"])
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто}, {"ж-04892": "outerwear_not_closed"})


class КомплектЧастинами(unittest.TestCase):
    def test_додаткова_частина_при_основній_речі(self):
        дані = {"місце": "верх", "повний_запис": True, "код": {"kind": "blouse",
                "parts": [{"kind": "skirt", "material": "textile"}]},
                "джерела_частин": [{"kind": "skirt", "крамниця": ["material"]}]}
        рядок = {"id": "набір", "слот": "верх", "мітки_речі": дані}
        основна = річ.читати(рядок)
        self.assertEqual(основна.слот, "верх")
        спідниця, = річ.частини(основна)
        self.assertEqual((спідниця.слот, спідниця.код["material"].джерело), ("низ", "крамниця"))
        del дані["джерела_частин"]
        self.assertEqual(річ.частини(річ.читати(рядок)), ())

    def test_джерело_матеріалу_кожної_частини_окреме(self):
        from ядро import записи_речей

        склад = [{"kind": "pullover", "material": "textile"}, {"kind": "trousers", "material": "textile"}]
        запис_речі = {"місце": "комплект", "код": {"kind": "set", "parts": склад},
                      "повний_запис": True, "крамниця": ["material"],
                      "джерела_частин": [{"kind": "pullover", "крамниця": ["material"]},
                                          {"kind": "trousers", "крамниця": []}]}
        рядок, = записи_речей.вкласти([{"id": "набір", "слот": "комплект"}], {"набір": запис_речі})
        частини = річ.частини(річ.читати(рядок))
        self.assertEqual([ч.код["material"].джерело for ч in частини], ["крамниця", "фото"])
        self.assertNotIn("from_shop", склад[0])
        запис_речі["джерела_частин"].reverse()
        self.assertEqual([ч.код["material"].джерело for ч in річ.частини(річ.читати(рядок))], ["фото", "фото"])

    def test_правило_судить_комплект_частинами_коли_його_запис_мовчить(self):
        """Новий запис пише ошатність і тепло комплекту часто лише в частинах (`parts`: «each coded as a separate item
        with its own kind and fields»; крок 4 наряду Каталог-запис-повний: ошатність 21 комплекту з 41 — лише там), і
        правило про одну річ мовчало про такий комплект. Тепер, коли запис комплекту про поле правила мовчить, правило
        судить частини (`правила_речі._частинами`): «не» хоч однієї — «не», «так» кожної — «так»; запис комплекту, що
        каже сам, лишається вироком. Слово поза переліком у полі частини не стирає частини (`запис.поле_факту`). Вхід —
        три справжні записи кроку 4; вихід — осі `під_день` і межа пулу."""
        from pathlib import Path

        from формальність import смуга_щабля
        from ядро import під_день, пул
        from ядро.поняття import Ситуація

        шлях = Path(__file__).with_name("фікстури") / "комплект_частинами.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))["речі"]
        жакет_і_шорти, трійка, светр_і_штани = (
            річ.читати({"id": ід, "слот": "комплект", "фото": ["https://example.org/set.jpg"], "мітки_речі": вхід[ід]})
            for ід in ("ж-02168@twice.com.ua", "ж-07047@feelyou.com.ua", "ж53-29a0c64b8ed629e7e80b@cooshwear.com"))
        # Театр — щабель розмови `neat` (його дала на театр записана відповідь Sonnet 06.12): подія сама смуги не дає
        # (`під_день.смуга_нагоди`; рішення менеджера 10.12 про рядок «подія», наряд #5654).
        театр = Ситуація(1, {"подія": Факт("theatre", "її_слова", "театр"),
                             "ошатність": Факт(смуга_щабля("neat"), "вивела", "театр")},
                         {"світло": Факт("evening", "код", з_чого=("частина_дня",))})
        мороз = Ситуація(1, {"смуга_погоди": Факт("frost", "її_слова", "мороз")})
        спека = Ситуація(1, {"смуга_погоди": Факт("hot", "її_слова", "спека")})
        вийшло = {(назва, день_): _вісь(комплект, день, вісь)
                  for назва, комплект in (("жакет і шорти", жакет_і_шорти), ("трійка", трійка),
                                          ("светр і штани", светр_і_штани))
                  for день_, день, вісь in (("театр", театр, "K-KOH-07"), ("мороз", мороз, "K-WEA-04"),
                                            ("спека", спека, "K-WEA-04"))}
        self.assertEqual(вийшло, {
            # Запис комплекту ошатності й тепла не каже — кажуть частини: жакет «neat–smart», шорти «neat» на театр;
            # у мороз шорти «light» знімають увесь комплект, жакет «medium» — ні.
            ("жакет і шорти", "театр"): ("так", None), ("жакет і шорти", "мороз"): ("не", "warmth_off_temperature"),
            ("жакет і шорти", "спека"): ("так", None),
            # Тепло «medium» записано й комплекту: модель судила його цілим, жилет «light» вироку не міняє.
            ("трійка", "театр"): ("так", None), ("трійка", "мороз"): ("так", None),
            ("трійка", "спека"): ("так", None),
            # Светр із «ribbed» у деталях судиться разом зі штанами: обидва «warm».
            ("светр і штани", "театр"): ("так", None), ("светр і штани", "мороз"): ("так", None),
            ("светр і штани", "спека"): ("не", "warmth_off_temperature")})
        self.assertEqual(пул.межа_речі(жакет_і_шорти, мороз), ("K-WEA-04", "warmth_off_temperature"))
        # Сезону тканини (K-MAT-03) нема (власник 17.12): комплект судить тепло частин, день цілим каже «так».
        self.assertEqual(під_день.судити(светр_і_штани, під_день.день(мороз)).вирок, "так")
        частини = річ.частини(светр_і_штани)
        self.assertEqual([(ч.слот, ч.код["kind"].значення, ч.код["dressiness"].значення) for ч in частини],
                         [("верх", "pullover", "neat"), ("низ", "trousers", "neat")])
        self.assertNotIn("details", частини[0].код)  # лише «ribbed»: слово поза переліком до речі не доходить
        self.assertEqual([ч.збої for ч in частини], [(), ()])

    def test_не_частин_несе_факти_правила_а_щаблі_лише_в_розширної_осі(self):
        """Третій елемент «не» — факти заяви (K-WEA-05 — опади дня; `правила_речі`, «Функція правила»), а щаблі пулу —
        лише в розширної осі (`правила_речі.РОЗШИРНА`). Комплект, чиї частини правило судить «не» з фактами, — «не»
        першої частини з її фактами; розширна вісь — щаблів найдальшої частини. ДО: `_частинами` брав «не» з
        найбільшим третім елементом будь-якого правила й падав TypeError на порівнянні двох словників фактів. Вхід —
        справжній запис комплекту кроку 4 (жакет і шорти); правило — заглушка, що мовчить про комплект і каже «не» про
        кожну частину: правила з фактами в «не» (K-WEA-05) судять лише взуття й сумку, а склад (`parts`) запис пише
        лише комплекту."""
        from pathlib import Path

        from ядро import під_день, правила_речі
        from ядро.поняття import Ситуація

        шлях = Path(__file__).with_name("фікстури") / "комплект_частинами.json"
        ід = "ж-02168@twice.com.ua"
        комплект = річ.читати({"id": ід, "слот": "комплект", "фото": ["https://example.org/set.jpg"],
                               "мітки_речі": json.loads(шлях.read_text(encoding="utf-8"))["речі"][ід]})
        день = під_день.день(Ситуація(1, {}))

        def з_фактами(р, _д):
            return ("мовчить", "field_unknown") if р.ід == ід else ("не", "field_off", {"part": р.ід})

        def зі_щаблями(р, _д):
            return ("мовчить", "field_unknown") if р.ід == ід else ("не", "field_off", len(р.ід))

        self.assertEqual(правила_речі._частинами("K-WEA-05", з_фактами)(комплект, день),
                         ("не", "field_off", {"part": f"{ід}·1"}))
        self.assertEqual(правила_речі._частинами(правила_речі.РОЗШИРНА, зі_щаблями)(комплект, день),
                         ("не", "field_off", len(f"{ід}·1")))
        self.assertEqual(під_день.РОЗШИРНА, правила_речі.РОЗШИРНА)


class ВзуттяЗапису(unittest.TestCase):
    def test_у_мороз_взуття_закриває_закритий_чобіт_а_тепле_лише_в_сильний(self):
        """Паспорт Річ-запис-речі, п.16 (#6434): на −8…+2 взуття дня закриває закритий чобіт чи черевик, утеплення не
        вимагається (вісь K-WEA-04 `під_день`); нижче −8 — пара з теплом у записі: утеплення, а без нього — сезон крамниці
        (п.23). Тепла пара цієї фікстури має гладку підошву, тож її знімає K-WEA-06; пара з невідомим протектором
        в пулі лишається."""
        from pathlib import Path

        from ядро import пул, під_день
        from ядро.поняття import Ситуація
        from ядро.річ import читати
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "тепло_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        каталог = [_запис(ід, "взуття", тип=тип, фото=["https://example.org/boots.jpg"], мітки_речі=вхід["речі"][ід])
                   for ід, тип in вхід["типи"].items()]
        for смуга in ("frost", "deep_frost"):
            with self.subTest(смуга=смуга):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", "мороз")})
                тепло = {р["id"]: _вісь(читати(р), день, "K-WEA-04") for р in каталог}
                холодні = ("так", None) if смуга == "frost" else ("не", "shoes_not_warm")
                self.assertEqual(тепло, {"ж-08779@favoriteshoes.com.ua": холодні, "ж-10181@kasandra.ua": холодні,
                                         "ж-09208@favoriteshoes.com.ua": ("так", None)})
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual([р["ід"] for р in добір.речі],
                                 ["ж-08779@favoriteshoes.com.ua"] if смуга == "frost" else [])
                self.assertEqual((добір.обовʼязкові, добір.потрібні),
                                 (("shoes",), ({"kind": "outerwear"},)) if смуга == "frost"
                                 else ((), ({"kind": "shoes"}, {"kind": "outerwear"})))
                self.assertEqual(під_день.межа(читати(каталог[2]), день), ("K-WEA-06", "smooth_sole_on_ice"))

    def test_рядок_кандидата_несе_опис_тепло_й_ошатність_запису(self):
        """Стилістка бачить повний опис запису, ошатність щаблем шкали, а тепло взуття — ступенем утеплення запису (п.13
        паспорта; дошка 17645: сезон взуття був невідомий у 20 з 21 пари, бо рядок ніс `fabric_season` каталогу, а
        шкали `warmth` у взуття нема). Вхід — три пари перегляду 05.12 у холодний день; вихід — колонки й рядки пулу."""
        from pathlib import Path

        from ядро import пул, запит
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "тепло_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        каталог = [_запис(ід, "взуття", тип=тип, фото=["https://example.org/boots.jpg"], мітки_речі=вхід["речі"][ід])
                   for ід, тип in вхід["типи"].items()]
        день = Ситуація(1, {"смуга_погоди": Факт("cold", "її_слова", "холодно")})
        добір = пул.зібрати(день, 1, 17, каталог)
        з = запит.запит("складання", добір, день, {})
        таблиця = json.loads(з.модель["messages"][0]["content"])["pool"]
        self.assertEqual(таблиця["cols"], ["n", "price", "kind", "description", "warmth", "dressiness",
                                           "shop_composition"])
        рядки = {добір.записи[р[0]].ід: dict(zip(таблиця["cols"], р)) for р in таблиця["rows"]}
        self.assertEqual({ід: р["warmth"] for ід, р in рядки.items()},
                         {"ж-08779@favoriteshoes.com.ua": "unknown", "ж-10181@kasandra.ua": "light insulation",
                          "ж-09208@favoriteshoes.com.ua": "warm insulation"})
        self.assertEqual({р["dressiness"] for р in рядки.values()}, {"neat"})
        self.assertEqual({ід: р["description"] for ід, р in рядки.items()},
                         {ід: вхід["речі"][ід]["опис"] for ід in вхід["типи"]})
        self.assertIn("demi-season", рядки["ж-08779@favoriteshoes.com.ua"]["description"])

    def test_склад_зі_слів_крамниці_доходить_стилістці_окремою_колонкою(self):
        """Опис першого кроку пишуть із кадрів, а волокна, шкіри, підкладки, підошви й металу на фото напевно не видно:
        запис бере їх лише зі слів крамниці (наряд #5654, п.2), і стилістці вони доходять колонкою `shop_composition`
        (погоджено #5652, коментар 7620722294 у #5816). Вхід — три пари перегляду 05.12: шкіра й повна підкладка зі
        слів крамниці, волокно й підошва — «невідомо»; вихід — колонка пулу. Друга половина — лише засвідчене
        крамницею: матеріал з фото, «не певна» підкладка, волокно без назви й частка «невідомо» не доходять, а речі без
        засвідченого складу колонка не має."""
        from pathlib import Path

        from ядро import пул
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "тепло_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        каталог = [_запис(ід, "взуття", тип=тип, фото=["https://example.org/boots.jpg"], мітки_речі=вхід["речі"][ід])
                   for ід, тип in вхід["типи"].items()]
        день = Ситуація(1, {"смуга_погоди": Факт("cold", "її_слова", "холодно")})
        добір = пул.зібрати(день, 1, 17, каталог)
        таблиця = json.loads(запит.запит("складання", добір, день, {}).модель["messages"][0]["content"])["pool"]
        self.assertIn("shop_composition", таблиця["cols"])
        рядки = {добір.записи[р[0]].ід: dict(zip(таблиця["cols"], р)) for р in таблиця["rows"]}
        self.assertEqual({ід: р["shop_composition"] for ід, р in рядки.items()},
                         dict.fromkeys(вхід["типи"], {"material": "leather", "lining": "full"}))

        верх = річ.читати({"id": "ж-тест-3", "слот": "верх", "ціна": 900, "фото": ["c.jpg"], "мітки_речі": {
            "код": {"kind": "blouse", "material": "textile", "lining": {"uncertain": ["none", "partial"]},
                    "fiber": [{"fiber": "silk", "share": 90, "part": "shell"},
                              {"fiber": "elastane", "share": "невідомо", "part": "shell"},
                              {"fiber": "невідомо", "share": 100, "part": "lining"}],
                    "metal": "невідомо"},
            "крамниця": ["fiber", "lining", "metal"], "опис": "A silk blouse."}})
        self.assertEqual(запит._рядок("#1·03", верх, {"за": None})["shop_composition"],
                         {"fiber": [{"fiber": "silk", "share": 90, "part": "shell"},
                                    {"fiber": "elastane", "part": "shell"}]})
        без_складу = річ.читати({"id": "ж-тест-4", "слот": "верх", "ціна": 900, "фото": ["d.jpg"], "мітки_речі": {
            "код": {"kind": "blouse", "material": "textile"}, "опис": "A blouse."}})
        рядок = запит._рядок("#1·04", без_складу, {"за": None})
        self.assertEqual(рядок["shop_composition"], "unknown")
        self.assertNotIn("shop_composition", запит._колонки_з_фактом(запит._КОЛОНКИ, [рядок]))

    def test_утеплення_нема_цілим_полем_читають_як_ступінь_нема(self):
        """Запис каже відсутність утеплення кодом «none» цілим полем (`запис.поле_запису` зводить `{"degree": "none"}`
        до «none»), а читачі тепла взуття брали ступінь лише з об'єкта: пара без утеплення з сезоном крамниці «зима»
        закривала мороз, а стилістка бачила «unknown» (вимір 19: 1 474 пари з 3 442; у пулі −8 зі снігом — 15). Вхід —
        три пари з того пулу; вихід — пул у мороз і колонка `warmth` у холод."""
        from pathlib import Path

        from ядро import пул, запит
        from ядро.поняття import Ситуація
        from ядро.річ import читати
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "утеплення_нема.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        каталог = [_запис(ід, "взуття", тип=тип, фото=["https://example.org/boots.jpg"], мітки_речі=вхід["речі"][ід])
                   for ід, тип in вхід["типи"].items()]
        мороз = Ситуація(1, {"смуга_погоди": Факт("deep_frost", "її_слова", "сильний мороз")})
        self.assertEqual({р["id"]: _вісь(читати(р), мороз, "K-WEA-04") for р in каталог},
                         {"ж53-e544f8a5e20fa01d0a7a@emmeliedelage.com": ("не", "shoes_not_warm"),
                          "ж53-b97693af7aecc9eb430b@favoriteshoes.com.ua": ("не", "shoes_not_warm"),
                          "ж-09868@emmeliedelage.com": ("так", None)})
        день = Ситуація(1, {"смуга_погоди": Факт("cold", "її_слова", "холодно")})
        добір = пул.зібрати(день, 1, 17, каталог)
        таблиця = json.loads(запит.запит("складання", добір, день, {}).модель["messages"][0]["content"])["pool"]
        рядки = {добір.записи[р[0]].ід: dict(zip(таблиця["cols"], р)) for р in таблиця["rows"]}
        self.assertEqual({ід: р["warmth"] for ід, р in рядки.items()},
                         {"ж53-e544f8a5e20fa01d0a7a@emmeliedelage.com": "no insulation",
                          "ж53-b97693af7aecc9eb430b@favoriteshoes.com.ua": "no insulation",
                          "ж-09868@emmeliedelage.com": "warm insulation"})

    def test_верхній_шар_без_тепла_запису_на_холод_мовчить(self):
        """Шість записів верхнього шару з дошки 17763. За відсутності тепла в записі вісь K-WEA-04 утримується."""
        from pathlib import Path

        from ядро import придатність
        from ядро.поняття import Ситуація
        from ядро.річ import читати
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "тепло_верхнього_типу_холод.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        речі = {ід: читати(_запис(ід, "верхній_шар", тип=тип, мітки_речі=вхід["речі"][ід]))
                for ід, тип in вхід["типи"].items()}
        холод = Ситуація(1, {"смуга_погоди": Факт("cold", "її_слова", "холодно")})
        мовчить = ("мовчить", "outerwear_warmth_unknown")
        self.assertEqual({ід: _вісь(р, холод, "K-WEA-04") for ід, р in речі.items()},
                         {"ж-01710@rito.ua": мовчить, "ж-01643@vilni.store": мовчить, "ж-15698@wearme.ua": мовчить,
                          "ж53-7a65d8613a8fcd70ecdd@maxa.ua": ("так", None),
                          "ж-04762@dolcedonna.com.ua": ("не", "outerwear_not_warm"),
                          "ж-01656@sarahberlin.com": мовчить})
        self.assertEqual({ід for ід, р in речі.items() if придатність.причина(р, "cold") is None},
                         {"ж53-7a65d8613a8fcd70ecdd@maxa.ua"})

    def test_непевне_утеплення_кандидата_словами_шкали(self):
        """Рецензія Codex #5404: модель вагається між ступенями утеплення — запис має `degree` «не певний»
        (`{"не_певний": ["light", "warm"]}`), і рядок кандидата каже це так само, як шкала: «light or warm insulation»,
        а не падає на ключі-словнику. Вхід — пара перегляду 05.12 з непевним ступенем; вихід — колонка `warmth`."""
        from copy import deepcopy
        from pathlib import Path

        from ядро import пул, запит
        from ядро.поняття import НЕ_ПЕВНИЙ, Ситуація
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "тепло_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        ід = "ж-10181@kasandra.ua"
        мітки = deepcopy(вхід["речі"][ід])
        мітки["код"]["insulation"]["degree"] = {НЕ_ПЕВНИЙ: ["light", "warm"]}
        каталог = [_запис(ід, "взуття", тип=вхід["типи"][ід], фото=["https://example.org/boots.jpg"],
                          мітки_речі=мітки)]
        день = Ситуація(1, {"смуга_погоди": Факт("cold", "її_слова", "холодно")})
        добір = пул.зібрати(день, 1, 17, каталог)
        з = запит.запит("складання", добір, день, {})
        таблиця = json.loads(з.модель["messages"][0]["content"])["pool"]
        рядок, = [dict(zip(таблиця["cols"], р)) for р in таблиця["rows"]]
        self.assertEqual(рядок["warmth"], "light or warm insulation")


    def test_мокра_дорога_міняє_добір_взуття(self):
        """Мороз зі снігом — сіль на дорозі (`сценарій.сіль_на_дорозі`), K-WEA-05: не захищене від вологи відпадає, а
        замша без захисту — «у мокру погоду з умовою» (`аудит/ПРОДУКТ.md`, п.17) — лишається, умову ставить суд.
        Мокрий сніг із сіллю — сильна непогода (`сценарій.сильна_непогода`): замша відпадає, хіба що її запис збігся з
        її бажанням. Гладку підошву мороз знімає й без снігу (K-WEA-06, протектор запису); лофери в мороз не гріють
        (K-WEA-04, утеплення запису)."""
        from pathlib import Path

        from ядро import пул
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "волога_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        каталог = [_запис(ід, "взуття", тип=тип, фото=["https://example.org/boots.jpg"], мітки_речі=вхід["речі"][ід])
                   for ід, тип in вхід["типи"].items()]
        гладкі = {"ж-08704@emmeliedelage.com": "smooth_sole_on_ice",
                  "ж-09208@favoriteshoes.com.ua": "smooth_sole_on_ice"}
        мокрі = {"ж-09826@cultboutique.com.ua": "not_protected_from_wet"}
        очікуване = {
            ("none", False): (["ж-08732@vittorossi.ua", "ж-09876@emmeliedelage.com"],
                             гладкі | {"ж-09826@cultboutique.com.ua": "smooth_sole_on_ice"}),
            ("snow", False): (["ж-08732@vittorossi.ua", "ж-09876@emmeliedelage.com"], гладкі | мокрі),
            ("sleet", False): (["ж-09876@emmeliedelage.com"],
                              гладкі | мокрі | {"ж-08704@emmeliedelage.com": "pile_on_wet_road",
                                                "ж-08732@vittorossi.ua": "pile_on_wet_road"}),
            ("sleet", True): (["ж-08732@vittorossi.ua", "ж-09876@emmeliedelage.com"], гладкі | мокрі),
        }
        # бажання — частковий запис «хочу замшеві»: замша, яку вона сама просить, лишається й у сильну непогоду
        замша = {"бажання": Факт(({"surface": ("short_pile",)},), "її_слова", "хочу замшеві")}
        for (опади, бажання), (речі, відкинуто) in очікуване.items():
            with self.subTest(опади=опади, бажання=бажання):
                поля = {"смуга_погоди": Факт("frost", "її_слова", "мороз"), "опади": Факт(опади, "її_слова", опади)}
                день = Ситуація(1, поля | (замша if бажання else {}))
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual(sorted(р["ід"] for р in добір.речі), речі)
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто}, відкинуто)

    def test_суд_каже_умову_замші_в_мокру_погоду(self):
        """K-WEA-05 у суді — тим самим вироком осі, яким добір: уггі з ворсом без захисту в мороз зі снігом (сіль на
        дорозі) під день з умовою (`аудит/ПРОДУКТ.md`, п.17) — заява `pile_on_wet_road` без гейту з порадою просочити
        заздалегідь (`waterproof_before_wet_day`, складу не міняє); у мокрий сніг із сіллю (сильна непогода) — гейт, а
        коли вона сама просила замшу — знову умова, а бажання лише про вид («хочу такі») — гейт. ДО: суд казав
        про ворс лише гейт, а умови — ніде (з #5508 знахідку старого рушія K-WEA-05 суд не бере)."""
        from dataclasses import replace
        from pathlib import Path

        from ядро import пул, розбір, суд
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис, _збір

        шлях = Path(__file__).with_name("фікстури") / "волога_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        уггі = "ж-08732@vittorossi.ua"
        каталог = [_запис("plain", "сукня", тип="сукня", фото=["https://example.org/dress.jpg"]),
                   _запис(уггі, "взуття", тип=вхід["типи"][уггі], фото=["https://example.org/boots.jpg"],
                          мітки_речі=вхід["речі"][уггі])]
        # Пул — без погоди: склад судить суд на дні сцени.
        кандидати = пул.зібрати(Ситуація(1), 1, 37, каталог)
        образ, = розбір.прочитати(_збір(кандидати, "plain", уггі), "складання", кандидати)
        умова = [("pile_on_wet_road", None, "waterproof_before_wet_day")]
        замша = {"бажання": Факт(({"surface": ("short_pile",)},), "її_слова", "хочу замшеві")}
        # «хочу такі» — бажання про вид, не про замшу: у сильну непогоду ворс лишається гейтом (рецензія Codex)
        вид = {"бажання": Факт(({"kind": (вхід["речі"][уггі]["код"]["kind"],)},), "її_слова", "хочу такі")}
        гейт = [("pile_on_wet_road", "гейт", None)]
        for опади, бажання, очікувано in (("snow", {}, умова), ("sleet", {}, гейт), ("sleet", замша, умова),
                                          ("sleet", вид, гейт)):
            with self.subTest(опади=опади, бажання=бажання):
                поля = {"смуга_погоди": Факт("frost", "її_слова", "мороз"), "опади": Факт(опади, "її_слова", опади)}
                вирок = суд.судити(образ, Ситуація(1, поля | бажання), кандидати, {})
                заяви = [з for з in вирок.заяви if з.правило == "K-WEA-05"]
                self.assertEqual([(з.код, з.значення["регістр"], з.значення["ремонт"]) for з in заяви], очікувано)
                # волога дня — факти заяви від самого правила (договір `правила_речі`; дошка 17780)
                self.assertEqual([з.значення["факти"] for з in заяви],
                                 [{"weather_band": "frost", "precipitation": опади, "salt": True}])
                if очікувано is умова:
                    self.assertFalse(суд.потребує_ремонту(replace(вирок, заяви=tuple(заяви))))


    def test_замша_в_дощ_умова_за_матеріалом_і_місцем(self):
        """У звичайний дощ кожна підтверджена замша отримує одну пораду без заяв про сіль."""
        from ядро import знання, пул, розбір, суд
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис, _збір

        день = Ситуація(1, {"опади": Факт("rain", "форма")})
        for код_пальта, ворс, догляд in (({}, False, False), ({"surface": "short_pile"}, True, False),
                                         ({"material": "suede"}, True, True)):
            with self.subTest(код_пальта=код_пальта):
                каталог = [_запис(ід, місце, волокно="замша", мітки_речі={"місце": місце, "код": код})
                           for ід, місце, код in (("сукня", "сукня", {"material": "suede"}),
                                                ("чоботи", "взуття", {"material": "leather", "surface": "short_pile"}),
                                                ("сумка", "сумка", {"material": "nubuck"}),
                                                ("пальто", "верхній_шар", код_пальта))]
                кандидати = пул.зібрати(день, 1, 37, каталог)
                образ, = розбір.прочитати(_збір(кандидати, *(р["id"] for р in каталог)), "складання", кандидати)
                адреса = {р["ід"]: р["н"] for р in кандидати.речі}
                вирок = суд.судити(образ, день, кандидати, {})
                про_вологу = [(з.правило, з.речі, з.код, з.значення["ремонт"]) for з in вирок.заяви
                              if з.правило == "K-OUT-45" or з.код in (
                                  "material_in_rain", "material_on_salted_road", "pile_on_wet_road")]
                очікувано = {"сукня": "K-WEA-01-M", "чоботи": "K-WEA-05", "сумка": "K-WEA-08"}
                if догляд:
                    очікувано["пальто"] = "K-WEA-01-M"
                self.assertCountEqual(про_вологу, [(к, (адреса[ід],), "pile_on_wet_road", "waterproof_before_wet_day")
                                                  for ід, к in очікувано.items()])
                for ід, н in адреса.items():
                    опис = знання.відоме_для_опису(кандидати.записи[н])
                    self.assertEqual(опис.get("surface") == "short_pile", ід != "пальто" or ворс)

    def test_гладка_підошва_взимку_й_на_ожеледиці(self):
        """K-WEA-06: гладка підошва — «однозначне „ні“ для зими» (тема 10 корпусу, р.1620–1623; рішення менеджера 06.12):
        у мороз без снігу і на ожеледиці, яку вона сказала (поверхня `ice`), навіть у м'яку погоду, — не під день; без
        зими й льоду вісь не судить. Вибір гладкої підошви засвідчує tread=smooth. Самого виду взуття
        навіть із крамницею замало, щоб вважати підошву її вибором."""
        from pathlib import Path

        from ядро.поняття import НазванаРіч, Ситуація
        from ядро.річ import читати
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "волога_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        гладка, з_протектором = "ж-09208@favoriteshoes.com.ua", "ж-09876@emmeliedelage.com"
        речі = {ід: читати(_запис(ід, "взуття", тип=вхід["типи"][ід], фото=["https://example.org/boots.jpg"],
                                  магазин=ід.split("@", 1)[1], мітки_речі=вхід["речі"][ід]))
                for ід in (гладка, з_протектором)}
        мʼяко = {"смуга_погоди": Факт("mild", "її_слова", "плюс п'ять")}
        мороз = {"смуга_погоди": Факт("frost", "її_слова", "мороз")}
        чоботи = {"kind": ("boots",)}
        названа = НазванаРіч("ті гладкі чоботи", запис={**чоботи, "tread": ("smooth",)})
        вид = НазванаРіч("чоботи з Favorite Shoes", запис=чоботи, крамниця=речі[гладка].крамниця)
        не, так, протектор = ("не", "smooth_sole_on_ice"), ("так", "smooth_sole_on_ice"), ("так", None)
        випадки = (
            ("мʼяко", мʼяко, None, None),
            ("ожеледиця", мʼяко | {"поверхня": Факт("ice", "її_слова", "ожеледиця")}, не, протектор),
            ("мороз", мороз, не, протектор),
            ("мороз, названа гладка підошва", мороз | {"названі_речі": (названа,)}, так, протектор),
            ("мороз, лише вид і крамниця", мороз | {"названі_речі": (вид,)}, не, протектор),
            ("мороз, хоче гладку", мороз | {"бажання": Факт(({"tread": ("smooth",)},), "її_слова", "на гладкій")},
             так, протектор),
            ("мороз, хоче чоботи", мороз | {"бажання": Факт(({"kind": ("boots",)},), "її_слова", "хочу чоботи")},
             не, протектор),
        )
        for назва, поля, очікувано_гладка, очікувано_протектор in випадки:
            with self.subTest(день=назва):
                день = Ситуація(1, поля)
                self.assertEqual((_вісь(речі[гладка], день, "K-WEA-06"), _вісь(речі[з_протектором], день, "K-WEA-06")),
                                 (очікувано_гладка, очікувано_протектор))
    def test_межа_речі_та_сама_що_в_зібрати(self):
        """`пул.межа_речі` — те саме визначення, що в `зібрати` (`під_день`; функція «Купити річ», #5380): на пари
        фікстури мокрої дороги вона дає ту саму причину, що й відкинуто пулу, а річ поза каталогом — лише з записом, без
        полів каталогу — судить так само: замша без захисту в мороз із мокрим снігом (сильна непогода) відпадає; на
        театральний вечір із щаблем розмови `neat` (його дала на театр записана відповідь Sonnet 06.12) і домашні штани
        запису, і буденні шорти не під день за K-KOH-07:
        поблажки на щабель-два нема (паспорт, п.17; рішення менеджера 10.12). Сама подія смуги не дає: театр увечері
        без щабля розмови речей за ошатністю не знімає (рішення менеджера 10.12 про рядок «подія», наряд #5654)."""
        from pathlib import Path

        from ядро import пул, річ
        from ядро.поняття import Ситуація
        from ядро.тести import ситуації
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "волога_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        каталог = [_запис(ід, "взуття", тип=тип, фото=["https://example.org/boots.jpg"], мітки_речі=вхід["речі"][ід])
                   for ід, тип in вхід["типи"].items()]
        день = Ситуація(1, {"смуга_погоди": Факт("frost", "її_слова", "мороз"),
                            "опади": Факт("sleet", "її_слова", "мокрий сніг")})
        відкинуто = {р["ід"]: (р["межа"], р["причина"]) for р in пул.зібрати(день, 1, 17, каталог).відкинуто}
        self.assertEqual({р["id"]: пул.межа_речі(річ.читати(р), день) for р in каталог},
                         {р["id"]: відкинуто.get(р["id"]) for р in каталог})
        self.assertEqual(sum(1 for в in відкинуто.values() if в), 4)

        замша = річ.читати({"id": "посилання-1", "слот": "взуття", "фото": ["https://example.org/a.jpg"],
                             "мітки_речі": вхід["речі"]["ж-08704@emmeliedelage.com"]})
        self.assertEqual(пул.межа_речі(замша, день), ("K-WEA-05", "pile_on_wet_road"))
        шорти = річ.читати({"id": "посилання-2", "слот": "низ", "фото": ["https://example.org/b.jpg"], "мітки_речі": {
            "код": {"kind": "shorts", "dressiness": "everyday"}, "опис": "Denim shorts."}})
        домашні = річ.читати({"id": "посилання-3", "слот": "низ", "фото": ["https://example.org/c.jpg"], "мітки_речі": {
            "код": {"kind": "trousers", "dressiness": "home"}, "опис": "Fleece joggers."}})

        def театр(щабель):
            факти = {"occasion": ситуації._ф("theatre", "вечір у театрі")}
            if щабель:
                факти["formality"] = {**ситуації._ф(щабель, "вечір у театрі"), "derived": True}
            етапи = [{"place": "theatre", "part_of_day": "evening", "quote": "вечір у театрі"}]
            с, збій, _ = ситуації.прогнати([{"хто": "вона", "текст": "вечір у театрі, вистава о 19:00"}],
                                           [{"текст": ситуації._в(факти, stages=етапи)}])
            self.assertIsNone(збій)
            self.assertEqual(с.виведено["світло"].значення, "evening")
            return с

        for р in (домашні, шорти):
            self.assertEqual(пул.межа_речі(р, театр("neat")), ("K-KOH-07", "below_event_level"))
            self.assertIsNone(пул.межа_речі(р, театр(None)))
        self.assertIsNone(пул.межа_речі(домашні, Ситуація(1, {})))


class ЦінаРядка(unittest.TestCase):
    """Річ каталогу з ціною 0 купити з картки не можна — до пулу вона не доходить; наявність на сайті річ із пулу не
    виключає (`аудит/ПРОДУКТ.md`, «Наявність на сайті…»)."""

    def test_ціна_0_не_доходить_до_пулу_а_недоступна_доходить(self):
        """Два рядки повного каталогу з прогону ж8_зима (дошка 17663): спідниця-шорти з `<price>0</price>` відпадає
        межею ціни `no_price`; майка з `available="false"` і ціною лишається в пулі. Річ поза каталогом (посилання
        жінки), чию ціну код не знає, ця межа не судить."""
        from pathlib import Path

        from ядро import пул, річ
        from ядро.поняття import Ситуація

        шлях = Path(__file__).with_name("фікстури") / "ціна_пулу.json"
        каталог = json.loads(шлях.read_text(encoding="utf-8"))["рядки"]
        добір = пул.зібрати(Ситуація(1, {}), 1, 17, каталог)
        self.assertEqual({р["ід"]: (р["межа"], р["причина"]) for р in добір.відкинуто},
                         {"ж53-724e3b9e1a5a9fd3a200@maryline.ua": ("показ", "no_price")})
        self.assertEqual([р["ід"] for р in добір.речі], ["ж-03669@feelyou.com.ua"])
        без_ціни = {к: в for к, в in каталог[0].items() if к != "ціна"} | {"id": "посилання-1"}
        self.assertIsNone(пул.межа_речі(річ.читати(без_ціни), Ситуація(1, {})))


if __name__ == "__main__":
    unittest.main()


class ПогодаЗапису(unittest.TestCase):
    def test_межа_погоди_одягу_читає_запис_речі(self):
        """Погоду одягу пул бере із запису (вісь K-WEA-04 `під_день`): сезон крамниці, тип тканини, основне
        волокно, тепло запису, а без тепла — товщина, а не словник слів назви (`придатність.смуги_запису`; прогін
        пачки 06.12, ж8_зима: «пляжна спідниця» з сезоном «весна-осінь, літо» в руці 1 при −10). Вхід — сім справжніх
        записів; вихід — причини відсіву пулу в шести смугах дня. Межа — п.29 паспорта (рішення менеджера 06.12 (15)):
        річ під верхнім шаром на сусідній смузі лишається. ДО (точно): демісезонна сукня (ж-00004: cold–mild) не йшла
        в frost, вовняна зимова — у cool, тонка спідниця без тепла — у cool. ПІСЛЯ: усі три лишаються на сусідній
        смузі й не йдуть далі — сукня в deep_frost і hot, вовняна в mild. Спідницю з «весна-осінь, літо» в сезоні від
        холоду й морозу знімає її тонкість (thin) — окремого «літо в мороз» нема (власник 13.12: «це не моє рішення»). Сукня без сезону, що каже
        погоду (ж-00005), каже її теплом запису light (дошка 17694); всесезонна з теплом light–medium (ж-00030) — ні:
        medium сезону не читає."""
        from pathlib import Path

        from ядро import пул
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "погода_запису.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        каталог = [_запис(ід, вхід["речі"][ід]["місце"], тип=тип, фото=["https://example.org/a.jpg"],
                          мітки_речі=вхід["речі"][ід]) for ід, тип in вхід["типи"].items()]
        спідниця, сарафан, льон, вовна, демісезон = ("ж-06269@cultboutique.com.ua", "ж-00015@cooshwear.com",
                                                    "ж53-85fc5f4cb7430b15a2e8@maxa.ua",
                                                    "ж53-9f43fd83abf6a51686d6@natali-style.com.ua",
                                                    "ж-00004@vmma.com.ua")
        без_сезону = "ж-00005@alot.com.ua"
        поза, тепло, товщина = "season_off_temperature", "warmth_off_temperature", "thickness_off_temperature"
        # Сезон крамниці — лише свідчення там, де запис тепла не каже (власник 17.12: «сезон це поняття розтяжиме»;
        # паспорт, п.29): сарафан і вовняну знімає їхнє тепло, демісезонну сукню з теплом medium сезон не знімає ніде.
        # Сезон лишився лише в спідниці без тепла — і її знімає тонкість, а сезон «весна-осінь, літо» мороз не відкидає.
        del поза, демісезон
        очікуване = {
            "deep_frost": {спідниця: товщина, сарафан: тепло, льон: тепло, без_сезону: тепло},
            "frost": {спідниця: товщина, сарафан: тепло, льон: тепло, без_сезону: тепло},
            "cold": {спідниця: товщина, сарафан: тепло, льон: тепло, без_сезону: тепло},
            "cool": {},
            "mild": {вовна: тепло},
            "hot": {вовна: тепло},
        }
        for смуга, відкинуто in очікуване.items():
            with self.subTest(смуга=смуга):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", смуга)})
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто
                                  if р["межа"] == "K-WEA-04"}, відкинуто)

    def test_погоди_не_сказала_пору_року_дає_дата(self):
        """Погоди вона не назвала — пору року дає дата (`аудит/ПРОДУКТ.md`, р.27; дошка 17719: у грудні без її слів
        про погоду осі погоди мовчали, і стилістка діставала літнє — ж7_звичайний_день_кеди, ж1_блуза). Дата каже
        пору, а не градуси: день має одну смугу з норми місяця (`сценарій.СМУГА_МІСЯЦЯ`, #6433), і річ під день, коли
        тримає її (сезон крамниці читає `придатність.СМУГИ_СЕЗОНУ`). Вхід — сім справжніх записів `погода_запису.json`; вихід — причини
        відсіву пулу. Грудень (frost) і жовтень (cold) — те, що не тримає холоду: спідниця з «літом» у сезоні, сарафан, лляна
        річ і сукня з теплом light; вовняна зимова й демісезонна лишаються. Липень (mild) — лише вовняна зимова;
        квітень (cool) — нічого. Її слова про погоду старші за дату: «mild» у грудні судить mild. Суд
        речі судить тією самою смугою (`під_день.судити`): перше «не» погоди `знання.осі_дня` — та сама причина."""
        from pathlib import Path

        from ядро import знання, пул, ситуація
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "погода_запису.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        каталог = [_запис(ід, вхід["речі"][ід]["місце"], тип=тип, фото=["https://example.org/a.jpg"],
                          мітки_речі=вхід["речі"][ід]) for ід, тип in вхід["типи"].items()]
        спідниця, сарафан, льон, вовна = ("ж-06269@cultboutique.com.ua", "ж-00015@cooshwear.com",
                                          "ж53-85fc5f4cb7430b15a2e8@maxa.ua",
                                          "ж53-9f43fd83abf6a51686d6@natali-style.com.ua")
        без_сезону = "ж-00005@alot.com.ua"
        # сарафан і вовняну знімає їхнє тепло запису, а не сезон крамниці (власник 17.12; паспорт, п.29)
        тепло = "warmth_off_temperature"
        грудень = ситуація.порожня("2026-12-06")
        очікуване = {
            "грудень": (грудень, {спідниця: "thickness_off_temperature", сарафан: тепло, льон: тепло, без_сезону: тепло}),
            "липень": (ситуація.порожня("2026-07-06"), {вовна: тепло}),
            "квітень": (ситуація.порожня("2026-04-06"), {}),
            "жовтень": (ситуація.порожня("2026-10-06"), {спідниця: "thickness_off_temperature", сарафан: тепло,
                                                         льон: тепло, без_сезону: тепло}),
            "грудень, вона сказала mild": (ситуація.правка(грудень, "смуга_погоди", "mild", "2026-12-06"),
                                           {вовна: тепло}),
        }
        for назва, (день, відкинуто) in очікуване.items():
            with self.subTest(день=назва):
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто
                                  if р["межа"] == "K-WEA-04"}, відкинуто)
                суд = {}
                for ід, осі in знання.осі_дня(день, [пул.читати(з) for з in каталог]).items():
                    не = [осі[п][1] for п in ("K-WEA-04",) if п in осі and осі[п][0] == "не"]
                    if не:
                        суд[ід] = не[0]
                self.assertEqual(суд, відкинуто)

    def test_літньої_речі_руки_1_сцен_морозу_нема(self):
        """Річ тримає смугу погоди — одне визначення для всього одягу (`під_день`, `придатність.відстані_погоди`,
        дошка 17694).
        Вхід — записи всіх речей руки 1 двох сцен морозу прогону пачки 06.12 (ж8_зима, −10; ж7_мороз_без_відкритого,
        −15; обидві зі снігом, смуга прогону — frost, як записала розмова, за її градусами — deep_frost): літніх серед
        них три — спідниця, костюм у паєтки, сарафан. Вихід: в обох смугах усі три пул знімає, і так само їх не тримає
        визначення однієї речі (`під_день.межа` — його читають «Купити річ» і суд); спідницю з сезоном «весна-осінь,
        літо» знімає її тонкість (thin), а не окреме «літо в мороз» (власник 13.12: «це не моє рішення»). Пальта, чоботи, черевики й
        брошку погода запису не знімає."""
        from pathlib import Path

        from ядро import пул, під_день
        from ядро.поняття import Ситуація
        from ядро.річ import читати
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "погода_руки_1.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        літні = {"ж-06269@cultboutique.com.ua": "thickness_off_temperature",
                 "ж53-ca97c86a61df404a9161@theoriginals.com.ua": "warmth_off_temperature",
                 "ж-14416@wearme.ua": "warmth_off_temperature"}  # сарафан: тепло запису, не сезон (власник 17.12)
        for (сцена, ідс), смуга in ((с, м) for с in вхід["сцени"].items() for м in ("frost", "deep_frost")):
            with self.subTest(сцена=сцена, смуга=смуга):
                каталог = [_запис(ід, вхід["речі"][ід]["місце"], тип=вхід["типи"][ід],
                                  фото=["https://example.org/a.jpg"], мітки_речі=вхід["речі"][ід]) for ід in ідс]
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", "мінус"),
                                    "опади": Факт("snow", "її_слова", "сніг")})
                добір = пул.зібрати(день, 1, 17, каталог)
                очікуване = {ід: к for ід, к in літні.items() if ід in ідс}
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто
                                  if р["межа"] == "K-WEA-04"}, очікуване)
                суд = {р.ід: під_день.межа(р, день) for р in map(читати, каталог)}
                self.assertEqual({ід: к[1] for ід, к in суд.items() if к}, очікуване)

    def test_стилістка_бачить_градуси_смуги_дня(self):
        """Температуру дня стилістка бачить сама (рішення менеджера 10.12 в наряді області «каталог і добір»): у `day`
        запиту складання поруч зі смугою погоди — її межа в градусах за тим самим визначенням, за яким модель розмови
        кладе градуси її слів у смугу (`сценарій.МЕЖІ_СМУГ`). Смуги нема — нема й межі. ДО: лише слово смуги
        («cool», «cold»), а градуси — тільки ті, які жінка назвала словами (`her_day_in_words`)."""
        from ядро import пул
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        каталог = [_запис("сукня", "сукня", тип="сукня", фото=["https://example.org/dress.jpg"])]
        for смуга, межа in (("deep_frost", "below -8 C"), ("frost", "-8 to below 2 C"), ("cold", "2 to below 10 C"),
                            ("cool", "10 to below 18 C"), ("hot", "26 C and above"), (None, None)):
            with self.subTest(смуга=смуга):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", "погода")} if смуга else {})
                тіло = json.loads(запит.запит("складання", пул.зібрати(день, 1, 17, каталог), день, {})
                                  .модель["messages"][0]["content"])
                self.assertEqual(тіло["day"].get("weather_band_range"), межа)
                self.assertEqual(тіло["day"]["weather_band"] == "unknown", смуга is None)


class ЇЇРічЗакриваєМісця(unittest.TestCase):
    """Її закріплена річ з фото в пул не йде — закриває собою свої місця в усіх образах рук 1–2 (власник 03.12,
    `аудит/ПРОДУКТ.md`; наряд Добір-наново, «Будова», п.3; контракт складання, вада 12, #5476)."""

    def test_блуза_ж1_закриває_верх_сукню_й_комплект(self):
        """Вхід — записаний паспорт її блузи з ж1_робота_блуза_фото (`фікстури/її_блуза_ж1.json`, слот «верх»,
        «закріплена»). Вихід: її `Річ` — у `Пул.записи` під ід «її-ф1», ід — у `Пул.її_речі`, рядком вибору вона не є;
        рядки каталогу у верху, сукні й комплекті (`річ_з_фото.займає`) — відкинуто з причиною `her_item_in_slot`; верху
        й сукні в пулі нема — ні рядків, ні нестачі, а місце комплекту лишається: комплект без складу в записі її блуза
        знімає, а з жакетом і низом — ні (паспорт `Річ-запис-речі`, п.31; `тест_н2.ЇЇРічІКомплект`); низ і взуття — як
        були; місце комплекту без жодного комплекту — нестача з її річчю за причину. Без її речі верх, сукня й
        комплект — у пулі, `її_речі` порожній."""
        from pathlib import Path

        from ядро import пул, ситуація as ч1
        from ядро.поняття import Ситуація
        from ядро.тести.ситуації import ДАТА
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "її_блуза_ж1.json"
        блуза, = json.loads(шлях.read_text(encoding="utf-8"))["речі"]
        каталог = [_запис("top", "верх", тип="блуза"), _запис("dress", "сукня", тип="сукня"),
                   _запис("set", "комплект", тип="костюм"), _запис("skirt", "низ", тип="спідниця"),
                   _запис("pumps", "взуття", тип="туфлі")]
        закриті = {"top": "верх", "dress": "сукня", "set": "комплект"}
        без_неї = пул.зібрати(Ситуація(1, {}), 1, 3, каталог)
        self.assertEqual(без_неї.її_речі, ())
        self.assertEqual({р["ід"] for р in без_неї.речі}, {р["id"] for р in каталог})

        з_нею = пул.зібрати(ч1.речі_з_фото(Ситуація(1, {}), [блуза], ДАТА), 1, 3, каталог)
        self.assertEqual(з_нею.її_речі, ("її-ф1",))
        self.assertEqual((з_нею.записи["її-ф1"].слот, з_нею.записи["її-ф1"].назва),
                         ("верх", "сорочка"))
        self.assertEqual({р["ід"] for р in з_нею.речі}, {"skirt", "pumps"})
        self.assertEqual({р["ід"]: (р["межа"], р["причина"]) for р in з_нею.відкинуто},
                         {ід: ("її_річ", "her_item_in_slot") for ід in закриті})
        self.assertFalse({"верх", "сукня"} & set(з_нею.слоти))
        self.assertFalse({н["слот"] for н in з_нею.нестача} & {"верх", "сукня"})
        # Місце комплекту відкрите, але єдиний комплект каталогу без складу — нестача з її річчю за причину.
        self.assertEqual([(н["є"], н["причина"]) for н in з_нею.нестача if н["слот"] == "комплект"],
                         [(0, {"her_item_in_slot": 1})])
        self.assertEqual({слот: з_нею.слід[слот]["знято"] for слот in закриті.values()},
                         {слот: {"її_річ": 1} for слот in закриті.values()})

    def test_її_рукавички_йдуть_в_образ_своїм_місцем(self):
        """Її закріплені рукавички мають місце пулу «рукавички» (#6058), тож у `Пул.її_речі` йдуть поруч із блузою.
        Склад образу (`розбір._склад`) читає вид кожної її речі з `СЛОТИ` пулу. Коли рукавичок там не було, він падав
        `KeyError` (рецензія Codex #5464)."""
        from pathlib import Path

        from ядро import пул, розбір, ситуація as ч1
        from ядро.поняття import Ситуація
        from ядро.тести.ситуації import ДАТА
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "її_блуза_ж1.json"
        блуза, = json.loads(шлях.read_text(encoding="utf-8"))["речі"]
        рукавички = dict(блуза, фото="ф2", ід="ф2", слот="рукавички", вид="gloves", назва="Leather gloves")
        каталог = [_запис("skirt", "низ", тип="спідниця"), _запис("pumps", "взуття", тип="туфлі")]
        з_нею = пул.зібрати(ч1.речі_з_фото(Ситуація(1, {}), [блуза, рукавички], ДАТА), 1, 3, каталог)
        self.assertEqual(з_нею.її_речі, ("її-ф1", "її-ф2"))
        номери = {р["ід"]: р["н"] for р in з_нею.речі}
        склад = розбір._склад([номери["skirt"], номери["pumps"]], з_нею, "outfit", set(номери.values()))
        self.assertEqual([р["ід"] for р in склад], ["її-ф1", "її-ф2", "skirt", "pumps"])


class ТканинаНеМаєСезону(unittest.TestCase):
    def test_тканина_сама_дня_не_судить_її_тепло_судить_в_обидва_боки(self):
        """Слово власника 17.12: «сезон це поняття розтяжиме. Навіщо взагалі обмежувати сезон, якщо ми вже обмежуємо по
        теплоті, водовідштовхуванню, кольорам і тд?»; «Тепло може працювати в обидва боки, його може бути недостатньо
        або забагато» (паспорт Річ-запис-речі, п.29). ДО: тип тканини чи основне волокно разом з товщиною давали вісь
        K-MAT-03 (`fabric_off_temperature`): важкий твід знімали в спеку, тонкий льон — у холод. ПІСЛЯ: осі K-MAT-03
        нема ні в кого; тканина без тепла й товщини дню нічого не каже (K-WEA-04 мовчить `weather_unknown`); день судить
        тепло запису, а без нього — товщина, тією самою межею п.29 (під верхнім шаром знімає лише смуга, дальша за
        сусідню) і в обидва боки: тепле льняне плаття (warmth warm) знімає спека, а не слово «льон»."""
        from ядро import під_день

        def сукня(**код):
            return річ.читати({"id": "ж-тест-тк", "слот": "сукня", "тип": "сукня", "назва": "Сукня", "ціна": 2000,
                               "фото": ["t.jpg"], "мітки_речі": {"місце": "сукня", "код": {"kind": "dress", **код}}})

        def погода(р, смуга):
            вирок = під_день.судити(р, під_день.День(погода=смуга))
            self.assertNotIn("K-MAT-03", {вісь for вісь, _, _ in вирок.осі})
            return next(((в, причина) for вісь, в, причина in вирок.осі if вісь == "K-WEA-04"), None)

        лляне = [{"part": "shell", "fiber": "linen", "share": 100}]
        # тканина без тепла й товщини — дню нічого не каже
        for без_тепла in (сукня(fabric_type="tweed"), сукня(fiber=лляне)):
            for смуга in ("hot", "cool", "frost"):
                self.assertEqual(погода(без_тепла, смуга), ("мовчить", "weather_unknown"))
        # твід середньої товщини — товщина medium читає всі смуги
        self.assertEqual({погода(сукня(fabric_type="tweed", thickness="medium"), с) for с in ("hot", "cool", "frost")},
                         {("так", None)})
        # без тепла каже товщина: важке лишається на сусідній смузі й не йде далі; тонке — так само
        важкий = сукня(fabric_type="tweed", thickness="thick")
        self.assertEqual(погода(важкий, "cool"), ("так", None))
        self.assertEqual(погода(важкий, "mild"), ("не", "thickness_off_temperature"))
        self.assertEqual(погода(важкий, "hot"), ("не", "thickness_off_temperature"))
        тонкий = сукня(fiber=лляне, thickness="thin")
        self.assertEqual(погода(тонкий, "cool"), ("так", None))
        self.assertEqual(погода(тонкий, "frost"), ("не", "thickness_off_temperature"))
        # тепло запису — в обидва боки, а тканина (льон) його не перекриває
        тепле_льняне = сукня(fiber=лляне, thickness="thin", warmth="warm")
        self.assertEqual(погода(тепле_льняне, "frost"), ("так", None))
        self.assertEqual(погода(тепле_льняне, "hot"), ("не", "warmth_off_temperature"))


class ВидЗаписуВОписі(unittest.TestCase):
    def test_тип_речі_в_описі_з_того_ж_запису_що_й_назва(self):
        """Ж-04508. Стара колонка крамниці не може підтвердити жоден з непевних видів."""
        for код, вид in (({"kind": "dress"}, "dress"), ({"kind": {"uncertain": ["dress", "set"]}}, "unknown"),
                         ({"lining": "none"}, "unknown")):
            for слово in ("костюм", "сукня"):
                with self.subTest(код=код, слово=слово):
                    запис = річ.читати({"id": "ж-тест-4", "слот": "сукня", "тип": слово, "назва": "Костюм",
                                        "ціна": 2000, "фото": ["c.jpg"],
                                        "мітки_речі": {"місце": "сукня", "код": код}})
                    self.assertEqual(запит._річ_для_опису(запис)["type"], вид)


class ЧитанняПолівОкремо(unittest.TestCase):
    """Перечитання виду речі каталогу (наряд #5787): відповідь — лише названі поля, означення — те саме, що в записі."""

    def test_підказка_називає_лише_запрошені_поля_і_їхні_картки(self):
        т = запис.підказка_полів(("kind",))
        self.assertIn('{"code": {"kind": <value>}}', т)
        self.assertIn("### kind", т)
        self.assertNotIn("### dressiness", т)
        self.assertNotIn("### heel_cm", т)
        self.assertNotIn("Use the listed steps", т)

    def test_означення_виду_каже_що_вид_це_товар_а_не_те_на_чому_він_на_фото(self):
        о = запис.ВИЗНАЧЕННЯ["поля"]["kind"]["означення"]
        self.assertIn("what the listing sells", о)
        self.assertIn("is still that accessory", о)

    def test_картки_брошки_і_заколки_для_волосся_знають_бант_на_шпильці_й_затиску(self):
        межі = запис.ВИЗНАЧЕННЯ["поля"]["kind"]["значення"]["за_місцем"]
        self.assertIn("bow on a pin is a brooch", межі["брошка"]["межі"]["brooch"])
        self.assertIn("a hair bow on a barrette or clip is a hair_clip", межі["волосся"]["межі"]["hair_clip"])
        self.assertIn("is not a headband", межі["головний_убір"]["межі"]["headband"])

    def test_прочитати_поля_дає_лише_названі_поля(self):
        бачили = {}

        def модель(система, повідомлення, фото):
            бачили["повідомлення"] = повідомлення
            return json.dumps({"code": {"kind": "hair_clip", "colour": "unknown"}}, ensure_ascii=False)

        знач, _ = запис.прочитати_поля(("kind",), "Бант на заколці", [b"x", b"y"], модель)
        self.assertEqual(знач, {"kind": "hair_clip"})
        self.assertIn("2 photo(s)", бачили["повідомлення"])

    def test_частина_комплекту_читається_як_звичайна_річ(self):
        п = запис.повідомлення_полів(("kind",), "Костюм", 3, None, ("jacket", 1, 2))
        self.assertIn('Read only part 1 of 2, a "jacket"', п)


class ВимірФотоПротиЗапису(unittest.TestCase):
    """Рамка на сусідній речі чи тлі дає вимір чужої сім'ї тону: колір лишається записом з опису (#6035, тред Codex)."""

    def test_вимір_чужої_сімʼї_не_підміняє_відтінку_запису(self):
        from ядро.річ import з_фото

        синя = {"slot": "top", "code": {"kind": "shirt", "colour": [{"shade": "moderate_blue"}], "print": "none"},
                "description": "blue shirt"}

        def колір(lab, hx):
            р = {"ід": "ф1", "фото": "ф1", "слот": "верх", "назва": "shirt", "мітки_речі": синя,
                 "вимір": {"lab": list(lab), "hex": hx, "у_вікні": True, "частка": 0.9}}
            return з_фото(р).поля["колір"].значення

        self.assertEqual(колір((45, 60, 40), "#c0392b")["color"], "moderate_blue")
        self.assertEqual(колір((40, 5, -40), "#2c5aa0")["lab"], (40.0, 5.0, -40.0))


class СкладЗВолокномПозаСловником(unittest.TestCase):
    """Пункт складу чи принта, чию головну частину модель назвала словом поза словником, лишається з цим словом: воно
    відоме, модель його записала (власник 12.12). ДО #6065: читач викидав пункт цілим, і частки решти брехали — штани з
    ягнячої шкіри 97 % мали основним волокном бавовну 2 %, черевики з замші 50 % і вовни 40 % — вовну; після #6065
    основне було «невідомо», хоч модель його назвала. Вхід — записи каталогу цілком."""

    def test_основне_волокно_словом_моделі(self):
        from ядро import придатність
        from ядро.записи_речей import записи

        з = записи()
        for ід, волокно, частка in (("ж-11151@theoriginals.com.ua", "lamb_leather", 97),
                                    ("ж-08712@cultboutique.com.ua", "suede", 50)):
            with self.subTest(ід):
                р = річ.читати({"id": ід, "слот": з[ід]["місце"], "назва": ід, "ціна": 1000,
                                "фото": ["https://example.org/x.jpg"], "мітки_речі": з[ід]})
                self.assertEqual(придатність.основне_волокно(р), волокно)
                self.assertIn({"fiber": волокно, "share": частка, "part": "shell"}, list(р.код["fiber"].значення))

    def test_мала_складова_словом_не_гасить_основного(self):
        """Умова #5652: мала складова поза словником не міняє основного волокна."""
        from ядро import придатність
        from ядро.записи_речей import вкласти

        for склад, основне in (([("lamb_leather", 97), ("cotton", 2), ("elastane", 1)], "lamb_leather"),
                               ([("cotton", 95), ("merino_wool", 5)], "cotton")):
            with self.subTest(склад):
                код = {"kind": "trousers", "fiber": [{"fiber": в, "share": ч, "part": "shell"} for в, ч in склад]}
                рядок, = вкласти([{"id": "1", "слот": "низ", "фото": ["x.jpg"]}],
                                 {"1": {"місце": "низ", "код": код, "повний_запис": True}})
                self.assertEqual(придатність.основне_волокно(річ.читати(рядок)), основне)

    def test_великий_принт_зі_словом_моделі_знімає_відмова(self):
        """Принт з мотивом поза словником (`paisley`) лишається принтом зі словом моделі й своїм масштабом. ДО: пункт
        випадав цілим, і сукня з великим принтом проходила повз її «без великого принта» (6 речей каталогу)."""
        from ядро import під_день
        from ядро.записи_речей import вкласти

        код = {"kind": "dress", "print": [{"motif": "paisley", "scale": "large", "placement": "all_over"}]}
        рядок, = вкласти([{"id": "1", "слот": "сукня", "фото": ["x.jpg"]}],
                         {"1": {"місце": "сукня", "код": код, "повний_запис": True}})
        р = річ.читати(рядок)
        self.assertEqual(list(р.код["print"].значення), [{"motif": "paisley", "scale": "large", "placement": "all_over"}])
        self.assertEqual(під_день.відмова(р, {"ознака": ["large_print"]}), "принт")

class ЇїКостюмЗФото(unittest.TestCase):
    """Її костюм із фото — речі її гардероба кожна: жакет, жилет і штани. Вхід — справжня відповідь малої моделі із зором
    (Haiku за підпискою) на кадр ж-07047 зі словами «мій костюм» (проба «гардероб-фото» напряму #6058). ДО:
    «mine» тримався лише на верху й низу, жакет ставав «невідомо чиїм», і в образ ішли жилет без рукавів і штани."""

    def test_кожна_частина_її_костюма_її(self):
        from pathlib import Path

        import річ_з_фото

        відповідь = (Path(__file__).with_name("фікстури") / "її_костюм_з_фото.json").read_text(encoding="utf-8")
        речі = річ_з_фото.речі_з_відповіді_фото(відповідь, [{"ід": "ф1", "ширина": 346, "висота": 480}], None,
                                               [{"quote": "мій костюм", "slot": "set", "status": "has"}])["речі_з_фото"]
        self.assertEqual({(р["слот"], р["чия"], р["закріплена"]) for р in речі},
                         {("верхній_шар", "моя", True), ("верх", "моя", True), ("низ", "моя", True),
                          ("взуття", "невідомо", False), ("сережки", "невідомо", False)})


class ГлибинаСпини(unittest.TestCase):
    """Відкриту спину запис казав лише текстом (`exposure.open_back`), і її «не відкривати спину» код виконати не міг.
    Тепер запис має шкалу `exposure.back_depth` (шкала «тіло»): до якої висоти тулуба сягає відкрита спина. У 555
    записах каталогу її вклала мала модель із тексту `open_back` (проба «спина» напряму #6058). Вхід —
    записи каталогу цілком."""

    def test_глибина_спини_доходить_до_речі(self):
        from ядро.записи_речей import записи

        з = записи()
        for ід, глибина in (("ж-01565@brenda.ua", {НЕ_ПЕВНИЙ: ["underbust", "waist"]}),
                            ("ж-01199@stolyarchuk.com.ua", {НЕ_ПЕВНИЙ: ["neck", "collarbone"]})):
            with self.subTest(ід):
                р = річ.читати({"id": ід, "слот": з[ід]["місце"], "назва": ід, "ціна": 1000,
                                "фото": ["https://example.org/x.jpg"], "мітки_речі": з[ід]})
                self.assertEqual(р.код["exposure"].значення["back_depth"], глибина)
                self.assertIsInstance(р.код["exposure"].значення["open_back"], str)

    def test_запит_фактів_просить_глибину_спини(self):
        self.assertIn('"back_depth":"neck|collarbone|bust|underbust|waist|high_hip"',
                      запис.підказка_фактів("A dress.", "сукня"))


class КодЗУточненням(unittest.TestCase):
    """Значення — код словника й точніше слово моделі поруч, `{"value": код, "exact": слово}` (власник 13.12: «Можна
    писати загальний матеріал а в скобках уточнення, якщо відомо. Там можна робити з усіма параметрами»): добір і суд
    читають код, запис зберігає обидва. ДО: точне слово моделі було словом поза словником, і «без вовни» мериносовий
    светр пропускало."""

    def test_код_для_добору_уточнення_в_записі(self):
        from ядро import під_день, придатність
        from ядро.item_record import decode, encode
        from ядро.записи_речей import вкласти

        принт = {"value": "floral", "exact": "paisley"}
        відповідь = json.dumps({"code": {"kind": {"value": "pullover", "exact": "polo jumper"},
                                         "print": [{"motif": принт, "scale": "large"}],
                                         "fabric_type": {"value": "plain", "exact": "gabardine"}}, "estimates": {}})
        мітки = encode(запис.з_опису("A pullover with a large paisley print.", відповідь, "верх"))
        self.assertEqual(decode(мітки)["код"]["print"][0]["motif"], принт)
        р = річ.читати({"id": "1", "слот": "верх", "фото": ["x.jpg"], "мітки_речі": мітки})
        self.assertEqual((р.код["kind"].значення, р.код["fabric_type"].значення), ("pullover", "plain"))
        self.assertEqual(під_день.відмова(р, {"ознака": ["large_print"]}), "принт")
        код = {"kind": "pullover", "fiber": [{"fiber": {"value": "wool", "exact": "merino"}, "share": 80, "part": "shell"},
                                             {"fiber": "polyamide", "share": 20, "part": "shell"}]}
        рядок, = вкласти([{"id": "2", "слот": "верх", "фото": ["x.jpg"]}],
                         {"2": {"місце": "верх", "код": код, "повний_запис": True}})
        р = річ.читати(рядок)
        self.assertEqual(придатність.основне_волокно(р), "wool")
        self.assertEqual(під_день.відмова(р, {"речі": ({"fiber": ("wool",)},)}), "запис")

    def test_уточнення_без_коду_не_код(self):
        значення, _ = запис.поле_факту("fabric_type", {"value": "gabardin", "exact": "x"}, "низ")
        self.assertIsNone(значення)

    def test_запити_просять_код_з_уточненням(self):
        self.assertIn('{"value": <value>, "exact": <the exact word>}', запис.підказка_фактів("A dress.", "сукня"))
        self.assertIn('{"value": <code>, "exact": <your word>}', запис.підказка(True))


class ТипСумки(unittest.TestCase):
    """Тип сумки — окреме поле запису `bag_type` (власник 13.12: форми сумок «важлива властивість сумок»). ДО: вид
    сумки в 1 450 записах був просто `bag`, а `bag_shape` каже лише обрис. Вхід — записи каталогу цілком."""

    def test_тип_сумки_доходить_до_речі(self):
        from ядро.записи_речей import записи

        з = записи()
        for ід, тип in (("ж53-8e1a8edeb56c68e4bf27@cultboutique.com.ua", "hobo"),
                        ("ж53-13239b9384cd95439c35@favoriteshoes.com.ua", "baguette")):
            with self.subTest(ід):
                р = річ.читати({"id": ід, "слот": "сумка", "назва": ід, "ціна": 1000,
                                "фото": ["https://example.org/x.jpg"], "мітки_речі": з[ід]})
                self.assertEqual(р.код["bag_type"].значення, тип)

    def test_запит_фактів_сумки_просить_тип(self):
        self.assertIn('"bag_type":', запис.підказка_фактів("A bag.", "сумка"))
        self.assertNotIn('"bag_type":', запис.підказка_фактів("A dress.", "сукня"))


class ВзуттяДочитанеЗОпису(unittest.TestCase):
    """Протектор і утеплення взуття, яких запис не мав, мала модель дочитала з готового опису запису (два згодні
    читання, проба «взуття-дочитано» напряму #6058). ДО: поля не було, і правила морозу й ожеледиці про цю пару мовчали.
    Вхід — записи каталогу цілком."""

    def test_дочитані_поля_доходять_до_речі(self):
        from ядро import придатність
        from ядро.записи_речей import записи

        з = записи()

        def пара(ід):
            return річ.читати({"id": ід, "слот": "взуття", "назва": ід, "ціна": 1000,
                               "фото": ["https://example.org/x.jpg"], "мітки_речі": з[ід]})

        self.assertEqual(придатність.ступені_утеплення(пара("ж-09208@favoriteshoes.com.ua")), ("warm",))
        self.assertIn("tread", пара("ж-10097@favoriteshoes.com.ua").код)


class ПоляДочитаніДляПравил(unittest.TestCase):
    """Поля, без яких правила корпусу мовчали («немає_входу»), мала модель дочитала з повного опису запису: візерунок
    («нема» в однотонної речі), довжина одягу, висота підбора, блиск. Карта правил без входу — проба
    «правила-без-входу» напряму #6058. ДО: однотонна сукня мала візерунок «невідомо», і K-PAL-10 мовчав за полем
    «візерунок»; джинси не мали довжини. Вхід — записи каталогу цілком."""

    def test_однотонна_річ_і_довжина_доходять_до_правил(self):
        from ядро import суд, знання
        from ядро.записи_речей import записи
        from ядро.тести import ситуації

        з = записи()

        def річ_(ід, слот):
            return річ.читати({"id": ід, "слот": слот, "назва": ід, "ціна": 1000,
                               "фото": ["https://example.org/x.jpg"], "мітки_речі": з[ід]})

        сукня = річ_("ж-00003@wearme.ua", "сукня")
        self.assertEqual(з["ж-00003@wearme.ua"]["код"]["print"], "none")
        тіло = {"мірки": {"зріст": 158, "обхвати": {"плечі": 95, "груди": 96, "талія": 80, "стегна": 104}}}
        вирок = суд.судити_річ(сукня, ситуації.ситуація("с5"), знання.профіль_суду(тіло))
        self.assertNotIn("візерунок", str(вирок.чекліст["K-PAL-10"].get("поле", "")))
        # довжина джинсів доходить до правил: щабель шкали, яким би його не прочитали (з опису — «low_calf–ankle»,
        # з фото — «ankle»)
        self.assertIsNotNone(запис.межі_шкали("тіло", з["ж-12319@musthave.ua"]["код"]["length"]))


class ДочитуванняПолівПравил(unittest.TestCase):
    """Запис за описом: поля, які читають правила корпусу про річ цього місця (`запис.поля_правил`), а перша відповідь
    фактів їх не дала, модель дочитує з того самого опису одним викликом (`дочитати` моста). Дочитане ставиться лише там,
    де запису бракувало поля. ДО: таке поле лишалось порожнім, і правило на ній мовчало («немає_входу»)."""

    def test_міст_просить_і_дописує_лише_поля_без_входу(self):
        import json
        import міст_річ
        from ядро import запис

        self.assertIn("print", запис.поля_правил("верх"))
        self.assertIn("tread", запис.поля_правил("взуття"))
        self.assertNotIn("tread", запис.поля_правил("верх"))
        # поля, які читають осі `правила_речі` й величини без рядка в `правила.json` (ведуча каталогу, #6058): довжина
        # верхнього шару (K-OUT-02, тепло), висота взуття (K-SHO-05, ноги), будова п'яти (K-WEA-04)
        self.assertIn("length", запис.поля_правил("верхній_шар"))
        self.assertIn("shoe_height", запис.поля_правил("взуття"))
        self.assertIn("heel_opening", запис.поля_правил("взуття"))
        опис = "A plain black cotton shirt with long sleeves and a buttoned front."
        вхід = {"опис_фото": "факти", "опис_речі": опис, "місце_речі": "top"}
        перша = json.dumps({"code": {"kind": "shirt", "sleeve_length": "wrist", "colour": [{"shade": "black"}]}})
        р = json.loads(міст_річ.річ_з_фото(dict(вхід, відповідь_моделі=перша)))
        поля = р["дочитати"]["поля"]
        self.assertIn("print", поля)
        self.assertNotIn("colour", поля)
        self.assertIn("Answer only these fields", р["дочитати"]["промпт"])
        self.assertIn(опис, р["дочитати"]["промпт"])
        словник = json.loads(р["дочитати"]["промпт"].split("Vocabulary: ")[1].splitlines()[0])
        self.assertLessEqual(set(словник["code"]) | set(словник["estimates"]), set(поля))
        друга = json.dumps({"code": {"print": "none", "colour": [{"shade": "white"}], "shine": "unknown"}})
        р2 = json.loads(міст_річ.річ_з_фото(dict(вхід, відповідь_моделі=перша, відповідь_дочитування=друга)))
        self.assertNotIn("дочитати", р2)
        код = р2["мітки_речі"]["code"]
        self.assertEqual(код["print"], "none")
        self.assertEqual(код["colour"], [{"shade": "black"}])
        self.assertNotIn("shine", {к for к, в in код.items() if в != "unknown"})


class МіркиЗТекстуКартки(unittest.TestCase):
    """Мірку, яку крамниця дала лише текстом картки («Довжина: 120 см»), а не параметром фіду, запис тепер має, і
    стилістка бачить її (`described`). ДО: прохід каталогу брав мірки лише з параметрів, і в записі стояло «невідомо».
    Вхід — записи каталогу цілком."""

    def test_довжина_з_тексту_доходить_до_стилістки(self):
        from ядро import запит
        from ядро.записи_речей import записи

        ід = "ж-00065@likeangel.com.ua"
        з = записи()[ід]
        р = річ.читати({"id": ід, "слот": з["місце"], "назва": ід, "ціна": 1000,
                        "фото": ["https://example.org/x.jpg"], "мітки_речі": з})
        self.assertIn(["garment_length", 120], запит._компактні_мірки(р)["described"])


class ЗаклепкиНеПринт(unittest.TestCase):
    """Заклепки, стрази, паєтки й стьобання — деталі, а не принт. ДО: давній прохід каталогу записав сірим стьобаним
    черевикам із заклепками принт «polka_dot», і картка назвала їх «у горох» (прогін 14.12-1, #6058). Вхід — записи
    каталогу цілком."""

    def test_черевики_з_заклепками_без_принту(self):
        from ядро import назва_з_запису
        from ядро.записи_речей import записи

        ід = "ж53-26c2e122b05485c3b197@cultboutique.com.ua"
        з = записи()[ід]
        self.assertEqual(з["код"]["print"], "none")
        р = річ.читати({"id": ід, "слот": з["місце"], "назва": ід, "ціна": 1000,
                        "фото": ["https://example.org/x.jpg"], "мітки_речі": з})
        self.assertNotEqual(назва_з_запису.слово_ознаки("візерунок", р.поля["візерунок"].значення), "у горох")


class КонтрастПринтуДляПравил(unittest.TestCase):
    """Контраст мотиву принту з тлом дочитано з опису запису (два згодні читання). ДО: у записі принту контрасту не
    було, і K-PAL-10 мовчав за «внутрішнім контрастом принту» навіть з її профілем. Вхід — записи каталогу цілком."""

    def test_k_pal_10_не_просить_контрасту_принту(self):
        from ядро import суд, знання
        from ядро.записи_речей import записи
        from ядро.тести import ситуації

        ід = "ж-12364@musthave.ua"
        з = записи()[ід]
        self.assertEqual(з["код"]["print"][0]["contrast"], "high")
        р = річ.читати({"id": ід, "слот": "сукня", "назва": ід, "ціна": 1000,
                        "фото": ["https://example.org/x.jpg"], "мітки_речі": з})
        тіло = {"мірки": {"зріст": 158, "обхвати": {"плечі": 95, "груди": 96, "талія": 80, "стегна": 104}}}
        вирок = суд.судити_річ(р, ситуації.ситуація("с5"), знання.профіль_суду(тіло))
        self.assertNotIn("контраст принту", str(вирок.чекліст["K-PAL-10"].get("поле", "")))


class КолірДавньогоПроходу(unittest.TestCase):
    """Головний відтінок запису — той колір, який каже його опис (два згодні читання). ДО: давній прохід каталогу
    записав сірому шарфу й сірому пуловеру коричневі відтінки, і картка назвала шарф «коричневим» (прогін 14.12-1,
    #6058). Вхід — записи каталогу цілком."""

    def test_сірі_речі_з_сірим_відтінком(self):
        from ядро import назва_з_запису as Н
        from ядро.записи_речей import записи
        from ядро.поняття import Факт

        for ід, вид, слово in (("ж-12393@musthave.ua", "scarf", "шарф"), ("ж-12277@musthave.ua", "pullover", "пуловер")):
            головний = max(записи()[ід]["код"]["colour"], key=lambda ч: ч["share"])["shade"]
            self.assertEqual(головний, "light_gray", ід)
            self.assertEqual(Н.назва_речі({"kind": Факт(вид, "фото")}, слово, головний)["н"], f"сірий {слово}")


class МісцеРукавичок(unittest.TestCase):
    """Рукавички мають своє місце запису «рукавички». ДО: давній прохід записав їм місце «інше», якого нема серед місць
    пулу. Тому пул морозного дня рукавичок не давав, і 120 образів повторного складання їх не мали (#5652, прогін
    14.12-1). Вхід — записи каталогу цілком."""

    def test_пул_морозного_дня_бере_рукавички(self):
        from ядро import пул
        from ядро.записи_речей import записи
        from ядро.тести import ситуації
        from ядро.тести.тест_н2 import _запис

        рукавички = {ід: з for ід, з in записи().items() if (з.get("код") or {}).get("kind") == "gloves"}
        self.assertTrue(рукавички)
        self.assertEqual({з["місце"] for з in рукавички.values()}, {"рукавички"})
        ід = "ж53-5b829aca362b2e36b484@nyni.shop"
        каталог = [_запис("сукня", "сукня", мітки_речі={"місце": "сукня", "код": {"kind": "dress", "warmth": "warm"}}),
                   _запис(ід, "рукавички", мітки_речі=рукавички[ід])]
        добір = пул.зібрати(ситуації.ситуація("с8"), 1, 37, каталог)
        self.assertIn(ід, {р["ід"] for р in добір.речі})
        self.assertIn("рукавички", добір.слоти)


class ОписЛишеПроРіч(unittest.TestCase):
    """Опис речі каталогу каже лише про річ. ДО: ~7 % тексту описів були речення про зйомку й чужі речі на кадрі
    («the dress is shown with black mary-jane style shoes …, but these are not part of the dress itself»). Вони
    займали місце запиту складання, і новому виду (рукавичкам) не вистачало підлоги 20 (#6195). Сказане про річ
    лишилося слово в слово. Вхід — записи каталогу цілком."""

    def test_сукня_в_горох_без_чужого_взуття(self):
        from ядро.записи_речей import записи

        опис = записи()["ж-00112@vmma.com.ua"]["опис"]
        self.assertNotIn("mary-jane", опис)
        self.assertIn("The dress is a mini length, ending well above the knee.", опис)
        self.assertIn("oversized white collar", опис)


class ЗвіркаКольоруЗіСловом(unittest.TestCase):
    """Крок запису звіряє головний відтінок зі словом кольору опису (`colour_name`). ДО: давній прохід каталогу дав 438
    записам код іншого кольору, ніж каже опис, — серед них опис «light grey», код сірувато-коричневий (#6058), — і ніщо
    цього не ловило. Тепер такий колір невідомий, і дочитування читає його ще раз."""

    def _запис(self, відтінок):
        return запис.з_опису("A pullover in a soft heathered light grey.", json.dumps(
            {"code": {"kind": "pullover", "colour": [{"shade": відтінок, "share": 1}], "colour_name": "grey"}}), "верх")

    def test_сірий_опис_коричневий_код_дочитується(self):
        р = self._запис("light_grayish_yellowish_brown")
        self.assertEqual(р["код"]["colour"], "невідомо")
        self.assertIn("colour", запис.поля_без_входу(р, "верх"))
        друга = json.dumps({"code": {"colour": [{"shade": "light_gray", "share": 1}]}})
        р = запис.дописати(р, запис.з_опису("A pullover in a soft heathered light grey.", друга, "верх"), ("colour",))
        self.assertEqual(р["код"]["colour"], [{"shade": "light_gray", "share": 1}])

    def test_сірий_опис_сірий_код_лишається(self):
        self.assertEqual(self._запис("light_gray")["код"]["colour"], [{"shade": "light_gray", "share": 1}])

    def test_слова_таблиці_й_словника_одні(self):
        import словник_кольору
        from ядро import відтінки

        сім_ї = json.loads((Path(запис.__file__).with_name("дані") / "слова_кольору.json").read_text(encoding="utf-8"))
        self.assertEqual(tuple(сім_ї["сім_ї"]), словник_кольору.КОДИ)
        self.assertEqual(tuple(запис.ПОЛЯ["colour_name"]["значення"]["коди"]), словник_кольору.КОДИ)
        self.assertLessEqual({р for с in сім_ї["сім_ї"].values() for р in с}, set(відтінки.групи()))

    def test_wardrobe_rechecks_repeated_shade_against_original_name(self):
        import міст_річ as bridge

        initial = [{"shade": "light_grayish_yellowish_brown", "share": 0.8}, {"shade": "black", "share": 0.2}]
        request = {"опис_фото": "факти", "місце_речі": "top",
                   "опис_речі": "A light grey pullover with black stripes.",
                   "відповідь_моделі": json.dumps({"code": {"kind": "pullover", "colour_name": "grey",
                                                           "colour": initial}})}
        pending = json.loads(bridge.річ_з_фото(request))
        self.assertIn("colour", pending["дочитати"]["поля"])
        for retry_name in ({}, {"colour_name": "brown"}):
            with self.subTest(retry_name=retry_name):
                retry = json.dumps({"code": {"colour": initial, **retry_name}})
                result = json.loads(bridge.річ_з_фото(dict(request, відповідь_дочитування=retry)))
                self.assertNotIn("дочитати", result)
                record = result["мітки_речі"]
                self.assertEqual(record["code"]["colour"], "unknown")
                self.assertEqual(record["code"]["colour_name"], "grey")
                self.assertEqual(record["raw"]["code"]["colour"], initial)
        corrected = [{"shade": "light_gray", "share": 0.8}, {"shade": "black", "share": 0.2}]
        retry = json.dumps({"code": {"colour": corrected}})
        result = json.loads(bridge.річ_з_фото(dict(request, відповідь_дочитування=retry)))
        self.assertEqual(result["мітки_речі"]["code"]["colour"], corrected)

    def test_retry_only_replaces_the_disputed_shade(self):
        initial = [{"shade": "light_grayish_yellowish_brown", "share": 0.8}, {"shade": "white", "share": 0.2}]
        description = "A light grey pullover with a white edge."
        first = запис.з_опису(description, json.dumps({"code": {"colour_name": "grey", "colour": initial}}), "верх")
        second = запис.з_опису(description, '{"code":{"colour":[{"shade":"light_gray"}]}}', "верх")
        combined = запис.дописати(first, second, ("colour",))
        self.assertEqual(combined["код"]["colour"], [{"shade": "light_gray", "share": 0.8}, initial[1]])
        self.assertEqual(combined["слова"]["code"]["colour"], initial)

    def test_missing_colour_requests_its_name_in_the_same_retry(self):
        missing = запис.поля_без_входу({"код": {"kind": "pullover"}}, "верх")
        self.assertIn("colour", missing)
        self.assertIn("colour_name", missing)

    def test_body_colour_is_independent_of_motif_area(self):
        for body in ({"shade": "light_gray"}, {"shade": "light_gray", "share": 0.4}):
            palette = [body, {"shade": "black", "share": 0.6}]
            record = запис.з_опису("A light grey pullover covered with large black flowers.",
                                   json.dumps({"code": {"colour_name": "grey", "colour": palette}}), "верх")
            self.assertEqual(record["код"]["colour"], palette)

    def test_single_retry_must_not_erase_a_different_region(self):
        palette = [{"shade": "dark_brown", "share": 0.6}, {"shade": "light_gray", "share": 0.4}]
        first = запис.з_опису("Grey ground, brown stripes.",
                              json.dumps({"code": {"colour_name": "grey", "colour": palette}}), "верх")
        retry = запис.з_опису("Grey ground, brown stripes.", '{"code":{"colour":[{"shade":"light_gray"}]}}', "верх")
        record = запис.дописати(first, retry, ("colour",))
        self.assertEqual(record["код"]["colour"], "невідомо")
        self.assertEqual(record["слова"]["code"]["colour"], palette)
