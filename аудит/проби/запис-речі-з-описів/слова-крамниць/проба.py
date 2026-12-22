"""Проба «слова крамниць»: ознаку речі називає не мовна модель, а прилад, навчений на словах самих крамниць.

Крамниця тримала річ у руках і часто сама пише в назві, з чого вона й чим оздоблена: «сукня з паєтками», «оксамитова
спідниця». Це мітки від людей, і їх у каталозі тисячі. Прилад — відкрита модель, що переводить фото в ряд чисел
(вкладення, Marqo FashionSigLIP); мовної моделі, запиту й опису тут нема. Перевіряємо двома способами, чи вкладення
фото відрізняє речі, які крамниця назвала так, від речей, про які вона цього не каже:

- без навчання: фото порівнюється з коротким реченням про ознаку;
- з навчанням на словах крамниць: проста межа в просторі вкладень, і оцінка лише на речах крамниць, яких навчання
  не бачило.

Поруч — що про ті самі речі каже чинний запис. Вибірка мала, жеребом; фото й модель — у /tmp, у репозиторій не йдуть.

    python3 аудит/проби/запис-речі-з-описів/слова-крамниць/проба.py вибірка   # -> вибірка.json
    python3 аудит/проби/запис-речі-з-описів/слова-крамниць/проба.py вкласти   # -> /tmp/mira/vkladennia.npz
    python3 аудит/проби/запис-речі-з-описів/слова-крамниць/проба.py лічба     # -> лічба.json
"""
import json
import random
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТЕКА = Path(__file__).resolve().parent
sys.path.insert(0, str(ТЕКА.parent / "міра"))
import міра  # noqa: E402

грамотно = міра.грамотно
СХОВ = міра.ПРИЛАДИ / "vkladennia.npz"
МОДЕЛЬ = "hf-hub:Marqo/marqo-fashionSigLIP"
ОДЯГ = {"верх", "низ", "сукня", "верхній_шар"}
# Ознака: слова крамниці в назві речі; слова чинного запису (код і опис); речення для порівняння без навчання.
ОЗНАКИ = {
    "паєтки": (r"паєтк|лелітк|пайєтк|пайетк", r"sequin|paillette", "a garment covered with sequins"),
    "мереживо": (r"мережив|гіпюр", r"\blace\b|guipure", "a garment made of lace"),
    "оксамит": (r"оксамит|велюр|вельвет", r"velvet|velour|corduroy", "a garment made of velvet or corduroy"),
    "атлас": (r"атлас|сатин|шовк", r"satin|silk", "a garment made of satin or silk"),
    "в'язане": (r"в['’ʼ]язан", r"knit", "a knitted garment"),
    "джинс": (r"джинс|денім", r"denim|jean", "a garment made of denim"),
    "шкіра": (r"шкір", r"leather", "a garment made of leather"),
    "льон": (r"льон|ллян|льня", r"linen", "a garment made of linen"),
}
ПО_СКІЛЬКИ, ІНШИХ = 40, 160


def крамниця_речі(дані):
    return next((str(п[1]) for п in дані.get("параметри") or [] if len(п) >= 2 and п[0] == "магазин"), "невідомо")


def вибірка(крамниця, запис, зерно=6478):
    жереб = random.Random(зерно)
    свої = sorted(ід for ід, річ in запис.items() if isinstance(річ["місце"], str) and річ["місце"] in ОДЯГ
                  and (крамниця[ід].get("кадри") or []))
    назви = {ід: (крамниця[ід].get("назва") or "").lower() for ід in свої}
    усе = {ід: json.dumps(крамниця[ід], ensure_ascii=False).lower() for ід in свої}
    вихід = {"речі": {}, "у каталозі": {}}
    for ознака, (слова, _, _) in ОЗНАКИ.items():
        названі = [ід for ід in свої if re.search(слова, назви[ід])]
        вихід["у каталозі"][ознака] = len(названі)
        for ід in жереб.sample(названі, min(ПО_СКІЛЬКИ, len(названі))):
            вихід["речі"].setdefault(ід, [])
    мовчить = [ід for ід in свої if not any(re.search(слова, усе[ід]) for слова, _, _ in ОЗНАКИ.values())]
    for ід in жереб.sample(мовчить, ІНШИХ):
        вихід["речі"].setdefault(ід, [])
    for ід in вихід["речі"]:
        вихід["речі"][ід] = [ознака for ознака, (слова, _, _) in ОЗНАКИ.items() if re.search(слова, назви[ід])]
    return вихід


