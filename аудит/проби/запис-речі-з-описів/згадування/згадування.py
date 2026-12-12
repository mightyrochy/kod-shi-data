"""Локальний F-coref. На вході токени spaCy. Межі від нуля, права межа не входить."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import types
from functools import cache

import torch
from tokenizers import Tokenizer
from transformers import RobertaConfig


@cache
def мережа(тека):
    # Завантажуємо лише обчислювальні модулі бібліотеки, без тренера й datasets.
    модуль = types.ModuleType("fastcoref")
    модуль.__path__ = importlib.util.find_spec("fastcoref").submodule_search_locations
    sys.modules["fastcoref"] = модуль
    from fastcoref.coref_models.modeling_fcoref import FCorefModel
    файл = тека / "pytorch_model.bin"
    with файл.open("rb") as ф:
        if hashlib.file_digest(ф, "sha256").hexdigest() != "30ea6efe2bce49a857fe8aba41dcfe28b4147f77e3dec9f14100950bf4de1aa5":
            raise ValueError("Інший знімок моделі")
    модель = FCorefModel(RobertaConfig.from_json_file(тека / "config.json"))
    параметри = torch.load(файл, map_location="cpu", weights_only=True)
    зайві = модель.load_state_dict(параметри, strict=False)
    assert not зайві.missing_keys and set(зайві.unexpected_keys) <= {"roberta.embeddings.position_ids"}, зайві
    return модель.eval(), Tokenizer.from_file(str(тека / "tokenizer.json"))


@torch.inference_mode()
def групи(мережа, слова):
    from fastcoref.utilities.util import create_clusters, create_mention_to_antecedent
    модель, поділ = мережа
    частини = поділ.encode(слова, is_pretokenized=True)
    індекси = частини.word_ids
    вхід = torch.tensor(частини.ids)
    межа = модель.config.coref_head["max_segment_len"]
    довжина = min(len(вхід), межа)
    к = len(вхід) // довжина * довжина
    дані = вхід[:к].view(1, -1, довжина)
    хвіст = вхід[к:].unsqueeze(0) if к < len(вхід) else вхід[к:]
    пакет = {"input_ids": дані, "attention_mask": torch.ones_like(дані),
             "leftovers": {"input_ids": хвіст, "attention_mask": torch.ones_like(хвіст)}}
    поч, кін, _, оцінки = модель(пакет, return_all_outputs=True)
    _, пари = create_mention_to_antecedent(поч.numpy(), кін.numpy(), оцінки.numpy())
    for група in create_clusters(пари):
        згадки = {(індекси[а], індекси[б]+1) for а, б in група
                  if індекси[а] is not None and індекси[б] is not None}
        if len(згадки) > 1:
            yield sorted(згадки)


if __name__ == "__main__":
    зразок = мережа(Path(sys.argv[1]))
    for рядок in sys.stdin:
        і, хеш, вузли = json.loads(рядок)
        слова = [в[1] for в in вузли]
        print(json.dumps([і, хеш, sorted(групи(зразок, слова))], ensure_ascii=False), flush=True)
