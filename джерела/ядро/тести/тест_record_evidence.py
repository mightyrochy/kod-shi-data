"""The second answer must survive the same reader as the first one."""
import json
import unittest

from міст_річ import річ_з_фото as bridge
from ядро import запис as records, річ as items
from ядро.item_record import encode


def wardrobe(first, second=None, slot="shoes"):
    request = {"опис_фото": "факти", "опис_речі": "An item.", "місце_речі": slot,
               "відповідь_моделі": json.dumps({"code": first})}
    if second is not None:
        request["відповідь_дочитування"] = json.dumps({"code": second})
    return json.loads(bridge(request))


def read(record):
    return items.читати({"id": "test", "слот": record["місце"], "фото": ["test.jpg"], "мітки_речі": encode(record)})


class RecordEvidence(unittest.TestCase):
    def test_unreadable_answer(self):
        first = {"kind": "dress", "thickness": "thin–medium", "print": "none"}
        fields = wardrobe(first, slot="dress")["дочитати"]["поля"]
        self.assertIn("thickness", fields)
        self.assertNotIn("print", fields)
        second = {"thickness": "medium", "print": "stripes", "fabric_type": "unregistered"}
        response = wardrobe(first, second, "dress")
        self.assertNotIn("дочитати", response)
        record = response["мітки_речі"]
        self.assertEqual(record["code"]["thickness"], "medium")
        self.assertEqual(record["code"]["print"], "none")
        self.assertNotIn("fabric_type", record["code"])
        self.assertEqual(record["raw"]["code"]["thickness"], "thin–medium")
        self.assertEqual(record["raw"]["retry"]["fabric_type"], "unregistered")

    def test_source_moves_with_answer(self):
        def parse(code, **data):
            return records.з_опису("A coat.", json.dumps(dict(data, code=code)), "верхній_шар", картка=True)

        first = parse({"kind": "coat", "front_closure": "unknown"}, from_shop=["front_closure"])
        second = parse({"front_closure": "single_breasted", "lining": "none"},
                       shop_says={"front_closure": "double_breasted"}, from_shop=["lining"],
                       why={"lining": "Explicitly unlined."})
        merged = records.дописати(first, second, ("front_closure", "lining"))
        self.assertEqual(merged["крамниця"], ["lining"])
        self.assertEqual(merged["причини"], {"lining": "Explicitly unlined."})
        facts = read(merged).код
        self.assertEqual(facts["lining"].джерело, "крамниця")
        self.assertEqual(facts["front_closure"].межі, ("single_breasted", "double_breasted"))

    def test_material_is_visual_in_every_form(self):
        for value in ("leather", ["leather", "leather"], {"uncertain": ["leather", "leather"]},
                      {"value": "leather", "exact": "cowhide"}, {"type": "leather"}):
            for retry in (False, True):
                with self.subTest(value=value, retry=retry):
                    code = {"kind": "boots", "material": value}
                    record = wardrobe({"kind": "boots"}, code) if retry else wardrobe(code)
                    self.assertEqual(record["мітки_речі"]["code"]["material"],
                                     {"uncertain": ["leather", "faux_leather"]})

    def test_exact_word(self):
        value = {"value": "smooth", "exact": "slick rubber"}
        first = records.з_опису("Boots.", json.dumps({"code": {"kind": "boots", "tread": value}}), "взуття")
        self.assertEqual(read(first).код["tread"].значення, "smooth")
        self.assertEqual(encode(first)["raw"]["code"]["tread"], value)

    def test_match_components_by_identity(self):
        pattern = [{"motif": "stripes", "scale": "large"}, {"motif": "floral", "scale": "small"}]
        first = {"kind": "shirt", "print": pattern}
        self.assertIn("print", wardrobe(first, slot="top")["дочитати"]["поля"])
        second = {"print": [{"motif": "floral", "contrast": "tonal"},
                            {"motif": "stripes", "contrast": "high", "scale": "large", "repeat_cm": 3}]}
        result = wardrobe(first, second, "top")["мітки_речі"]["code"]
        self.assertEqual(result["print"], [dict(pattern[0], contrast="high"), dict(pattern[1], contrast="tonal")])
        for ambiguous in ([*pattern, {"motif": "stripes", "where": "collar"}],
                          [{"motif": "stripes", "scale": "small"}]):
            result = wardrobe(dict(first, print=ambiguous), second, "top")["мітки_речі"]["code"]
            self.assertNotIn("contrast", result["print"][0])

    def test_no_photo_measurements(self):
        field = {"motif": "stripes", "stripe_width_cm": 1, "scale": "large"}
        photo = wardrobe({"kind": "shirt", "print": [field]}, slot="top")["мітки_речі"]
        self.assertNotIn("stripe_width_cm", photo["code"]["print"][0])
        shop = records.з_опису("Shirt.", json.dumps({"code": {"print": [field]}, "from_shop": ["print"]}),
                                "верх", картка=True)
        self.assertEqual(shop["код"]["print"][0], field)

    def test_hem_belongs_to_the_piece(self):
        # ж-04758@vmma.com.ua. The saved replies referred to two different garments.
        first = {"kind": "set", "length": "waist–above_hip",
                 "parts": [{"kind": "jacket"}, {"kind": "trousers"}]}
        second = {"length": "ankle", "parts": [{"kind": "trousers", "length": "ankle"},
                                                 {"kind": "jacket", "length": "waist"}]}
        request = wardrobe(first, slot="set")["дочитати"]
        self.assertNotIn("length", request["поля"])
        self.assertIn("parts", request["поля"])
        self.assertIn("part_fields", request["промпт"])
        record = wardrobe(first, second, "set")["мітки_речі"]
        self.assertNotIn("length", record["code"])
        self.assertEqual(record["raw"]["code"]["length"], "waist–above_hip")
        self.assertEqual([part["length"] for part in record["code"]["parts"]], ["waist", "ankle"])
        first["parts"].append({"kind": "jacket"})
        parts = wardrobe(first, second, "set")["мітки_речі"]["code"]["parts"]
        self.assertNotIn("length", parts[0])
        self.assertEqual(parts[1]["length"], "ankle")

    def test_real_shop_measurement_including_zero(self):
        first = json.dumps({"code": {"kind": "boots", "heel_cm": 0}, "from_shop": ["heel_cm"]})
        retry = json.dumps({"code": {"heel_cm": 7, "tread": "ridged"}, "from_shop": ["heel_cm", "tread"]})
        record, pending = records.record_description("Boots.", first, "взуття", shop=True, retry=retry)
        self.assertEqual(pending, ())
        self.assertEqual(record["код"]["heel_cm"], 0)
        self.assertEqual(read(record).код["tread"].джерело, "крамниця")

    def test_shop_available_does_not_make_a_photo_a_shop_fact(self):
        code = {"kind": "boots", "heel_cm": 6, "material": "leather", "insulation": {"filling": "fur"}}
        record, pending = records.record_description("Leather-like boots.", json.dumps({"code": code}),
                                                     "взуття", shop=True)
        self.assertNotIn("heel_cm", record["код"])
        self.assertEqual(record["слова"]["code"]["heel_cm"], 6)
        self.assertNotIn("insulation", record["код"])
        self.assertIn("insulation", pending)
        self.assertEqual(record["код"]["material"], {records.НЕ_ПЕВНИЙ: ["leather", "faux_leather"]})
        retry = json.dumps({"code": code, "from_shop": ["heel_cm", "material", "insulation"]})
        known, _ = records.record_description("Leather-like boots.", retry, "взуття", shop=True)
        self.assertEqual(read(known).код["material"].значення, "leather")
        self.assertEqual(read(known).код["heel_cm"].значення, 6)

    def test_update_dependencies_when_combining_evidence(self):
        first = {"kind": "boots", "water_protection": "waterproof"}
        record = wardrobe(first, {"heel_opening": "open"})["мітки_речі"]
        self.assertEqual(record["code"]["water_protection"], "not_protected")

    def test_alternative_cannot_turn_into_certainty(self):
        first = {"kind": "shirt", "fabric_type": {"uncertain": ["satin", "viscose"]}}
        record = wardrobe(first, {"fabric_type": "satin"}, "top")["мітки_речі"]
        self.assertNotEqual(record["code"]["fabric_type"], "satin")

    def test_explicit_unobservable_is_not_an_omission(self):
        fields = records.поля_правил("верх")
        first = dict.fromkeys(fields, "unknown")
        first.update(kind="shirt", colour_name="white", colour=[{"shade": "white"}])
        self.assertNotIn("дочитати", wardrobe(first, slot="top"))
        del first["length"]
        request = wardrobe(first, slot="top")["дочитати"]
        self.assertEqual(request["поля"], ["length"])
        first["length"] = "above_waist"
        self.assertEqual(wardrobe(first, slot="top")["дочитати"]["поля"], ["length"])

    def test_do_not_retry_optional_details_alone(self):
        first = dict.fromkeys(records.поля_правил("верх"), "unknown")
        first.update(kind="shirt", details=[{"what": "pockets"}])
        self.assertNotIn("дочитати", wardrobe(first, slot="top"))
