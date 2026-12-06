"""Запис речі кодом (корінь `Річ-запис-речі`, наряд `Запис-речі-код-виконання`): модуль `ядро/запис.py`.

Моделей тест не кличе: відповідь моделі — записаний текст. Перевіряє визначення (`дані/мітки_речі.json`), спільний
запит з усіма полями, розбір відповіді, виведені поля, рядок кандидата стилістці й читання запису в Річ.
"""
import json
import unittest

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
        self.assertIn("Use a listed code when it fits. If no code fits, use your own words", текст)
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
        self.assertEqual(виклики[0], запис.підказка())
        self.assertEqual((р["місце"], р["джерело_місця"]), ("взуття", "код"))
        за_місцем = запис.записати("взуття", "Черевики челсі", ("a.jpg",), lambda с, к, ф: ВІДПОВІДЬ_ЧЕРЕВИКИ)
        self.assertEqual(р["код"], за_місцем["код"])
        self.assertNotIn("sleeve_length", р["код"])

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
        """Рецензія Codex #5416: виду в відповіді нема — місце «невідомо», але матеріал і колір від виду не залежать:
        запис їх не губить, а поле одного місця (форма каблука) відкидає зі збоєм."""
        код = {"kind": "unknown", "material": "leather", "colour": {"shade": "black"}, "heel_shape": "stiletto"}
        р = запис.записати(None, "Річ", ("a.jpg",), lambda с, к, ф: json.dumps({"code": код}))
        self.assertEqual(р["місце"], НЕВІДОМО)
        self.assertEqual(р["код"]["material"], "leather")
        self.assertIn("colour", р["код"])
        self.assertNotIn("heel_shape", р["код"])
        self.assertIn(f"heel_shape: поле не для місця {НЕВІДОМО}", р["збої"])


class Розбір(unittest.TestCase):
    def test_записана_відповідь_в_огорожі(self):
        текст = ВІДПОВІДЬ_ЧЕРЕВИКИ
        self.assertEqual(запис.розібрати(f"```json\n{текст}\n```", "взуття"), запис.розібрати(текст, "взуття"))

    def test_значення_поза_переліком_у_запис_не_входить(self):
        р = запис.розібрати(ВІДПОВІДЬ_БИТА, "взуття")
        self.assertEqual(р["код"], {"kind": НЕВІДОМО, "tread": НЕВІДОМО, "dressiness": НЕВІДОМО, "heel_cm": НЕВІДОМО})
        self.assertEqual(sorted(з.split(":")[0] for з in р["збої"]), ["dressiness", "heel_cm", "kind", "tread"])

    def test_поле_не_для_місця_й_виведене_відкинуто_зі_збоєм(self):
        р = запис.розібрати(ВІДПОВІДЬ_ЧЕРЕВИКИ, "взуття")
        self.assertNotIn("sleeve_length", р["код"])
        self.assertNotIn("nickname", р["код"])
        self.assertEqual(sorted(з.split(":")[0] for з in р["збої"]), ["nickname", "sleeve_length"])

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
            "print": [{"motif": "unknown"}], "trim": ["unknown"], "details": [],
            "fastening": [{"means": "none"}], "metal_tone": "none"}}), "взуття")
        к = р["код"]
        self.assertEqual(к["shoe_straps"], "none")
        self.assertEqual(к["insulation"], {"degree": "warm", "filling": НЕВІДОМО})
        self.assertEqual(к.get("print", НЕВІДОМО), НЕВІДОМО)
        self.assertEqual([з.split(":")[0] for з in р["збої"] if з.startswith("print")], ["print"])
        self.assertEqual(к["trim"], НЕВІДОМО)  # ["unknown"] — той самий стан, без збою
        self.assertEqual(к.get("details", НЕВІДОМО), НЕВІДОМО)
        self.assertEqual(к["fastening"], "none")  # головна частина «нема» — поле «нема»
        self.assertEqual(к["metal_tone"], "none")
        # «none» поля з частинами доходить і до виведених полів (прізвисько читає утеплення й частини комплекту)
        пальто = json.dumps({"code": {"kind": "coat", "insulation": "none", "fastening": "none"}})
        self.assertEqual(запис.записати("верхній_шар", {}, [], lambda *а: пальто)["код"]["insulation"], "none")
        діапазон = json.dumps({"code": {"dressiness": {"from": "neat", "to": "smart"}}})
        self.assertEqual(запис.розібрати(діапазон, "верх")["код"]["dressiness"], "neat–smart")
        бахрома = [{"what": "fringe", "where": "hem", "motif": "none"}]  # частина «нема» — бахрома без мотиву
        self.assertEqual(запис.розібрати(json.dumps({"code": {"trim": бахрома}}), "верх")["код"]["trim"], бахрома)
        self.assertEqual(sorted(з.split(":")[0] for з in р["збої"]), ["details", "print"])

    def test_не_json_нічого_не_вгадує(self):
        р = запис.розібрати("вибачте, не можу", "верх")
        self.assertEqual((р["код"], р["опис"]), ({}, НЕВІДОМО))
        self.assertTrue(р["збої"])


