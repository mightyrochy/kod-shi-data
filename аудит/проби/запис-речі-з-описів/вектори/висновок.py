"""Чи випливає твердження з уривка? Незалежна локальна модель NLI."""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from пошук import ТУТ, ПИТАННЯ, Вектори, запити, прочитати, рядки
from уривки import відібрати


class Висновок:
    def __init__(self, тека):
        опції = ort.SessionOptions()
        опції.intra_op_num_threads = 3
        self.модель = ort.InferenceSession(str(тека / "nli.onnx"), опції, providers=["CPUExecutionProvider"])
        self.токени = Tokenizer.from_file(str(тека / "nli-tok.json"))
        self.токени.no_truncation()
        self.токени.enable_padding(pad_id=0, pad_token="[PAD]")

    def бали(self, пари):
        for поч in range(0, len(пари), 8):
            серія = self.токени.encode_batch(пари[поч:поч+8])
            дані = dict(input_ids=np.array([р.ids for р in серія], dtype=np.int64),
                        attention_mask=np.array([р.attention_mask for р in серія], dtype=np.int64))
            assert дані["input_ids"].shape[1] <= 512
            бали = self.модель.run(None, дані)[0]
            # id2label в config.json моделі. 0 суперечить, 1 випливає, 2 невідомо.
            yield from (бали.argmax(axis=1) == 1)


def проба(дані, модель):
    мітки = json.loads((ТУТ / "свідчення.json").read_text())
    уривки = json.loads((ТУТ / "з_уривків.json").read_text())
    результати = {}
    пари = {}
    for ід, м, номери, текст in дані:
        for н, (теза, _) in enumerate(ПИТАННЯ[м].values()):
            ключ = ід, н
            а, б = мітки[ід]
            результати[ключ] = bool(а[н]), bool(б[н])
            пари[ключ] = (" ".join(текст[i] for i in sorted(номери[н])), теза)
    for режим in ("три речення", "лише названі читачем"):
        if режим == "лише названі читачем":
            тексти = {і: т for і, _, _, т in дані}
            пари = {(і, н): (" ".join(тексти[і][i] for i in sorted(уривки[і][н])), теза)
                    for (і, н), (_, теза) in пари.items() if уривки[і][н]}
        прийнято = {к for к, є in zip(пари, модель.бали(list(пари.values())), strict=True) if є}
        рах = Counter()
        for к, (а, б) in результати.items():
            if а == б:
                рах[а, к in прийнято] += 1
        print(режим, len(пари), dict(рах), flush=True)


if __name__ == "__main__":
    архів, тека = map(Path, sys.argv[1:])
    записи = dict(рядки(архів))
    дані = list(відібрати(записи, прочитати(тека, записи), запити(Вектори(тека))))
    проба(дані, Висновок(тека))
