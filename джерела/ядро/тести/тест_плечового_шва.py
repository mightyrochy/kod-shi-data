"""Передача фактів про плечовий шов з каталогу й гардероба."""
import hashlib
import json
import unittest

from ядро import запис, записи_речей, річ


class ПлечовийШов(unittest.TestCase):
    def test_річ_і_її_частина_мають_окремі_свідчення(self):
        опис = "dropped"
        дані = {"місце": "комплект", "повний_запис": True, "крамниця": ["shoulder_seam"],
                "код": {"kind": "set", "shoulder_seam": опис, "parts": [
                    {"kind": "blouse", "shoulder_seam": опис},
                    {"kind": "pullover", "shoulder_seam": "not dropped"}]}}
        записи_речей._доповнити_плечі({"а": дані}, {
            hashlib.sha256(опис.encode()).hexdigest(): {"shoulder_position": "dropped"}})
        р = річ.читати({"id": "а", "слот": "комплект", "мітки_речі": дані})
        self.assertEqual(р.код["shoulder_position"].джерело, "крамниця")
        блуза, светр = річ.частини(р)
        self.assertEqual(блуза.код["shoulder_position"].значення, "dropped")
        self.assertEqual(блуза.код["shoulder_position"].джерело, "фото")
        self.assertNotIn("shoulder_symmetry", блуза.код)
        self.assertNotIn("shoulder_position", светр.код)

    def test_гардероб_отримує_ті_самі_коди(self):
        дані = {"kind": "shirt", "shoulder_position": {"uncertain": ["at_shoulder", "dropped"]},
                "shoulder_symmetry": "asymmetric"}
        одяг = запис.з_опису("A shirt.", json.dumps({"code": дані}), "верх")
        р = річ.читати({"id": "в", "слот": "верх", "мітки_речі": одяг})
        self.assertEqual(р.код["shoulder_position"].межі, ("at_shoulder", "dropped"))
        self.assertEqual(р.код["shoulder_symmetry"].значення, "asymmetric")
        self.assertEqual(р.код["shoulder_symmetry"].джерело, "фото")
