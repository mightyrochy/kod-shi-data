"""Будуємо шлях від ознаки до названої речі. Не вибираємо сусіда за відстанню."""
from collections import defaultdict
import json
from pathlib import Path

from граматика import ПІДМЕТИ
from заперечення import області

НАЗВИ = {л: м for л, м, *_ in json.loads(Path(__file__).with_name("назви.json").read_text())}
ЗАЙМЕННИКИ = {"it", "its", "they", "their"}


class Опис:
    def __init__(self, слова):
        self.слова = слова
        self.леми = [с[2].lower() for с in слова]
        self.діти = defaultdict(list)
        self.заперечення = defaultdict(set)
        self.попереднє = {}
        корені = []
        for н, с in enumerate(слова):
            if н != с[5]:
                self.діти[с[5]].append(н)
            else:
                корені.append(н)
        for м, _, шлях in області(слова):
            for н in шлях:
                self.заперечення[н].add(м)
        for г, поп in zip(корені[1:], корені):
            self.попереднє[г] = поп

    def названо(self, н):
        return self.слова[н][3] == "NOUN" and self.леми[н] in НАЗВИ and self.слова[н][4] != "compound"

    def підмет(self, г):
        return [д for д in self.діти[г] if self.слова[д][4] in ПІДМЕТИ]

    def попередник(self, н):
        г = н
        while self.слова[г][5] != г:
            г = self.слова[г][5]
        поп = self.попереднє.get(г)
        if поп is None:
            return
        # Лише просте речення з одним названим предметом. Зв'язок гіпотетичний.
        черга = [поп]
        назви = []
        while черга:
            в = черга.pop()
            if self.названо(в):
                назви.append(в)
            черга.extend(self.діти[в])
        if len(назви) == 1:
            д, = назви
            if self.слова[д][5] == поп and self.слова[д][4] in ПІДМЕТИ | {"attr"}:
                return д

    def уточнення(self, н):
        власники = []
        for д in self.діти[н]:
            if self.слова[д][4] == "poss":
                власники.append(д)
            if self.слова[д][4] == "prep" and self.леми[д] in ("of", "on"):
                власники.extend(к for к in self.діти[д] if self.слова[к][4] == "pobj" and self.названо(к))
        return власники

    def крок(self, н):
        _, _, _, тип, роль, г = self.слова[н]
        if тип in ("VERB", "AUX"):
            підмет = self.підмет(н)
            if підмет:
                return підмет
            if роль in ("acl", "relcl", "conj"):
                return [г]
            return []
        if тип in ("NOUN", "PROPN"):
            власники = self.уточнення(н)
            if власники:
                return власники
        if роль in ПІДМЕТИ:
            if self.слова[г][4] == "relcl" and self.леми[н] in ("that", "which", "who"):
                return [self.слова[г][5]]
            return []
        if роль == "conj":
            while self.слова[г][4] == "conj":
                г = self.слова[г][5]
            if self.слова[г][4] in ПІДМЕТИ:
                return []
            г = self.слова[г][5]
        return [] if н == г else [г]

    def ланцюг(self, н):
        шлях = []
        while н not in шлях:
            шлях.append(н)
            if self.названо(н):
                власники = self.уточнення(н)
                if len(власники) == 1 and self.названо(власники[0]) and власники[0] not in шлях:
                    шлях.extend(власники)
                break
            if self.леми[н] == "item":
                break
            if self.леми[н] in ЗАЙМЕННИКИ:
                поп = self.попередник(н)
                if поп is not None:
                    шлях.append(поп)
                break
            далі = self.крок(н)
            if len(далі) != 1:
                break
            н, = далі
        return шлях