class ВиведенняЙРядокКандидата(unittest.TestCase):
    def test_прізвисько_й_місце_з_коду_а_кандидат_несе_опис_і_щаблі(self):
        """Кандидат стилістці — опис запису й лише те, чого опис не каже: тепло й ошатність щаблями шкал запису
        назвою (тепло взуття без шкали — ступенем утеплення), гілка палітри, факти рангу (наряд Запис-речі-читачі-кодів, «Запит стилістці — опис речі»). Колонок
        кодів, їхніх джерел і стислого рядка нема: жоден факт про річ не йде стилістці двічі."""
        р = запис.записати("взуття", "Черевики челсі", ("a.jpg",), lambda с, к, ф: ВІДПОВІДЬ_ЧЕРЕВИКИ)
        к = р["код"]
        self.assertEqual((к["slot"], к["nickname"], р["місце"], р["джерело_місця"]),
                         ("взуття", "chelsea", "взуття", "код"))
        self.assertNotIn("рядок", р)
        р_ = річ.читати({"id": "ж-тест-1", "слот": "взуття", "назва": "Черевики", "ціна": 3000, "фото": ["a.jpg"],
                         "мітки_речі": р})
        рядок = запит._рядок("#1·01", р_, {"за": None, "факти_рангу": {"branch": "ядро", "wave": 0}})
        self.assertEqual(tuple(рядок), запит._КОЛОНКИ)
        self.assertEqual((рядок["n"], рядок["price"], рядок["kind"], рядок["description"]),
                         ("#1·01", 3000, "shoes", р["опис"]))
        self.assertEqual((рядок["warmth"], рядок["dressiness"], рядок["palette_branch"], рядок["rank_facts"]),
                         ("warm insulation", "everyday–neat", "ядро", {"wave": 0}))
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
        self.assertEqual(р_.збої, ())

    def test_збережене_значення_поза_переліком_не_доходить_до_речі(self):
        битий = {"місце": "взуття", "код": {"kind": "ankle_boots", "tread": "deep", "colour": ["not_a_shade"]}}
        р_ = річ.читати(dict(self.РЯДОК, мітки_речі=битий))
        self.assertNotIn("tread", р_.код)
        self.assertNotIn("colour", р_.код)
        self.assertEqual(sorted(з.поле for з in р_.збої), ["мітки_речі.код.colour", "мітки_речі.код.tread"])
        self.assertNotIn("deep", json.dumps(запит._рядок("n", р_, {"за": None}), ensure_ascii=False))


