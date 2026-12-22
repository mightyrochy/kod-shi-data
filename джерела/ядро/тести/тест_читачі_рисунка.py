"""Спільний вигляд рисунка в суді образу, фокусах та перевірці палітри."""
from dataclasses import replace
from unittest import TestCase

from ядро import величини, палітра_рисунка, поверхні, суд
from ядро.поняття import Збій
from ядро.тести.величини_спільне import _день, _одяг
from ядро.тести.тест_н2 import _запис
from ядро.тести.тест_величина_обіцянка_схеми import _ситуація, одяг, скласти
from ядро.тести.тест_палітра_рисунка import _ПРИНТ
from ядро.величини import фокус


class ЧитачіРисунка(TestCase):
    def test_видимість_суцільного_рисунка_в_суді_образу(self):
        день = _ситуація()
        верх = одяг("в", "верх", "vivid_red")
        верх["мітки_речі"]["код"]["print"] = [_ПРИНТ]
        низ = одяг("н", "низ", "black")
        низ["мітки_речі"]["код"]["print"] = "none"
        шар = _запис("ш", "верхній_шар", тип="пальто", мітки_речі={
            "місце": "верхній_шар", "код": {"print": "none"},
        })
        пул, образ = скласти(день, (верх, низ, шар), "в", "н", "ш")
        адреси = {р.ід: н for н, р in пул.записи.items()}

        for носіння, очікування, поле in (
            ((), "немає_входу", "видимість рисунка"),
            (({"item": адреси["ш"], "unbuttoned": "yes"},), "немає_входу", "персональна палітра"),
            (({"item": адреси["ш"], "unbuttoned": "yes"}, {"item": адреси["в"], "print_visible": "no"}), "нема_чого", None),
        ):
            with self.subTest(носіння=носіння):
                вирок = суд.судити(replace(образ, носіння=носіння), день, пул, {})
                self.assertNotIsInstance(вирок, Збій)
                пункт = вирок.чекліст["palette.print_dominant_hers"]
                self.assertEqual(пункт["стан"], очікування)
                if поле:
                    self.assertIn(поле, пункт["поле"])

    def test_колір_рисунка_береться_з_його_частини_комплекту(self):
        for відтінок in (None, "vivid_yellow", "vivid_red"):
            with self.subTest(відтінок=відтінок):
                частина = {"slot": "верх", "kind": "shirt", "print": [_ПРИНТ]}
                if відтінок:
                    частина["colour"] = [{"shade": відтінок, "share": 1}]
                комплект = _одяг("к", "комплект", colour=[{"shade": "vivid_red", "share": 1}],
                                 parts=[частина, {"slot": "низ", "kind": "trousers", "print": "none"}])
                рисунок, = поверхні.прочитати((комплект,)).рисунки
                self.assertEqual((рисунок.ід, палітра_рисунка.домінанта(рисунок)), ("к", відтінок))

    def test_підтверджене_тло_не_є_рисунком_образу(self):
        річ = _одяг("в", "верх", print=[dict(_ПРИНТ, contrast="tonal")])
        for вдягнено, тло in (({"в": {"print_role": "background"}}, True), ({}, False)):
            рисунок, = поверхні.прочитати((річ,), вдягнено).рисунки
            self.assertEqual(bool(рисунок.тло), тло)

    def test_невидимий_розміщений_мотив_не_дає_другого_фокуса(self):
        верх = _одяг("в", "верх", print=[dict(_ПРИНТ, placement="placed", where="front", scale="large")])
        низ = _одяг("н", "низ", print=[dict(_ПРИНТ, motif="animals", placement="placed", where="front", scale="large")])
        день = _день()
        for вдягнено, іди in (({}, ("в", "н")), ({"в": {"print_visible": "no"}}, ("н",))):
            with self.subTest(вдягнено=вдягнено):
                рахунок = величини.виміри((верх, низ), день, вдягнено=вдягнено)
                self.assertEqual(рахунок[фокус][0], іди)

    def test_мотив_на_грудях_спереду_так_само_як_нижче(self):
        верх = _одяг("в", "верх", print=[dict(_ПРИНТ, placement="placed", where="bust", scale="large")])
        вигляд = поверхні.прочитати((верх,))
        self.assertEqual((вигляд.рисунки[0].видно, фокус.фокуси((верх,), вигляд=вигляд)[0]), ("так", ("в",)))

    def test_носіння_єдиного_рисунка_комплекту(self):
        мотив = dict(_ПРИНТ, placement="placed", where="front", scale="large")
        верх = {"slot": "верх", "kind": "shirt", "print": [мотив]}
        низ = {"slot": "низ", "kind": "trousers", "print": "none"}
        комплект = _одяг("к", "комплект", parts=[верх, низ])
        інша = _одяг("с", "сумка", print=[dict(мотив, motif="animals")])
        for показано, іди in (("yes", ("к", "с")), ("no", ("с",))):
            як = {"к": {"print_visible": показано, "print_role": "lead"}}
            вигляд = поверхні.прочитати((комплект, інша), як)
            self.assertEqual(фокус.фокуси((комплект, інша), вигляд=вигляд)[0], іди)
            self.assertEqual([п.роль for п in вигляд.рисунки if п.ід == "к"],
                             ["lead"] if показано == "yes" else [])
        сховано = {"к": {"visible_under_coat": "no", "print_visible": "yes", "print_role": "lead"}}
        self.assertFalse(поверхні.прочитати((комплект,), сховано).рисунки)

    def test_носіння_не_обирає_між_рисунками_частин(self):
        мотив = dict(_ПРИНТ, placement="placed", where="front")
        for другий in (None, [dict(мотив, motif="animals")]):
            низ = {"slot": "низ", "kind": "trousers"}
            if другий is not None:
                низ["print"] = другий
            комплект = _одяг("к", "комплект", parts=[
                {"slot": "верх", "kind": "shirt", "print": [мотив]}, низ])
            без = поверхні.прочитати((комплект,)).рисунки
            self.assertEqual(len(без), 2)
            for показано in ("no", "yes"):
                як = {"к": {"print_visible": показано, "print_role": "lead"}}
                self.assertEqual(поверхні.прочитати((комплект,), як).рисунки, без)

    def test_добір_і_суд_бачать_ту_саму_частину_комплекту(self):
        from ядро.рисунок import виразний

        частина = {"slot": "верх", "kind": "shirt", "print": [
            dict(_ПРИНТ, contrast="high", scale="medium", placement="all_over")]}
        комплект = _одяг("к", "комплект", parts=[частина, {"slot": "низ", "kind": "trousers", "print": "none"}])
        self.assertTrue(виразний(комплект))
        рисунок, = поверхні.прочитати([комплект]).рисунки
        self.assertEqual((рисунок.ід, рисунок.річ.слот, рисунок.видно), ("к", "верх", "так"))
        self.assertFalse(поверхні.прочитати([комплект], {"к": {"visible_under_coat": "no"}}).рисунки)
