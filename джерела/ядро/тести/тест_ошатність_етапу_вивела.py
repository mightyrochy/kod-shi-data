"""Щабель етапу: сказала вона його сама чи його вивела модель з норми нагоди (`stages[].formality_derived`).

Її слова про щабель беруться як є — і в смугах етапів, як у дня; норма (вечір + світська гілка — щабель угору) лише для
виведеного. Входи — записана відповідь моделі, а не складені рукою `Етап`."""
import unittest

from ядро import ситуація
from ядро.тести import ситуації

_РЕПЛІКА = "зранку робота в офісі, а ввечері святкова вечеря в ресторані"


def _день(**вечеря_поля):
    вечеря = {"place": "restaurant_upscale", "outdoors": False, "part_of_day": "evening", "occasion": "celebration",
              "formality": "smart", "formality_branch": "social", "quote": "ввечері святкова вечеря в ресторані",
              **вечеря_поля}
    відповідь = ситуації._в(
        {"occasion": ситуації._ф("work", "робота")},
        stages=[{"place": "office", "outdoors": False, "part_of_day": "morning", "occasion": "work",
                 "formality": "neat", "quote": "зранку робота в офісі"}, вечеря])
    return ситуації.прогнати([{"хто": "вона", "текст": _РЕПЛІКА}], [{"текст": відповідь}] * 4)


class ОшатністьЕтапуВивела(unittest.TestCase):
    def test_її_щабель_береться_як_є_а_виведений_іде_крізь_норму(self):
        сама, збій, _ = _день()
        self.assertIsNone(збій)
        вивела, збій, _ = _день(formality_derived=True)
        self.assertIsNone(збій)
        смуги = lambda с: {н: (а, б) for н, а, б in с.виведено["смуги_етапів"].значення}  # noqa: E731
        self.assertEqual(смуги(сама)[1], (7, 7))
        self.assertEqual(смуги(вивела)[1], (8, 8))
        self.assertEqual(смуги(сама)[0], смуги(вивела)[0])
        self.assertFalse(сама.сказала["етапи"][1].ошатність_вивела)
        self.assertTrue(вивела.сказала["етапи"][1].ошатність_вивела)

    def test_ознака_лишається_в_записі_для_наступної_розмови_й_переживає_перечитування(self):
        from ядро import запит
        вивела, _, _ = _день(formality_derived=True)
        for стан in (вивела, ситуація.з_json(вивела.в_json())):
            записане = запит._записано(стан)["stages"]
            self.assertEqual([е.get("formality_derived") for е in записане], [None, True])
            self.assertTrue(стан.сказала["етапи"][1].ошатність_вивела)

    def test_ознака_без_щабля_етапу_відхиляється(self):
        _, збій, _ = _день(formality=None, formality_branch=None, formality_derived=True)
        self.assertIsNotNone(збій)


if __name__ == "__main__":
    unittest.main()