def вкласти(вибране, крамниця):
    import numpy as np
    import open_clip
    import torch
    from PIL import Image
    модель, _, підготувати = open_clip.create_model_and_transforms(МОДЕЛЬ)
    слова = open_clip.get_tokenizer(МОДЕЛЬ)
    модель.eval()
    речі = sorted(вибране["речі"])
    адреси = {ід: крамниця[ід]["кадри"][0] for ід in речі}
    міра.ФОТО.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as гурт:
        list(гурт.map(міра.кадр, адреси.values()))
    ряди, є = [], []
    with torch.no_grad():
        for ід in речі:
            шлях = міра.ФОТО / (міра.hashlib.sha1(адреси[ід].encode()).hexdigest() + ".jpg")
            try:
                образ = підготувати(Image.open(шлях).convert("RGB")).unsqueeze(0)
            except Exception:  # noqa: BLE001 — крамниця не віддала фото: речі у вибірці нема
                continue
            ряд = модель.encode_image(образ)
            ряди.append((ряд / ряд.norm(dim=-1, keepdim=True))[0].numpy())
            є.append(ід)
        речення = модель.encode_text(слова([речення for _, _, речення in ОЗНАКИ.values()]))
        речення = (речення / речення.norm(dim=-1, keepdim=True)).numpy()
    np.savez_compressed(СХОВ, речі=np.array(є), фото=np.array(ряди), речення=речення)
    return len(є)


def лічба(вибране, крамниця, запис):
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import GroupKFold
    дані = np.load(СХОВ)
    речі, фото, речення = [str(ід) for ід in дані["речі"]], дані["фото"], дані["речення"]
    гурти = np.array([крамниця_речі(крамниця[ід]) for ід in речі])
    вихід = {"речей із фото": len(речі), "крамниць": len(set(гурти)), "у каталозі названо крамницями": вибране["у каталозі"],
             "ознаки": {}}
    for номер, (ознака, (_, слова_запису, _)) in enumerate(ОЗНАКИ.items()):
        так = np.array([ознака in вибране["речі"][ід] for ід in речі])
        запис_каже = np.array([bool(re.search(слова_запису, json.dumps(
            [запис[ід]["код"], запис[ід].get("опис")], ensure_ascii=False).lower())) for ід in речі])
        без_навчання = фото @ речення[номер]
        навчений = np.zeros(len(речі))
        for вчити, питати in GroupKFold(n_splits=5).split(фото, так, гурти):
            межа = LogisticRegression(C=10, max_iter=2000, class_weight="balanced").fit(фото[вчити], так[вчити])
            навчений[питати] = межа.predict_proba(фото[питати])[:, 1]

        def при_тій_самій_хибі(бали, так=так, запис_каже=запис_каже):
            """Скільки названих крамницею знаходить прилад, коли хибно спрацьовує не частіше за чинний запис."""
            чужі = np.sort(бали[~так])[::-1]
            дозволено = int(запис_каже[~так].sum())
            поріг = чужі[дозволено] if дозволено < len(чужі) else -1e9
            return int((бали[так] > поріг).sum())

        вихід["ознаки"][ознака] = {
            "крамниця назвала": int(так.sum()), "крамниця не назвала": int((~так).sum()),
            "чинний запис каже це слово": {"з названих": int(запис_каже[так].sum()),
                                           "з не названих": int(запис_каже[~так].sum())},
            "прилад без навчання": {"розрізнення (1 — безпомилково, 0,5 — навмання)": round(
                float(roc_auc_score(так, без_навчання)), 3), "знаходить з названих": при_тій_самій_хибі(без_навчання)},
            "прилад, навчений на словах інших крамниць": {"розрізнення (1 — безпомилково, 0,5 — навмання)": round(
                float(roc_auc_score(так, навчений)), 3), "знаходить з названих": при_тій_самій_хибі(навчений)}}
    return вихід


def головна(дія):
    крамниця, запис = грамотно.сестри.каталог()
    if дія == "вибірка":
        вибране = вибірка(крамниця, запис)
        (ТЕКА / "вибірка.json").write_text(json.dumps(вибране, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(len(вибране["речі"]), "речей", вибране["у каталозі"])
        return
    вибране = json.loads((ТЕКА / "вибірка.json").read_text(encoding="utf-8"))
    if дія == "вкласти":
        print(вкласти(вибране, крамниця), "фото вкладено")
    elif дія == "лічба":
        вихід = лічба(вибране, крамниця, запис)
        (ТЕКА / "лічба.json").write_text(json.dumps(вихід, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(json.dumps(вихід, ensure_ascii=False, indent=1))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    головна(sys.argv[1] if len(sys.argv) > 1 else "")
