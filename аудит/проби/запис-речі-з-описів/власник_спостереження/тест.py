"""Відмови на зсуві відповідей і переході від невидимості до відсутності."""
import unittest
from привязка import привязати, для_опису, узгодити
from запис_звязків import запит, записати
from звести import ТУТ, читати


class Перевірка(unittest.TestCase):
    def test_місце(self):
        т = "A green cuff and a white cuff."
        self.assertEqual(привязати(т, 2, 7, "P/cuff")[0], "кілька")
        self.assertEqual(привязати(т, 2, 12, "P/cuff"), ["P", "+", [8, 12]])
        self.assertEqual(привязати(т, 2, 12, "P/sleeve")[0], "немає слова")
        self.assertEqual(привязати(т, 2, 12, "P/uff")[0], "немає слова")

    def test_застереження(self):
        а, б = (привязати("back", 0, 4, м) for м in ("!P/back", "~P/back"))
        self.assertNotEqual(а, б)
        self.assertEqual(узгодити(а, б), "різні класи або стани")
        self.assertEqual(узгодити(а, а), "застереження")

    def test_одна_річ(self):
        і, р = next(читати(ТУТ / "записи.jsonl.gz"))
        вузли = next(в for ф in ("картки", "проба")
                     for к, _, в in читати(ТУТ.parent / "згадування" / f"{ф}.jsonl.gz") if і == к)
        текст, місце = р["опис"], р["місце"]
        адреси, аркуш = запит(текст, місце, вузли)
        мітка = аркуш.split()[0]
        for рядок in (мітка, мітка+" T"*(len(адреси)+1), "чужа"+" T"*len(адреси)):
            вихід = для_опису(текст, адреси, рядок)
            self.assertTrue(all(с[0] == "довжина або ID" for с in вихід))
        запис = записати(текст, місце, вузли, адреси, [мітка+" T"*len(адреси)])
        self.assertEqual(запис["опис"], текст)
        self.assertTrue(all(п[-1] == "одне читання" for п in запис["підказки"]))
        with self.assertRaises(ValueError):
            записати(текст, місце, вузли, адреси[:-1], [])


if __name__ == "__main__":
    unittest.main()
