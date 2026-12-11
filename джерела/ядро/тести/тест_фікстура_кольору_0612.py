"""Записані склади для перевірок кольору, фактури й блиску без вироків старого суду."""
import json
from pathlib import Path
import unittest

from ядро import річ


class ФікстураКольору0612(unittest.TestCase):
    def test_записані_склади_читаються(self):
        шлях = Path(__file__).with_name("фікстури") / "колір_складу_0612.json"
        вхід = json.loads(шлях.read_text(encoding="utf-8"))
        self.assertEqual(вхід["джерело_образів"], "аудит/проби/суд-наново-0612/образи.json")
        self.assertEqual(вхід["джерело_записів"], "каталог_записи_речей_v1.json.gz")

        очікувані = [
            (
                ("ж1_робота_блуза_фото", 2, "work-contrast-1", "00015.json", "ремонт"),
                {"scheme": "neutrals_plus_accent", "scheme_reasons": ["why_first_advice"], "base": "b1",
                 "base_reasons": ["why_goal_flatter"], "saturation": "muted", "accent_place": "clothing"},
                [
                    ("#6·01", "ж-12259@musthave.ua", "верх",
                     [("dark_brown", 0.9), ("very_dark_purplish_red", 0.1)], "smooth", "matte"),
                    ("#59·02", "ж-06435@alot.com.ua", "комплект",
                     [("dark_grayish_blue", 0.9), ("dark_bluish_gray", 0.1)], "smooth", "matte"),
                    ("#189·06", "ж-09657@attico.ua", "взуття", [("black", 1)], "smooth", "silky"),
                    ("#27·08", "ж53-c69226d37380e6d59fbf@cultboutique.com.ua", "пояс",
                     [("black", 1)], "smooth", "silky"),
                ],
            ),
            (
                ("ж2_йога_зранку", 1, "fit-09", "00014.json", "вибір"),
                {"scheme": "tonal", "scheme_reasons": ["why_first_advice"], "base": "b1",
                 "base_reasons": ["why_first_advice", "why_her_contrast"], "saturation": "medium",
                 "accent_place": "none"},
                [
                    ("#68·03", "ж53-f19f5d0d3281c46ba112@25union.com.ua", "сукня",
                     [("moderate_yellowish_brown", 1)], "ribbed", "silky"),
                    ("#574·03", "ж53-36e965184e1a1da8b595@theoriginals.com.ua", "сукня",
                     None, "smooth", "matte"),
                    ("#217·05", "ж-14821@wearme.ua", "верхній_шар",
                     [("light_grayish_yellowish_brown", 0.95), ("pale_yellowish_pink", 0.05)], "textured", "matte"),
                    ("#1085·06", "ж-09452@favoriteshoes.com.ua", "взуття",
                     [("dark_brown", 0.6), ("moderate_brown", 0.3), ("dark_reddish_brown", 0.1)],
                     "short_pile", "matte"),
                ],
            ),
        ]
        self.assertEqual(len(вхід["образи"]), len(очікувані))
        for образ, (похід, палітра, речі) in zip(вхід["образи"], очікувані):
            with self.subTest(образ=похід[2]):
                self.assertEqual(tuple(образ[к] for к in ("сцена", "рука", "ід", "обмін", "вид")), похід)
                self.assertEqual(образ["палітра"], палітра)
                self.assertEqual(len(образ["речі"]), len(речі))
                for запис, (адреса, ід, слот, відтінки, фактура, блиск) in zip(образ["речі"], речі):
                    with self.subTest(адреса=адреса):
                        self.assertEqual((запис["адреса"], запис["id"], запис["слот"]), (адреса, ід, слот))
                        мітки = запис["мітки_речі"]
                        self.assertEqual((мітки["місце"], мітки["джерело_місця"]), (слот, "код"))
                        колір = ([{"shade": код, "share": частка} for код, частка in відтінки]
                                 if відтінки is not None else "невідомо")
                        self.assertEqual(мітки["код"], {"colour": колір, "surface": фактура, "shine": блиск})
                        прочитана = річ.читати(запис)
                        self.assertEqual((прочитана.ід, прочитана.слот, прочитана.збої), (ід, слот, ()))
                        for поле, значення in (("surface", фактура), ("shine", блиск)):
                            self.assertEqual((прочитана.код[поле].значення, прочитана.код[поле].джерело),
                                             (значення, "фото"))
                        if відтінки is None:
                            self.assertNotIn("colour", прочитана.код)
                            self.assertEqual(прочитана.поля["колір"].значення, "невідомо")
                        else:
                            self.assertEqual((прочитана.код["colour"].значення, прочитана.код["colour"].джерело),
                                             (tuple(колір), "фото"))


if __name__ == "__main__":
    unittest.main()
