"""Картка речі: запит із кодбука, читання відповіді й шлях запису до правил, назви та суду."""
import json
import unittest

from ядро import запис as З, картка_речі as К, записи_речей, під_день
from ядро.item_record import decode, encode
from ядро.назва_з_запису import назва
from ядро.річ import читати, частини
from ядро.тести.картки import відповідь

СУКНЯ = відповідь(
    "dress", "dress", "off-white", fabric_type="satin", shine="silky", length="mid_calf", sleeve_length="straps",
    neckline_shape="draped", neckline_depth="just above the bust", exposure_back_depth="waist", fit="tight",
    dressiness=["smart", "very_smart"], purpose=["evening", "for a garden party"],
    details=[{"what": "sequins", "where": "all_over"}, {"what": "slit", "where": "side"}],
    colours=[{"name": "off-white", "share": 0.9, "on": "body"}, {"name": "gold", "share": 0.1, "on": "metal"}])


def запис(*картки, зі_слів=False):
    return К.запис("An item.", К.прочитати(json.dumps({"items": list(картки)}), зі_слів=зі_слів))


def річ(*картки, **як):
    return читати(записи_речей.вкласти([{"id": "р", "слот": None, "фото": ["a"]}], {"р": запис(*картки, **як)})[0])


class КарткаРечі(unittest.TestCase):
    def test_запит_дає_кожен_код_питання_з_його_означенням_у_кодбуці(self):
        запит = К.запит_картки("A dress.", крамниця={"name": "Сукня"})
        for ключ, питання in К.ПИТАННЯ.items():
            поле, частина = питання["поле"], питання.get("частина")
            форма = З.ПОЛЯ[поле]["значення"]
            if частина or "частини" in питання:
                форма = форма["частини"][частина or питання["частини"][0]]
            with self.subTest(питання=ключ):
                self.assertIn(f"\n{ключ} ({питання['скільки']}) — ", запит)
                for код in форма.get("коди", ()):
                    self.assertIn(f"\n  {код}", запит)
                    self.assertIn((форма.get("межі") or {}).get(код, код), запит)
        for назва_кольору in К.КОЛЬОРИ:
            self.assertIn(f"\n  {назва_кольору} = ", запит)
        self.assertIn('"A dress."', запит)

    def test_кожен_код_доходить_до_правил_таким_як_обраний(self):
        """Між відповіддю моделі й полем правила перекладу нема."""
        for ключ, питання in К.ПИТАННЯ.items():
            поле, частина = питання["поле"], питання.get("частина")
            if ключ in ("heel_cm", "stride_room"):  # число; «вільний крок» читач бере лише з крою (`запис.наслідок_кроку`)
                continue
            форма = З.ПОЛЯ[поле]["значення"]
            if частина or "частини" in питання:
                форма = форма["частини"][частина or питання["частини"][0]]
            місце = next(м for м in З.ПОЛЯ[поле]["де"] if м != "комплект")
            place = next(к for к, м in К._МІСЦЯ.items() if м == місце)
            for код in форма["коди"]:
                сказано = код if питання["скільки"] == "one" else [код]
                if "частини" in питання:
                    сказано = [{питання["частини"][0]: код}]
                решта = {"print": {"print_motif": ["floral"]}, "settings": {"settings_what": ["clear_stone"]}}.get(поле, {})
                решта = {к: в for к, в in решта.items() if к != ключ}
                код_речі = запис(відповідь(place, "own word", **решта, **{ключ: сказано}))["код"]
                значення, збій = З.поле_факту(поле, код_речі.get(поле), місце)
                with self.subTest(питання=ключ, код=код):
                    self.assertIsNone(збій)
                    if код != "none":
                        self.assertIn(f'"{код}"', json.dumps(значення, ensure_ascii=False))

    def test_власне_слово_моделі_лишається_в_записі_а_правило_мовчить(self):
        записане = запис(СУКНЯ)
        self.assertEqual("just above the bust", записане["код"]["neckline"]["depth"])
        self.assertIn("for a garden party", записане["код"]["purpose"])
        р = річ(СУКНЯ)
        self.assertEqual({"shape": "draped"}, р.код["neckline"].значення)
        self.assertEqual(("evening",), р.код["purpose"].значення)

    def test_кольори_мають_назву_й_точку(self):
        for слово in К.КОЛЬОРИ:
            with self.subTest(колір=слово):
                р = річ(відповідь("outerwear", "coat", слово))
                колір = К.КОЛЬОРИ[слово]["uk"]
                очікувана = f"{колір[:-2]}е пальто" if колір[-2:] == "ий" else (
                    f"{колір[:-2]}є пальто" if колір[-2:] == "ій" else f"пальто {колір}")
                self.assertEqual(очікувана, назва(р)["н"])
                self.assertEqual(tuple(К.КОЛЬОРИ[слово]["lab"]), р.поля["колір"].значення["lab"])

    def test_річ_доходить_до_правил_і_назви(self):
        р = річ(СУКНЯ)
        self.assertEqual(((), "сукня", "An item."), (р.збої, р.слот, р.опис))
        self.assertEqual("молочна сукня", назва(р)["н"])
        self.assertEqual("smart–very_smart", р.код["dressiness"].значення)
        self.assertEqual("mid_calf", р.код["length"].значення)
        self.assertEqual("waist", р.код["exposure"].значення["back_depth"])
        self.assertEqual({"sequins", "slit"}, {д["what"] for д in р.код["details"].значення})
        self.assertEqual("free", р.код["stride_room"].значення)
        self.assertEqual("none", р.код["print"].значення)

    def test_слова_крамниці_є_в_запиті_лише_коли_вони_є(self):
        запит = К.запит_картки("Briefs.", крамниця={"name": "Плавки Goa", "text": None})
        self.assertIn('{"name": "Плавки Goa"}', запит)
        self.assertIn("\nshop_season (any)", запит)
        for слово in ("what the shop says", "\nshop_season (any)"):
            self.assertNotIn(слово, К.запит_картки("Briefs."))

    def test_колір_біля_обличчя_названо_частиною(self):
        кольори = [{"name": "black", "share": 0.6, "on": "body", "at_neck": False},
                   {"name": "cream", "share": 0.4, "on": "body", "at_neck": True}]
        for один, чекаємо in ((False, [None, "collar"]), (True, [None])):
            with self.subTest(один=один):
                р = річ({**відповідь("dress", "dress"), "colours": кольори[:1] if один else кольори})
                self.assertEqual((), р.збої)
                self.assertEqual(чекаємо, [м.get("part") for м in р.код["colour_placements"].значення])

    def test_пояс_і_ручка_мають_своє_місце_кольору(self):
        for place, kind, місце in (("dress", "dress", "belt"), ("bag", "bag", "handle")):
            with self.subTest(місце=місце):
                р = річ({**відповідь(place, kind), "colours": [{"name": "cream", "share": 0.9, "on": "body"},
                                                               {"name": "black", "share": 0.1, "on": місце}]})
                self.assertEqual((), р.збої)
                self.assertEqual([("ground", None), ("detail", місце)],
                                 [(м["role"], м.get("part")) for м in р.код["colour_placements"].значення])
                self.assertIsNone(під_день.відмова(р, {"колір": ["black"]}))
                self.assertEqual("колір", під_день.відмова(р, {"колір": ["cream"]}))

    def test_її_відмова_бачить_сумнів_голі_плечі_й_не_головний_колір_тла(self):
        верх_чорний = [{"name": "cream", "share": 0.7, "on": "body"}, {"name": "black", "share": 0.3, "on": "body"}]
        рисунок = [{"name": "cream", "share": 0.7, "on": "body"}, {"name": "black", "share": 0.3, "on": "pattern"}]
        двічі = [{"name": "black", "share": 0.5, "on": "body"}, {"name": "cream", "share": 0.3, "on": "body"},
                 {"name": "black", "share": 0.2, "on": "trim"}]
        великий = {"print_motif": ["floral"], "print_scale": ["medium", "large"]}
        for відмова, поля, знято in (
                ({"зона": ["neckline"]}, {"neckline_depth": ["collarbone", "bust"]}, "зона"),
                ({"зона": ["neckline"]}, {"neckline_depth": "collarbone"}, None),
                ({"зона": ["shoulders"]}, {"sleeve_length": "strapless", "neckline_shape": "straight"}, "зона"),
                ({"зона": ["belly"]}, {"length": ["underbust", "waist"]}, "зона"),
                ({"ознака": ["large_print"]}, великий, "принт"),
                ({"колір": ["black"]}, {"colours": верх_чорний}, "колір"),
                ({"колір": ["black"]}, {"colours": рисунок}, None),
                ({"колір": ["black"]}, {"colours": двічі}, "колір")):
            with self.subTest(відмова=відмова, поля=поля):
                р = річ({**відповідь("top", "top"), **поля})
                self.assertEqual(((), знято), (р.збої, під_день.відмова(р, відмова)))

    def test_вид_двох_місць_і_вид_власним_словом_беруть_місце_з_відповіді(self):
        for place, kind, місце in (("bracelet", "chain", "браслет"), ("collar_necklace", "chain", "кольє"),
                                   ("scarf", "shawl", "шарф"), ("top", "skirt", "низ")):
            with self.subTest(place=place, kind=kind):
                self.assertEqual(місце, річ(відповідь(place, kind)).слот)

    def test_підбор_на_око_має_форму_й_висоту(self):
        р = річ(відповідь("shoes", "shoes", heel_cm=[8, 9], heel_thickness="thin", heel_profile="tapered",
                          toe_contour="pointed", toe_opening="closed", heel_back="closed"))
        self.assertEqual(("stiletto", "pointed", "pumps"),
                         tuple(р.код[п].значення for п in ("heel_shape", "toe_shape", "nickname")))
        self.assertEqual((8, 9), р.код["heel_cm"].межі)

    def test_комплект_має_відповіді_на_кожен_одяг(self):
        спільне = {"fabric_type": "suiting", "dressiness": ["neat", "smart"]}
        р = річ(відповідь("outerwear", "jacket", "navy", **спільне),
                відповідь("bottom", "trousers", "navy", length="ankle", **{**спільне, "dressiness": ["formal"]}))
        self.assertEqual(("комплект", "suit", "neat–formal"),
                         (р.слот, р.код["nickname"].значення, р.код["dressiness"].значення))
        self.assertEqual(["верхній_шар", "низ"], [ч.слот for ч in частини(р)])
        self.assertEqual("ankle", частини(р)[1].код["length"].значення)

    def test_без_речі_кольору_чи_відповіді_запису_нема(self):
        без_довжини = {к: в for к, в in СУКНЯ.items() if к != "length"}
        без_каблука = {к: в for к, в in СУКНЯ.items() if к != "heel_thickness"}
        for зіпсоване in ("no", "{}", {"items": []}, *({"items": [{**СУКНЯ, **зміна}]} for зміна in (
                {"place": "somewhere"}, {"kind": 0}, {"colours": []}, {"colours": [{"name": "moon", "share": 1}]})),
                {"items": [без_довжини]}):
            with self.subTest(зіпсоване=str(зіпсоване)[:60]), self.assertRaises(ValueError):
                К.прочитати(зіпсоване)
        self.assertTrue(К.прочитати({"items": [без_каблука]}), "каблука в сукні ніхто не питає")
        остання = К.прочитати({"items": [без_довжини]}, остання=True)
        self.assertNotIn("length", остання[0], "більше не питаємо — пропущене невідоме, а річ є")
        свій_колір = К.прочитати({"items": [{**СУКНЯ, "colours": [{"name": "moon", "share": 1}]}]}, остання=True)
        self.assertEqual("moon", свій_колір[0]["colour"][0]["shade"], "назва поза переліком — слово моделі, а річ є")
        with self.assertRaises(ValueError):
            К.прочитати({"items": [{**СУКНЯ, "colours": None}]}, остання=True)

    def test_код_у_зайвій_обгортці_той_самий_код(self):
        for сказано in ("light", ["light"], [{"warmth": "light"}], [["light"]]):
            with self.subTest(сказано=сказано):
                self.assertEqual("light", запис({**СУКНЯ, "warmth": сказано})["код"]["warmth"])

    def test_трикотажна_частина_комплекту_читається(self):
        р = річ(відповідь("top", "pullover", "cream", construction="knit"),
                відповідь("bottom", "skirt", "cream", construction="knit"))
        self.assertEqual((), р.збої)
        self.assertEqual(["stretch", "stretch"], [ч.код["stretch"].значення for ч in частини(р)])

    def test_зі_слів_жінки_решта_може_бути_незнана(self):
        р = річ({"place": "top", "kind": "shirt", "material": "textile"}, зі_слів=True)
        self.assertEqual(((), "сорочка"), (р.збої, назва(р)["н"]))

    def test_гардероб_зберігає_запис_тієї_самої_форми_що_каталог(self):
        записане = запис(СУКНЯ)
        збережене = json.loads(json.dumps(encode(записане)))
        self.assertEqual({"slot", "slot_source", "description", "code", "complete", "from_shop"}, set(збережене))
        self.assertEqual(записане, decode(збережене))


if __name__ == "__main__":
    unittest.main()
