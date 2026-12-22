"""Спостереження подолу в розпізнанні фото доходить до суду його речі."""

import json
from unittest import TestCase

from міст_оцінка import оцінка
from річ_з_фото import промпт_фото
from ядро import ситуація
from ядро.оцінка_фото import слова_знахідки


ДАТА = "2026-12-12"
ПОДІЛ = "outfit_visible_hem_at_widest_point"


class ВидимістьПодолуФото(TestCase):
    def _розпізнати(self, *ознаки):
        дані = {"photo": "ф1", "slot": "dress", "kind": "dress_generic", "in_outfit": True,
                "description": "A black mid-calf dress."}
        вихід = json.loads(оцінка({
            "крок": "речі", "фото": [{"ід": "ф1"}], "з_описами": True,
            "відповідь_моделі": json.dumps({"items": [{**дані, **о} for о in ознаки]}),
        }))
        self.assertIsNone(вихід["причина"], вихід)
        річ, = вихід["речі"]
        річ["мітки_речі"] = {"місце": "сукня", "код": {"kind": "dress", "length": "mid_calf"}}
        return річ

    def _суд(self, річ):
        день = ситуація.правка(ситуація.порожня(ДАТА), "мета_зони", ["legs"], ДАТА)
        return json.loads(оцінка({"крок": "суд", "дата": ДАТА, "сценарій_ситуації": день.в_json(), "речі": [річ]}))

    def _заяви(self, річ):
        return [(з["код"], з["речі"], з["значення"]["факти"]) for з in self._суд(річ)["суд"]["заяви"]
                if з["правило"] == "K-FIT-03"]

    def test_видимість_подолу_запитує_лише_оцінка(self):
        фото = [{"ід": "ф1"}]
        промпт = json.loads(json.loads(оцінка({"крок": "речі_промпт", "фото": фото}))["промпт"])
        self.assertEqual(промпт["answer_schema"]["items"][0]["hem_visible"], "<yes | no | unknown>")
        self.assertNotIn("body_evidence", промпт["answer_schema"]["items"][0])
        for поля in ({}, {"підпис": "сукня"}):
            with self.subTest(поля=поля):
                промпт = json.loads(промпт_фото(фото, **поля))
                self.assertCountEqual(промпт["answer_schema"]["items"][0],
                                      ("photo", "description", "name", "slot", "kind", "owner", "frame", "body_evidence"))

    def test_бачений_поділ_дає_заяву_про_сукню_на_фото(self):
        річ = self._розпізнати({"hem_visible": "yes"})
        self.assertEqual(річ["hem_visible"], "yes")
        self.assertEqual(self._заяви(річ), [(ПОДІЛ, ["ф1"], {"zones": ["legs"]})])

    def test_бачений_поділ_доходить_до_запиту_словами_про_сукню(self):
        суд = self._суд(self._розпізнати({"hem_visible": "yes"}))
        факти = json.loads(json.loads(оцінка({"крок": "оцінка_промпт", "суд": суд}))["промпт"])["facts"]
        сукня, = (н for н, ф in факти.items() if ф["state"] == "item")
        слова = слова_знахідки(ПОДІЛ, {"zones": ["legs"]})
        self.assertTrue(слова)
        self.assertEqual([ф["items"] for ф in факти.values() if ф.get("label") == слова], [[сукня]])

    def test_відомі_річ_і_довжина_не_засвідчують_видимості_подолу(self):
        for ознаки, видимість in (({}, None), ({"hem_visible": "no"}, "no"),
                                  ({"hem_visible": "unknown"}, "unknown"), ({"hem_visible": True}, "unknown")):
            with self.subTest(ознаки=ознаки):
                річ = self._розпізнати(ознаки)
                self.assertEqual(річ.get("hem_visible"), видимість)
                self.assertEqual(self._заяви(річ), [])

    def test_без_цього_фото_спостереження_не_діє(self):
        річ = self._розпізнати({"hem_visible": "yes"})
        self.assertEqual(self._заяви(dict(річ, фото=None)), [])
        виправлено = json.loads(оцінка({
            "крок": "виправити", "речі": [річ],
            "дії": [{"op": "set", "item": "ф1", "photo": "ф2", "frame": [100, 100, 900, 900]}],
        }))
        річ, = виправлено["речі"]
        self.assertEqual((річ["ід"], річ["фото"]), ("ф1", "ф2"))
        self.assertNotIn("hem_visible", річ)
        self.assertEqual(self._заяви(річ), [])

    def test_суперечливі_спостереження_однієї_речі_лишають_видимість_невідомою(self):
        річ = self._розпізнати({"hem_visible": "yes"}, {"hem_visible": "no"})
        self.assertEqual(річ["hem_visible"], "unknown")
        self.assertEqual(self._заяви(річ), [])