class КолірЗапису(unittest.TestCase):
    """Колір — коди відтінку моделі зору (`відтінки.py`): читач зводить ясну форму до визначення, хибне відкидає."""

    def test_понад_чотири_коди_основний_і_три_найбільші(self):
        from ядро import відтінки
        в = [{"код": "black", "частка": 0.3}, {"код": "strong_orange_yellow", "частка": 0.25},
             {"код": "strong_red", "частка": 0.1}, {"код": "moderate_purplish_pink", "частка": 0.2},
             {"код": "moderate_green", "частка": 0.15}]
        мітка, збій = відтінки.перевірити({"в": в, "принт": True}, "фото")
        self.assertIsNone(збій)
        self.assertEqual([к["код"] for к in мітка["значення"]],
                         ["black", "strong_orange_yellow", "moderate_purplish_pink", "moderate_green"])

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

    def test_вкласти_лише_речі_із_записом(self):
        from ядро.записи_речей import вкласти
        записи = {"ж-1@к": {"місце": "взуття", "джерело_місця": "код", "код": {"kind": "boots"}, "опис": "Опис."}}
        каталог = [{"id": "ж-1@к", "слот": "взуття", "назва": "А", "ціна": 1},
                   {"id": "ж-2@к", "слот": "взуття", "назва": "Б", "ціна": 2}]
        вихід = вкласти(каталог, записи)
        self.assertEqual(вихід[0]["мітки_речі"]["опис"], "Опис.")
        self.assertNotIn("мітки_речі", вихід[1])
        self.assertNotIn("мітки_речі", каталог[0])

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
        from ядро.записи_речей import ФІД_ВАНТАЖУ, вкласти, файл_оферів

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
            with (patch.object(таблиця, "_таблиця_поруч", return_value=шлях_таблиці),
                  patch.object(фід, "читати_збагачення") as збагачення):
                відновлені = фід.база_прогону(шлях_фіду, 0, Path(тека) / "кеш.json", кешувати=False)["каталог"]
            збагачення.assert_not_called()
        self.assertEqual(відновлені, приєднані)
        self.assertEqual((відновлені[0]["слот"], відновлені[0]["джерело_слота"]), ("низ", "код"))
        self.assertEqual(річ.читати(відновлені[0]).слот, "низ")
        self.assertEqual(відновлені[1], офери[1])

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
        from ядро import знання

        каталог = {"id": "coat", "слот": "верхній_шар", "фото": "https://example.org/coat.jpg", "крій": "straight",
                   "довжина_рівень": "максі", "довжина_виробу_см": 104, "довжина_виробу_точка": "лінія_плеча",
                   "мітки_речі": {"місце": "верхній_шар", "опис": "Пальто з поясом і краєм посеред литки.",
                                  "код": {"silhouette": "fitted", "length": "mid_calf"}}}
        з_фото = річ.читати(каталог)
        self.assertEqual(з_фото.поля["крій"], Факт("fitted", "фото"))
        self.assertEqual(з_фото.поля["довжина"], Факт("міді", "фото"))
        для_суду = знання.старий_запис(з_фото)
        self.assertEqual((для_суду["довжина_рівень"], для_суду["довжина_джерело"]), ("міді", "фото"))
        self.assertNotIn("довжина_рівень_крамниці", для_суду)
        self.assertEqual(для_суду["довжина_виробу_см"], 104)
        без_фото = річ.читати(dict(каталог, фото=[]))
        self.assertEqual(без_фото.поля["крій"], Факт("straight", "крамниця"))
        self.assertEqual(без_фото.поля["довжина"], Факт("максі", "крамниця"))
        self.assertEqual(без_фото.опис, НЕВІДОМО)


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
        def так(в, коди):
            if isinstance(в, dict) and "не_певний" in в:
                return all(к in коди for к in в["не_певний"])
            return isinstance(в, str) and в in коди
        return {ід for ід, з in self.записи.items()
                if all(так((з.get("код") or {}).get(поле), коди) for поле, коди in частковий.items())} - self.битих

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

        каталог = [_запис("низький", "взуття", каблук_см=3), _запис("високий", "взуття", каблук_см=7),
                   _запис("невідомий", "взуття")]
        добір = self._пул(каталог, відмови=Факт({"підбор_до_см": 5}, "її_слова", "підбор до 5 см"))
        self.assertEqual({(р["ід"], р["причина"]) for р in добір.відкинуто}, {("високий", "каблук")})


