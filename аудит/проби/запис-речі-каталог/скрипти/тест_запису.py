"""Записаний вхід проходу каталогу. Команда: python3 аудит/проби/запис-речі-каталог/скрипти/тест_запису.py."""
import gzip
import json
from pathlib import Path
import re
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import прохід_каталог as прохід


class ЗапитЗапису(unittest.TestCase):
    def test_першими_йдуть_ознаки_групи_а(self):
        """Спільна картка починається з властивостей добору й записує їх без втрати."""
        початкові = (
            "warmth", "water_protection", "water_resistance", "purpose", "shop_occasion", "dressiness",
            "shoe_height", "tread", "tread_direction", "tread_depth", "sole_stiffness", "material",
            "pile_height_mm", "construction", "knit_gauge", "exposure", "fabric_type",
        )
        код = {"kind": "boots", "warmth": "medium–warm", "water_protection": "water_repellent", "water_resistance": "unknown",
               "purpose": ["everyday"], "shoe_height": "below_knee", "tread": "lug", "tread_direction": "crosswise grooves",
               "tread_depth": "deep grooves", "sole_stiffness": "flexible forefoot", "material": "suede", "pile_height_mm": 1.5,
               "construction": "knit", "knit_gauge": "coarse", "exposure": {"cutout_where": "outer ankle"}, "fabric_type": "canvas"}
        виклики = []

        def модель(системний, текст, фото):
            виклики.append(системний)
            return json.dumps({"code": код})

        запис = прохід.З.записати("взуття", "Чоботи", (b"jpeg",), модель)
        системний, = виклики
        поля = re.findall(r"^### ([a-z_]+) \(", системний, re.M)
        self.assertEqual(поля[:len(початкові)], list(початкові))
        self.assertIn("where the top edge of the shaft sits on the leg", системний)
        self.assertIn("the least dressy and most dressy outfits", системний)
        self.assertNotIn("a cocktail dress", системний)
        self.assertIn("~1–3 cm", системний)
        очікуваний = {**код, "water_resistance": прохід.З.НЕВІДОМО}
        self.assertEqual({п: запис["код"][п] for п in код}, очікуваний)
        self.assertEqual(запис["збої"], [])

    def test_ошатність_записує_широкий_проміжок_і_його_підставу(self):
        """Картка просить обидва краї й свідчення, а запис приймає їх для речі та частин."""
        основа = "Matte fabric, a clean cut, restrained embroidery."
        частини = [{"kind": "shirt", "dressiness": "everyday–formal", "dressiness_basis": основа},
                   {"kind": "trousers", "dressiness": "neat–neat", "dressiness_basis": "A clean line and no embellishment."}]
        код = {"kind": "set", "dressiness": "everyday–formal", "dressiness_basis": основа, "parts": частини}
        підказки = []

        def модель(системний, текст, фото):
            підказки.append(системний)
            return json.dumps({"code": код})

        запис = прохід.З.записати(None, "Комплект", (b"jpeg",), модель)
        підказка, = підказки
        self.assertIn("Use as many rungs as the item can be worn in", підказка)
        self.assertIn("fabric, cut and embellishment", підказка)
        self.assertNotIn("two neighbouring steps give the range", підказка)
        self.assertEqual((запис["код"]["dressiness"], запис["код"]["dressiness_basis"]), ("everyday–formal", основа))
        self.assertEqual([(ч["dressiness"], ч["dressiness_basis"]) for ч in запис["код"]["parts"]],
                         [("everyday–formal", основа), ("neat", "A clean line and no embellishment.")])
        self.assertEqual(запис["збої"], [])

    def test_одна_повна_картка_попри_розділ_каталогу(self):
        """Запит і місце запису для одного офера за різних місць каталогу."""
        корінь = Path(прохід.П.КОРІНЬ)
        фікстура = корінь / "джерела/ядро/тести/фікстури/запис_два_проходи.json"
        відповідь = json.loads(фікстура.read_text(encoding="utf-8"))["відповіді"][0]
        with gzip.open(корінь / "каталог_записи_v1.jsonl.gz", "rt", encoding="utf-8") as файл:
            офер = next(р for л in файл if (р := json.loads(л)).get("ід") == "ж-00047")

        виклики = []
        записи = []

        def модель(системний, текст, фото, _облік):
            виклики.append((системний, текст, tuple(фото)))
            return відповідь

        with (patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
              patch.object(прохід, "виклик_моста", side_effect=модель)):
            for місце in ("низ", "взуття", "верхній_шар"):
                картка, відбиток = прохід.П.картка(офер, місце)
                записи.append(прохід.обробити({"ід": офер["ід"], "слот": місце}, картка, відбиток))

        self.assertEqual(len(виклики), 3)
        self.assertEqual(len(set(виклики)), 1)
        системний, текст, _ = виклики[0]
        self.assertNotIn("розділ крамниці:", текст)
        self.assertNotIn("Категорії:", текст)
        поля = set(re.findall(r"^### ([a-z_]+) \(", системний, re.M))
        self.assertEqual(поля, set(прохід.З.ПОЛЯ) - set(прохід.З.ВИВЕДЕНІ))
        self.assertLessEqual({"warmth", "water_protection", "purpose", "other_observations"}, поля)
        self.assertIn("use your own words", системний)
        self.assertNotIn("Only for:", системний)
        self.assertEqual([р["запис"]["місце"] for р in записи], ["верх", "верх", "верхній_шар"])

    def test_група_б_записує_слова_моделі_й_свідчення(self):
        """Вільні властивості й новий стильовий термін доходять до запису."""
        код = {"kind": "shirt", "shoulder_seam": "intentionally dropped on the left", "fit_zones": "loose at the waist",
               "dressiness_basis": "matte fabric, clean cut, no embellishment", "care": "wash cold, line dry",
               "colour_regions": "blue ground and pale cuff edging", "colour_evidence": "cuff colour seen in the first frame",
               "register": [{"style": "minimalism", "confidence": "high"}, {"style": "gallery casual", "confidence": "medium"}]}
        підказки = []

        def модель(системний, текст, фото):
            підказки.append(системний)
            return json.dumps({"code": код})

        запис = прохід.З.записати("верх", "Сорочка", (b"jpeg",), модель)
        підказка, = підказки
        поля = set(re.findall(r"^### ([a-z_]+) \(", підказка, re.M))
        self.assertLessEqual({"shoulder_seam", "volume_zones", "fit_zones", "closure_point", "stride_room",
                              "hold_security", "hem_finish", "dressiness_basis", "breathability", "care", "colour_regions",
                              "colour_evidence", "uniform_status", "sole_construction", "resoleable", "denier", "lens_use",
                              "frame_shape", "condition", "register"}, поля)
        self.assertEqual({п: запис["код"][п] for п in код}, код)
        self.assertIn("care", запис["крамниця"])
        self.assertEqual(запис["збої"], [])

    def test_групи_в_і_г_дають_частини_полів_і_підказки(self):
        """Нові ознаки крою, рисунка й мірок доповнюють давні значення."""
        код = {"kind": "jacket", "collar": "lapels", "lapel_type": "notch", "structure": "semi_rigid", "drape": "crisp",
               "surface": "grained", "surface_prominence": "distinct", "surface_zone": ["front", "sleeves"],
               "details": [{"what": "bias", "where": "hip"}], "pockets": [{"kind": "patch", "where": "thigh", "size": "12 by 8 cm"}],
               "print": [{"motif": "ukrainian_ethno", "scale": "small", "motif_size_cm": 2, "repeat_cm": 5,
                          "density": "open", "geometry": "angles", "where": "back"}],
               "insulation": {"degree": "light", "filling": "down", "fill_power": 650, "fill_weight_g": 90, "loft_cm": 2},
               "settings": [{"what": "coloured_stone", "transparency": "translucent"}],
               "hardware_tones": [{"part": "buttons", "tone": "white"}], "metal_tone": "white",
               "shop_measurements": [{"what": "adjust_range", "value": 60, "to_value": 84, "from": "buckle",
                                      "to": "working hole", "method": "laid flat", "tolerance": "±1 cm"}]}
        підказки = []

        def модель(системний, текст, фото):
            підказки.append(системний)
            return json.dumps({"code": код})

        запис = прохід.З.записати("верхній_шар", "Жакет", (b"jpeg",), модель)
        підказка, = підказки
        for вказівка in ("shell and lining in fiber", "model_height and model_size", "measurement with its reference points",
                         "heel_back, vamp and shoe_straps", "belt_width and", "with brim for headwear", "fastening.means"):
            with self.subTest(вказівка=вказівка):
                self.assertIn(вказівка, підказка)
        self.assertIn("repeat_cm", підказка)
        self.assertEqual({п: запис["код"][п] for п in код}, код)
        self.assertEqual(запис["збої"], [])
        хустинка = прохід.З.записати(None, "Нагрудна хустинка", (b"jpeg",),
                                     lambda *_: '{"code":{"kind":"pocket_square"}}')
        self.assertEqual(хустинка["код"]["kind"], "pocket_square")


