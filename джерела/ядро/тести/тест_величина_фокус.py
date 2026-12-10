"""K-CRA-02 на записах каталогу й носінні образу."""

import unittest

from ядро import величини
from ядро.поняття import Ситуація
from ядро.тести.величини_спільне import _день, _одяг

# Поля принту з каталог_записи_речей_v1.json.gz.
_ВЕРХ = _одяг("ж-02114@wearme.ua", "верх", print=[
    {"motif": "monogram", "placement": "placed", "where": "front", "contrast": "high", "scale": "large"},
])
_НИЗ = _одяг("ж53-17d948463abfb482a75b@pitaya.ua", "низ", print=[
    {"motif": "animals", "placement": "placed", "where": "front", "contrast": "high", "scale": "large"},
])


class ОдинФокус(unittest.TestCase):
    def test_два_різні_мотиви_дають_одну_заяву_образу(self):
        з = list(величини.заяви({_ВЕРХ.ід: 1, _НИЗ.ід: 2}, Ситуація(1), [_ВЕРХ, _НИЗ]))
        фокуси = [(п, к, і, д["факти"], д["вага"]) for п, к, і, д in з if п == "K-CRA-02"]
        self.assertEqual(фокуси, [("K-CRA-02", "outfit_multiple_foci", (1, 2), {"at_least": 2}, None)])
        self.assertTrue(величини.слова("outfit_multiple_foci", {"at_least": 2}))

    def test_видимість_і_брак_входу(self):
        в = величини.ВЕЛИЧИНИ["фокус"]
        шар = _одяг("шар", "верхній_шар")
        склад = [_ВЕРХ, _НИЗ, шар]
        невидимо = {_ВЕРХ.ід: {"visible_under_coat": "no"}, _НИЗ.ід: {"visible_under_coat": "yes"}}
        заяви, невідомі = в.причини(склад, _день(), вдягнено=невидимо)
        self.assertEqual(заяви, ())
        self.assertEqual(невідомі, {в.КІЛЬКА})
        явно_видно = {**невидимо, _ВЕРХ.ід: {"visible_under_coat": "yes"}}
        self.assertEqual(в.причини(склад, _день(), вдягнено=явно_видно)[0][0][1], {"at_least": 2})
        без_даних = [_одяг("верх", "верх"), _одяг("низ", "низ")]
        заяви, невідомі = в.причини(без_даних, _день())
        self.assertEqual(заяви, ())
        self.assertEqual(невідомі, set(в.ПРАВИЛА))