class ОшатністьЗапису(unittest.TestCase):
    """Ошатність речі — шкала `dressiness` її запису, зведена до смуги драбини (паспорт Річ-запис-речі, п.15, п.17)."""

    РЯДОК = {"id": "ж-тест-2", "слот": "сукня", "назва": "Сукня", "ціна": 2000, "тип": "сукня", "формальність": 9}

    def test_щабель_діапазон_і_не_певний_із_запису_а_без_запису_невідомо(self):
        for ошатність, смуга in (("everyday", (3, 4)), ("everyday–neat", (3, 6)),
                                 ({"uncertain": ["neat", "smart"]}, (5, 7)), ("ceremonial", (10, 10))):
            with self.subTest(ошатність=ошатність):
                відповідь = json.dumps({"code": {"kind": "dress", "dressiness": ошатність}})
                р = запис.записати("сукня", "Сукня міді", ("a.jpg",), lambda с, к, ф, в=відповідь: в)
                факт = річ.читати(dict(self.РЯДОК, мітки_речі=р)).поля["ошатність"]
                self.assertEqual((факт.значення, факт.з_чого), (смуга, ("dressiness",)))
        # ДО: поле каталогу «формальність» і тип давали смугу; ПІСЛЯ: запис ошатності не каже чи запису нема — невідомо
        self.assertEqual(річ.читати(self.РЯДОК).поля["ошатність"], Факт())
        без_ошатності = {"місце": "сукня", "код": {"kind": "dress"}}
        self.assertEqual(річ.читати(dict(self.РЯДОК, мітки_речі=без_ошатності)).поля["ошатність"], Факт())


class ВерхнійШарЗапису(unittest.TestCase):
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
                                 (3, {"K-WEA-07": 1}, 1, {"було": 1, "допущено": 1}, {"під_день": 1, "мовчить": 1}))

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


