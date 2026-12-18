"""Чи знаходить паєтки відкритий прилад, навчений на людській розмітці оздоби одягу. Відповідь проби — ні.

Прилад — SegFormer, навчений на Fashionpedia (`sayeed99/segformer-b3-fashion`): 46 класів, серед них частини речі
(комір, кишеня, каптур, блискавка) й оздоба (паєтки, бісер, бант, рюш, торочки). Мовної моделі нема.
Правда — слово крамниці: сукні, які вона в назві назвала сукнями з паєтками чи лелітками, і сукні, де в усій картці
про блиск ані слова.

    python3 аудит/проби/запис-речі-з-описів/слова-крамниць/оздоба.py   # -> оздоба.json
"""
import collections
import json
import random
import re
import sys
from pathlib import Path

ТЕКА = Path(__file__).resolve().parent
sys.path.insert(0, str(ТЕКА.parent / "міра"))
import міра  # noqa: E402

грамотно = міра.грамотно
МОДЕЛЬ = "sayeed99/segformer-b3-fashion"
ОЗДОБА = ("sequin", "bead", "applique", "ruffle", "flower", "bow", "fringe", "rivet")


def головна(зерно=6477, по_скільки=30):
    import cv2
    import torch
    from transformers import AutoModelForSemanticSegmentation, SegformerImageProcessor
    крамниця, запис = грамотно.сестри.каталог()
    підготувати = SegformerImageProcessor.from_pretrained(МОДЕЛЬ)
    модель = AutoModelForSemanticSegmentation.from_pretrained(МОДЕЛЬ).eval()
    мітки = модель.config.id2label
    сукні = sorted(ід for ід, річ in запис.items() if річ["місце"] == "сукня")
    названі = [ід for ід in сукні if re.search(r"паєтк|лелітк|пайєтк|пайетк", (крамниця[ід].get("назва") or "").lower())]
    мовчить = [ід for ід in сукні if not re.search(r"паєтк|лелітк|пайєтк|пайетк|блиск|sequin|люрекс|страз|бісер",
                                                   json.dumps(крамниця[ід], ensure_ascii=False).lower())]
    жереб = random.Random(зерно)
    обрані = [(ід, True) for ід in жереб.sample(названі, min(по_скільки, len(названі)))]
    обрані += [(ід, False) for ід in жереб.sample(мовчить, по_скільки)]
    речі, лік = {}, collections.Counter()
    for ід, є in обрані:
        кадри = []
        for адреса in (крамниця[ід].get("кадри") or [])[:2]:
            образ = міра.кадр(адреса)
            if образ is None:
                continue
            with torch.no_grad():
                бали = модель(**підготувати(images=cv2.cvtColor(образ, cv2.COLOR_BGR2RGB), return_tensors="pt")).logits
            карта = бали[0].argmax(0).numpy()
            частки = collections.Counter(карта.ravel().tolist())
            кадри.append({мітки[клас]: round(скільки / карта.size, 4) for клас, скільки in частки.items()
                          if мітки[клас] in ОЗДОБА})
        знайдено = any("sequin" in кадр for кадр in кадри)
        речі[ід] = {"крамниця назвала паєтки": є, "прилад знайшов паєтки": знайдено, "оздоба на кадрах": кадри}
        лік[("названі крамницею" if є else "без слова про блиск") + (": знайдено" if знайдено else ": не знайдено")] += 1
    вихід = {"суконь із паєтками в назві крамниці": len(названі), "взято": dict(collections.Counter(
        "названі крамницею" if є else "без слова про блиск" for _, є in обрані)), "лічба": dict(лік), "речі": речі}
    (ТЕКА / "оздоба.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({к: з for к, з in вихід.items() if к != "речі"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    головна()
