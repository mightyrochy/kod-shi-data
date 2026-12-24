"""Картка речі: запит із кодбука й читання відповіді."""
import json
import unittest

from ядро import запис as З, картка_речі as К, записи_речей
from ядро.item_record import decode, encode
from ядро.річ import читати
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

    def test_власне_слово_моделі_лишається_в_записі(self):
        записане = запис(СУКНЯ)
        self.assertEqual("just above the bust", записане["код"]["neckline"]["depth"])
        self.assertIn("for a garden party", записане["код"]["purpose"])

    def test_слова_крамниці_є_в_запиті_лише_коли_вони_є(self):
        запит = К.запит_картки("Briefs.", крамниця={"name": "Плавки Goa", "text": None})
        self.assertIn('{"name": "Плавки Goa"}', запит)
        self.assertIn("\nshop_season (any)", запит)
        for слово in ("what the shop says", "\nshop_season (any)"):
            self.assertNotIn(слово, К.запит_картки("Briefs."))

    def test_вид_двох_місць_і_вид_власним_словом_беруть_місце_з_відповіді(self):
        for place, kind, місце in (("bracelet", "chain", "браслет"), ("collar_necklace", "chain", "кольє"),
                                   ("scarf", "shawl", "шарф"), ("top", "skirt", "низ")):
            with self.subTest(place=place, kind=kind):
                self.assertEqual(місце, річ(відповідь(place, kind)).слот)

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

    def test_гардероб_зберігає_запис_тієї_самої_форми_що_каталог(self):
        записане = запис(СУКНЯ)
        збережене = json.loads(json.dumps(encode(записане)))
        self.assertEqual({"slot", "slot_source", "description", "code", "complete", "from_shop"}, set(збережене))
        self.assertEqual(записане, decode(збережене))


if __name__ == "__main__":
    unittest.main()