class ВзуттяЗапису(unittest.TestCase):
    def test_у_мороз_взуття_закриває_лише_тепле_за_записом(self):
        """У мороз взуття дня закриває пара з теплом у записі: утеплення, а без нього — сезон крамниці (п.23 паспорта;
        вісь K-WEA-07 `під_день`). Тепла пара цієї фікстури має гладку підошву, тож у мороз її знімає K-WEA-06, і пул
        називає взуття потрібним видом (`needed`), а не обов'язковим."""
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
                тепло = {р["id"]: _вісь(читати(р), день, "K-WEA-07") for р in каталог}
                self.assertEqual(тепло, {"ж-08779@favoriteshoes.com.ua": ("не", "shoes_not_warm"),
                                         "ж-10181@kasandra.ua": ("не", "shoes_not_warm"),
                                         "ж-09208@favoriteshoes.com.ua": ("так", None)})
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual((добір.обовʼязкові, добір.потрібні, добір.речі), ((), ("shoes",), ()))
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
        self.assertEqual(таблиця["cols"], ["n", "price", "kind", "description", "warmth", "dressiness"])
        рядки = {добір.записи[р[0]].ід: dict(zip(таблиця["cols"], р)) for р in таблиця["rows"]}
        self.assertEqual({ід: р["warmth"] for ід, р in рядки.items()},
                         {"ж-08779@favoriteshoes.com.ua": "unknown", "ж-10181@kasandra.ua": "light insulation",
                          "ж-09208@favoriteshoes.com.ua": "warm insulation"})
        self.assertEqual({р["dressiness"] for р in рядки.values()}, {"neat"})
        self.assertEqual({ід: р["description"] for ід, р in рядки.items()},
                         {ід: вхід["речі"][ід]["опис"] for ід in вхід["типи"]})
        self.assertIn("demi-season", рядки["ж-08779@favoriteshoes.com.ua"]["description"])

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
        мороз = Ситуація(1, {"смуга_погоди": Факт("frost", "її_слова", "мороз")})
        self.assertEqual({р["id"]: _вісь(читати(р), мороз, "K-WEA-07") for р in каталог},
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
        """У мороз зі снігом замша без захисту від вологи відпадає, без снігу — лишається (п.23 паспорта): мороз зі
        снігом — сіль на дорозі (`сценарій.сіль_на_дорозі`), K-WEA-05. Гладку підошву мороз знімає й без снігу
        (K-WEA-06, протектор запису); лофери в мороз не гріють (K-WEA-07, утеплення запису)."""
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
        очікуване = {
            "none": (["ж-08939@vittorossi.ua", "ж-09876@emmeliedelage.com"],
                     гладкі | {"ж-09826@cultboutique.com.ua": "smooth_sole_on_ice"}),
            "snow": (["ж-09876@emmeliedelage.com"],
                     гладкі | {"ж-08704@emmeliedelage.com": "pile_on_wet_road",
                               "ж-08939@vittorossi.ua": "pile_on_wet_road",
                               "ж-09826@cultboutique.com.ua": "not_protected_from_wet"}),
        }
        for опади, (речі, відкинуто) in очікуване.items():
            with self.subTest(опади=опади):
                день = Ситуація(1, {"смуга_погоди": Факт("frost", "її_слова", "мороз"),
                                    "опади": Факт(опади, "її_слова", опади)})
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual(sorted(р["ід"] for р in добір.речі), речі)
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто}, відкинуто)

    def test_межа_речі_та_сама_що_в_зібрати(self):
        """`пул.межа_речі` — те саме визначення, що в `зібрати` (`під_день`; функція «Купити річ», #5380): на пари
        фікстури мокрої дороги вона дає ту саму причину, що й відкинуто пулу, а річ поза каталогом — лише з записом, без
        полів каталогу — судить так само: замша без захисту в мороз зі снігом відпадає; на театральний вечір (smart)
        домашні штани запису — на три щаблі нижче нагоди (K-KOH-07), а буденні шорти — на два, у зрізі: образ судить суд
        (паспорт, п.17)."""
        from pathlib import Path

        from ядро import пул, річ
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "волога_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        каталог = [_запис(ід, "взуття", тип=тип, фото=["https://example.org/boots.jpg"], мітки_речі=вхід["речі"][ід])
                   for ід, тип in вхід["типи"].items()]
        день = Ситуація(1, {"смуга_погоди": Факт("frost", "її_слова", "мороз"), "опади": Факт("snow", "її_слова", "сніг")})
        відкинуто = {р["ід"]: (р["межа"], р["причина"]) for р in пул.зібрати(день, 1, 17, каталог).відкинуто}
        self.assertEqual({р["id"]: пул.межа_речі(річ.читати(р), день) for р in каталог},
                         {р["id"]: відкинуто.get(р["id"]) for р in каталог})
        self.assertEqual(sum(1 for в in відкинуто.values() if в), 4)

        замша = річ.читати({"id": "посилання-1", "слот": "взуття", "фото": ["https://example.org/a.jpg"],
                             "мітки_речі": вхід["речі"]["ж-08704@emmeliedelage.com"]})
        self.assertEqual(пул.межа_речі(замша, день), ("K-WEA-05", "pile_on_wet_road"))
        шорти = річ.читати({"id": "посилання-2", "слот": "низ", "фото": ["https://example.org/b.jpg"], "мітки_речі": {
            "код": {"kind": "shorts", "dressiness": "everyday"}, "опис": "Denim shorts."}})
        театр = Ситуація(1, {"подія": Факт("theatre", "її_слова", "театр")},
                         {"світло": Факт("evening", "код", з_чого=("частина_дня",))})
        домашні = річ.читати({"id": "посилання-3", "слот": "низ", "фото": ["https://example.org/c.jpg"], "мітки_речі": {
            "код": {"kind": "trousers", "dressiness": "home"}, "опис": "Fleece joggers."}})
        self.assertEqual(пул.межа_речі(домашні, театр), ("K-KOH-07", "below_event_level"))
        self.assertIsNone(пул.межа_речі(шорти, театр))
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
        """Погоду одягу пул бере із запису (осі K-WEA-07 і K-MAT-03 `під_день`): сезон крамниці, тип тканини, основне
        волокно, тепло запису, а без тепла — товщина, а не словник слів назви (`придатність.смуги_запису`; прогін
        пачки 06.12, ж8_зима: «пляжна спідниця» з сезоном «весна-осінь, літо» в руці 1 при −10). Вхід — сім справжніх
        записів; вихід — причини відсіву пулу в чотирьох смугах дня. Точно, без допуску (наряд Добір-наново, «Будова»,
        п.2): демісезонна сукня (ж-00004: cold–mild) не йде і в frost, вовняна зимова — і в cool; тонка спідниця без
        тепла в записі — не в cool (товщина thin). Сукня без сезону, що каже погоду (ж-00005), каже її теплом запису
        light (дошка 17694); всесезонна з теплом light–medium (ж-00030) — ні: medium сезону не читає."""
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
        поза, тепло = "season_off_temperature", "warmth_off_temperature"
        очікуване = {
            "deep_frost": {спідниця: поза, сарафан: поза, льон: тепло, демісезон: поза, без_сезону: тепло},
            "frost": {спідниця: поза, сарафан: поза, льон: тепло, демісезон: поза, без_сезону: тепло},
            "cool": {спідниця: "thickness_off_temperature", сарафан: поза, льон: тепло, вовна: поза, без_сезону: тепло},
            "hot": {вовна: поза, демісезон: поза},
        }
        for смуга, відкинуто in очікуване.items():
            with self.subTest(смуга=смуга):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", смуга)})
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто
                                  if р["межа"] in ("K-WEA-07", "K-MAT-03")}, відкинуто)

    def test_літньої_речі_руки_1_сцен_морозу_нема(self):
        """Річ тримає смугу погоди — одне визначення для всього одягу (`під_день`, `придатність.відстані_погоди`,
        дошка 17694).
        Вхід — записи всіх речей руки 1 двох сцен морозу прогону пачки 06.12 (ж8_зима, −10; ж7_мороз_без_відкритого,
        −15; обидві зі снігом, смуга прогону — frost, як записала розмова, за її градусами — deep_frost): літніх серед
        них три — спідниця, костюм у паєтки, сарафан. Вихід: в обох смугах усі три пул знімає, і так само їх не тримає
        визначення однієї речі (`під_день.межа` — його читають «Купити річ» і суд); спідницю з сезоном «весна-осінь,
        літо» без тепла в записі — і у frost, де «весна-осінь» з допуском доти її пускала. Пальта, чоботи, черевики й
        брошку погода запису не знімає."""
        from pathlib import Path

        from ядро import пул, під_день
        from ядро.поняття import Ситуація
        from ядро.річ import читати
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "погода_руки_1.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        літні = {"ж-06269@cultboutique.com.ua": "season_off_temperature",
                 "ж53-ca97c86a61df404a9161@theoriginals.com.ua": "warmth_off_temperature",
                 "ж-14416@wearme.ua": "season_off_temperature"}
        for (сцена, ідс), смуга in ((с, м) for с in вхід["сцени"].items() for м in ("frost", "deep_frost")):
            with self.subTest(сцена=сцена, смуга=смуга):
                каталог = [_запис(ід, вхід["речі"][ід]["місце"], тип=вхід["типи"][ід],
                                  фото=["https://example.org/a.jpg"], мітки_речі=вхід["речі"][ід]) for ід in ідс]
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", "мінус"),
                                    "опади": Факт("snow", "її_слова", "сніг")})
                добір = пул.зібрати(день, 1, 17, каталог)
                очікуване = {ід: к for ід, к in літні.items() if ід in ідс}
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто
                                  if р["межа"] in ("K-WEA-07", "K-MAT-03")}, очікуване)
                суд = {р.ід: під_день.межа(р, день) for р in map(читати, каталог)}
                self.assertEqual({ід: к[1] for ід, к in суд.items() if к}, очікуване)


