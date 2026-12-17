"""Запис речі з фото (#6058): відповідь моделі про поля, які читають правила, → код запису за погодженим форматом."""
import ast
import inspect
import unittest
from copy import deepcopy

from ядро import запис, запис_з_фото as зф
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ

ЗАПИС = {"місце": "верх", "повний_запис": True, "опис": "A long hoodie.", "крамниця": ["kind"],
         "код": {"kind": "pullover", "thickness": "thick", "fabric_type": "fleece", "length": "hip–mid_thigh",
                 "print": [{"motif": "stripes", "technique": "knitted", "direction": "horizontal"}],
                 "colour": [{"shade": "white", "share": 0.7}, {"shade": "black", "share": 0.3}],
                 "hem_finish": "double-stitched"},
         "свідчення": {"thickness": {"речення": 1}, "dressiness": {"речення": 1}},
         "слова": {"code": {"fabric_type": "fleecy"}}}


def читання(поля, тіло="white", кадри=("yes",)):
    return {"photos": [{"photo": f"{н}.jpg", "shows": к} for н, к in enumerate(кадри)], "item": "Hoodie.",
            "parts": [{"part": "body", "status": "visible"}], "fields": поля,
            "colour": {"body": тіло, "parts": {"cuffs": "black"}}, "notes": ["Side slits."]}


class Відповіді(unittest.TestCase):
    def test_пять_відповідей_поля(self):
        код, слова = зф.код_полів({
            "thickness": {"value": "medium (ordinary shirting or suiting, medium folds)"},
            "length": {"between": ["hip", "mid_thigh"]},
            "sleeve_length": {"not_visible": True},
            "metal_tone": {"absent": True},
            "fabric_type": {"other": "heavy cotton jersey"}}, "верх")
        self.assertEqual(код, {"thickness": "medium", "length": {НЕ_ПЕВНИЙ: ["hip", "mid_thigh"]},
                               "sleeve_length": НЕВІДОМО, "metal_tone": "none", "fabric_type": НЕВІДОМО})
        self.assertEqual(слова, {"fabric_type": "heavy cotton jersey"})

    def test_значення_без_обгортки(self):
        код, слова = зф.код_полів({"fabric_type": [{"value": "denim"}], "fit": "tight",
                                   "construction": ["knit", "jersey"], "thickness": [{"between": ["thin", "medium"]}]},
                                  "низ")
        self.assertEqual((код["fabric_type"], код["fit"], код["thickness"]),
                         ("denim", "tight", {НЕ_ПЕВНИЙ: ["thin", "medium"]}))
        self.assertEqual(код["construction"], ["knit", "jersey"])
        self.assertEqual(слова, {})

    def test_значення_поза_переліком_лишається_словом(self):
        код, слова = зф.код_полів({"fabric_type": {"value": "loopback cotton"}}, "верх")
        self.assertEqual((код, слова), ({"fabric_type": НЕВІДОМО}, {"fabric_type": "loopback cotton"}))

    def test_складені_поля(self):
        код, слова = зф.код_полів({
            "print.motif": {"absent": True}, "print.scale": {"absent": True},
            "details": {"what": {"value": ["slit", "drawstring"]}, "where": {"value": ["side", "hem"]}},
            "neckline": {"shape": {"value": "v"}, "depth": {"between": ["collarbone", "bust"]}}}, "верхній_шар")
        self.assertEqual(код["print"], "none")
        self.assertEqual(код["details"], [{"what": "slit", "where": "side"}, {"what": "drawstring", "where": "hem"}])
        self.assertEqual(код["neckline"], {"shape": "v", "depth": {НЕ_ПЕВНИЙ: ["collarbone", "bust"]}})
        self.assertEqual(слова, {})

    def test_пункт_переліку_зберігає_неназвані_частини(self):
        з_застібкою = {"місце": "верхній_шар", "код": {"kind": "coat", "fastening": [
            {"means": "snaps", "where": "front", "visibility": "concealed"}]}}
        стало = зф.застосувати(з_застібкою, читання({"fastening": [{"means": "snaps", "where": "front"},
                                                                  {"means": "zip", "where": "front"}]}))
        self.assertEqual(стало["код"]["fastening"], [{"means": "snaps", "where": "front", "visibility": "concealed"},
                                                     {"means": "zip", "where": "front"}])

    def test_деталі_парами_й_нерівні_переліки(self):
        пари, _ = зф.код_полів({"details": [{"what": "slit", "where": "side"}, {"what": "pockets", "where": "front"}]},
                               "верх")
        self.assertEqual(пари["details"], [{"what": "slit", "where": "side"}, {"what": "pockets", "where": "front"}])
        self.assertEqual(зф.код_полів({"details": {"absent": True}}, "верх")[0]["details"], "none")
        нерівні, _ = зф.код_полів({"details": {"what": {"value": ["ruffles", "elastic"]},
                                               "where": {"value": ["neckline", "waist", "cuffs"]}}}, "верх")
        self.assertEqual(нерівні["details"], [{"what": "ruffles", "where": НЕВІДОМО},
                                              {"what": "elastic", "where": НЕВІДОМО}])

    def test_одна_ознака_один_код(self):
        """Прогін 17.12-2, ж4: паєтки — `details.what: sequins`, а #6342 дав ще й `fabric_type: sequin_fabric`. Пошук
        за другим кодом не знайшов жодної спідниці з паєтками. Тип тканини не повторює кодів полотна, оздоби, блиску,
        матеріалу й поверхні."""
        сусіди = {к for п in ("construction", "shine", "material", "surface") for к in запис.ПОЛЯ[п]["значення"]["коди"]}
        сусіди |= set(запис.ПОЛЯ["details"]["значення"]["частини"]["what"]["коди"])
        self.assertEqual(set(запис.ПОЛЯ["fabric_type"]["значення"]["коди"]) & сусіди, set())

    def test_переліки_полів_правил_її_слів_і_прізвиська_без_оцінок(self):
        from ядро.договір_розмови import ЧАСТИНИ_ЗАПИСУ
        переліки = зф.переліки("верх")
        self.assertTrue(set(переліки) <= {*запис.поля_правил("верх"), *ЧАСТИНИ_ЗАПИСУ, *запис.ПОЛЯ_ПРІЗВИСЬКА})
        self.assertTrue({п for п in запис.поля_правил("верх") if зф.перелік(п, "верх")} - зф.ОЦІНКИ <= set(переліки))
        self.assertFalse(set(переліки) & зф.ОЦІНКИ)
        self.assertIn("medium (ordinary shirting or suiting, medium folds)", переліки["thickness"])


