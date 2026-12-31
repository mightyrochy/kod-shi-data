"""Голі ноги, які видно на її фото, доходять до суду оцінки, а невідоме лишається невідомим (#7770)."""

import json
from unittest import TestCase

from міст_оцінка import оцінка
from паспорт_нагоди import промпт_паспорта
from річ_з_фото import промпт_фото

ФОТО = [{"ід": "ф1"}]
ВЕРХ = {"photo": "ф1", "slot": "top", "name": "Shirt", "description": "A shirt.", "in_outfit": True}
НИЗ = {"photo": "ф1", "slot": "bottom", "name": "Mini skirt", "description": "A mini skirt.", "in_outfit": True}
ВЗУТТЯ = {"photo": "ф1", "slot": "shoes", "name": "Loafers", "description": "Loafers.", "in_outfit": True}
ЗАПИСИ = {
    "верх": "place top | kind shirt | sleeve wrist\nc base, main, white, white, very light: white",
    "низ": "place bottom | kind skirt | hem mid-thigh\nc base, main, beige, beige, light: beige",
    "сукня": "place dress | kind dress | hem mid-thigh\nc base, main, beige, beige, light: beige",
    "взуття": "place shoes | kind loafers | shoe top ends at foot\nc base, main, brown, brown, medium: brown"}
КОДИ = {"legs_without_own_layer", "legs_need_long_warm_socks"}


def _міст(крок, **вхід):
    return json.loads(оцінка({"крок": крок, **вхід}))


class НогиНаФото(TestCase):
    def _речі(self, *items, записи=ЗАПИСИ):
        вихід = _міст("речі", фото=ФОТО, відповідь_моделі=json.dumps({"items": items}))
        self.assertIsNone(вихід["причина"], вихід)
        return [dict(р, запис={"редакція": 6, "рядки": записи[р["слот"]]}) if р["слот"] in записи else р
                for р in вихід["речі"]]

    def _суд(self, *items, смуга="cool", стать="woman", записи=ЗАПИСИ):
        return _міст("суд", дата="2026-12-12", sex=стать, речі=self._речі(*items, записи=записи),
                     сценарій_оцінки={"нагода": "прогулянка", "смуга_погоди": смуга})

    def _коди(self, *items, **решта):
        return {з["код"] for з in self._суд(*items, **решта)["знахідки"]} & КОДИ

    def test_питають_лише_для_оцінки(self):
        промпт = json.loads(_міст("речі_промпт", фото=ФОТО)["промпт"])
        self.assertEqual(промпт["answer_schema"]["items"][0]["legs"], "<bare | covered | none | unknown | null>")
        for інший in (промпт_фото(ФОТО), промпт_паспорта({}, "", фото=ФОТО)):
            self.assertNotIn('"legs"', інший)

    def test_голі_ноги_в_холод_дістають_пораду_про_колготки(self):
        for смуга in ("cool", "cold"):
            for низ in (НИЗ, dict(НИЗ, slot="dress")):
                with self.subTest(смуга=смуга, низ=низ["slot"]):
                    суд = self._суд(ВЕРХ, dict(низ, legs="bare"), ВЗУТТЯ, смуга=смуга)
                    self.assertIn("legs_without_own_layer", {з["код"] for з in суд["знахідки"]})
                    факти = json.loads(_міст("оцінка_промпт", суд=суд)["промпт"])["facts"]
                    дія, = [ф for ф in факти.values() if ф["state"] == "finding_action" and "колготки" in ф["label"]]
                    self.assertIn("голі", факти[дія["finding"]]["label"])

    def test_голі_ноги_видно_і_без_взуття_в_кадрі(self):
        self.assertEqual(self._коди(ВЕРХ, dict(НИЗ, legs="bare")), {"legs_without_own_layer"})

    def test_чоловікові_колготок_не_радить(self):
        шорти = dict(НИЗ, name="Shorts", legs="bare")
        записи = dict(ЗАПИСИ, низ=ЗАПИСИ["низ"].replace("kind skirt | hem mid-thigh", "kind shorts | hem above knee"))
        self.assertEqual(self._коди(ВЕРХ, шорти, ВЗУТТЯ, стать="man", записи=записи), {"legs_need_long_warm_socks"})
        суд = self._суд(ВЕРХ, шорти, ВЗУТТЯ, стать="man", записи=записи)
        self.assertNotIn("колгот", json.dumps(json.loads(_міст("оцінка_промпт", суд=суд)["промпт"])["facts"],
                                              ensure_ascii=False))

    def test_у_тепло_мовчить(self):
        for смуга in ("mild", "hot"):
            self.assertEqual(self._коди(ВЕРХ, dict(НИЗ, legs="bare"), ВЗУТТЯ, смуга=смуга), set())

    def test_невідоме_лишається_невідомим(self):
        без = self._суд(ВЕРХ, НИЗ, ВЗУТТЯ)["знахідки"]
        self.assertFalse({з["код"] for з in без} & КОДИ)
        for слово in ("covered", "none", "unknown", None, "wrong", ["bare"], True):
            with self.subTest(слово=слово):
                self.assertEqual(self._суд(ВЕРХ, dict(НИЗ, legs=слово), ВЗУТТЯ)["знахідки"], без)
        # «голі» при речі, що не низ, або при речі не на ній — не про її ноги
        self.assertEqual(self._суд(dict(ВЕРХ, legs="bare"), НИЗ, dict(ВЗУТТЯ, legs="bare"))["знахідки"], без)
        self.assertEqual(self._коди(ВЕРХ, dict(НИЗ, legs="bare", in_outfit="unknown"), ВЗУТТЯ), set())

    def test_суперечливі_дублі_не_доводять(self):
        self.assertEqual(self._коди(ВЕРХ, dict(НИЗ, legs="bare"), dict(НИЗ, legs="covered"), ВЗУТТЯ), set())
        self.assertEqual(self._коди(ВЕРХ, dict(НИЗ, legs="bare"), dict(НИЗ, legs="bare"), ВЗУТТЯ),
                         {"legs_without_own_layer"})

    def test_порада_стоїть_на_самій_готовій_дії(self):
        суд = self._суд(ВЕРХ, dict(НИЗ, legs="bare"), ВЗУТТЯ)
        факти = json.loads(_міст("оцінка_промпт", суд=суд)["промпт"])["facts"]
        дія, = [н for н, ф in факти.items() if ф["state"] == "finding_action" and "колготки" in ф["label"]]
        верх = next(н for н, ф in факти.items() if ф["state"] == "item" and ф["slot"] == "top")
        вихід = _міст("оцінка", суд=суд, відповідь_моделі=json.dumps({
            "answer": [{"about": [верх], "says": "Це спокійний образ для прогулянки."}], "verdict": "wear_with_change",
            "works": [{"about": [верх], "says": "Рівний білий колір робить верх чистим і світлим."}],
            "change": [{"about": [дія], "says": "Вдягни колготки: вони прикриють голі ноги."}], "unknown": []},
            ensure_ascii=False))
        self.assertEqual([з["текст"] for з in вихід["картка"]["змінити"]], ["Вдягни колготки: вони прикриють голі ноги."])
