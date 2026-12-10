"""Величина складеного образу «Ошатність» — `ядро/величини/ошатність.py` (договір теки — її `__init__.py`).

Моделей тест не кличе: речі — записи з самою ошатністю (щаблі драбини), день — смуга нагоди. Перевіряє, що рівень
образу рахується з проміжків речей, допуск між речами — два щаблі, рівень проти нагоди має бік і кроки, річ без запису
ошатності в рахунку не бере участі, а речення картки дає той самий модуль."""
import unittest

from ядро import картка, величини
from ядро.величини import ошатність as величина
from ядро.тести.величини_спільне import _день, _річ, _ситуація


def _заяви(речі, щабель):
    о = величина.ошатність(речі, _день(щабель))
    return {код: (факти, tuple(іди)) for код, факти, іди in величина._зауваження_ошатності(о)}


class ОшатністьОбразу(unittest.TestCase):
    def test_спільний_щабель_речей_і_є_рівнем(self):
        о = величина.ошатність([_річ("а", "верх", "everyday–neat"), _річ("б", "низ", "neat–smart"),
                                _річ("в", "взуття", "neat")], _день("neat"))
        self.assertEqual((о.рівень, о.розрив, о.бік), ((2, 2), 0, None))

    def test_розрив_у_межах_допуску_дає_середину_без_заяви_про_розрив(self):
        # речі на everyday і на smart–formal: розрив два щаблі — у допуску, рівень — середина розриву (neat)
        речі = [_річ("а", "верх", "everyday"), _річ("б", "низ", "everyday"), _річ("в", "взуття", "smart–formal")]
        о = величина.ошатність(речі, _день("smart"))
        self.assertEqual((о.розрив, о.рівень, о.бік, о.кроків), (2, (2, 2), "below", 1))
        заяви = _заяви(речі, "smart")
        self.assertNotIn("outfit_dressiness_gap", заяви)
        факти, іди = заяви["outfit_dressiness_off_occasion"]
        self.assertEqual(факти, {"direction": "below", "level": ["neat", "neat"], "occasion": ["smart", "smart"]})
        self.assertEqual(іди, ("а", "б"))
        self.assertEqual(_заяви(речі, "neat"), {})

    def test_розрив_понад_допуск_називає_речі_по_обидва_боки(self):
        речі = [_річ("а", "верх", "home–everyday"), _річ("б", "низ", "everyday"), _річ("в", "взуття", "formal"),
                _річ("г", "сумка", "neat–formal")]
        факти, іди = _заяви(речі, None)["outfit_dressiness_gap"]
        self.assertEqual(факти, {"lower": "everyday", "upper": "formal"})
        self.assertEqual(іди, ("а", "б", "в"))
        self.assertEqual(величина.ошатність(речі, _день()).розрив, 3)

    def test_граничні_проміжки_менеджера_0712(self):
        # Лист менеджера 07.12 10:26: 1–3, 2–4 і 4–6 за шкалою 1–10 — на драбині home–everyday, home–everyday і
        # everyday–neat: спільний щабель everyday, розриву й заяви нема; 1–1 і 7–7 — home і smart: розрив три щаблі
        # (на 1–10 — шість), заява про обидві речі.
        речі = [_річ("а", "верх", "home–everyday"), _річ("б", "низ", "home–everyday"),
                _річ("в", "взуття", "everyday–neat")]
        о = величина.ошатність(речі, _день("everyday"))
        self.assertEqual((о.рівень, о.розрив), ((1, 1), 0))
        self.assertEqual(_заяви(речі, "everyday"), {})
        речі = [_річ("а", "низ", "home"), _річ("б", "верх", "smart")]
        self.assertEqual(величина.ошатність(речі, _день()).розрив, 3)
        self.assertEqual(_заяви(речі, None)["outfit_dressiness_gap"], ({"lower": "home", "upper": "smart"}, ("а", "б")))

    def test_рівень_вище_нагоди(self):
        речі = [_річ("а", "сукня", "formal–very_smart"), _річ("б", "взуття", "smart–very_smart")]
        факти, іди = _заяви(речі, "everyday")["outfit_dressiness_off_occasion"]
        self.assertEqual((факти["direction"], факти["level"], іди), ("above", ["formal", "very_smart"], ("а", "б")))
        self.assertEqual(величина.ошатність(речі, _день("everyday")).кроків, 3)

    def test_запис_мовчить_річ_не_бере_участі_а_без_нагоди_порівняння_нема(self):
        о = величина.ошатність([_річ("а", "верх", "everyday"), _річ("б", "низ")], _день())
        self.assertEqual((о.проміжки, о.мовчить, о.нагода, о.бік), ((("а", 1, 1),), ("б",), None, None))
        self.assertEqual(величина.ошатність([_річ("б", "низ")], _день("neat")).рівень, None)

    def test_заяви_суду_з_правилом_і_номерами_а_над_її_річчю_репліка(self):
        речі = [_річ("а", "верх", "home", чия="photo"), _річ("б", "низ", "everyday"), _річ("в", "взуття", "formal")]
        заяви = {код: (правило, номери, дані) for правило, код, номери, дані
                 in величини.заяви({"а": 1, "б": 2, "в": 3}, _ситуація("everyday"), речі)}
        # home і everyday — далі ніж на два щаблі від formal: розрив несуть усі три речі
        self.assertEqual(заяви["outfit_dressiness_gap"][:2], ("K-KOH-02", (1, 2, 3)))
        self.assertEqual(заяви["outfit_dressiness_gap"][2]["регістр"], "репліка")
        # рівень — середина розриву home…formal (neat); нагода everyday: вище на щабель, і цілком вище — лише взуття
        правило, номери, дані = заяви["outfit_dressiness_off_occasion"]
        self.assertEqual((правило, номери, дані["факти"]["level"], дані["факти"]["direction"], дані["регістр"],
                          дані["ремонт"]), ("K-KOH-01", (3,), ["neat", "neat"], "above", None, None))

    def test_речення_картки_з_того_самого_модуля(self):
        self.assertEqual(картка.слова_знахідки("outfit_dressiness_off_occasion", {"direction": "below"}),
                         "образ простіший, ніж зазвичай вдягають на таку нагоду")
        self.assertEqual(картка.слова_знахідки("outfit_dressiness_gap", {"lower": "everyday"}),
                         величина.СЛОВА["outfit_dressiness_gap"])
        for код in величини.ЗАМІНЕНІ:
            self.assertNotIn(код, картка.СЛОВА_ЗНАХІДОК)


if __name__ == "__main__":
    unittest.main()
