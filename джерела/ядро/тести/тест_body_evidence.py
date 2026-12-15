"""Flat and worn garments share a description path but support different observations."""
import json
import unittest

from міст_річ import річ_з_фото as bridge
from ядро import річ as items, знання as knowledge, ситуація as situation
from ядро.правила_речі.основа import положення as positions
from ядро.поняття import НазванаРіч as Named, Ситуація as Scenario

DESCRIPTION = "Emerald green dress with a round neckline, long sleeves and a straight hem."
ANSWER = {"kind": "dress", "sleeve_length": "wrist", "length": "midi", "fit": "regular",
          "neckline": {"shape": "round"}, "silhouette": "straight"}


def vision(**fields):
    item = dict(photo="f1", slot="dress", kind="dress_generic", description=DESCRIPTION, **fields)
    reply = bridge({"опис_фото": "відповідь", "фото": [{"ід": "f1"}],
                    "відповідь_моделі": json.dumps({"items": [item]})})
    return json.loads(reply)["речі_з_фото"][0]


def facts(evidence, answer=ANSWER, retry=None, slot="dress"):
    request = {"опис_фото": "факти", "опис_речі": DESCRIPTION, "місце_речі": slot,
               "body_evidence": evidence, "відповідь_моделі": json.dumps({"code": answer})}
    if retry is not None:
        request["відповідь_дочитування"] = json.dumps({"code": retry})
    return json.loads(bridge(request))


class BodyEvidence(unittest.TestCase):
    def test_hanging_dress(self):
        photo = vision(body_evidence=[])
        result = facts(photo["body_evidence"])
        record = result["мітки_речі"]
        self.assertEqual(record["raw"]["body_evidence"], [])
        self.assertEqual(record["description"], DESCRIPTION)
        self.assertEqual(record["code"]["neckline"]["shape"], "round")
        self.assertEqual(record["code"]["silhouette"], "straight")
        for field in ("length", "fit", "sleeve_length"):
            self.assertEqual(record["code"][field], "unknown")
            self.assertEqual(record["raw"]["code"][field], ANSWER[field])
            self.assertNotIn(field, result["дочитати"]["поля"])
        photo["мітки_речі"] = record
        item = items.з_фото(photo)
        self.assertEqual(positions(item, "length"), ())
        caption = knowledge.опис_закріпленої(item)
        self.assertEqual(caption["description"], DESCRIPTION)
        self.assertCountEqual(caption["unverified_in_photos"], ["hem_position", "sleeve_endpoint", "fit"])

    def test_only_the_observed_landmarks(self):
        photo = vision(body_evidence=["cuff", "guess", "fit", "fit"])
        self.assertCountEqual(photo["body_evidence"], ["cuff", "fit"])
        record = facts(photo["body_evidence"])["мітки_речі"]
        self.assertEqual(record["code"]["length"], "unknown")
        self.assertEqual(record["code"]["sleeve_length"], "wrist")
        self.assertEqual(record["code"]["fit"], "regular")
        self.assertEqual(facts(["hem"])["мітки_речі"]["code"]["length"], "below_knee–mid_calf")

    def test_missing_or_malformed_vision_cannot_authorize_a_guess(self):
        for data in ({}, {"body_evidence": "hem"}, {"body_evidence": [None, {}, "yes"]}):
            self.assertEqual(vision(**data)["body_evidence"], [])

    def test_reference_scope(self):
        evidence = ["hem", "cuff", "fit"]
        record = facts(evidence)["мітки_речі"]
        refreshed = facts(record["raw"]["body_evidence"])["мітки_речі"]
        self.assertEqual(record, refreshed)
        shoes = facts([], {"kind": "boots", "fit": "regular"}, slot="shoes")["мітки_речі"]
        self.assertEqual(shoes["code"]["fit"], "regular")
        self.assertNotIn("body_evidence", shoes.get("raw", {}))
        first = {"kind": "dress", "length": {"uncertain": ["knee", "ankle"]}}
        self.assertEqual(facts([], first)["мітки_речі"]["code"]["length"], "unknown")

    def test_retry_and_structure(self):
        dress = facts([], {"kind": "dress"}, ANSWER)["мітки_речі"]
        self.assertIn(dress["code"].get("length"), (None, "unknown"))
        for style in ("straps", "sleeveless"):
            dress = facts([], dict(ANSWER, sleeve_length=style))["мітки_речі"]
            self.assertEqual(dress["code"]["sleeve_length"], style)
        skirt = {"kind": "skirt", "length": "knee", "rise": "high"}
        self.assertEqual(facts([], skirt, slot="bottom")["мітки_речі"]["code"]["rise"], "unknown")
        parts = [{"kind": "jacket", "length": "waist"}, {"kind": "trousers", "length": "ankle"}]
        suit = facts([], {"kind": "set", "parts": parts}, slot="set")["мітки_речі"]
        self.assertEqual([p["length"] for p in suit["code"]["parts"]], ["unknown", "unknown"])

    def test_owner_can_supply_a_length_without_a_worn_photo(self):
        photo = vision(body_evidence=[])
        photo["мітки_речі"] = facts([])["мітки_речі"]
        state = situation.речі_з_фото(Scenario(1, {}), [photo], None)
        statement = Named("my knee-length dress", запис={"kind": ("dress",), "length": ("knee",)}, її_річ=True)
        said = dict(state.сказала, названі_речі=(statement,))
        item, = knowledge.закріплені_речі(situation.скласти(2, said, None))
        self.assertEqual(item.код["length"].значення, "knee")
        self.assertEqual(item.код["length"].джерело, "її_слова")
