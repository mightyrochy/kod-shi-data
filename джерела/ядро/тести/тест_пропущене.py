"""«Чого тут нема й чому»: `left_out` ремонту — реченням картки, лише коли вона про це просила (#6720, #5653; т6 §4.4).

Пропущене — з запису прогону пачки (`Прогін-пачки-1219-хмара`, ж7_мороз_без_відкритого), обмін 00007."""
import json
from dataclasses import replace
from unittest import TestCase

from ядро import картка, пул, розбір, руки, ситуація, суд
from ядро.поняття import Збій, Картка, Факт
from ядро.тести.записи_проб import збережений, місце_слота
from ядро.тести.тест_н2 import _відповідь, _запис, _облік

_ПРОПУЩЕНЕ = [{"what": "шарф", "why": "комір пальта вже закриває шию"},
              {"what": "прикраси", "why": "під шарами не видно"},
              {"what": "сумка із замші", "why": "сіль і сніг псують замшу"}]
_СКЛАД = (("ж-1", "сукня", "dress"), ("ж-2", "взуття", "tall boots"), ("ж-3", "верхній_шар", "coat"), ("ж-4", "сумка", "bag"))
_ШАРФ = "Шарфа не додала: комір пальта вже закриває шию."
_ПРИКРАС = "Прикрас не додала: під шарами їх не видно."


