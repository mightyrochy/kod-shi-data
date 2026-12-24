"""Давній запис речі зі станами «невідомо» й «не стосується» (корінь `Річ-запис-речі`): читачі не беруть їх за факт.
Моделей тест не кличе: записи — готові."""
import unittest

from ядро import пошук_покупки, покриття_запису, річ
from ядро.питання_речі import РЕДАКЦІЯ
from ядро.поняття import НЕВІДОМО, НЕ_СТОСУЄТЬСЯ


class РічІЧитачі(unittest.TestCase):
    """Читач не дістає ні «не стосується», ні «невідомо» як факт."""

    КОД = {"kind": "blouse", "collar": "band", "lapel_type": НЕ_СТОСУЄТЬСЯ, "print": НЕВІДОМО, "hood": НЕВІДОМО,
           "fastening": "none"}

    def setUp(self):
        self.запис = {"місце": "верх", "код": dict(self.КОД), "повний_запис": True}
        self.рядок = {"id": "т", "ід": "т", "слот": "верх", "мітки_речі": self.запис}

    def test_річ(self):
        р = річ.читати(self.рядок)
        self.assertEqual({"lapel_type", "print", "hood"} & set(р.код), set())
        self.assertNotEqual(р.поля["візерунок"].значення, "solid")

    def test_стилістці_й_судді(self):
        код = річ.запис_фото(self.рядок)["код"]
        self.assertNotIn(НЕ_СТОСУЄТЬСЯ, код.values())
        self.assertEqual(код["hood"], НЕВІДОМО)
        self.assertEqual(self.запис["код"]["lapel_type"], НЕ_СТОСУЄТЬСЯ)  # збережене не міняється

    def test_пошук_покупки(self):
        рядок = dict(self.рядок, запис={"редакція": РЕДАКЦІЯ, "рядки": "place top | kind blouse"})  # про рисунок мовчить
        точні, (знахідка,), лічба = пошук_покупки.знайти([рядок], {"record": {"kind": ["blouse"], "pattern": ["none"]}})
        self.assertEqual((точні, знахідка.інше, знахідка.не_сказано), ([], (), ("pattern",)))
        self.assertEqual(лічба["без_коду"], {"pattern": 1})

    def test_покриття_запису(self):
        стани = [покриття_запису.стан_поля(self.запис, п) for п in ("lapel_type", "hood", "fastening")]
        self.assertEqual(стани, [покриття_запису.НЕВІДОМЕ, покриття_запису.НЕВІДОМЕ, покриття_запису.ВІДСУТНЄ])

    def test_частина_комплекту(self):
        код = {"kind": "set", "parts": [
            {"kind": "jacket", "slot": "верх", "collar": "band", "lapel_type": НЕ_СТОСУЄТЬСЯ, "hood": НЕВІДОМО},
            {"kind": "trousers", "slot": "низ", "print": "none"}]}
        р = {"місце": "комплект", "код": код, "повний_запис": True}
        рядок = {"id": "т", "ід": "т", "слот": "комплект", "мітки_речі": р}
        перша_річ = річ.частини(річ.читати(рядок))[0]
        self.assertEqual({"lapel_type", "hood"} & set(перша_річ.код), set())
        self.assertNotIn("lapel_type", річ.запис_фото(рядок)["код"]["parts"][0])


if __name__ == "__main__":
    unittest.main()
