"""Запис речі кодом (корінь `Річ-запис-речі`, наряд `Запис-речі-код-виконання`): модуль `ядро/запис.py`.

Моделей тест не кличе: відповідь моделі — записаний текст. Перевіряє визначення (`дані/мітки_речі.json`), спільний
запит з усіма полями, розбір відповіді, виведені поля, рядок кандидата стилістці й читання запису в Річ.
"""
import json
import re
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
ВІДПОВІДЬ_БИТА = json.dumps({"code": {"kind": "moon_boots", "tread": "deep", "dressiness": "dressy",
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


# Опис першого кроку — проза моделі, що дивилась на кадри (паспорт Річ-запис-речі, п.1).
ОПИС = ("Black suede chelsea boots with elastic side gores, a low block heel and a rounded toe; the shop says the "
        "upper is natural suede and the lining is warm.")


def двома_кроками(таблиця, опис=ОПИС, виклики=None):
    """Модель запису двома кроками: на запит опису — проза, на запит таблиці — записана відповідь коду."""
    def модель(системний, текст, фото):
        if виклики is not None:
            виклики.append((системний, текст, фото))
        return опис if системний == запис.ОПИС_СИСТЕМНИЙ else таблиця
    return модель


class ДваКроки(unittest.TestCase):
    """Запис — два кроки (слово власника 10.12 ~18:08 UTC): опис із кадрів без полів, потім таблиця з опису без кадрів."""

    def test_опис_без_полів_а_таблиця_з_опису_без_кадрів_і_без_оцінок(self):
        виклики = []
        р = запис.записати("взуття", "Черевики челсі", ("a.jpg",), двома_кроками(ВІДПОВІДЬ_ЧЕРЕВИКИ, виклики=виклики),
                           назва="Черевики челсі")
        (с1, т1, ф1), (св, тв, фв), (с2, т2, ф2) = виклики
        self.assertEqual((с1, ф1, св, фв, с2, ф2),
                         (запис.ОПИС_СИСТЕМНИЙ, ("a.jpg",), запис.підказка_виду(), (), запис.підказка_таблиці(), ()))
        # Запит опису — кілька речень у дусі слів власника: жодного поля, переліку, шкали чи оцінки.
        слова = set(re.findall(r"[a-z_]+", (с1 + т1).lower()))
        self.assertEqual(слова & set(запис.ПОЛЯ), set())
        self.assertNotIn("###", с1 + т1)
        self.assertIn("will later be laid out into a unified code table", с1)
        self.assertIn("Черевики челсі", т1)
        self.assertIn("=== DESCRIPTION ===\n" + ОПИС, тв)
        self.assertIn("=== DESCRIPTION ===\n" + ОПИС, т2)
        # Другий крок кадрів не бачить і знає це з першого рядка: без нього опис «the photos show…» давав відповідь прозою
        # «I can't see any photos» замість JSON (вибірка 291, прогін 15: 16 відповідей у 14 речах; після — 0 у двох).
        for т_ in (тв, т2):
            self.assertIn("You get no photos: the description was written from them.", т_.split("\n", 1)[0])
        # Вид і частини — окремим коротким запитом; решта таблиці — з уже відомим видом.
        self.assertEqual(tuple(р_.split()[1] for р_ in св.splitlines() if р_.startswith("### ")), запис.ВИД)
        поля = tuple(р_.split()[1] for р_ in с2.splitlines() if р_.startswith("### "))
        self.assertEqual(поля, tuple(п for п in запис.поля_таблиці() if п not in запис.ВИД))
        self.assertIn("=== THIS ITEM ===\nIts kind: ankle_boots.", т2)
        self.assertEqual(set(поля) & set(запис.ОЦІНКИ), set())
        self.assertIn("keep the description's value", с2)
        # Таблиця бере код із відповіді другого кроку, а опис — з першого; оцінок, які модель дала без запиту, нема.
        self.assertEqual((р["опис"], р["викликів"], р["код"]["material"]), (ОПИС, 3, "leather"))
        self.assertEqual(next(iter(р["код"])), "kind")
        self.assertNotIn("dressiness", р["код"])
        self.assertEqual(р["крамниця_каже"], {"heel_shape": "stiletto"})

    def test_таблиця_питає_кожне_поле_про_кожну_річ(self):
        """Паспорт п.5 (власник 10.12 19:52 UTC): таблиця опису не обрізає — кожне поле про кожну річ, без поділу за
        місцем; правила всіх полів ідуть у запит; чого річ не має — «none»."""
        self.assertEqual(запис.поля_таблиці(), tuple(п for п in запис.поля_моделі(None) if п not in запис.ОЦІНКИ))
        текст = запис.підказка_таблиці()
        for поле in ("sleeve_length", "shoe_height", "handles", "drop"):
            self.assertIn(f"### {поле} (", текст)
        self.assertIn("read shoe_height from the upper edge", текст)
        self.assertIn("Describe each handle and strap in handles", текст)
        self.assertIn('a feature this item does not have is "none"', текст)
        self.assertNotIn("leave out", текст)
        повідомлення = запис.повідомлення_таблиці(ОПИС, "слова", вид="ankle_boots")
        self.assertEqual(повідомлення.split("=== CHECKLIST ===")[1].strip().split(", "),
                         [п for п in запис.поля_таблиці() if п not in запис.ВИД])

    def test_перший_крок_дістає_назву_речі_а_тексту_крамниці_не_бачить(self):
        """Паспорт пп.1, 12 (власник 10.12 19:52 UTC: «чому модель взагалі бачить текст крамниці? Її задача дивитися на
        зображення.»): першому крокові — кадри й назва речі (підпис фото), без опису, параметрів, складу й мірок
        крамниці і без заборон переказу; усе це цілком дістає другий крок."""
        виклики = []
        слова = "назва: Черевики челсі\nСклад: натуральна замша\nопис: Теплі черевики на байці"
        запис.записати("взуття", слова, ("a.jpg",), двома_кроками(ВІДПОВІДЬ_ЧЕРЕВИКИ, виклики=виклики),
                       таблиця="38: устілка 24,5 см", назва="Черевики челсі")
        (с1, т1, _), _, (_, т2, _) = виклики
        self.assertIn("=== PHOTO CAPTION ===\nЧеревики челсі", т1)
        for слово in ("натуральна замша", "на байці", "24,5"):
            self.assertNotIn(слово, т1)
            self.assertIn(слово, т2)
        self.assertNotIn("retell", с1)
        # Яку річ описати, каже підпис — набір цілком; пише те, що бачить (власник 10.12 17:45 UTC); погоду й нагоду
        # застосунок судить сам (вибірка 40: без цього 14 описів із 40 судили погоду й нагоду, з ним — 3); опис
        # англійською прозою (вибірка 291: 22 описи українською, доки запит не казав мови; 122 — з заголовками й
        # переліками, доки він не казав «без заголовків і переліків»).
        self.assertIn("describe the clothing item named in the photo caption", с1)
        self.assertIn("when it names a set, that is every piece of the set", с1)
        self.assertIn("what you see of the item in the images", с1)
        self.assertIn("the app judges those itself from what you describe", с1)
        self.assertIn("Write in English, in plain prose, without headings or lists", с1)
        self.assertTrue(т1.endswith("Describe in English what you see of this item in the images."))

    def test_один_запит_для_різних_місць_і_речі_без_місця(self):
        виклики = []
        for місце in ("верх", "сумка", "взуття", None):
            запис.записати(місце, "Черевики челсі", ("a.jpg",), двома_кроками(ВІДПОВІДЬ_ЧЕРЕВИКИ, виклики=виклики))
        self.assertEqual(len(виклики), 12)
        self.assertEqual(len(set(виклики)), 3)

    def test_картка_таблиці_просить_відкритий_запис_і_всі_види(self):
        текст = запис.підказка_таблиці()
        self.assertIn("Use a listed code when it fits. If no code fits, use your own words", текст)
        # Мовчання опису про видиме — «нема»; чого на фото не видно — лише слова крамниці (менеджер 11.12 16:51, наряд
        # #5654). Запит виду ці правила не міняють: він лишається той самий, і перечитується лише таблиця.
        self.assertIn("so a visible feature it does not name is not there", текст)
        self.assertIn("comes only from the shop's words; where they are silent, write \"unknown\"", текст)
        self.assertNotIn("so a visible feature it does not name is not there", запис.підказка_виду())
        відкрите = текст.split("### other_observations (", 1)[1].split("\n### ", 1)[0]
        self.assertIn("every further observable or stated fact about this item that no other field captures", відкрите)
        self.assertNotIn("### kind (", текст)
        self.assertNotIn("### parts (", текст)
        вид = запис.підказка_виду()
        self.assertIn('Where they are silent, write "unknown"', вид)
        self.assertIn("from description", вид.split("### kind (", 1)[1].split("\n", 1)[0])
        види = вид.split("### kind (", 1)[1].split("\n### ", 1)[0]
        рядки = [р.split(":", 1)[0][2:] for р in види.splitlines() if р.startswith("- ")]
        за_місцем = запис.ПОЛЯ["kind"]["значення"]["за_місцем"]
        self.assertEqual({р.split(" (", 1)[0] for р in рядки},
                         {к for група in за_місцем.values() for к in група["коди"]})
        # Код виду — з українською назвою: слово підпису фото модель зводить до коду через назву, а не через переклад.
        назви = {f"{к} ({група['назви'][к]})" for група in за_місцем.values() for к in група["коди"]}
        self.assertLessEqual(set(рядки), назви)
        for поле in запис.ОЦІНКИ:
            self.assertNotIn(f"### {поле} (", текст)

    def test_вид_без_кадрів_загальний_і_місце_з_нього(self):
        """Опис «drop or stud earrings» не розрізняє сусідніх видів; запит виду без кадрів пише загальний вид, і річ
        дістає місце, а не «невідомо» (вибірка 300 двома кроками: 18 із 291 речей без місця — власні слова виду)."""
        вид = запис.підказка_виду().split("### kind (", 1)[1].split("\n- ", 1)[0]
        self.assertIn("write the general kind: necklace, necklace_choker, necklace_chain, earrings, bracelet, headwear",
                      вид)
        self.assertNotIn("general kind", запис.підказка().split("### kind (", 1)[1].split("\n### ", 1)[0])
        таблиця = json.dumps({"code": {"kind": "earrings", "colour": [{"shade": "gold", "share": 1}], "material": "metal",
                                       "metal_tone": "yellow", "shine": "high", "fastening": "none"}})
        р = запис.записати(None, "Сережки", ("a.jpg",), двома_кроками(таблиця))
        self.assertEqual((р["місце"], р["джерело_місця"]), ("сережки", "код"))

    def test_вид_поза_переліком_одна_нова_спроба_з_ним_у_тексті(self):
        """Без кадрів модель бере слово опису («pencil skirt») замість коду переліку, і місця з нього не взяти (вибірка
        291: 21 річ без місця); запит виду повторюється раз, з цим словом у тексті, а решта таблиці — з виправленим
        видом."""
        виклики = []
        види = iter([{"kind": "pencil_skirt", "parts": "none"}, {"kind": "skirt", "parts": "none"}])
        таблиця = {"colour": [{"shade": "black", "share": 1}], "material": "textile", "fit": "slim", "lining": "none",
                   "rise": "high"}

        def модель(системний, текст, фото):
            виклики.append((системний, текст))
            if системний == запис.ОПИС_СИСТЕМНИЙ:
                return ОПИС
            return json.dumps({"code": next(види) if системний == запис.підказка_виду() else таблиця})
        р = запис.записати(None, "Спідниця-олівець", ("a.jpg",), модель)
        self.assertEqual([с for с, _ in виклики],
                         [запис.ОПИС_СИСТЕМНИЙ, запис.підказка_виду(), запис.підказка_виду(), запис.підказка_таблиці()])
        self.assertNotIn("=== NOTE ===", виклики[1][1])
        self.assertIn('The kind "pencil_skirt" in your previous answer is not a listed code', виклики[2][1])
        self.assertIn("Its kind: skirt.", виклики[3][1])
        self.assertEqual((р["код"]["kind"], р["місце"], р["викликів"]), ("skirt", "низ", 4))

    def test_що_це_за_річ_каже_підпис_а_інший_вид_опису_записано(self):
        """Наряд #5654 п.2 (менеджер 10.12 21:50): що це за річ і з яких частин комплект — каже назва крамниці, за якою
        модель шукала річ на кадрах; сумнів опису другий крок записує, а виду за ним не міняє (каталог, 11.12: за
        правилом «вид — з опису» 109 речей із назвою-комплектом записано сукнею, 21 купальник — боді)."""
        виклики = []
        таблиця = {"colour": [{"shade": "black", "share": 1}], "material": "textile", "fit": "regular",
                   "lining": "none", "rise": "high"}

        def модель(системний, текст, фото):
            виклики.append((системний, текст))
            if системний == запис.ОПИС_СИСТЕМНИЙ:
                return ОПИС
            if системний == запис.підказка_виду():
                return json.dumps({"code": {"kind": "shorts", "parts": "none"}, "from_shop": ["kind"],
                                   "description_says": {"kind": "trousers", "parts": "none"}})
            return json.dumps({"code": таблиця})
        р = запис.записати(None, "назва: Шорти трикотажні", ("a.jpg",), модель, назва="Шорти трикотажні")
        вид = виклики[1][1]
        self.assertLess(вид.index("=== PHOTO CAPTION ===\nШорти трикотажні"), вид.index("=== DESCRIPTION ==="))
        правило = запис.підказка_виду()
        self.assertIn("What the item is and which parts a set has, the photo caption says", правило)
        self.assertIn("keep the caption's and write the description's in description_says", правило)
        self.assertNotIn("keep the description's", правило)
        self.assertEqual((р["код"]["kind"], р["місце"], р["опис_каже"]), ("shorts", "низ", {"kind": "trousers"}))
        self.assertIn("kind", р["крамниця"])
        # Та сама думка опису, що й підпис, — не сумнів: її не записують.
        self.assertNotIn("опис_каже", запис.розібрати(json.dumps({"code": {"kind": "shorts"},
                                                                    "description_says": {"kind": "shorts"}}), "низ"))

    def test_вид_за_словом_назви_пише_код_а_модель_обирає_лише_в_родині(self):
        """Наряд #5654 пп.2, 4: ті самі слова назви — той самий вид. Запит виду без родини давав інший вид у 18 % речей
        між двома проходами тих самих описів (проба 160, 11.12); слово назви з одним кодом пише вид без запиту, а з
        кількома (родина) модель обирає лише серед них за описом."""
        таблиця = ВІДПОВІДЬ_ЧЕРЕВИКИ
        виклики = []
        р = запис.записати(None, "назва: Чоботи", ("a.jpg",), двома_кроками(таблиця, виклики=виклики),
                           назва="Чоботи зимові", вид_назви=lambda н: ["boots"] if "Чоботи" in н else [])
        self.assertEqual([в[0] for в in виклики], [запис.ОПИС_СИСТЕМНИЙ, запис.підказка_таблиці()])
        self.assertEqual((р["код"]["kind"], р["місце"], р["вид_з"], р["викликів"]), ("boots", "взуття", "назви", 2))
        self.assertIn("Its kind: boots.", виклики[1][1])

        відповіді = iter(["shoes", "loafers"])

        def модель(системний, текст, фото):
            виклики.append((системний, текст))
            if системний == запис.ОПИС_СИСТЕМНИЙ:
                return ОПИС
            if системний == запис.підказка_виду():
                return json.dumps({"code": {"kind": next(відповіді), "parts": "none"}})
            return таблиця
        виклики.clear()
        р = запис.записати(None, "назва: Туфлі", ("a.jpg",), модель, назва="Туфлі замшеві",
                           вид_назви=lambda н: ["lace_ups", "loafers"])
        self.assertEqual([в[0] for в in виклики], [запис.ОПИС_СИСТЕМНИЙ, запис.підказка_виду(), запис.підказка_виду(),
                                                   запис.підказка_таблиці()])
        self.assertIn("=== KIND FROM CAPTION ===\nlace_ups, loafers", виклики[1][1])
        self.assertIn('The kind "shoes" in your previous answer is not one of KIND FROM CAPTION', виклики[2][1])
        self.assertEqual((р["код"]["kind"], р["вид_з"]), ("loafers", "родини назви"))
        self.assertEqual([з for з in р["збої"] if з.startswith("kind")], [])
        # Двічі поза родиною — перший код родини і збій у записі, а не вид, якого слово назви не називає.
        відповіді = iter(["shoes", "shoes"])
        р = запис.записати(None, "назва: Туфлі", ("a.jpg",), модель, назва="Туфлі", вид_назви=lambda н: ["lace_ups",
                                                                                                         "loafers"])
        self.assertEqual(р["код"]["kind"], "lace_ups")
        self.assertTrue(р["збої"][0].startswith("kind: поза родиною назви (lace_ups, loafers)"))

    def test_відповідь_першого_кроку_не_проза_одна_спроба_ще_й_таблиці_нема(self):
        виклики = []
        р = запис.записати("взуття", "Черевики", ("a.jpg",),
                           двома_кроками(ВІДПОВІДЬ_ЧЕРЕВИКИ, опис=ВІДПОВІДЬ_ЧЕРЕВИКИ, виклики=виклики))
        self.assertEqual([в[0] for в in виклики], [запис.ОПИС_СИСТЕМНИЙ] * 2)
        self.assertEqual((р["код"], р["опис"], р["викликів"]), ({}, НЕВІДОМО, 2))
        self.assertTrue(р["збої"][0].startswith("*: опису нема"))
        self.assertIsNone(запис.прочитати_опис("Boots."))
        self.assertEqual(запис.прочитати_опис(f"```\n{ОПИС}\n```"), ОПИС)

    def test_зміна_таблиці_повторює_лише_другий_крок(self):
        """Фото читають раз: з описами готового запису кадрів удруге не читають."""
        р = запис.записати("взуття", "Черевики челсі", ("a.jpg",), двома_кроками(ВІДПОВІДЬ_ЧЕРЕВИКИ))
        виклики = []
        наново = запис.записати("взуття", "Черевики челсі", (), двома_кроками(ВІДПОВІДЬ_ЧЕРЕВИКИ, виклики=виклики),
                                описи=запис.описи_запису(р))
        self.assertEqual([(в[0], в[2]) for в in виклики], [(запис.підказка_виду(), ()), (запис.підказка_таблиці(), ())])
        self.assertEqual((наново["код"], наново["опис"], наново["викликів"]), (р["код"], р["опис"], 2))
        self.assertEqual(запис.описи_запису({"опис": НЕВІДОМО}), {})


class ЗнайденеВОписі(unittest.TestCase):
    """Наряд #5654 п.4: ті самі слова опису завжди дають той самий код — розкладає код (словник опису поза ядром,
    `знайти(опис, місце)`), а модель на річ обирає серед знайденого. Ядро слів не читає: `знайти` тут — заглушка."""

    def знайти(self, відповідь, *, місце="взуття", **знайдене):
        бачило = []

        def знайти(опис, місце_):
            бачило.append((опис, місце_))
            return знайдене
        виклики = []
        р = запис.записати(місце, "Черевики челсі", ("a.jpg",), двома_кроками(відповідь, виклики=виклики), знайти=знайти)
        return р, бачило, виклики[-1][1]

    def test_одне_знайдене_стає_кодом_кілька_вибір_моделі_поза_ними_не_певний(self):
        відповідь = json.loads(ВІДПОВІДЬ_ЧЕРЕВИКИ)
        відповідь["from_shop"].append("toe_shape")
        р, бачило, текст = self.знайти(
            json.dumps(відповідь), heel_shape=["block"], toe_shape=["round"], sole_thickness=["thin", "medium", "huge"],
            tread=["lug", "ridged"], sleeve_length=["wrist"], nickname=["chelsea"], neckline={"shape": ["v"]})
        self.assertEqual(бачило, [(ОПИС, "взуття")])
        код = р["код"]
        # Одне знайдене — код, хоч модель вагалась (toe_shape) чи погодилась (heel_shape).
        self.assertEqual((код["heel_shape"], код["toe_shape"]), ("block", "round"))
        # Кілька знайдених: вибір моделі серед них лишається (tread «lug»); поза ними — «не певний» між знайденими, а
        # кандидат поза визначенням — збій, не значення.
        self.assertEqual(код["tread"], "lug")
        self.assertEqual(код["sole_thickness"], {НЕ_ПЕВНИЙ: ["thin", "medium"]})
        self.assertIn("sole_thickness: словник опису: 'huge' поза переліком", р["збої"])
        # Поле не цього місця, виведене кодом і частини поля іншого місця з того, що знайшов словник, у запис не йдуть.
        self.assertEqual(код["sleeve_length"], "wrist")  # слово моделі лишається, як було (паспорт п.5)
        self.assertNotIn("neckline", код)
        self.assertEqual(р["з_опису"], ["heel_shape", "sole_thickness", "tread", "toe_shape"])
        self.assertEqual(р["модель_каже"], {"toe_shape": {НЕ_ПЕВНИЙ: ["round", "almond"]}, "sole_thickness": "thick"})
        self.assertNotIn("toe_shape", р["крамниця"])
        self.assertIn("material", р["крамниця"])
        # Модель бачить у запиті лише вибір серед кількох знайдених; одне знайдене ставить код, а її власне значення
        # того поля лишається звіркою словника.
        розділ = текст.split("=== READ FROM THE DESCRIPTION ===\n")[1].split("\n\n")[0].splitlines()
        self.assertEqual(розділ[1:], ["- sole_thickness: one of thin, medium", "- tread: one of lug, ridged"])

    def test_частини_й_перелік_принту(self):
        відповідь = json.dumps({"code": {
            "kind": "blouse", "fit": "regular", "sleeve_length": "wrist", "collar": "none", "hood": "none",
            "neckline": {"shape": "v", "depth": "bust"},
            "print": [{"motif": "floral", "scale": "small"}, {"motif": "stripes"}]}})
        р, _, текст = self.знайти(відповідь, місце="верх", neckline={"shape": ["round"], "depth": ["collarbone", "bust"]},
                                  print={"motif": ["floral", "check"], "scale": ["large"]})
        self.assertEqual(р["код"]["neckline"], {"shape": "round", "depth": "bust"})
        # Пункт на кожен знайдений мотив і лише на них; решту частин пункту дає модель, а не словник.
        self.assertEqual(р["код"]["print"], [{"motif": "floral", "scale": "small"}, {"motif": "check"}])
        self.assertIn("- neckline.depth: one of collarbone, bust", текст)
        self.assertNotIn("neckline.shape", текст)
        self.assertIn("- print: one entry for each motif: floral, check", текст)
        self.assertEqual(set(р["модель_каже"]), {"neckline", "print"})

    def test_без_знайденого_запит_і_запис_як_були(self):
        р, бачило, текст = self.знайти(ВІДПОВІДЬ_ЧЕРЕВИКИ, місце=None)
        self.assertEqual(бачило, [(ОПИС, "взуття")])  # місце для словника — з прочитаного виду
        self.assertNotIn("READ FROM THE DESCRIPTION", текст)
        self.assertNotIn("з_опису", р)
        self.assertEqual(р["код"]["toe_shape"], {НЕ_ПЕВНИЙ: ["round", "almond"]})

    def test_набір_словник_не_читає(self):
        """Опис набору — про всі частини разом: «hem falls to the ankle» штанів не стає довжиною набору."""
        бачило = []
        знайдене, збої = запис._знайдене(lambda о, м: бачило.append(м) or {"length": ["ankle"]}, ОПИС, "комплект")
        self.assertEqual((знайдене, збої, бачило), ({}, [], []))


class БезМісця(unittest.TestCase):
    """Місце речі без вхідного місця береться з виду, визначеного моделлю."""

    def test_місце_з_виду_двома_кроками(self):
        виклики = []
        р = запис.записати(None, "Черевики челсі", ("a.jpg",), двома_кроками(ВІДПОВІДЬ_ЧЕРЕВИКИ, виклики=виклики))
        self.assertEqual(([в[0] for в in виклики], р["викликів"]),
                         ([запис.ОПИС_СИСТЕМНИЙ, запис.підказка_виду(), запис.підказка_таблиці()], 3))
        self.assertEqual((р["місце"], р["джерело_місця"]), ("взуття", "код"))
        за_місцем = запис.записати("взуття", "Черевики челсі", ("a.jpg",), двома_кроками(ВІДПОВІДЬ_ЧЕРЕВИКИ))
        self.assertEqual(р["код"], за_місцем["код"])
        self.assertEqual(р["код"]["sleeve_length"], "wrist")

    def test_вид_двох_місць_не_певний_а_без_виду_невідомо(self):
        for код, місце in (({"kind": "chain"}, {НЕ_ПЕВНИЙ: ["кольє", "браслет"]}),
                           ({"kind": "chain", "drop": "collarbone"}, "кольє"),
                           ({"kind": {"uncertain": ["boots", "ankle_boots"]}}, "взуття"),
                           ({"kind": {"uncertain": ["pullover", "cardigan"]}}, {НЕ_ПЕВНИЙ: ["верх", "верхній_шар"]}),
                           ({"kind": "unknown"}, НЕВІДОМО), ({}, НЕВІДОМО)):
            with self.subTest(код=код):
                р = запис.з_відповіді(json.dumps({"code": код}))
                self.assertEqual((р["місце"], р["джерело_місця"]), (місце, "код"))

    def test_без_виду_лишаються_поля_всіх_місць(self):
        """Невідоме місце не заважає зберегти поля, заповнені моделлю."""
        код = {"kind": "unknown", "material": "leather", "colour": {"shade": "black"}, "heel_shape": "stiletto"}
        р = запис.з_відповіді(json.dumps({"code": код}))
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
        self.assertEqual(р["слова"], {"code": {"dressiness": "dressy", "heel_cm": -2}})
        текст = json.dumps({"code": {"kind": "ankle_boots", "heel_cm": "not applicable: flat boots", "tread": "unknown",
                                     "details": [{"what": "unknown", "where": "unknown"}],
                                     "insulation": {"degree": "unknown", "filling": "unknown"}},
                            "shop_says": {"dressiness": "dressy", "fit": "unknown"}}, ensure_ascii=False)
        р = запис.розібрати(текст, "взуття")
        self.assertEqual(р["слова"], {"code": {"heel_cm": "not applicable: flat boots"}, "shop_says": {"dressiness": "dressy"}})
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
                self.assertEqual(bool(р.get("слова")), код == НЕВІДОМО and слово != "uncertain")  # «uncertain» — стан

    def test_слова_частини_комплекту_йдуть_у_слова_набору_за_номером(self):
        набір = json.dumps({"code": {"kind": "set", "parts": [{"kind": "jacket", "slot": "верхній_шар"},
                                                              {"kind": "trousers", "slot": "низ"}],
                                     "exposure": "none", "lining": "none", "collar": "none", "rise": "unknown"}})
        повні = {"exposure": "none", "lining": "none", "collar": "none", "rise": "unknown"}  # таблиця, а не огризок
        частини = {"jacket": {"kind": "jacket", "length": -2, **повні},
                   "trousers": {"kind": "trousers", "fit": "relaxed", **повні}}

        def модель(системний, текст, фото):
            if системний == запис.ОПИС_СИСТЕМНИЙ:
                return ОПИС
            for вид, код in частини.items():
                if f'a "{вид}"' in текст:
                    return json.dumps({"code": код, "shop_says": {"fit": "loose"} if вид == "trousers" else {}})
            return набір
        р = запис.записати(None, "Костюм", ("a.jpg",), модель)
        self.assertEqual(р["слова"], {"parts": {"1": {"code": {"length": -2}}}})
        self.assertEqual(р["частини_запису"][1]["крамниця_каже"], {"fit": "loose"})  # слово крамниці частини не губиться

    def test_вид_поза_переліком_дістає_код_від_назви_і_місце_від_слова(self):
        """Крок 6 #5657: `pants` — той самий код, що `trousers`; `necklace` — місце кольє без коду виду."""
        for слово, код, місце in (("pants", "trousers", "низ"), ("bomber_jacket", "outer_jacket", "верхній_шар"),
                                  ("sundress", "dress", "сукня"), ("necklace", "necklace", "кольє"),
                                  ("earrings", "earrings", "сережки"), ("bracelet", "bracelet", "браслет")):
            with self.subTest(слово=слово):
                р = запис.з_відповіді(json.dumps({"code": {"kind": слово}}))
                self.assertEqual((р["код"]["kind"], р["місце"]), (код, місце))
                self.assertEqual(р["збої"], [])
        self.assertEqual(запис.місця_виду("bottoms"), ())  # неоднозначне слово місцем не стає

    def test_перелік_полів_у_повідомленні_таблиці_кожне_поле_раз_а_вид_окремо(self):
        """Крок 4а #5657: повідомлення другого кроку несе перелік усіх полів таблиці (без виведених і оцінок), щоб модель
        не пропускала поле мовчки; вид і частини — перелік окремого запиту виду."""
        перелік = запис.повідомлення_таблиці(ОПИС, "слова").split("=== CHECKLIST ===")[1].strip().split(", ")
        вид = запис.повідомлення_виду(ОПИС, "слова").split("=== CHECKLIST ===")[1].strip().split(", ")
        self.assertEqual(вид, list(запис.ВИД))
        self.assertEqual(sorted(перелік + вид), sorted(запис.поля_таблиці()))
        self.assertEqual(len(перелік), len(set(перелік)))
        for текст in (запис.підказка(), запис.підказка_таблиці(), запис.підказка_виду(), запис.ОПИС_СИСТЕМНИЙ):
            self.assertNotIn('"why"', текст)

    def test_комплект_читають_частинами_кожну_раз_і_поля_частини_лише_з_її_таблиці(self):
        """Рішення менеджера 10.12, паспорт п.1: таблиця набору дає частини (вид, місце), кожну частину описують тими
        самими кадрами й розкладають окремо; поля частини — з її таблиці, а не з рівня набору."""
        набір = json.dumps({"code": {"kind": "set", "colour": [{"shade": "black", "share": 1}],
                                     "parts": [{"kind": "jacket", "slot": "верхній_шар", "fit": "slim"},
                                               {"kind": "trousers", "slot": "низ"}],
                                     "exposure": "none", "lining": "none", "collar": "none"}}, ensure_ascii=False)
        частина = {"jacket": {"kind": "jacket", "dressiness": "neat", "exposure": "none", "fit": "relaxed", "lining": "none",
                              "collar": "none"},
                   "trousers": {"kind": "trousers", "exposure": "none", "fit": "relaxed", "rise": "high", "lining": "none"}}
        виклики = []

        def модель(системний, текст, фото):
            виклики.append((системний, текст, фото))
            if системний == запис.ОПИС_СИСТЕМНИЙ:
                for вид in частина:
                    if f'a "{вид}"' in текст:
                        return f"A black {вид}, described on its own from the same photos as the whole set."
                return "A black suit of a jacket and trousers, sold together as one set."
            for вид, код in частина.items():
                if f'a "{вид}"' in текст:
                    return json.dumps({"code": код}, ensure_ascii=False)
            return набір
        р = запис.записати(None, "Костюм", ("a.jpg",), модель)
        # Опис набору, вид і частини, таблиця набору; кожна частина — опис і таблиця з видом із переліку частин.
        self.assertEqual(р["викликів"], 7)
        self.assertEqual([в[0] for в in виклики],
                         [запис.ОПИС_СИСТЕМНИЙ, запис.підказка_виду(), запис.підказка_таблиці(),
                          запис.ОПИС_СИСТЕМНИЙ, запис.підказка_таблиці(), запис.ОПИС_СИСТЕМНИЙ,
                          запис.підказка_таблиці()])
        self.assertEqual({в[2] for в in виклики if в[0] == запис.ОПИС_СИСТЕМНИЙ}, {("a.jpg",)})
        self.assertNotIn("=== THIS ITEM ===", виклики[0][1])
        self.assertIn("part 2 of 2", виклики[5][1])
        self.assertIn("A black trousers, described on its own", виклики[6][1])
        self.assertEqual([р_["kind"] for р_ in р["код"]["parts"]], ["jacket", "trousers"])
        жакет, штани = р["код"]["parts"]
        self.assertEqual((жакет["slot"], жакет["fit"], штани["slot"], штани["rise"]), ("верхній_шар", "relaxed", "низ", "high"))
        self.assertNotIn("colour", жакет)  # колір набору в частину не переноситься
        self.assertNotIn("dressiness", жакет)  # оцінок другий крок не пише й у частині
        self.assertEqual(р["частини_запису"][0]["опис"], "A black jacket, described on its own from the same photos as the whole set.")
        self.assertEqual(запис.описи_запису(р)["частини"]["2"], р["частини_запису"][1]["опис"])

    def test_лише_перший_крок_описує_набір_і_частини_а_таблиця_потім_без_кадрів(self):
        """Наряд #5654, порядок: перший крок на весь каталог — опис, вид і частини набору, опис кожної частини, без
        таблиці; таблицю потім пише другий крок з тих описів, кадрів удруге не читаючи."""
        набір = json.dumps({"code": {"kind": "set", "parts": [{"kind": "jacket", "slot": "верхній_шар"},
                                                              {"kind": "trousers", "slot": "низ"}]}})
        виклики = []

        def модель(системний, текст, фото):
            виклики.append(системний)
            if системний == запис.ОПИС_СИСТЕМНИЙ:
                for вид in ("jacket", "trousers"):
                    if f'a "{вид}"' in текст:
                        return f"A black {вид}, described on its own from the same photos as the whole set."
                return "A black suit of a jacket and trousers, sold together as one set."
            if системний == запис.підказка_виду() or "jacket" not in текст and "trousers" not in текст:
                return набір
            return json.dumps({"code": {"kind": "jacket" if "jacket" in текст else "trousers"}})
        р = запис.описати_річ(None, "Костюм", ("a.jpg",), модель)
        self.assertEqual(виклики, [запис.ОПИС_СИСТЕМНИЙ, запис.підказка_виду(), запис.ОПИС_СИСТЕМНИЙ,
                                   запис.ОПИС_СИСТЕМНИЙ])
        self.assertEqual((р["викликів"], р["місце"], р["код"]["kind"]), (4, "комплект", "set"))
        self.assertEqual(запис.описи_запису(р), {"опис": "A black suit of a jacket and trousers, sold together as one set.",
                                                 "частини": {"1": "A black jacket, described on its own from the same photos as the whole set.",
                                                             "2": "A black trousers, described on its own from the same photos as the whole set."}})
        виклики.clear()
        р2 = запис.записати(None, "Костюм", ("a.jpg",), модель, описи=запис.описи_запису(р))
        self.assertNotIn(запис.ОПИС_СИСТЕМНИЙ, виклики)
        self.assertEqual([ч["kind"] for ч in р2["код"]["parts"]], ["jacket", "trousers"])

    def test_частина_що_не_прочиталась_лишає_вид_і_місце_а_збій_пишеться(self):
        набір = json.dumps({"code": {"kind": "set", "parts": [{"kind": "jacket", "slot": "верхній_шар"}],
                                     "exposure": "none", "fit": "relaxed", "lining": "none", "collar": "none"}})
        відповіді = iter([набір, набір, "не JSON", "ще не JSON"])
        р = запис.записати(None, "Костюм", ("a.jpg",),
                           lambda с, т, ф: ОПИС if с == запис.ОПИС_СИСТЕМНИЙ else next(відповіді))
        self.assertEqual(р["код"]["parts"], [{"kind": "jacket", "slot": "верхній_шар"}])
        self.assertEqual(р["викликів"], 6)  # опис, вид і таблиця набору, опис частини й дві спроби її таблиці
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
        # у списку; принт, чиї частини всі «невідомо», — той самий стан «невідомо» без збою; порожній перелік —
        # «нема» (правило таблиці: «none» за порожній перелік), а не збій, що гасить поле (наряд #5654, після п.6).
        р = запис.розібрати(json.dumps({"code": {
            "kind": "ankle_boots", "shoe_straps": "none", "insulation": [{"degree": "warm", "filling": "unknown"}],
            "print": [{"motif": "unknown"}], "trim": ["unknown"], "details": [],
            "fastening": [{"means": "none"}], "metal_tone": "none"}}), "взуття")
        к = р["код"]
        self.assertEqual(к["shoe_straps"], "none")
        self.assertEqual(к["insulation"], {"degree": "warm", "filling": НЕВІДОМО})
        self.assertEqual(к["print"], НЕВІДОМО)
        self.assertEqual(к["trim"], НЕВІДОМО)  # ["unknown"] — той самий стан, без збою
        self.assertEqual(к["details"], "none")
        self.assertEqual(к["fastening"], "none")  # головна частина «нема» — поле «нема»
        self.assertEqual(к["metal_tone"], "none")
        # «none» поля з частинами доходить і до виведених полів (прізвисько читає утеплення й частини комплекту)
        пальто = json.dumps({"code": {"kind": "coat", "insulation": "none", "fastening": "none"}})
        self.assertEqual(запис.з_відповіді(пальто, "верхній_шар")["код"]["insulation"], "none")
        діапазон = json.dumps({"code": {"dressiness": {"from": "neat", "to": "smart"}}})
        self.assertEqual(запис.розібрати(діапазон, "верх")["код"]["dressiness"], "neat–smart")
        бахрома = [{"what": "fringe", "where": "hem", "motif": "none"}]  # частина «нема» — бахрома без мотиву
        self.assertEqual(запис.розібрати(json.dumps({"code": {"trim": бахрома}}), "верх")["код"]["trim"], бахрома)
        self.assertEqual(р["збої"], [])

    def test_пункт_із_самих_невідомих_частин_не_збій_і_не_губить_відомих(self):
        # Таблиця каталогу 11.12: details {"what": "unknown", "where": "unknown"} — збій форми у 3 092 речах, handles —
        # у 1 898, pockets — у 1 765; у 83 відповідях такий пункт стояв поруч із відомими, і поле губило їх цілим.
        невідоме = {"what": "unknown", "where": "unknown"}
        for в in (невідоме, [невідоме], [невідоме, "unknown"]):
            self.assertEqual(запис.поле_запису("details", в, "верх", повний=True), (НЕВІДОМО, None))
        self.assertEqual(запис.поле_запису("details", [невідоме, {"what": "pleats", "where": "unknown"}], "низ",
                                           повний=True), ([{"what": "pleats", "where": НЕВІДОМО}], None))
        застібка = [{"means": "zip", "where": "front", "visibility": "visible"},
                    {"means": "unknown", "where": "unknown", "visibility": "unknown"}]
        з, збій = запис.поле_запису("fastening", застібка, "верхній_шар", повний=True)
        self.assertEqual((з, збій), ([{"means": "zip", "where": "front", "visibility": "visible"}], None))
        # частина поза визначенням чи порожній об'єкт — і далі збій форми, а не «невідомо»
        self.assertIsNotNone(запис.поле_запису("details", {"colour": "unknown"}, "верх", повний=True)[1])
        self.assertIsNotNone(запис.поле_запису("details", [{}], "верх", повний=True)[1])

    def test_значення_поза_переліком_не_гасить_поля(self):
        """Наряд #5654, абзац після п.6: значення поза переліком не гасить усього поля. Форми — з відповідей таблиці
        каталогу 11.12 (журнал проходу): слово поза словником відтінків, слово крамниці (`midi`, `beige`), порожній
        перелік, «не певний» з однаковими кандидатами, об'єкт з одним ключем, частина пункту поза визначенням,
        частина комплекту назвою виду, проміжок шкали, написаний з другого кінця."""
        def поле(п, в, місце="верх"):
            return запис.поле_запису(п, в, місце, повний=True)

        # Колір: слово поза словником лишається як є на своєму місці, названі правильно — теж.
        колір = [{"shade": "black", "share": 0.7}, {"shade": "milky white", "share": 0.3}]
        self.assertEqual(поле("colour", колір), (колір, None))
        self.assertEqual(запис.поле_факту("colour", колір, "верх"), ([{"shade": "black", "share": 1}], None))
        # основний відтінок поза словником: запис тримає обидва, а читач кольору з другого не вигадує
        основний = [{"shade": "light_grayish_yellow", "share": 0.6}, {"shade": "black", "share": 0.4}]
        self.assertEqual(поле("colour", основний), (основний, None))
        self.assertEqual(запис.поле_факту("colour", основний, "верх"), (None, None))
        # Слова крамниці: не збій, а слово крамниці як є.
        р = запис.розібрати(json.dumps({"code": {"kind": "skirt", "length": "mid_calf"},
                                        "shop_says": {"length": "midi", "colour": "beige", "print": [],
                                                      "sleeve_length": "short sleeve (короткий рукав)"}}), "низ")
        self.assertEqual(р["збої"], [])
        self.assertEqual(р["крамниця_каже"], {"length": "midi", "colour": [{"shade": "beige"}],
                                               "sleeve_length": "short sleeve (короткий рукав)"})
        склад = "100% polyester shell, 100% viscose lining"
        р = запис.розібрати(json.dumps({"code": {"kind": "coat"}, "shop_says": {"fiber": склад, "heel_cm": "low"}}),
                            "верхній_шар")
        self.assertEqual((р["збої"], р["крамниця_каже"]), ([], {"fiber": [склад], "heel_cm": "low"}))
        # Порожній перелік — «нема»; «не певний» з однаковими кандидатами — цей кандидат; «uncertain» — «невідомо».
        self.assertEqual(поле("shoe_straps", [], "взуття"), ("none", None))
        self.assertEqual(поле("heel_cm", {"uncertain": [2.5, 2.5]}, "взуття"), (2.5, None))
        self.assertEqual(поле("length", "uncertain"), (НЕВІДОМО, None))
        # Об'єкт з одним ключем там, де значення — слово: його значення; ключ-стан — стан.
        self.assertEqual(поле("shoe_straps", [{"kind": "ankle"}], "взуття"), (["ankle"], None))
        self.assertEqual(поле("surface_zone", {"zone": "all_over"}), (["all_over"], None))
        self.assertEqual(поле("worn_at", {"value": "none"}, "кольє"), ("none", None))
        self.assertEqual(поле("shop_season", {"unknown": True}), (НЕВІДОМО, None))
        self.assertEqual(поле("shoe_straps", [{"kind": "over_toes", "where": "vamp"}], "взуття"), (["over_toes"], None))
        self.assertEqual(поле("worn_at", ["unknown", "unknown"], "кольє"), (НЕВІДОМО, None))
        self.assertEqual(поле("worn_at", [{"from": "unknown", "to": "unknown"}], "пояс"), (НЕВІДОМО, None))
        # Слово крамниці під назвою поля, якого нема у визначенні, лишається серед слів як є.
        розбір = запис.розібрати(json.dumps({"code": {"kind": "belt"}, "shop_says": {"width": "3 cm"}}), "пояс")
        self.assertEqual((розбір["збої"], розбір["слова"]), ([], {"shop_says": {"width": "3 cm"}}))
        # Слова замість об'єкта частин і кілька значень поля «одне» лишаються в повному записі як названо.
        відкрите = "open toe and open heel; the upper is an open mesh of cord"
        self.assertEqual(поле("exposure", відкрите, "взуття"), (відкрите, None))
        self.assertEqual(запис.поле_факту("exposure", відкрите, "взуття"), (None, None))
        self.assertEqual(поле("construction", ["jersey", "knit"]), (["jersey", "knit"], None))
        self.assertEqual(поле("colour", [{"shade": "black", "share": "unknown"}]), ([{"shade": "black"}], None))
        # Пункт, який не читається, випадає сам; прочитані поруч лишаються, збій називає те, що випало. Слова моделі
        # об'єктом (`{"part": "front tab", "placement": "vamp"}`) — пункт повного запису як є; читач бере лише код.
        ремінці = [{"part": "front tab", "count": 2}, "ankle"]
        з, збій = поле("shoe_straps", ремінці, "взуття")
        self.assertEqual(з, ["ankle"])
        self.assertIn("front tab", збій)
        ремінці = [{"part": "front tab", "placement": "vamp"}, "ankle"]
        self.assertEqual(поле("shoe_straps", ремінці, "взуття"), (ремінці, None))
        self.assertEqual(запис.поле_факту("shoe_straps", ремінці, "взуття"), (["ankle"], None))
        ділянки = [{"region": "upper", "colour": "grey"}, {"region": "sole", "colour": "navy"}]
        self.assertEqual(поле("colour_regions", ділянки, "взуття"), (ділянки, None))
        # Кілька значень частини «одне» — у повному записі як названо; читач бере решту частин пункту, а пункт без
        # прочитаної головної частини випадає.
        принт = [{"motif": "floral", "placement": ["hem", "sleeves"]}]
        self.assertEqual(поле("print", принт, "сукня"), (принт, None))
        self.assertEqual(запис.поле_факту("print", принт, "сукня"), ([{"motif": "floral"}], None))
        self.assertEqual(поле("print", [{"motif": "floral", "placement": ["all_over"]}], "сукня"),
                         ([{"motif": "floral", "placement": "all_over"}], None))
        # Частини exposure незалежні: «нема» відкритої спини не гасить відкритого живота.
        відкрите = {"open_back": "none", "open_shoulders": "none", "midriff_exposure": "midriff bare below the hem",
                    "cutout_where": "none", "slit_height": "none"}
        self.assertEqual(поле("exposure", відкрите, "верх"), (відкрите, None))
        self.assertEqual(поле("exposure", dict.fromkeys(відкрите, "none"), "верх"), ("none", None))
        # `{"abstract": true}` — цей код; перелік з одного слова поля «одне» — це слово.
        self.assertEqual(поле("jewellery_motif", {"abstract": True}, "кольє"), (["abstract"], None))
        self.assertEqual(поле("breathability", ["breathable fabric"]), ("breathable fabric", None))
        # Частина пункту поза визначенням лишається в записі; читач бере лише свої частини.
        деталі = [{"what": "pleats", "where": "front", "note": "pressed"}]
        self.assertEqual(поле("details", деталі, "низ"), (деталі, None))
        self.assertEqual(запис.поле_факту("details", деталі, "низ"), ([{"what": "pleats", "where": "front"}], None))
        # Слово поза шкалою лишається як є; проміжок, написаний з другого кінця, — той самий проміжок.
        self.assertEqual(поле("length", "upper thigh"), ("upper thigh", None))
        self.assertEqual(запис.поле_факту("length", "upper thigh", "верх"), (None, None))
        self.assertEqual(поле("length", "mid_calf–below_knee", "низ"), ("below_knee–mid_calf", None))
        # Шкали оцінок закриті: слова поза щаблями ошатності запис не тримає.
        self.assertEqual(поле("dressiness", "dressy")[0], НЕВІДОМО)
        # Частина комплекту назвою виду — та сама частина; мірка числом рядком — число.
        self.assertEqual([ч["kind"] for ч in поле("parts", ["jacket", {"kind": "trousers"}], "комплект")[0]],
                         ["jacket", "trousers"])
        self.assertEqual(поле("shop_measurements", [{"what": "garment_length", "value": "34"}])[0][0]["value"], 34)

    def test_не_json_нічого_не_вгадує(self):
        р = запис.розібрати("вибачте, не можу", "верх")
        self.assertEqual((р["код"], р["опис"]), ({}, НЕВІДОМО))
        self.assertTrue(р["збої"])


class ВиведенняЙРядокКандидата(unittest.TestCase):
    def test_прізвисько_й_місце_з_коду_а_кандидат_несе_опис_і_щаблі(self):
        """Кандидат стилістці — опис запису й лише те, чого опис не каже: тепло й ошатність щаблями шкал запису
        назвою (тепло взуття без шкали — ступенем утеплення), гілка палітри, факти рангу (наряд Запис-речі-читачі-кодів, «Запит стилістці — опис речі»). Колонок
        кодів, їхніх джерел і стислого рядка нема: жоден факт про річ не йде стилістці двічі."""
        р = запис.з_відповіді(ВІДПОВІДЬ_ЧЕРЕВИКИ, "взуття")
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

    def test_два_кроки_по_виклику_і_вид_іншого_місця_не_кличе_удруге(self):
        виклики = []
        р = запис.записати("верх", "Кардиган", ("a.jpg",),
                           двома_кроками(json.dumps({"code": {"kind": "cardigan", "fit": "relaxed", "lining": "none",
                                                                       "collar": "none", "exposure": "none"}}), виклики=виклики))
        self.assertEqual((len(виклики), р["викликів"]), (3, 3))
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
        р = запис.з_відповіді(ВІДПОВІДЬ_ЧЕРЕВИКИ, "взуття")
        р_ = річ.читати(dict(self.РЯДОК, мітки_речі=р))
        self.assertEqual(р_.код["material"], Факт("leather", "крамниця"))
        self.assertEqual(р_.код["tread"], Факт("lug", "фото"))
        self.assertEqual(р_.код["nickname"], Факт("chelsea", "код", з_чого=("kind",)))
        self.assertEqual(р_.код["toe_shape"], Факт(НЕ_ПЕВНИЙ, "фото", межі=("round", "almond")))
        self.assertEqual(р_.поля["колір"].значення["color"], "black")
        self.assertEqual(р["код"]["sleeve_length"], "wrist")
        self.assertNotIn("sleeve_length", р_.код)
        self.assertEqual(р_.збої, ())

    def test_збережене_значення_поза_переліком_не_доходить_до_речі(self):
        деталі = [{"what": "pleats"}, {"what": "laser-cut perforations"}]
        відповідь = json.dumps({"code": {"kind": "ankle_boots", "tread": "deep", "details": деталі}})
        р = запис.з_відповіді(відповідь, "взуття")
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
            р = запис.з_відповіді(json.dumps(відповідь), "взуття")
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
        """K-WEA-05: ворс без захисту від вологи в зливу — не під день, крім замші, яку вона сама попросила, будь-яким
        способом; «хочу шкіряні» — не прохання про ворс."""
        from ядро import під_день
        from ядро.правила_речі import погода

        злива = під_день.День(опади="downpour", непогода="downpour")
        for назва in sorted(self.З_ВОРСОМ):
            with self.subTest(річ=назва):
                self.assertEqual(погода._вологе(self.речі[назва], злива),
                                 (під_день.НЕ, "pile_on_wet_road", {"precipitation": "downpour"}))
        шкіряні = ("шкіряні", {"material": ["leather"]}, set())
        for слова, частковий, очікувано in (*self.ОЧІКУВАНО[:2], шкіряні):
            for назва in sorted(self.З_ВОРСОМ):
                with self.subTest(бажання=слова, річ=назва):
                    д = під_день.День(опади="downpour", непогода="downpour", бажання=(("wishes", частковий, None),))
                    вирок = під_день.ТАК if назва in очікувано else під_день.НЕ
                    self.assertEqual(погода._вологе(self.речі[назва], д),
                                     (вирок, "pile_on_wet_road", {"precipitation": "downpour"}))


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
                return all(к in коди for к in в["не_певний"])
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

        каталог = [_запис("низький", "взуття", каблук_см=3), _запис("високий", "взуття", каблук_см=7),
                   _запис("невідомий", "взуття")]
        добір = self._пул(каталог, відмови=Факт({"підбор_до_см": 5}, "її_слова", "підбор до 5 см"))
        self.assertEqual({(р["ід"], р["причина"]) for р in добір.відкинуто}, {("високий", "каблук")})

    def test_підбор_із_запису_й_без_підборів_за_формою_запису(self):
        """Вада 7 області (дошка 17627): підбор пари — число запису (`heel_cm`), далі число колонки фіду, далі межі
        «не певного» запису; «без підборів» — форма підбора запису (`heel_shape`, крім «none»; корпус, тема 10,
        ч. XVI: «каблук: є / нема — категорія»), а де форми запис не каже, — підбор понад 1 см («none» — «flat sole,
        heel up to 1 cm»). Запис мовчить чи межі перетинають межу — пара лишається, як на відмові від речі."""
        from ядро.тести.тест_н2 import _запис

        def пара(ід, каблук_см=None, **код):
            рядок = _запис(ід, "взуття", мітки_речі={"місце": "взуття", "код": {"kind": "loafers", **код}})
            return dict(рядок, каблук_см=каблук_см) if каблук_см is not None else рядок

        каталог = [пара("запис-7", heel_cm=7), пара("запис-3", heel_cm=3), пара("фід-7", каблук_см=7),
                   пара("запис-4-фід-7", каблук_см=7, heel_cm=4), пара("фото-6-8", heel_cm={"uncertain": [6, 8]}),
                   пара("фото-4-6", heel_cm={"uncertain": [4, 6]}), пара("мовчить")]
        добір = self._пул(каталог, відмови=Факт({"підбор_до_см": 5}, "її_слова", "підбор до 5 см"))
        self.assertEqual({р["ід"] for р in добір.відкинуто if р["межа"] == "її_відмова"}, {"запис-7", "фід-7", "фото-6-8"})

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
        ноги — поділ на коліні й вище; живіт — верх під груди, до талії лишається; спини запис не описує."""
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
        ]
        очікувано = {
            "neckline": {"v-груди", "виріз-ключиці-груди", "виріз-не-певний"},
            "shoulders": {"без-рукава", "спущені-плечі"},
            "arms": {"без-рукава", "ковпачок", "рукав-не-певний"},
            "legs": {"поділ-коліно", "поділ-коліно-литка"},
            "belly": {"кроп"},
            "back": set(),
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
                р = запис.з_відповіді(відповідь, "сукня")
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
        from формальність import ДРАБИНА

        сп = запис.ПОЛЯ["dressiness"]["значення"]
        self.assertEqual(сп["коди"], [щ["код"] for щ in ДРАБИНА])
        self.assertEqual(запис.ШКАЛИ["ошатність"], [щ["код"] for щ in ДРАБИНА])
        for щ in ДРАБИНА:
            with self.subTest(щабель=щ["код"]):
                означення = сп["межі"][щ["код"]]
                for г in щ["гілки"]:
                    self.assertIn(г["норма"], означення)
                    self.assertNotIn(г["одяг"], означення)
                if щ["вибиває"]:
                    self.assertNotIn(щ["вибиває"], означення)
        картка = запис._картка_поля("dressiness")
        for приклад in ("a cocktail dress", "an evening gown", "pyjamas", "a hoodie", "an evening bag", "a train", "a corset"):
            with self.subTest(приклад=приклад):
                self.assertNotIn(приклад, картка)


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


class КомплектЧастинами(unittest.TestCase):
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
                  for день_, день, вісь in (("театр", театр, "K-KOH-07"), ("мороз", мороз, "K-WEA-07"),
                                            ("спека", спека, "K-WEA-07"))}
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
        self.assertEqual(пул.межа_речі(жакет_і_шорти, мороз), ("K-WEA-07", "warmth_off_temperature"))
        # Сезон тканини (K-MAT-03) частин не судить — їхню погоду каже тепло, — тож не судить і комплекту: день цілим
        # каже «так», а не «мовчить».
        self.assertIsNone(_вісь(светр_і_штани, мороз, "K-MAT-03"))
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
    def test_у_мороз_взуття_закриває_лише_тепле_за_записом(self):
        """У мороз взуття дня закриває пара з теплом у записі: утеплення, а без нього — сезон крамниці (п.23 паспорта;
        вісь K-WEA-04 `під_день`). Тепла пара цієї фікстури має гладку підошву, тож у мороз її знімає K-WEA-06, і пул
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
                тепло = {р["id"]: _вісь(читати(р), день, "K-WEA-04") for р in каталог}
                self.assertEqual(тепло, {"ж-08779@favoriteshoes.com.ua": ("не", "shoes_not_warm"),
                                         "ж-10181@kasandra.ua": ("не", "shoes_not_warm"),
                                         "ж-09208@favoriteshoes.com.ua": ("так", None)})
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual((добір.обовʼязкові, добір.потрібні, добір.речі), ((), ({"kind": "shoes"},), ()))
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
        мороз = Ситуація(1, {"смуга_погоди": Факт("frost", "її_слова", "мороз")})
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

    def test_тип_верхнього_без_тепла_запису_на_холод_мовчить(self):
        """Дошка 17763: на холод теплова мітка типу каталогу (`суд_погода.ТЕПЛОВІ_ФУНКЦІЇ`) лише відкидає, а «так» дає
        тепло запису (K-OUT-16: теплової достатності з загальної оцінки речі не вирахувати; K-OUT-27: невідоме лишається
        невідомим). Вхід — шість справжніх записів верхнього шару; вихід — вісь K-WEA-07 у холод і чи річ закриває вид.
        ДО (`main` 832c6cba21): кардиган, жилет і куртка, чий запис тепла мовчить, — «так» з назви типу (52 речі з 3267
        верхнього шару каталогу)."""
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
        self.assertEqual({ід: _вісь(р, холод, "K-WEA-07") for ід, р in речі.items()},
                         {"ж-01710@rito.ua": мовчить, "ж-01643@vilni.store": мовчить, "ж-15698@wearme.ua": мовчить,
                          "ж53-7a65d8613a8fcd70ecdd@maxa.ua": ("так", None),
                          "ж-04762@dolcedonna.com.ua": ("не", "outerwear_not_warm"),
                          "ж-01656@sarahberlin.com": ("не", "outerwear_not_warm")})
        self.assertEqual({ід for ід, р in речі.items() if придатність.придатна(р, "cold")},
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


    def test_ворс_у_дощ_одна_заява_осі(self):
        """Одне поняття «ворс і замша в мокрий день» — один писач (дошка 17761). Про замшеві уггі в дощ суд каже лише
        віссю K-WEA-05 (`правила_речі.погода`), про пальто з ворсом — віссю K-OUT-45 (`правила_речі.верхній_одяг`),
        обидві — `pile_on_wet_road` з порадою просочити. Заяву старої гілки опадів K-WEA-01 (`material_in_rain`,
        `суд_погода`) про річ, яку вісь, що її заміняє (`правила_речі.ЗАМІНЕНІ`), цього дня судила, ядро не бере. Сукня з
        тим самим словом крамниці стару заяву лишає (сукні вісь не судить), і пальто, чий запис про поверхню мовчить,
        теж: вісь не каже нічого, і порада просочити лишається за старою заявою (рецензія Codex). ДО: про ті самі уггі
        й пальто — обидві заяви (прогін пачки 10.12, ж1_робота_дощ_замша: у кожному з 10 образів — про ті самі
        чоботи)."""
        from pathlib import Path

        from ядро import пул, розбір, суд
        from ядро.поняття import Ситуація
        from ядро.тести.тест_н2 import _запис, _збір

        вхід = json.loads((Path(__file__).with_name("фікстури") / "волога_взуття_мороз.json").read_text(encoding="utf-8"))
        уггі = "ж-08732@vittorossi.ua"
        поля = {"смуга_погоди": Факт("cool", "її_слова", "прохолодно"), "опади": Факт("rain", "її_слова", "дощ")}
        for код_пальта, про_пальто in (({"surface": "short_pile"}, ("K-OUT-45", "pile_on_wet_road")),
                                       ({}, ("K-WEA-01", "material_in_rain"))):
            with self.subTest(код_пальта=код_пальта):
                каталог = [_запис("сукня", "сукня", тип="сукня", волокно="замша", фото=["https://example.org/dress.jpg"]),
                           _запис(уггі, "взуття", тип=вхід["типи"][уггі], волокно="замша",
                                  фото=["https://example.org/boots.jpg"], мітки_речі=вхід["речі"][уггі]),
                           _запис("пальто", "верхній_шар", тип="пальто", волокно="замша",
                                  фото=["https://example.org/coat.jpg"],
                                  мітки_речі={"місце": "верхній_шар", "код": код_пальта})]
                кандидати = пул.зібрати(Ситуація(1), 1, 37, каталог)
                образ, = розбір.прочитати(_збір(кандидати, "сукня", уггі, "пальто"), "складання", кандидати)
                адреса = {р["ід"]: р["н"] for р in кандидати.речі}
                вирок = суд.судити(образ, Ситуація(1, поля), кандидати, {})
                про_вологу = sorted((з.правило, з.код, з.речі) for з in вирок.заяви
                                    if з.код in ("material_in_rain", "material_on_salted_road", "pile_on_wet_road"))
                self.assertEqual(про_вологу, sorted([(*про_пальто, (адреса["пальто"],)),
                                                     ("K-WEA-01", "material_in_rain", (адреса["сукня"],)),
                                                     ("K-WEA-05", "pile_on_wet_road", (адреса[уггі],))]))

    def test_гладка_підошва_взимку_й_на_ожеледиці(self):
        """K-WEA-06: гладка підошва — «однозначне „ні“ для зими» (тема 10 корпусу, р.1620–1623; рішення менеджера 06.12):
        у мороз без снігу і на ожеледиці, яку вона сказала (поверхня `ice`), навіть у м'яку погоду, — не під день; без
        зими й льоду вісь не судить. Гладку пару, яку вона сама попросила (названа нею річ чи бажання `tread` smooth),
        вісь пропускає; бажання лише про вид — ні. ДО: поверхні `ice` вісь не читала (у м'яку погоду — не судить), а
        названу й бажану гладку пару знімала."""
        from pathlib import Path

        from ядро.поняття import НазванаРіч, Ситуація
        from ядро.річ import читати
        from ядро.тести.тест_н2 import _запис

        шлях = Path(__file__).with_name("фікстури") / "волога_взуття_мороз.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        гладка, з_протектором = "ж-09208@favoriteshoes.com.ua", "ж-09876@emmeliedelage.com"
        речі = {ід: читати(_запис(ід, "взуття", тип=вхід["типи"][ід], фото=["https://example.org/boots.jpg"],
                                  мітки_речі=вхід["речі"][ід])) for ід in (гладка, з_протектором)}
        мʼяко = {"смуга_погоди": Факт("mild", "її_слова", "плюс п'ять")}
        мороз = {"смуга_погоди": Факт("frost", "її_слова", "мороз")}
        названа = {"названі_речі": (НазванаРіч("ті гладкі чоботи", запис={"kind": ("boots",)}),)}
        не, так, протектор = ("не", "smooth_sole_on_ice"), ("так", "smooth_sole_on_ice"), ("так", None)
        випадки = (
            ("мʼяко", мʼяко, None, None),
            ("ожеледиця", мʼяко | {"поверхня": Факт("ice", "її_слова", "ожеледиця")}, не, протектор),
            ("мороз", мороз, не, протектор),
            ("мороз, названа", мороз | названа, так, протектор),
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
        """Погоду одягу пул бере із запису (осі K-WEA-07 і K-MAT-03 `під_день`): сезон крамниці, тип тканини, основне
        волокно, тепло запису, а без тепла — товщина, а не словник слів назви (`придатність.смуги_запису`; прогін
        пачки 06.12, ж8_зима: «пляжна спідниця» з сезоном «весна-осінь, літо» в руці 1 при −10). Вхід — сім справжніх
        записів; вихід — причини відсіву пулу в шести смугах дня. Межа — п.29 паспорта (рішення менеджера 06.12 (15)):
        річ під верхнім шаром на сусідній смузі лишається. ДО (точно): демісезонна сукня (ж-00004: cold–mild) не йшла
        в frost, вовняна зимова — у cool, тонка спідниця без тепла — у cool. ПІСЛЯ: усі три лишаються на сусідній
        смузі й не йдуть далі — сукня в deep_frost і hot, вовняна в mild, спідниця (товщина thin) у cold. Спідниця з
        «літом» у сезоні без тепла в мороз не йде ні в яку з двох смуг (власник 06.12). Сукня без сезону, що каже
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
        поза, тепло = "season_off_temperature", "warmth_off_temperature"
        очікуване = {
            "deep_frost": {спідниця: поза, сарафан: поза, льон: тепло, демісезон: поза, без_сезону: тепло},
            "frost": {спідниця: поза, сарафан: поза, льон: тепло, без_сезону: тепло},
            "cold": {спідниця: "thickness_off_temperature", сарафан: поза, льон: тепло, без_сезону: тепло},
            "cool": {},
            "mild": {вовна: поза},
            "hot": {вовна: поза, демісезон: поза},
        }
        for смуга, відкинуто in очікуване.items():
            with self.subTest(смуга=смуга):
                день = Ситуація(1, {"смуга_погоди": Факт(смуга, "її_слова", смуга)})
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто
                                  if р["межа"] in ("K-WEA-07", "K-MAT-03")}, відкинуто)

    def test_погоди_не_сказала_пору_року_дає_дата(self):
        """Погоди вона не назвала — пору року дає дата (`аудит/ПРОДУКТ.md`, р.27; дошка 17719: у грудні без її слів
        про погоду осі погоди мовчали, і стилістка діставала літнє — ж7_звичайний_день_кеди, ж1_блуза). Дата каже
        пору, а не градуси: річ під день, коли тримає хоч одну смугу пори (`придатність.СМУГИ_СЕЗОНУ` — та сама
        таблиця, якою запис читає сезон крамниці). Вхід — сім справжніх записів `погода_запису.json`; вихід — причини
        відсіву пулу. Грудень — те, що не тримає жодної з deep_frost, frost, cold: спідниця з «літом» у сезоні, сарафан,
        лляна річ і сукня з теплом light; вовняна зимова й демісезонна лишаються. Липень — лише вовняна зимова; квітень
        і жовтень (cold, cool, mild) — нічого. Її слова про погоду старші за дату: «mild» у грудні судить mild. Суд
        речі судить тією самою смугою (`під_день.смуга_речі`): перше «не» погоди `знання.осі_дня` — та сама причина."""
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
        поза, тепло = "season_off_temperature", "warmth_off_temperature"
        грудень = ситуація.порожня("2026-12-06")
        очікуване = {
            "грудень": (грудень, {спідниця: поза, сарафан: поза, льон: тепло, без_сезону: тепло}),
            "липень": (ситуація.порожня("2026-07-06"), {вовна: поза}),
            "квітень": (ситуація.порожня("2026-04-06"), {}),
            "жовтень": (ситуація.порожня("2026-10-06"), {}),
            "грудень, вона сказала mild": (ситуація.правка(грудень, "смуга_погоди", "mild", "2026-12-06"),
                                           {вовна: поза}),
        }
        for назва, (день, відкинуто) in очікуване.items():
            with self.subTest(день=назва):
                добір = пул.зібрати(день, 1, 17, каталог)
                self.assertEqual({р["ід"]: р["причина"] for р in добір.відкинуто
                                  if р["межа"] in ("K-WEA-07", "K-MAT-03")}, відкинуто)
                суд = {}
                for ід, осі in знання.осі_дня(день, [пул.читати(з) for з in каталог]).items():
                    не = [осі[п][1] for п in ("K-WEA-07", "K-MAT-03") if п in осі and осі[п][0] == "не"]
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


class СезонТканиниЗаКорпусом(unittest.TestCase):
    def test_тканина_каже_сезон_лише_разом_із_товщиною_запису(self):
        """K-MAT-03 за розбором корпусу (тема 3 зведення, п.1; диспетчер 06.12, варіант 1): тип тканини чи волокно верху
        дає сигнал сезону, лише коли його засвідчує товщина запису; твід середньої товщини (сукня `ж-14863@wearme.ua`)
        і вовна сигналу не дають. Межа — одна для всіх осей запису (п.29 паспорта): сукня з важкого твіду лишається на
        10–18 °C і не йде вище +18, з тонкого льону — лишається на 10–18 °C і не йде нижче +10. Доти твід, оксамит,
        букле й велюр K-MAT-03 знімав уже на 10–18 °C (cool): у ж1 — 349 речей (проба «добір наново» 06.12)."""
        from ядро import під_день

        def сукня(**код):
            return річ.читати({"id": "ж-тест-тк", "слот": "сукня", "тип": "сукня", "назва": "Сукня", "ціна": 2000,
                               "фото": ["t.jpg"], "мітки_речі": {"місце": "сукня", "код": {"kind": "dress", **код}}})

        def сезон_тканини(р, погода):
            return next(((в, причина) for вісь, в, причина in під_день.судити(р, під_день.День(погода=погода)).осі
                         if вісь == "K-MAT-03"), None)

        твід, важкий = сукня(fabric_type="tweed", thickness="medium"), сукня(fabric_type="tweed", thickness="thick")
        льон = сукня(fiber=[{"part": "shell", "fiber": "linen", "share": 100}], thickness="thin")
        вовна = сукня(fiber=[{"part": "shell", "fiber": "wool", "share": 100}], thickness="medium")
        self.assertIsNone(сезон_тканини(твід, "cool"))
        self.assertIsNone(сезон_тканини(вовна, "mild"))
        self.assertEqual(сезон_тканини(важкий, "cool"), ("так", None))
        self.assertEqual(сезон_тканини(важкий, "mild"), ("не", "fabric_off_temperature"))
        self.assertEqual(сезон_тканини(важкий, "hot"), ("не", "fabric_off_temperature"))
        self.assertEqual(сезон_тканини(льон, "cool"), ("так", None))
        self.assertEqual(сезон_тканини(льон, "cold"), ("не", "fabric_off_temperature"))
        self.assertEqual(сезон_тканини(льон, "frost"), ("не", "fabric_off_temperature"))
        self.assertIsNone(сезон_тканини(сукня(fiber=[{"part": "shell", "fiber": "linen", "share": 100}],
                                              thickness="medium"), "frost"))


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
