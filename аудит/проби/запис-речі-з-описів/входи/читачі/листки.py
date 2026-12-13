"""Втрати читача за листками: кожна пара (поле.шлях, значення) повного запису, якої нема в прочитаному коді добору, —
з класом (список у полі одного значення, сусід загубленого пункту, код іншого поля, слово поза словником, число) і з
тим, чи цей шлях читає правило речі, величина чи її прохання (`README.md`, таблиці). Друкує JSON; моделі не кличе.

З кореня репозиторію: PYTHONPATH=джерела python3 <цей файл> джерела/каталог_записи_речей_v2.jsonl.gz
"""

import gzip, json, sys, re
from collections import Counter, defaultdict
from ядро import запис, записи_речей, річ
from ядро.поняття import НЕВІДОМО, НЕ_ПЕВНИЙ

НЕВ = (None, "", НЕВІДОМО, "unknown", "не_стосується", "невідомо")

def листки(в, шлях, out):
    if isinstance(в, str) or isinstance(в, (int, float)) or в is None:
        if в not in НЕВ:
            out.add((шлях, в if not isinstance(в, float) else round(в, 3)))
        return out
    if isinstance(в, dict):
        if НЕ_ПЕВНИЙ in в:
            return листки(в[НЕ_ПЕВНИЙ], шлях, out)
        for к, x in в.items():
            листки(x, f"{шлях}.{к}", out)
        return out
    if isinstance(в, (list, tuple)):
        for x in в:
            листки(x, шлях, out)
        return out
    out.add((шлях, str(в)))
    return out

def збіг(ф):
    if ф is None: return None
    return ф.межі if ф.значення == НЕ_ПЕВНИЙ else ф.значення

def коди(поле_шлях):
    """Коди підшляху поля з мітки_речі."""
    поле, *шлях = поле_шлях.split(".")
    сп = запис.ПОЛЯ.get(поле, {}).get("значення", {})
    for ч in шлях:
        if "частини" in сп and ч in сп["частини"]:
            сп = сп["частини"][ч]
        elif "речі" in сп:
            return None
        else:
            return None
    if "коди" in сп: return set(сп["коди"])
    if "за_місцем" in сп: return {к for з in сп["за_місцем"].values() for к in з["коди"]}
    if "шкала" in сп: return set(запис.ШКАЛИ[сп["шкала"]])
    return None

ВСІ = {}
def всі_коди():
    if ВСІ: return ВСІ
    def обійти(сп, шлях):
        if not isinstance(сп, dict): return
        for к in сп.get("коди", []) or []:
            ВСІ.setdefault(к, set()).add(шлях)
        if "за_місцем" in сп:
            for з in сп["за_місцем"].values():
                for к in з["коди"]: ВСІ.setdefault(к, set()).add(шлях)
        for ч, x in (сп.get("частини") or {}).items():
            обійти(x, f"{шлях}.{ч}")
    for п, о in запис.ПОЛЯ.items():
        обійти(о.get("значення", {}), п)
    return ВСІ

def норм(с):
    return re.sub(r"[\s\-]+", "_", с.strip().lower()) if isinstance(с, str) else с


ВСІ_ = {"kind","front_closure","warmth","thickness","length","neckline.shape","neckline.depth","drop","metal_tone",
        "dressiness","colour.shade","colour.share","shine","sleeve_length","rise","shoe_height","sheerness","heel_cm",
        "heel_shape","toe_shape","shop_season","insulation.degree","water_resistance","fiber.share","fiber.part",
        "print.motif","print.placement","print.where","print.scale","print.contrast","extras.detachable","hood","heel_back"}
ЧАСТКОВО = {"material":{"suede","nubuck","leather","patent_leather","shearling"},"surface":{"short_pile"},
            "tread":{"smooth"},"fabric_type":{"chiffon","tweed","boucle","velvet","velour","fleece","raincoat_fabric"},
            "fiber.fiber":{"linen","wool","cashmere","mohair","alpaca","silk"},"fit":{"oversized"},
            "construction":{"knit","jersey","woven"},"lining":{"full"},"details.what":{"cutout","ruffles","creases"},
            "trim.what":{"beads","lace","embroidery"},"extras.what":{"belt"}}
# її прохання за назвою поля (договір_розмови.ЧАСТИНИ_ЗАПИСУ): будь-який код
ПРОХАННЯ = {"material","fiber.fiber","fabric_type","surface","shine","sheerness","print.motif","length","sleeve_length",
            "fit","shoe_height","heel_shape","toe_shape","metal_tone","kind"}

def читає(шлях, код=None):
    if шлях in ВСІ_ or шлях in ПРОХАННЯ: return True
    return шлях in ЧАСТКОВО and (код is None or код in ЧАСТКОВО[шлях])

def main(архів):
    всі_коди()
    підс = defaultdict(Counter); прикл = {}
    for рядок in gzip.open(архів, "rt", encoding="utf-8"):
        ід, дані = json.loads(рядок)
        пр, = записи_речей.вкласти([{"id": ід, "слот": дані["місце"], "фото": ("x.jpg",)}], {ід: дані})
        прочитана = річ.читати(пр)
        місце = дані["місце"] if дані["місце"] in запис.МІСЦЯ else прочитана.слот
        є = set()
        for п, ф in прочитана.код.items():
            є |= листки(збіг(ф), п, set())
        for поле, сире in дані["код"].items():
            if поле not in запис.ПОЛЯ or поле in запис.ВИВЕДЕНІ or поле == "parts" or сире in НЕВ: continue
            if not запис.діє(поле, місце): continue
            було = листки(сире, поле, set())
            стало = листки(збіг(прочитана.код.get(поле)), поле, set())
            одне = запис.ПОЛЯ[поле]["кратність"] == "одне"
            форма_списку = одне and (isinstance(сире, list) or (isinstance(сире, dict) and any(isinstance(x, list) for x in сире.values() if not isinstance(x, dict))))
            for ш, з in було - стало:
                н = норм(з); свої = коди(ш)
                if isinstance(з, (int, float)): клас = "число"
                elif свої and н in свої:
                    клас = "список в полі одного" if форма_списку else ("не_певний з кандидатом поза словником" if isinstance(сире, dict) and "не_певний" in сире else "сусід загубленого пункту")
                elif н in ВСІ:
                    куди = sorted(ВСІ[н])
                    if any((к, н) in є for к in куди): клас = "код іншого поля, там уже є"
                    elif any(читає(к, н) for к in куди): клас = "код іншого поля, правило читає там"
                    else: клас = "код іншого поля, правило не читає"
                else: клас = "слово поза словником"
                правило = читає(ш, н if свої and н in свої else None) if клас in ("список в полі одного","не_певний з кандидатом поза словником","сусід загубленого пункту") else (клас == "код іншого поля, правило читає там" or (клас == "слово поза словником" and ш in (ВСІ_|ПРОХАННЯ|set(ЧАСТКОВО))))
                підс[(ш, клас, правило)][str(з)[:60]] += 1
                прикл.setdefault((ш, клас, str(з)[:60]), ід)
    рядки = []
    for (ш, клас, правило), к in подсорт(підс):
        рядки.append({"шлях": ш, "клас": клас, "правило_читає": правило, "разом": sum(к.values()),
                      "часті": [[n, з, прикл[(ш, клас, з)]] for з, n in к.most_common(8)]})
    json.dump(рядки, sys.stdout, ensure_ascii=False, indent=1)

def подсорт(п): return sorted(п.items(), key=lambda t: -sum(t[1].values()))
if __name__ == "__main__":
    main(sys.argv[1])
