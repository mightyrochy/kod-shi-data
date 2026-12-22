"""Правила корпусу на її питання (`слова_правил/розмова.py`): приходять словами названої теми — і лише тоді."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from ядро import готові_палітри, під_день, ситуація as ситуація_м, слова_правил, її_барви  # noqa: E402
from ядро.відтінки import ВІДТІНКИ  # noqa: E402
from ядро.слова_правил import розмова  # noqa: E402
from ядро.тести.ситуації import ситуація  # noqa: E402
from ядро.тести.тест_одне_вікно import ПРОФІЛЬ_ГЛИБОКИЙ, _профіль_ж3  # noqa: E402

ДЕНЬ = під_день.день(ситуація("ж3"))
ТОН = {"T6-5", "T8-A.1"}
# Положення задачі #6864 за темою, з якою жінка їх чує.
ПОЛОЖЕННЯ = {
    "size_fit": {"K-OUT-42", "K-SHO-13", "K-SHO-14", "K-END-02", "T6-3.6b", "T6-3.6f", "T6-3.6e"},
    "buying": {"R-USE-05", "R-USE-06", "R-USE-09", "T6-3.6d", "T6-3.6e", "T6-4.6"},
    "wardrobe": {"R-USE-01", "R-USE-02", "R-USE-08", "T6-3.6a"},
    "her_colours": {"K-PAL-14", "R-CHEV-08.face", "R-CHEV-02", "R-CHEV-18"}}


def _коди(*теми):
    return [с["id"] for с in слова_правил.для_тем(теми, ДЕНЬ)]


def _найдальші(профіль):
    портрет = її_барви.прочитати(профіль, ситуація_м.порожня("2026-12-22"))
    return портрет, готові_палітри.найдальші(портрет.риси, портрет.самозвіт)


class СловаТем(unittest.TestCase):
    def test_кожна_тема_несе_свої_положення_і_тон(self):
        self.assertEqual(set(розмова.ТЕМИ), set(ПОЛОЖЕННЯ))
        for тема, коди in ПОЛОЖЕННЯ.items():
            with self.subTest(тема):
                self.assertEqual(set(_коди(тема)), коди | ТОН)

    def test_без_теми_слів_нема_ні_тут_ні_в_інших_запитах(self):
        self.assertEqual(_коди(), [])
        свої = {с.код for с in розмова.СЛОВА}
        for вид in ("складання", "ремонт", "вибір", "опис", "відбір"):
            self.assertFalse(свої & {с["id"] for с in слова_правил.для(вид, ДЕНЬ, ())}, вид)

    def test_спільне_двох_тем_раз(self):
        коди = _коди("buying", "size_fit")
        self.assertEqual(len(коди), len(set(коди)))


class ЧогоУникати(unittest.TestCase):
    """K-PAL-14: найдальше від неї — протилежний бік її осей, і лише те, що й палітра зве не її."""

    def test_м_яка_глибока(self):
        портрет, далекі = _найдальші(ПРОФІЛЬ_ГЛИБОКИЙ)
        self.assertEqual(далекі["hers"], {"depth": "deep", "clarity": "soft"})
        self.assertEqual(далекі["furthest"], {"depth": "light", "clarity": "clear"})
        self.assertEqual(далекі["not_known"], ["undertone"], "підтону фото не каже")
        чужі = {ВІДТІНКИ[к]["uk"] for к in готові_палітри._Вона(портрет.риси, портрет.самозвіт).чужі}
        self.assertTrue(далекі["colours"])
        self.assertLessEqual(set(далекі["colours"]), чужі)

    def test_підтон_з_її_слів(self):
        _, далекі = _найдальші({**ПРОФІЛЬ_ГЛИБОКИЙ, "драп": {"метал": "золото"}})
        self.assertEqual((далекі["hers"]["undertone"], далекі["furthest"]["undertone"]), ("warm", "cool"))
        self.assertNotIn("not_known", далекі)

    def test_світла_шкіра_й_темне_волосся_обидва_кінці_її(self):
        _, далекі = _найдальші(_профіль_ж3())
        self.assertEqual(далекі["furthest"], {"clarity": "soft"})

    def test_без_портрета_не_знаємо(self):
        self.assertEqual(_найдальші({})[1], {"not_known": ["depth", "clarity", "undertone"]})


if __name__ == "__main__":
    unittest.main()
