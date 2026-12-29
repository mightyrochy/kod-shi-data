"""#7493. Волосся нема — теж відповідь: палітра, портрет і помади рахуються зі шкіри й очей, а «не видно» ще питаємо."""
import json
from unittest import TestCase

import bridge
import колорит_коду
from портрет_вхід import прийняти_колір
from ядро import готові_палітри as гп, знання, кольори_схеми as кс, ситуація, її_барви
from ядро.стать import ЖІНКА, ЧОЛОВІК

_ВОЛОССЯ = ("hair_depth", "hair_tone", "hair_grey")


def _портрет(чому=None, **поля):
    """Прочитане з фото; `чому` — причина, з якої волосся не названо."""
    волосся = dict.fromkeys(_ВОЛОССЯ) if чому else {"hair_depth": "deep", "hair_tone": "neutral", "hair_grey": "none"}
    return прийняти_колір(json.dumps({
        "photo": "usable", "skin_depth": "light", "skin_undertone": "neutral", "eye_family": "blue", "eye_depth": "light",
        "clarity": "clear", **волосся, "unknown": dict.fromkeys(_ВОЛОССЯ, чому) if чому else {}, **поля}))


def _колір(портрет):
    return {**портрет["зразки"], "колір_очей": портрет["колорит"]["поля"]["eye_family"],
            "колорит": {**портрет["колорит"], "слово": []}}


def _основи(хто, чому="none", драп=None, **поля):
    """(основи палітр «нейтралі + акцент», підстави цих основ, коди браку) людини, чийого волосся не названо."""
    if "clarity" in поля and поля["clarity"] is None:
        поля["unknown"] = {**dict.fromkeys(_ВОЛОССЯ, чому), "clarity": "hidden"}
    відповідь = гп.для_неї({"колір": _колір(_портрет(чому, **поля)), "sex": хто, "драп": драп or {}}, ситуація.порожня(None))
    свої = [п for п in відповідь["готові"] if п["вибір"]["схема"] == кс.СХЕМА_АКЦЕНТ]
    return ([п["вибір"]["база"] for п in свої],
            [(ч["код"], ч["риса"]) for п in свої for ч in п["чому"] if ч["роль"] == "основа"],
            {р["код"] for р in (відповідь["готові_брак"] or {"риси": ()})["риси"]})