class ПовнийЗапис(unittest.TestCase):
    def test_частини_комплекту_зберігають_поля_й_відсутність(self):
        """Дві частини комплекту лишаються в записі, коли деякі поля до них не застосовуються."""
        частини = [{"kind": "shirt", "heel_cm": "none", "warmth": "light", "length": "hip",
                    "fit": "very_baggy", "fiber": [{"fiber": "metallic yarn", "share": 12}]},
                   {"kind": "trousers", "sleeve_length": "none", "warmth": "medium", "length": "ankle"}]
        відповідь = json.dumps({"code": {"kind": "set", "parts": частини}})
        р = прохід.З.записати(None, "Сорочка і штани", (b"jpeg",), lambda *_: відповідь)
        self.assertEqual(р["місце"], "комплект")
        self.assertEqual(р["код"]["parts"], [{"slot": "верх", **частини[0]}, {"slot": "низ", **частини[1]}])
        self.assertEqual(р["збої"], [])

    def test_журнал_і_частина_зберігають_усі_відповіді(self):
        """Перша хибна й наступна коректна відповідь відновлюються цілком із файлів проходу."""
        код = {"kind": "shirt", "material": "seersucker", "details": [{"what": "laser-cut perforations"}]}
        слова = {"material": "embossed cotton"}
        відповідь = json.dumps({"code": код, "shop_says": слова}, ensure_ascii=False)
        сирі = ["  Не JSON\n", f"  ```json\n{відповідь}\n```\nХвіст відповіді\n  "]
        офер = {"ід": "ж-запис", "назва": "Сорочка", "параметри": [], "кадри": ["https://example.com/кадр.jpg"]}
        позиція = {"ід": офер["ід"], "ід_v1": офер["ід"], "слот": "верх", "фото_рядка": офер["кадри"]}

        with tempfile.TemporaryDirectory(prefix="запис-речі-") as тека:
            стан = Path(тека)
            гілка = стан / "гілка"
            (гілка / "частини").mkdir(parents=True)
            арг = ["прохід_каталог.py", "--стан", тека, "--гілка-стану", "тест", "--паралельно", "1"]
            with (patch.object(sys, "argv", арг),
                  patch.multiple(прохід.П, рядки_каталогу=lambda: [], v1=lambda: {офер["ід"]: офер},
                                 пул=lambda *_: ([позиція], {})),
                  patch.object(прохід, "гілка_стану", return_value=(str(гілка), True)),
                  patch.object(прохід, "git", return_value=SimpleNamespace(returncode=0)),
                  patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
                  patch.object(прохід, "виклик_моста", side_effect=сирі)):
                self.assertEqual(прохід.головна(), 0)

            рядок = json.loads((стан / "журнал.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(list(прохід.прочитати_частини(str(гілка))), [рядок])
        self.assertEqual(рядок["сирі_відповіді"], сирі)
        self.assertEqual(рядок["статус"], "ok")
        self.assertEqual(рядок["запис"]["код"]["material"], код["material"])
        self.assertEqual(рядок["запис"]["код"]["details"], код["details"])
        self.assertEqual(рядок["запис"]["крамниця_каже"], слова)

    def test_відповідь_до_зупинки_лишається_в_рядку_журналу(self):
        """До причини зупинки додається відповідь, яку вже встиг одержати прохід."""
        офер = {"ід": "ж-стоп", "слот": "верх"}
        картка = {"місце": None, "слова": "Сорочка", "таблиця": None, "кадри": ["https://example.com/кадр.jpg"]}
        сире = "  Не JSON\n"
        with (patch.object(прохід, "взяти_кадр", return_value=(b"jpeg", None)),
              patch.object(прохід, "виклик_моста", side_effect=[сире, прохід.Зупинка(4, "тестова зупинка")])):
            рядок = прохід.обробити(офер, картка, "відбиток")
        self.assertEqual(рядок["статус"], "збій")
        self.assertEqual(рядок["стоп"], {"код": 4, "текст": "тестова зупинка"})
        self.assertEqual(рядок["сирі_відповіді"], [сире])


if __name__ == "__main__":
    unittest.main()