class Застосувати(unittest.TestCase):
    def test_поля_з_фото_решта_запису_лишається(self):
        було = deepcopy(ЗАПИС)
        стало = зф.застосувати(ЗАПИС, читання({
            "kind": {"value": "blouse"}, "thickness": {"value": "thin"}, "fabric_type": {"other": "loopback"},
            "print": {"motif": {"value": "stripes"}, "scale": {"value": "small"}}}))
        self.assertEqual(ЗАПИС, було)
        код = стало["код"]
        self.assertEqual(код["kind"], "pullover")  # поле крамниці лишається її
        self.assertEqual(стало["з_фото"]["крамниця_інакше"], {"kind": "blouse"})
        self.assertEqual(код["thickness"], "thin")
        self.assertEqual(код["fabric_type"], "fleece")  # слово фото поза переліком не стирає відомого
        self.assertEqual(стало["слова"]["code"], {"fabric_type": "loopback"})
        self.assertEqual(код["print"], [{"motif": "stripes", "technique": "knitted", "direction": "horizontal",
                                         "scale": "small", "contrast": НЕВІДОМО, "placement": НЕВІДОМО}])
        self.assertEqual((код["hem_finish"], стало["опис"]), ("double-stitched", "A long hoodie."))
        self.assertEqual(стало["свідчення"], {"dressiness": {"речення": 1}})
        self.assertEqual(стало["з_фото"]["кадри"], ["yes"])
        self.assertNotIn("kind", стало["з_фото"]["поля"])

    def test_колір_фото_заповнює_запис_без_кольору(self):
        без_кольору = deepcopy(ЗАПИС)
        без_кольору["код"]["colour"] = НЕВІДОМО
        стало = зф.застосувати(без_кольору, читання({}, тіло="light_gray"))
        self.assertEqual(стало["код"]["colour"], [{"shade": "light_gray", "share": 1}])
        self.assertIn("colour", стало["з_фото"]["поля"])

    def test_колір_запису_лишається_інша_родина_в_черзі(self):
        сусідній = зф.застосувати(ЗАПИС, читання({}, тіло="yellowish_white"))
        self.assertEqual(сусідній["код"]["colour"], ЗАПИС["код"]["colour"])
        self.assertNotIn("колір_інакше", сусідній["з_фото"])
        інша = зф.застосувати(ЗАПИС, читання({}, тіло="moderate_red"))
        self.assertEqual(інша["код"]["colour"], ЗАПИС["код"]["colour"])
        self.assertEqual(інша["з_фото"]["колір_інакше"], "moderate_red")
        self.assertEqual(інша["з_фото"]["колір"], {"тіло": "moderate_red", "частини": {"cuffs": "black"}})

    def test_колір_не_того_варіанта_не_береться(self):
        стало = зф.застосувати(ЗАПИС, читання({"thickness": {"value": "thin"}}, тіло="red", кадри=("not_sure",)))
        self.assertEqual(стало["код"]["colour"], ЗАПИС["код"]["colour"])
        self.assertEqual(стало["код"]["thickness"], "thin")
        self.assertNotIn("колір_інакше", стало["з_фото"])

    def test_жоден_кадр_не_про_ціль(self):
        стало = зф.застосувати(ЗАПИС, читання({"thickness": {"value": "thin"}}, кадри=("other_item", "other_colour")))
        self.assertEqual(стало, ЗАПИС)

    def test_невидиме_на_фото_не_стирає_відомого(self):
        чоботи = {"місце": "взуття", "код": {"kind": "boots", "insulation": {"degree": "warm", "filling": "fur"},
                                            "tread": "lug", "material": "leather"}}
        стало = зф.застосувати(чоботи, читання({
            "insulation": {"degree": {"not_visible": True}, "filling": {"not_visible": True}},
            "tread": {"other": "zigzag"}, "material": {"value": "leather"}}))
        self.assertEqual(стало["код"]["insulation"], {"degree": "warm", "filling": "fur"})
        self.assertEqual(стало["код"]["tread"], "lug")
        self.assertEqual(стало["слова"]["code"]["tread"], "zigzag")
        self.assertNotIn("insulation", стало["з_фото"]["поля"])
        частково = зф.застосувати(чоботи, читання({
            "insulation": {"degree": {"not_visible": True}, "filling": {"value": "wool"}}}))
        self.assertEqual(частково["код"]["insulation"], {"degree": "warm", "filling": "wool"})

    def test_відкритий_носок_та_сама_проєкція(self):
        сандалі = {"місце": "взуття", "код": {"kind": "sandals", "toe_opening": "open", "toe_shape": "open"},
                   "крамниця": ["kind"]}
        стало = зф.застосувати(сандалі, читання({"toe_shape": {"value": "square (straight end)"}}))
        self.assertEqual((стало["код"]["toe_shape"], стало["код"]["toe_contour"]), ("open", "square"))

    def test_прізвисько_з_полів_фото(self):
        лосини = {"місце": "низ", "код": {"kind": "trousers", "fit": "regular", "construction": "woven",
                                         "nickname": "jeans"}, "крамниця": ["kind"]}
        стало = зф.застосувати(лосини, читання({"fit": {"value": "tight"}, "construction": {"value": "jersey"}}))
        self.assertEqual(стало["код"]["nickname"], "leggings")
        вязані = зф.застосувати(лосини, читання({"fit": {"value": "tight"}, "construction": {"value": "knit"}}))
        self.assertEqual(вязані["код"]["nickname"], "leggings")  # в'язані тісні штани — теж лосини
        self.assertIn("fit", зф.переліки("низ"))
        self.assertIn("sheerness", зф.переліки("низ"))

    def test_поля_прізвиська_ті_що_читають_умови(self):
        дерево = ast.parse(inspect.getsource(запис._умови_прізвиська))
        поля = {в.args[1].value for в in ast.walk(дерево) if isinstance(в, ast.Call) and isinstance(в.func, ast.Name)
                and в.func.id in ("_зн", "_є") and len(в.args) > 1 and isinstance(в.args[1], ast.Constant)}
        поля |= {"heel_cm"} if any(isinstance(в, ast.Name) and в.id == "_каблук" for в in ast.walk(дерево)) else set()
        self.assertEqual(set(запис.ПОЛЯ_ПРІЗВИСЬКА), поля)

    def test_правила_читають_запис_з_фото(self):
        стало = зф.застосувати(ЗАПИС, читання({"length": {"between": ["hip", "mid_thigh"]},
                                               "thickness": {"value": "thin"}}))
        факти = запис.факти(стало)
        self.assertEqual((факти["length"].значення, факти["length"].межі), (НЕ_ПЕВНИЙ, ("hip", "mid_thigh")))
        self.assertEqual((факти["thickness"].значення, факти["thickness"].джерело), ("thin", "фото"))
        self.assertEqual(факти["kind"].джерело, "крамниця")

if __name__ == "__main__":
    unittest.main()
