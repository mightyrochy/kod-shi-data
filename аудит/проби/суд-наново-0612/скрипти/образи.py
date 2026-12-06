"""Записані образи прогону 06.12 (`аудит/проби/Прогін-пачки-0612/`): кожен суджений склад (сцена, рука, ід, речі) — з
обмінів вибору й ремонту, як у `аудит/звіти/розбір-областей-0612/суд/прогін.py`; речі — ід каталогу через опис запису
(`каталог_записи_речей_v1.json.gz`, поле «опис» = «description» рядка кандидатів); пул руки — рядки запиту складання
тієї руки тим самим шляхом. Без мережі й моделі.

    python3 аудит/проби/суд-наново-0612/скрипти/образи.py <вихід.json>"""
import glob
import gzip
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parents[4]
ПРОГІН = КОРІНЬ / "аудит" / "проби" / "Прогін-пачки-0612"
# Підпис пулу руки 1 у запиті складання (рядків, перший рядок) — `розбір-областей-0612/суд/прогін.py`.
РУКА1 = {"ж1_робота_блуза_фото": (148, "#4·01"), "ж1_робота_дощ_замша": (145, "#4·01"), "ж2_йога_зранку": (147, "#87·01"),
         "ж2_похорон_срібло": (148, "#240·01"), "ж7_звичайний_день_кеди": (151, "#201·01"),
         "ж7_мороз_без_відкритого": (149, "#76·01"), "ж8_зима": (145, "#59·01")}


def _текст(вміст):
    if isinstance(вміст, list):
        return " ".join(ч.get("text", "") for ч in вміст if isinstance(ч, dict) and ч.get("type") == "text")
    return вміст


def _json(т):
    try:
        return json.loads(т)
    except Exception:
        try:
            return json.loads(т[т.index("{"):т.rindex("}") + 1])
        except Exception:
            return None


def обміни(сцена):
    for ф in sorted(glob.glob(str(ПРОГІН / сцена / "VIDPOVIDI" / "обмін" / "*.json"))):
        д = json.load(open(ф, encoding="utf-8"))
        пов = [_текст(м["content"]) for м in д["запит"].get("messages") or []]
        з = _json(пов[-1]) if пов else None
        роль = (з or {}).get("task", {}).get("role", "") if isinstance(з, dict) else ""
        вид = ("складання" if "Build outfits" in роль else "ремонт" if "Improve the outfits" in роль else
               "вибір" if "Choose one" in роль else "інше")
        тіло = д["відповідь"].get("body")
        try:
            тіло = "".join(ч.get("text", "") for ч in json.loads(тіло).get("content", []) if ч.get("type") == "text")
        except Exception:
            pass
        відповідь = _json(тіло or "")
        if вид == "інше" and isinstance(відповідь, dict) and відповідь.get("scheme"):
            вид = "палітра"
        yield os.path.basename(ф), вид, з, відповідь


# Опис запису змінився після збірки прогону (записи перезібрано) — три речі ж1_робота_блуза_фото: ід за початком
# опису й ціною рядка (рядок каталогу коду `main`: 4950, 8600, 2719 грн), звірено очима; решта — точний збіг опису.
ЗАМІНИ_ОПИСУ = {"A caramel-coloured hooded cardigan-coat in a soft, dense, fluffy boucle": "ж53-681c16f6bb2ef76652a8@25union.com.ua",
                "A long, oversized single-breasted jacket with notched lapels and two front buttons, in a small houndstooth":
                    "ж-12065@theoriginals.com.ua",
                "A cropped single-breasted jacket in pale lemon-yellow with thin dark pinstripes": "ж-02016@natalibolgar.com"}


def main(вихід):
    записи = json.load(gzip.open(КОРІНЬ / "каталог_записи_речей_v1.json.gz", "rt", encoding="utf-8"))
    за_описом = defaultdict(list)
    for ід, з in записи.items():
        за_описом[з.get("опис")].append(ід)

    def ід_рядка(опис, бракує):
        іди = за_описом.get(опис) or [ід for поч, ід in ЗАМІНИ_ОПИСУ.items() if (опис or "").startswith(поч)]
        if len(іди) != 1:
            бракує[len(іди)] += 1
        return іди[0] if іди else None

    сцени = sorted(с for с in os.listdir(ПРОГІН) if (ПРОГІН / с / "VIDPOVIDI" / "обмін").is_dir())
    образи, пули, палітри, лік = {}, {}, {}, Counter()
    бракує = Counter()
    for сц in сцени:
        руки_ід = {1: set(), 2: set()}
        for ф, вид, з, в in обміни(сц):
            if вид == "палітра" and isinstance(в, dict) and в.get("scheme"):
                палітри.setdefault(сц, в)
            if вид == "складання":
                рядки = з["pool"]["rows"]
                рука = 1 if РУКА1.get(сц) == (len(рядки), рядки[0][0]) else 2
                руки_ід[рука] |= {о.get("id") for о in (в or {}).get("outfits") or []}
                стовпці = з["pool"]["cols"]
                if (сц, рука) not in пули:
                    пули[(сц, рука)] = [ід_рядка(р[стовпці.index("description")], бракує) for р in рядки]
                continue
            if вид not in ("ремонт", "вибір"):
                continue
            вироки = з["verdict"]
            рука = 1 if {в_["id"] for в_ in вироки} & руки_ід[1] else 2
            стовпці = з["candidates"]["cols"]
            рядки = {р[0]: р for р in з["candidates"]["rows"]}
            for в_ in вироки:
                ключ = (сц, рука, в_["id"], tuple(в_["items"]))
                if ключ in образи:
                    continue
                речі, чужі, ціни = [], [], {}
                for н in в_["items"]:
                    р = рядки.get(н)
                    if р is None:
                        чужі.append(н)
                        continue
                    речі.append(ід_рядка(р[стовпці.index("description")], бракує))
                    ціни[речі[-1]] = р[стовпці.index("price")]
                образи[ключ] = {"сцена": сц, "рука": рука, "ід": в_["id"], "адреси": в_["items"], "речі": речі, "ціни": ціни,
                                "поза_кандидатами": чужі, "обмін": ф, "вид": вид,
                                "заяви_прогону": [{"правило": з_["rule"], "код": з_["code"], "регістр": з_["register"]}
                                                  for з_ in в_.get("findings") or []]}
                лік[(сц, рука)] += 1
    д = {"образи": list(образи.values()), "пули": {f"{с}|{р}": п for (с, р), п in пули.items()},
         "палітри": палітри, "бракує_ід": {str(к): н for к, н in бракує.items()}}
    Path(вихід).write_text(json.dumps(д, ensure_ascii=False), encoding="utf-8")
    print("образів", len(образи), "рука 1", sum(1 for о in образи.values() if о["рука"] == 1))
    print({f"{с}|{р}": н for (с, р), н in sorted(лік.items())})
    print("опис не дав одного ід:", dict(бракує), "| поза кандидатами:",
          sum(len(о["поза_кандидатами"]) for о in образи.values()), "| палітри:", {с: п["scheme"] for с, п in палітри.items()})


if __name__ == "__main__":
    main(sys.argv[1])