class БезВолосся(TestCase):
    def test_нема_це_відповідь_а_не_видно_ще_питаємо(self):
        портрет = _портрет("none")
        self.assertEqual((портрет["стан"], портрет["повтор"], портрет["зразки"]["волосся"]), ("готово", None, None))
        self.assertEqual({портрет["колорит"]["невідомо"][п] for п in _ВОЛОССЯ}, {"none"})
        self.assertEqual(_портрет("hidden")["стан"], "частково")
        # шкіра без причини «нема» не буває
        без_шкіри = _портрет("none", skin_depth=None, unknown={"skin_depth": "none", "hair_depth": "none"})
        self.assertEqual((без_шкіри["колорит"]["невідомо"]["skin_depth"], без_шкіри["стан"]), ("hidden", "частково"))
        # шкіри не видно з названої причини, а волосся нема: удруге читати нічого
        темно = _портрет("none", skin_depth=None, unknown={"skin_depth": "light", **dict.fromkeys(_ВОЛОССЯ, "none")})
        self.assertEqual((темно["стан"], темно["повтор"]), ("частково", None))

    def test_моделі_що_читає_жінку_причини_нема(self):
        self.assertNotIn(колорит_коду.НЕМА_ВОЛОССЯ, колорит_коду.ПРИЧИНИ)

    def test_палітри_й_портрет_без_волосся(self):
        for чому in (None, "none"):
            with self.subTest(чому=чому):
                колір = _колір(_портрет(чому))
                меню = json.loads(bridge.виклик("палітри", json.dumps(колір, ensure_ascii=False)))
                self.assertGreaterEqual(len(меню["готові"]), 3)
                риси = {к.get("риса") for п in меню["готові"] for к in п["чому"]}
                self.assertEqual(("очі" in риси, "волосся" in риси), (True, чому is None))
                портрет = знання.портрет_і_палітра({"профіль": {"колір": колір}}, ситуація.порожня(None))[0]
                self.assertEqual(портрет["шкіра"]["depth_band"], "light")
                self.assertTrue(її_барви.колір_профілю({"колір": колір})[1])
                self.assertTrue(json.loads(bridge.виклик("помади", json.dumps(колір)))["поділ"]["є"])

    def test_у_браку_волосся_лише_коли_його_не_видно(self):
        """Чого нема, того екран не питає; «не видно» — питає, як і питав."""
        for чому, є in (("none", False), ("hidden", True)):
            for хто in ({}, {"sex": ЖІНКА}, {"sex": ЧОЛОВІК}):
                with self.subTest(чому=чому, **хто):
                    меню = json.loads(bridge.виклик("палітри", json.dumps({**_колір(_портрет(чому)), **хто}, ensure_ascii=False)))
                    брак = меню["готові_брак"]
                    self.assertEqual("волосся" in {р["риса"] for р in брак["риси"]}, є)
                    self.assertEqual("palette_hair_unknown" in json.dumps(брак), є)

    def test_нейтралі_з_акцентом_мають_основу(self):
        """K-PAL-06: основа — власна нейтраль людини; волосся в підставах і в браку не згадано."""
        for хто in (ЖІНКА, ЧОЛОВІК):
            for поля in ({}, {"skin_depth": "deep", "eye_family": "brown", "eye_depth": "deep"},
                         {"eye_family": "grey", "clarity": "mid_chroma"}, {"clarity": None}):
                with self.subTest(хто=хто, **поля):
                    основи, підстави, брак = _основи(хто, **поля)
                    портрет = її_барви.прочитати({"колір": _колір(_портрет("none", **{к: в for к, в in поля.items() if в}))},
                                                 ситуація.порожня(None))
                    self.assertTrue(основи)
                    self.assertTrue(all(кс.нейтраль_коду(к).роль == "так" for к in основи))
                    if "clarity" not in поля or поля["clarity"]:
                        self.assertTrue(гп._Вона(портрет.риси, портрет.самозвіт).не_її.isdisjoint(основи))
                    self.assertTrue({риса for _, риса in підстави} <= {"ясність", "шкіра", "очі"}, підстави)
                    self.assertFalse({код for код in брак if "hair" in код}, брак)

    def test_чоловікові_темно_синє_а_при_світлій_шкірі_середнє(self):
        """K-MEN-16, K-MEN-15; певно теплому холодного синього й сірого нема (K-PAL-01)."""
        self.assertEqual(_основи(ЧОЛОВІК, skin_depth="mid_deep")[0][0], "dark_blue")
        self.assertEqual(_основи(ЧОЛОВІК)[0][0], "dark_grayish_blue")
        теплий = _основи(ЧОЛОВІК, skin_undertone="warm", драп={"метал": "gold", "білий": "cream"})[0]
        self.assertTrue(теплий)
        self.assertTrue(all(кс.нейтраль_коду(к).родина == "тепла" for к in теплий), теплий)

    def test_таких_основ_щонайбільше_дві_видимо_різні(self):
        for хто in (ЖІНКА, ЧОЛОВІК):
            риси = гп._Вона(її_барви.прочитати({"колір": _колір(_портрет("none"))}, ситуація.порожня(None)).риси, None)
            основи = [код for код, _ in гп._Складання(риси, гп.День(), хто)._нейтраль_людини()]
            self.assertEqual(len(основи), 2)
            self.assertTrue(гп.видно(*основи))

    def test_волосся_є_чи_не_видно_палітри_за_їхнім_словом_ті_самі_для_обох(self):
        for чому in (None, "hidden"):
            профіль = {"колір": _колір(_портрет(чому)), "палітра": {"схема": "тональна"}}
            її, його = (гп.для_неї(dict(профіль, sex=хто), ситуація.порожня(None)) for хто in (ЖІНКА, ЧОЛОВІК))
            self.assertEqual(її, його)
        self.assertIn("palette_hair_unknown", _основи(ЧОЛОВІК, "hidden")[2])

    def test_екран_передає_стать(self):
        колір = {**_колір(_портрет("none", skin_depth="mid_deep")), "sex": ЧОЛОВІК}
        меню = json.loads(bridge.виклик("палітри", json.dumps(колір, ensure_ascii=False)))
        self.assertIn("dark_blue", [п["вибір"]["база"] for п in меню["готові"]])
