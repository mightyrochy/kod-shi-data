"""K-SHO-05 на записах чобіт і спідниць з каталогу, від складу до картки."""
import json
import unittest
from pathlib import Path

from ядро import запит, картка, під_день, пул, розбір, суд
from ядро.величини import край_халяви
from ядро.поняття import Збій, Ситуація
from ядро.тести.величини_спільне import _із_записами
from ядро.тести.тест_н2 import _запис

_КАТАЛОГ = Path(__file__).with_name("фікстури") / "край_халяви_5949.json"
_ВЕРХ = "ж-12267@musthave.ua"
_МІДІ = "ж-06369@sunwin-store.com"
_ДОВГА = "ж-06595@cultboutique.com.ua"
_НЕПЕВНИЙ_ПОДІЛ = "ж53-253ba735dda754016088@pitaya.ua"
_ДО_ЛИТКИ = "ж-09891@emmeliedelage.com"
_ДО_ЩИКОЛОТКИ = "ж-11445@theoriginals.com.ua"
_НЕПЕВНА_ХАЛЯВА = "ж53-8a50c7f83cea283c09b8@theoriginals.com.ua"
_ПРАВИЛО = "K-SHO-05"
_КОД = "outfit_boot_shaft_at_widest_calf"
_ЗАПИСИ = {
    _ВЕРХ: "place top | kind cami or bandeau | hem waist",
    _МІДІ: "place bottom | kind skirt | hem below knee",
    _ДОВГА: "place bottom | kind skirt | hem ankle",
    _НЕПЕВНИЙ_ПОДІЛ: "place bottom | kind skirt | hem below knee / widest calf",
    _ДО_ЛИТКИ: "place shoes | kind tall boots | shoe top ends at widest calf",
    _ДО_ЩИКОЛОТКИ: "place shoes | kind heeled ankle boots | shoe top ends at ankle",
    _НЕПЕВНА_ХАЛЯВА: "place shoes | kind tall boots | shoe top ends at widest calf / below calf",
}


class КрайХаляви(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Збирає один пул із певними записами речей і лишає погоду неназваною."""
        каталог = json.loads(_КАТАЛОГ.read_text(encoding="utf-8"))["записи"]
        cls.день = Ситуація(1)
        рядки = [_запис(ід, каталог[ід]["місце"], мітки_речі=каталог[ід])
                 for ід in (_ВЕРХ, _МІДІ, _ДОВГА, _НЕПЕВНИЙ_ПОДІЛ, _ДО_ЛИТКИ, _ДО_ЩИКОЛОТКИ, _НЕПЕВНА_ХАЛЯВА)]
        cls.пул = _із_записами(пул.зібрати(cls.день, 1, 37, рядки), _ЗАПИСИ)
        cls.номери = {р["ід"]: р["н"] for р in cls.пул.речі}

    def _суд(self, низ, взуття, **носіння):
        """Читає склад з дроту, за потреби зі словами про видимість взуття."""
        вхід = {"id": "o1", "items": [self.номери[ід] for ід in (_ВЕРХ, низ, взуття)]}
        if носіння:
            вхід["worn"] = [dict(item=self.номери[взуття], **носіння)]
        образ = розбір.прийняти_образ("складання", self.пул, (), self.пул.записи)("o1", вхід)
        self.assertNotIsInstance(образ, Збій)
        вирок = суд.судити(образ, self.день, self.пул, {})
        self.assertNotIsInstance(вирок, Збій)
        return образ, вирок

    def test_видима_халява_дійшла_до_ремонту_і_картки(self):
        образ, вирок = self._суд(_МІДІ, _ДО_ЛИТКИ)
        заяви = [з for з in вирок.заяви if з.правило == _ПРАВИЛО]
        self.assertEqual(len(заяви), 1)
        заява, = заяви
        номер = self.номери[_ДО_ЛИТКИ]
        self.assertEqual((заява.код, заява.речі, заява.адресат), (_КОД, (номер,), "картка"))
        self.assertEqual(заява.значення["ремонт"], [{"item": номер, "options": [self.номери[_ДО_ЩИКОЛОТКИ]]}])
        ремонт = запит.запит("ремонт", self.пул, self.день, {}, образи=(образ,), вироки={образ.ід: вирок})
        self.assertNotIsInstance(ремонт, Збій)
        тіло = json.loads(ремонт.модель["messages"][0]["content"])
        self.assertIn("visible top edge", тіло["task"]["statement_codes"][_КОД])
        знахідка, = [з for з in тіло["verdict"][0]["findings"] if з["rule"] == _ПРАВИЛО]
        self.assertEqual((знахідка["code"], знахідка["items"], знахідка["repair"]),
                         (_КОД, [номер], заява.значення["ремонт"]))
        склад = картка.зібрати(образ, вирок, None, self.пул, (), ситуація=self.день)
        рядок, = [з for з in склад.заяви_картки if з["правило"] == _ПРАВИЛО]
        self.assertEqual(рядок["речі"], (_ДО_ЛИТКИ,))
        self.assertIn("найширшій частині литки", рядок["для_неї"])

    def test_халяву_яку_вона_просила_не_судять(self):
        """Чоботи до найширшого місця литки — її слово; прохання про інший край правила не спиняє."""
        речі = [self.пул.записи[self.номери[ід]] for ід in (_ВЕРХ, _МІДІ, _ДО_ЛИТКИ)]
        for край, адреси in (("widest calf", ()), ("knee", (_ДО_ЛИТКИ,))):
            with self.subTest(край):
                прохання = {"source": "wishes", "her_wish": {"kind": ("tall boots",), "shoe.top ends at": (край,)}}
                self.assertEqual(край_халяви.виміряти(речі, під_день.День(бажання=(прохання,)))[0], адреси)

    def test_прикритий_край_і_край_біля_щиколотки_мовчать(self):
        for низ, пара, носіння in ((_ДОВГА, _ДО_ЛИТКИ, {}), (_МІДІ, _ДО_ЩИКОЛОТКИ, {}),
                                   (_МІДІ, _ДО_ЛИТКИ, {"visible_under_coat": "no"})):
            with self.subTest(низ=низ, пара=пара, носіння=носіння):
                _, вирок = self._суд(низ, пара, **носіння)
                self.assertNotIn(_ПРАВИЛО, {з.правило for з in вирок.заяви})

    def test_непевний_поділ_або_халява_не_дають_зауваження(self):
        for низ, пара in ((_НЕПЕВНИЙ_ПОДІЛ, _ДО_ЛИТКИ), (_МІДІ, _НЕПЕВНА_ХАЛЯВА)):
            with self.subTest(низ=низ, пара=пара):
                _, вирок = self._суд(низ, пара)
                self.assertNotIn(_ПРАВИЛО, {з.правило for з in вирок.заяви})
