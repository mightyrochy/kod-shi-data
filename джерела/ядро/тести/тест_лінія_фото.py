"""Видима лінія з кадру доходить до входу суду оцінки."""

import json
from unittest import TestCase
from unittest.mock import patch

from міст_оцінка import оцінка
from паспорт_нагоди import промпт_паспорта
from річ_з_фото import промпт_фото, речі_з_відповіді_фото
from ядро import оцінка_фото
from ядро.лінія_носіння import коди_лінії


ФОТО = [{"ід": "ф1"}, {"ід": "ф2"}]
ВЕРХ = {"photo": "ф1", "slot": "top", "description": "A loose top.", "in_outfit": True,
        "frame": [100, 100, 900, 500]}
НИЗ = {"photo": "ф1", "slot": "bottom", "description": "Wide trousers.", "in_outfit": True,
       "frame": [100, 500, 900, 900]}


class ЛініяФото(TestCase):
    def _речі(self, *items):
        вихід = json.loads(оцінка({"крок": "речі", "фото": ФОТО, "відповідь_моделі": json.dumps({"items": items})}))
        self.assertIsNone(вихід["причина"], вихід)
        return вихід["речі"]

    def _суд(self, речі, **вхід):
        with patch.object(оцінка_фото, "судити_фото", wraps=оцінка_фото.судити_фото) as суд:
            вихід = json.loads(оцінка({"крок": "суд", "дата": "2026-12-12", "речі": речі, **вхід}))
        суд.assert_called_once()
        return вихід, {з["item"]: з for з in суд.call_args.kwargs["носіння"]}

    def test_запит_тільки_для_оцінки_фото(self):
        промпт = json.loads(json.loads(оцінка({"крок": "речі_промпт", "фото": ФОТО}))["промпт"])
        скелет = промпт["answer_schema"]["items"][0]
        self.assertEqual(скелет["visible_line"], "<" + " | ".join((*коди_лінії(), "unknown", "null")) + ">")
        self.assertEqual(скелет["hem_visible"], "<yes | no | unknown>")
        правила = json.dumps(промпт)
        for слова in ("one visible_line code", "in its stated photo", "Use none only", "fully visible", "unknown or null"):
            self.assertIn(слова, правила)
        for інший in (промпт_фото(ФОТО), промпт_фото(ФОТО, підпис="штани"), промпт_паспорта({}, "", фото=ФОТО)):
            self.assertNotIn("visible_line", інший)
        розмова = речі_з_відповіді_фото(json.dumps({"items": [dict(ВЕРХ, visible_line="exposed_wrist")]}), ФОТО[:1])
        річ, = розмова["речі_з_фото"]
        self.assertNotIn("visible_line", річ)

    def test_обидві_видимі_лінії_та_поділ_доходять_до_суду(self):
        речі = self._речі(dict(ВЕРХ, visible_line="exposed_wrist", hem_visible="yes"),
                          dict(НИЗ, visible_line="none", hem_visible="no"),
                          {"photo": "ф1", "slot": "belt", "description": "A belt.", "in_outfit": True,
                           "visible_line": "defined_waist"})
        _, носіння = self._суд(речі)
        self.assertEqual({і: з["visible_line"] for і, з in носіння.items()},
                         {"ф1": "exposed_wrist", "ф1·2": "none", "ф1·3": "defined_waist"})
        self.assertEqual((носіння["ф1"]["hem_visible"], носіння["ф1·2"]["hem_visible"]), ("yes", "no"))

    def test_невідоме_та_давня_відповідь_не_дають_лінії(self):
        давня = {"photo": "ф1", "slot": "top", "hem_visible": "yes"}
        # У давньому форматі весь перелік був без description і поля носіння.
        _, носіння = self._суд(self._речі(давня, {"photo": "ф1", "slot": "bottom"}))
        self.assertEqual(носіння["ф1"]["hem_visible"], "yes")
        self.assertNotIn("visible_line", носіння["ф1"])
        for верх in (давня, ВЕРХ, dict(ВЕРХ, in_outfit="unknown", visible_line="none"),
                     *(dict(ВЕРХ, visible_line=код) for код in (None, "unknown", "wrong", ["none"], True))):
            with self.subTest(верх=верх):
                вихід, носіння = self._суд(self._речі(верх, НИЗ))
                self.assertNotIn("visible_line", носіння.get("ф1", {}))
                if верх.get("in_outfit") is not True:
                    self.assertNotIn("ф1", носіння)
                    self.assertEqual(вихід["межа_образу"]["носіння"], ["ф1"])
                    self.assertEqual(вихід["запасні"], [])

    def test_запасна_і_непоказаний_кадр_не_дають_входу(self):
        речі = self._речі(ВЕРХ, НИЗ, dict(ВЕРХ, photo="ф2", in_outfit=False, visible_line="exposed_wrist"),
                          dict(НИЗ, photo="ф2", in_outfit=False, visible_line="exposed_ankle"),
                          dict(НИЗ, photo="ф3", visible_line="none"))
        вихід, носіння = self._суд(речі)
        self.assertEqual(вихід["образ"], ["ф1", "ф1·2"])
        self.assertCountEqual(вихід["запасні"], ["ф2", "ф2·2"])
        self.assertTrue(носіння.keys() <= set(вихід["образ"]))
        self.assertTrue(all("visible_line" not in з for з in носіння.values()))

    def test_шари_мають_окремі_адреси_і_власну_видимість(self):
        верх = dict(ВЕРХ, visible_line="exposed_wrist")
        шар = dict(ВЕРХ, description="Outer shirt.", visible_line="none")
        for перший, другий in ((верх, шар), (шар, верх)):
            вихід, носіння = self._суд(self._речі(перший, другий, НИЗ))
            self.assertEqual(вихід["образ"], ["ф1", "ф1·2", "ф1·3"])
            self.assertEqual(вихід["запасні"], [])
            self.assertEqual(носіння["ф1"]["visible_line"], перший["visible_line"])
            self.assertEqual(носіння["ф1·2"]["visible_line"], другий["visible_line"])

    def test_поки_немає_місця_не_називати_невпізнане_відсутнім(self):
        речі = self._речі(ВЕРХ, dict(НИЗ, slot=None))
        вихід, _ = self._суд(речі)
        self.assertEqual(вихід["межа_образу"]["без_місця"], ["ф1·2"])
        self.assertEqual(вихід["межа_образу"]["уточнити"], ["ф1·2"])
        self.assertEqual(вихід["образ"], ["ф1"])
        self.assertEqual(вихід["нема_на_фото"], [])
        запит = json.loads(оцінка({"крок": "оцінка_промпт", "суд": вихід}))
        факти = json.loads(запит["промпт"])["facts"]
        self.assertNotIn("not_in_photo", [ф.get("field") for ф in факти.values()])
        # без місця річ зветься «річ», а не кодом «невідомо»
        self.assertEqual(факти["f2"]["label"], "річ")
        self.assertNotIn('"невідомо"', запит["промпт"])

    def test_спостереження_скидається_зі_зміною_кадру_або_носіння(self):
        речі = self._речі(dict(ВЕРХ, visible_line="exposed_wrist"), НИЗ)
        for дії in ([{"photo": "ф2", "frame": ВЕРХ["frame"]}], [{"photo": "ф1", "frame": [200, 100, 800, 500]}],
                    [{"in_outfit": False}, {"in_outfit": True}]):
            with self.subTest(дії=дії):
                виправлені = json.loads(оцінка({"крок": "виправити", "речі": речі,
                                               "дії": [dict(д, op="set", item="ф1") for д in дії]}))["речі"]
                _, носіння = self._суд(виправлені)
                self.assertNotIn("visible_line", носіння.get("ф1", {}))
        _, носіння = self._суд([dict(речі[0], фото=None), речі[1]])
        self.assertNotIn("visible_line", носіння.get("ф1", {}))

    def test_перенесення_кадру_за_виміром_кольору_скидає_лінію(self):
        def інший_кадр(*args, **kwargs):
            yield from ()
            return "ф2", {}

        речі = self._речі(dict(ВЕРХ, visible_line="exposed_wrist"), НИЗ)
        # Вимір світлої поверхні суперечить чорному. Сам старий прапорець
        # спору без слова й виміру не дає підстав міняти кадр.
        речі[0].update(колір="чорний", вимір={"lab": [90, 0, 0]})
        with patch("річ_з_фото.фото_за_словом_кроками", інший_кадр):
            вихід, носіння = self._суд(речі, пікселі_фото={"ф1": {"ф2": "кадр"}})
        self.assertEqual(вихід["речі"][0]["фото"], "ф2")
        self.assertNotIn("visible_line", носіння.get("ф1", {}))

    def test_суперечливі_дублі_не_дають_лінії(self):
        верх = dict(ВЕРХ, visible_line="exposed_wrist", hem_visible="yes")
        for дубль in (dict(ВЕРХ, visible_line="none", hem_visible="yes"),
                      dict(верх, in_outfit=False), ВЕРХ):
            with self.subTest(дубль=дубль):
                _, носіння = self._суд(self._речі(верх, дубль, НИЗ))
                self.assertNotIn("visible_line", носіння.get("ф1", {}))
        _, носіння = self._суд(self._речі(верх, верх, НИЗ))
        self.assertEqual(носіння["ф1"]["visible_line"], "exposed_wrist")