class ЧогоНемаЙЧому(TestCase):
    def setUp(self):
        self._день({"купівля": Факт("own_first", "її_слова", "не хочу все нове")})
        self.каталог = [_запис(f"{ід}@frost.example", слот, назва=вид, запис=збережений(f"place {місце_слота(слот)} | kind {вид}"))
                        for ід, слот, вид in (*_СКЛАД, ("ж-5", "взуття", "tall boots"))]
        self.добір = пул.зібрати(self.день, 1, 37, self.каталог)
        self.адреси = _облік(self.добір)
        self.образ = self._її(self._образ(_ПРОПУЩЕНЕ))

    def _день(self, сказане=None):
        self.день = ситуація.скласти(1, {"смуга_погоди": Факт("frost", "форма"), **(сказане or {})}, None)

    def _її(self, образ):
        """Пропущене — її власні речі: про них картка каже, коли вона просила зібрати зі свого."""
        return replace(образ, поза=tuple({**з, "її": True} for з in образ.поза))

    def _образ(self, пропущене):
        образ, = розбір.прочитати(_відповідь(outfits=[{
            "id": "o1", "items": [self.адреси[f"{ід}@frost.example"] for ід, _, _ in _СКЛАД], "left_out": пропущене}]),
            "складання", self.добір)
        return образ

    def _обмін(self, образ=None):
        """Обмін тексту картки: перший запит, його тіло й журнал; відповіді тест дає сам."""
        образ = образ or self.образ
        вирок = суд.судити(образ, self.день, self.добір, {}, каталог=self.каталог)
        self.assertNotIsInstance(вирок, Збій, вирок)
        self.склад = картка.зібрати(образ, вирок, None, self.добір, (), ситуація=self.день)
        журнал = []
        обмін = руки._обмін("опис", self.добір, self.день, {}, {"мова_картки": "uk"}, журнал, образи=(образ,),
                            вироки={образ.ід: вирок}, склад_картки=self.склад)
        тіло = self._тіло(next(обмін))
        return обмін, тіло, журнал

    def _тіло(self, звернення):
        self.assertNotIsInstance(звернення, Збій, звернення)
        return json.loads(звернення.модель["messages"][0]["content"])

    def _номери(self, тіло):
        факти = тіло["facts"]
        стани = {}
        for н, ф in факти.items():
            стани.setdefault(ф["state"], []).append(н)
        self.день_картки, self.утримані = стани.pop("known"), стани.pop("held", [])
        self.знахідки = [н for стан, номери in стани.items() if стан not in ("item", "left_out") for н in номери]
        return {**{факти[н]["what"]: н for н in стани.get("left_out", ())},
                **{факти[н]["slot"]: н for н in стани["item"]}}

    def _дані(self, н, *пропущене, **інше):
        """Відповідь, що називає всі факти картки; `пропущене` — її частина `left_out`."""
        речі = [н[місце] for місце in ("dress", "shoes", "outerwear", "bag")]
        return {"text": [{"about": [*речі, *self.день_картки], "says": "Сукня з пальтом тримають тепло в мороз."},
                         *({"about": [ф], "says": "Верхній одяг тут важить найбільше."} for ф in self.знахідки)],
                "advice": [{"about": [н["outerwear"]], "says": "Застебни пальто перед виходом."}],
                "unknown": [{"about": [ф], "says": "Цього я не змогла перевірити."} for ф in self.утримані],
                "left_out": list(пропущене), **інше}

    def _кінець(self, обмін, дані):
        with self.assertRaises(StopIteration) as стоп:
            обмін.send({"текст": json.dumps(дані, ensure_ascii=False)})
        опис, *_ = стоп.exception.value
        self.assertNotIsInstance(опис, Збій, опис)
        return картка.з_реченнями(self.склад, опис.речення)

    def _знято(self, журнал):
        return [з["причини"] for з in журнал if з.get("заява") == "left_out_sentences_dropped"]

    def _речення(self, н, що, каже, *речі):
        return {"about": [н[що], *(н[р] for р in речі)], "says": каже}

    def test_пропущене_стає_фактом_і_реченням_картки_й_лишається_в_записі(self):
        обмін, тіло, журнал = self._обмін()
        self.assertEqual([{"what": ф["what"], "why": ф["why"]} for ф in тіло["facts"].values()
                          if ф["state"] == "left_out"], _ПРОПУЩЕНЕ)
        н = self._номери(тіло)
        правило, = [п for п in тіло["task"]["rules"] if "у left_out" in п]
        for що in ("шарф", "прикраси", "сумка із замші"):
            self.assertIn(н[що], правило)
        показ = self._кінець(обмін, self._дані(н, self._речення(н, "шарф", _ШАРФ, "outerwear"),
                                               self._речення(н, "прикраси", _ПРИКРАС)))
        self.assertEqual([р["says"] for р in показ.речення["left_out"]], [_ШАРФ, _ПРИКРАС])
        self.assertEqual(self._знято(журнал), [])
        збережена = Картка.з_json(json.loads(json.dumps(показ.в_json(), ensure_ascii=False)))
        self.assertEqual([р["says"] for р in збережена.речення["left_out"]], [_ШАРФ, _ПРИКРАС])

    def test_без_її_прохання_картка_про_пропущене_мовчить(self):
        self._день()
        обмін, тіло, _ = self._обмін()
        self.assertNotIn("left_out", [ф["state"] for ф in тіло["facts"].values()])
        self.assertFalse([п for п in тіло["task"]["rules"] if "left_out" in п])
        обмін.close()

    def test_чого_вона_просила_а_в_образі_нема_каже_пояснення(self):
        """Причину незакритого прохання каже text тим самим реченням, а не окрема частина."""
        self._день({"бажання": Факт(({"kind": ("long scarf",)},), "її_слова", "хочу шарф")})
        обмін, тіло, журнал = self._обмін(self._образ(_ПРОПУЩЕНЕ))
        н, факти = self._номери(тіло), тіло["facts"]
        прохання, = [і for і, ф in факти.items() if ф["state"] == "her_request"]
        правило, = [п for п in тіло["task"]["rules"] if н["шарф"] in п and "незакритого прохання" in п]
        дані = self._дані(н, self._речення(н, "прикраси", _ПРИКРАС))
        дані["text"].append({"about": [прохання, н["шарф"]], "says": _ШАРФ})
        показ = self._кінець(обмін, дані)
        self.assertIn(_ШАРФ, [р["says"] for р in показ.речення["text"]])
        self.assertEqual(показ.речення["left_out"], [])
        self.assertEqual(self._знято(журнал), [{"left_out_not_asked": 1}])

    def test_відхилене_речення_зникає_без_повтору(self):
        """Кожна вада речення про пропущене знімає його одне: обмін скінчується першою відповіддю."""
        def випадки(н):
            return {
                "нема номера": [{"says": _ШАРФ}],
                "чужий номер": [{"about": ["f999"], "says": _ШАРФ}],
                "лише річ": [{"about": [н["outerwear"]], "says": _ШАРФ}],
                "два пропущені": [{"about": [н["шарф"], н["прикраси"]], "says": _ШАРФ}],
                "не перелік": "Шарфа нема",
            }

        for назва in випадки(dict.fromkeys(("шарф", "прикраси", "outerwear"), "f0")):
            with self.subTest(назва):
                обмін, тіло, _ = self._обмін()
                н = self._номери(тіло)
                показ = self._кінець(обмін, self._дані(н, left_out=випадки(н)[назва]))
                self.assertEqual(показ.речення["left_out"], [])
                self.assertIn("тримають тепло в мороз", показ.речення["text"][0]["says"])
                self.assertEqual(len(показ.речення["advice"]), 1)

    def test_про_одне_пропущене_одне_речення(self):
        обмін, тіло, журнал = self._обмін()
        н = self._номери(тіло)
        показ = self._кінець(обмін, self._дані(н, self._речення(н, "шарф", _ШАРФ),
                                               self._речення(н, "шарф", "Шарф тут зайвий.")))
        self.assertEqual([р["says"] for р in показ.речення["left_out"]], [_ШАРФ])
        self.assertEqual(self._знято(журнал), [{"left_out_repeated": 1}])

    def test_у_поясненні_про_пропущене_не_кажуть(self):
        обмін, тіло, журнал = self._обмін()
        н = self._номери(тіло)
        дані = self._дані(н)
        дані["text"].append({"about": [н["шарф"], н["outerwear"]], "says": _ШАРФ})
        показ = self._кінець(обмін, дані)
        self.assertNotIn(_ШАРФ, [р["says"] for р in показ.речення["text"]])
        self.assertEqual(self._знято(журнал), [{"left_out_in_text": 1}])

    def test_повтор_з_іншої_причини_прийнятого_не_забирає(self):
        обмін, тіло, _ = self._обмін()
        н = self._номери(тіло)
        перша = self._дані(н, self._речення(н, "шарф", _ШАРФ),
                           text=[{"about": ["f999"], "says": "Речення без опори."}])
        друге = self._тіло(обмін.send({"текст": json.dumps(перша, ensure_ascii=False)}))
        н = self._номери(друге)
        показ = self._кінець(обмін, self._дані(н))
        self.assertEqual([р["says"] for р in показ.речення["left_out"]], [_ШАРФ])

    def test_після_заміни_речі_пропущеного_нема(self):
        нові = self.адреси["ж-5@frost.example"]
        заміна = розбір.замінити(self.образ, self.добір, self.адреси["ж-2@frost.example"], нові, "заміна")
        self.assertNotIsInstance(заміна, Збій, заміна)
        обмін, тіло, _ = self._обмін(заміна)
        self.assertNotIn("left_out", [ф["state"] for ф in тіло["facts"].values()])
        self.assertFalse([п for п in тіло["task"]["rules"] if "left_out" in п])
        обмін.close()

    def test_нічого_не_пропущено_договір_мовчить(self):
        обмін, тіло, _ = self._обмін(self._її(self._образ([])))
        self.assertFalse([п for п in тіло["task"]["rules"] if "left_out" in п])
        показ = self._кінець(обмін, self._дані(self._номери(тіло)))
        self.assertEqual(показ.речення["left_out"], [])
