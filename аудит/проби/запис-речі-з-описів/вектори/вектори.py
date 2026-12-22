"""Один прохід MiniLM для цілого опису й його частин. Вихід не містить текстів."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer


def речення(опис):
    return re.split(r"(?<=[.!?])\s+|\n+", опис)


def рядки(архів):
    with gzip.open(архів) as файл:
        for ід, р in map(json.loads, файл):
            yield ід, р


def одиничні(масив):
    return масив / np.maximum(np.linalg.norm(масив, axis=-1, keepdims=True), 1e-9)


class Вектори:
    def __init__(self, тека):
        опції = ort.SessionOptions()
        опції.intra_op_num_threads = 3
        self.модель = ort.InferenceSession(str(тека / "mini.onnx"), опції, providers=["CPUExecutionProvider"])
        self.токени = Tokenizer.from_file(str(тека / "tokenizer.json"))
        # Експорт має обрізання після 128 токенів за замовчуванням.
        self.токени.no_truncation()
        self.токени.no_padding()
        self.початок = self.токени.token_to_id("[CLS]")
        self.кінець = self.токени.token_to_id("[SEP]")

    def вхід(self, текст):
        return self.токени.encode(текст, add_special_tokens=False).ids

    def пакет(self, блоки):
        числа = np.zeros((len(блоки), max(map(len, блоки)) + 2), dtype=np.int64)
        маска = np.zeros_like(числа)
        for i, блок in enumerate(блоки):
            числа[i, :len(блок)+2] = [self.початок, *блок, self.кінець]
            маска[i, :len(блок)+2] = 1
        дані = dict(input_ids=числа, attention_mask=маска, token_type_ids=np.zeros_like(числа))
        вектори = self.модель.run(["last_hidden_state"], дані)[0]
        return [ряд[1:1+len(б)] for ряд, б in zip(вектори, блоки, strict=True)]

    def кодувати(self, тексти):
        частини = [[self.вхід(р) for р in речення(т)] for т in тексти]
        токени = [sum(ч, []) for ч in частини]
        блоки = [т[i:i+510] for т in токени for i in range(0, len(т), 510)]
        значення = iter(self.пакет(блоки))
        for т, ч in zip(токени, частини, strict=True):
            всі = np.concatenate([next(значення) for _ in range(0, len(т), 510)])
            границі = np.cumsum([0] + list(map(len, ч)))
            фрази = np.stack([всі[a:b].mean(axis=0) if b > a else np.zeros(384, dtype=np.float32)
                              for a, b in zip(границі, границі[1:])])
            yield одиничні(всі.mean(axis=0)), одиничні(фрази), len(т)


def зібрати(архів, тека):
    мережа = Вектори(тека)
    описи = [(ід, р["опис"], р["місце"]) for ід, р in рядки(архів)]
    # Лише порядок обчислення, не вхід мережі.
    описи.sort(key=lambda x: (str(x[2]) not in ("верх", "взуття"), len(x[1]), x[0]))
    for поч in range(0, len(описи), 256):
        вихід = тека / f"batch-{поч:05}.npz"
        блок = описи[поч:поч+256]
        відбитки = [hashlib.sha256(т.encode()).hexdigest() for _, т, _ in блок]
        if вихід.exists():
            with np.load(вихід) as кеш:
                if list(кеш["hashes"]) != відбитки or list(кеш["ids"]) != [i for i, _, _ in блок]:
                    raise ValueError(f"Інший архів у {тека}")
            continue
        результат = []
        for н in range(0, len(блок), 8):
            результат.extend(мережа.кодувати([т for _, т, _ in блок[н:н+8]]))
        весь, частини, довжини = zip(*результат, strict=True)
        np.savez(вихід, ids=[i for i, _, _ in блок], documents=np.stack(весь),
                 sentences=np.concatenate(частини).astype(np.float16), counts=list(map(len, частини)),
                 lengths=довжини, hashes=відбитки)
        print(поч + len(блок), flush=True)


if __name__ == "__main__":
    зібрати(*map(Path, sys.argv[1:]))
