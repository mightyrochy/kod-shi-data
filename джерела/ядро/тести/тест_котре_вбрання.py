"""«Котре вдаліше?»: кілька вбрань, кожне зі своїм судом, — один запит і одна відповідь."""
import json
from unittest import TestCase

import міст_оцінка
from ядро.котре_вбрання import Вибір
from ядро.тести.записи_проб import збережений


def _річ(ід, слот, рядки):
    return {"ід": ід, "фото": ід[:2], "слот": слот, "назва": слот, "в_образі": True, "запис": збережений(рядки)}


ПЕРШЕ = [_річ("ф1", "верх", "place top | kind shirt | dressiness smart\nc base, main, white, white, light, , neutral: white"),
         _річ("ф1·2", "низ", "place bottom | kind jeans\nc base, main, blue, blue, mid, muted, cool: blue"),
         _річ("ф1·3", "взуття", "place shoes | kind sandals\nc base, main, black, black, dark, , neutral: black")]
ДРУГЕ = [_річ("ф2", "сукня", "place dress | kind dress\nc base, main, burgundy, red, dark, muted, warm: burgundy"),
         _річ("ф2·2", "взуття", "place shoes | kind boots\nc base, main, black, black, dark, , neutral: black")]


def _міст(**вхід):
    return json.loads(міст_оцінка.оцінка(вхід))


def _суд(речі, смуга="cold"):
    return _міст(крок="суд", дата="2026-12-12", речі=речі, сценарій_оцінки={"смуга_погоди": смуга, "нагода": "театр"})


class КотреВбрання(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.вхід = dict(вбрання=[_суд(ПЕРШЕ), _суд(ДРУГЕ)], питання={"free_text": "Котре вдаліше?", "lang": "uk"},
                        фото=[{"ід": "ф1"}, {"ід": "ф2"}])
        cls.запит = json.loads(_міст(крок="оцінка_промпт", **cls.вхід)["промпт"])

    def _факти(self, **ознаки):
        return {н: ф for н, ф in self.запит["facts"].items() if all(ф.get(к) == з for к, з in ознаки.items())}

    def _відповідь(self, **поля):
        відповідь = {"answer": [{"about": self.сукня, "says": "Вдягни {%s:бордову сукню}: вона святковіша." % self.сукня[0]}],
                     "verdict": "2", "change": [], "unknown": [], **поля}
        return _міст(крок="оцінка", відповідь_моделі=json.dumps(відповідь, ensure_ascii=False), **self.вхід)

    @property
    def сукня(self):
        return list(self._факти(state="item", slot="dress"))

    def test_кожен_факт_про_своє_вбрання_а_день_один(self):
        речі = {н: ф["outfit"] for н, ф in self._факти(state="item").items()}
        self.assertEqual(sorted(речі.values()), [1, 1, 1, 2, 2])
        for ф in self.запит["facts"].values():
            self.assertLessEqual({речі[н] for н in ф.get("items", ())}, {ф.get("outfit")})
        for поле in ("подія", "смуга_погоди"):
            факт, = self._факти(field=поле).values()
            self.assertNotIn("outfit", факт)
        питання, = self._факти(state="her_question").values()
        self.assertEqual(питання, {"state": "her_question", "quote": "Котре вдаліше?"})

    def test_відповідь_називає_краще_і_зміну_лише_в_ньому(self):
        сорочка, = self._факти(state="item", slot="top")
        чуже = {"about": [сорочка], "says": "Заправ {%s:білу сорочку}." % сорочка}
        своє = {"about": self.сукня, "says": "Підв’яжи {%s:бордову сукню} поясом." % self.сукня[0]}
        картка = self._відповідь(change=[чуже, своє])["картка"]
        self.assertEqual((картка["вердикт"], картка["відповідь"]), ("2", "Вдягни бордову сукню: вона святковіша."))
        self.assertEqual([х["текст"] for х in картка["змінити"]], ["Підв’яжи бордову сукню поясом."])

    def test_без_слів_котре_або_з_чужим_висновком_іде_повтор(self):
        порожня = self._відповідь(answer=[])
        self.assertEqual((порожня["повтор"], порожня["картка"]), ("answer_missing", None))
        self.assertEqual(self._відповідь(verdict="3")["повтор"], "verdict_outside_list")
        self.assertIsNone(self._відповідь(verdict="either")["повтор"])

    def test_обране_що_так_не_вдягти_просить_зміни(self):
        вибір = Вибір(self.вхід["вбрання"], self.вхід["питання"])
        вибір.вбрання[1].гейти = self.сукня
        речення = [("answer", {"about": dict.fromkeys(self.сукня, "item"), "says": "Сукня."})]
        self.assertEqual(вибір.прогалини(речення, "2"), {("change_missing", tuple(self.сукня))})
        self.assertEqual(вибір.прогалини(речення, "1"), set())
        self.assertTrue(any("не дає йти у вбранні 2" in п for п in вибір.форма()[0]))