class ЇЇРічЗакриваєМісця(unittest.TestCase):
    """Її закріплена річ з фото в пул не йде — закриває собою свої місця в усіх образах рук 1–2 (власник 03.12,
    `аудит/ПРОДУКТ.md`; наряд Добір-наново, «Будова», п.3; контракт складання, вада 12, #5476)."""

    def test_блуза_ж1_закриває_верх_сукню_й_комплект(self):
        """Вхід — записаний паспорт її блузи з ж1_робота_блуза_фото (`фікстури/її_блуза_ж1.json`, слот «верх»,
        «закріплена»). Вихід: її `Річ` — у `Пул.записи` під ід «її-ф1», ід — у `Пул.її_речі`, рядком вибору вона не є;
        рядки каталогу у верху, сукні й комплекті (`річ_з_фото.займає`) — відкинуто з причиною `her_item_in_slot`, і
        цих місць у пулі нема — ні рядків, ні нестачі; низ і взуття — як були. Без її речі верх, сукня й комплект — у
        пулі, `її_речі` порожній."""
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
                         ("верх", "Yellow long-sleeved shirt"))
        self.assertEqual({р["ід"] for р in з_нею.речі}, {"skirt", "pumps"})
        self.assertEqual({р["ід"]: (р["межа"], р["причина"]) for р in з_нею.відкинуто},
                         {ід: ("її_річ", "her_item_in_slot") for ід in закриті})
        self.assertFalse(set(закриті.values()) & set(з_нею.слоти))
        self.assertFalse({н["слот"] for н in з_нею.нема_в_каталозі} & set(закриті.values()))
        self.assertEqual({слот: з_нею.слід[слот]["знято"] for слот in закриті.values()},
                         {слот: {"її_річ": 1} for слот in закриті.values()})

    def test_її_рукавички_поза_місцями_пулу_не_ламають_склад(self):
        """Її закріплені рукавички (слот внутрішньої мови, якого в пулі нема) у `Пул.її_речі` не йдуть і місць не
        закривають; блуза поруч — іде. Склад образу (`розбір._склад`) читає вид кожної її речі з `СЛОТИ` пулу — на
        рукавичках він падав `KeyError` (рецензія Codex #5464)."""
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
        self.assertEqual(з_нею.її_речі, ("її-ф1",))
        self.assertNotIn("рукавички", з_нею.слід)
        номери = {р["ід"]: р["н"] for р in з_нею.речі}
        склад = розбір._склад([номери["skirt"], номери["pumps"]], з_нею, "outfit", set(номери.values()))
        self.assertEqual([р["ід"] for р in склад], ["її-ф1", "skirt", "pumps"])


class ВидЗаписуВОписі(unittest.TestCase):
    def test_тип_речі_в_описі_з_виду_запису_а_слово_крамниці_лише_де_запис_мовчить(self):
        """Сукня, яку крамниця зве «костюм» (ж-04508@stolyarchuk.com.ua, прогін пачки 06.12-2): тип речі в запиті
        опису — вид запису `dress`, а не `suit` зі слова крамниці поруч із ним (вада 11 області «каталог і добір», дошка
        17705). Запис виду не каже чи не певний — тип зі слова крамниці, як і доти."""
        def сукня(код):
            return річ.читати({"id": "ж-тест-4", "слот": "сукня", "тип": "костюм", "назва": "Костюм", "ціна": 2000,
                               "фото": ["c.jpg"], "мітки_речі": {"місце": "сукня", "код": код}})

        self.assertEqual(запит._річ_для_опису(сукня({"kind": "dress"}))["type"], "dress")
        self.assertEqual(запит._річ_для_опису(сукня({"kind": {"uncertain": ["dress", "set"]}}))["type"], "suit")
        self.assertEqual(запит._річ_для_опису(сукня({"lining": "none"}))["type"], "suit")
