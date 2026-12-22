"""Проба #6793: чи каже крамниця назвою й описом, що річ утеплена (`прийом_запису.утеплити`), на картках каталогу.
Моделі дають лише назву й опис. Очікування записані тут, відповіді — у `дані/утеплення_крамниці_6793.jsonl`.

    python3 проби/утеплення_крамниці_6793.py            # за записаними відповідями, без моделі
    python3 проби/утеплення_крамниці_6793.py --виклик    # наново кличе claude-haiku-5-5 за підпискою
"""
import gzip
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ДЖЕРЕЛА = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ДЖЕРЕЛА))

from ядро import записи_речей  # noqa: E402
from ядро.прийом_запису import Вхід, утеплити  # noqa: E402

ВІДПОВІДІ = Path(__file__).with_name("дані") / "утеплення_крамниці_6793.jsonl"
УТЕПЛЕНА, БЕЗ, НЕВІДОМО = "утеплена, ступеня не названо", "none", "невідомо"
ЛЕГКЕ = "утеплена, легке"
ОЧІКУВАННЯ = {
    # приклади задачі
    "ж-04939@twice.com.ua": УТЕПЛЕНА,
    "ж53-eab0c5e817964d1d215b@diadia.ua": УТЕПЛЕНА,
    "ж-05904@solmar.com.ua": УТЕПЛЕНА,
    "ж53-dc71caa39c761491f979@theoriginals.com.ua": УТЕПЛЕНА,
    "ж-15682@wearme.ua": НЕВІДОМО,          # «утеплені», а описані для теплої пори
    # «без утеплювача»
    **{ід: БЕЗ for ід in (
        "ж-04822@sezone.ua", "ж-05148@bella-bicchi.com", "ж-05166@bella-bicchi.com", "ж-05294@bella-bicchi.com",
        "ж-05317@bella-bicchi.com", "ж-08508@bella-bicchi.com", "ж53-eb4a7f0516b80dd88ef3@bella-bicchi.com",
        "ж53-06c7df3b24c1f50d49d1@bella-bicchi.com", "ж53-ae3899f3980278e7b326@bella-bicchi.com",
        "ж53-a2082630024e2784a6ba@bella-bicchi.com")},
    # понад задачу
    "ж-07441@wearme.ua": УТЕПЛЕНА,          # штани з прогону: начіс лише в назві
    "ж-09878@emmeliedelage.com": ЛЕГКЕ,     # «на флісі»; ступінь — з параметрів підкладки й сезону
    "ж53-a9b25bf943468017b72f@morandi.ua": НЕВІДОМО,        # «без начосу» — не «без утеплювача»
    "ж53-cdfcb3b3b89d5b971f8d@yulashop.com.ua": НЕВІДОМО,   # шиють і з утеплювачем, і без нього
}


def картки():
    """Вхід кроку «запис» за ід архіву записів: назва, опис і параметри офера, як їх бере черга запису."""
    офери = {о.get("id"): о for о in ET.parse(gzip.open(ДЖЕРЕЛА.parent / "каталог_повний.xml.gz")).getroot().iter("offer")}
    for ід in ОЧІКУВАННЯ:
        офер = офери[ід.split("@")[0]]
        параметри = {п.get("name"): п.text or "" for п in офер.findall("param")}
        опис = параметри.pop("опис", None) or офер.findtext("description")
        yield Вхід(ід, офер.findtext("name") or "", факти={"опис": опис, "параметри": параметри})


def haiku(підказка, повідомлення, фото=()):
    with tempfile.TemporaryDirectory() as тека:  # порожня тека: модель не бачить правил репозиторію
        хід = subprocess.run(["claude", "-p", "--model", "claude-haiku-5-5", "--tools", "",
                              "--system-prompt", підказка],
                             input=повідомлення, cwd=тека, capture_output=True, text=True, timeout=240)
    if хід.returncode:
        raise SystemExit(f"claude: {хід.stderr or хід.stdout}")
    return хід.stdout.strip()


def стан(значення):
    if значення in (БЕЗ, НЕВІДОМО):
        return значення
    ступінь = значення.get("degree")
    return ЛЕГКЕ if ступінь == "light" else УТЕПЛЕНА if ступінь == {"не_певний": ["light", "warm"]} else str(ступінь)


def main():
    кликати = "--виклик" in sys.argv[1:]
    записані = {} if кликати else {р["ід"]: р["відповідь"] for р in map(json.loads, ВІДПОВІДІ.open(encoding="utf-8"))}
    записи, нові, хиби = записи_речей.записи(), [], 0
    for вхід in картки():
        def модель(підказка, повідомлення, фото):
            відповідь = haiku(підказка, повідомлення) if кликати else записані[вхід.ід]
            нові.append({"ід": вхід.ід, "назва": вхід.назва, "відповідь": відповідь})
            return відповідь

        запис = утеплити(записи[вхід.ід], вхід, модель)
        значення = запис["код"].get("insulation")
        добре = стан(значення) == ОЧІКУВАННЯ[вхід.ід]
        хиби += not добре
        збої = [з for з in запис.get("збої") or () if з.startswith("insulation: слова")]
        print(f"{'ok ' if добре else 'НІ '}{вхід.ід[:28]:28} {вхід.назва[:40]:40} "
              f"{json.dumps(значення, ensure_ascii=False)[:90]} "
              f"{(запис.get('свідчення') or {}).get('insulation', {}).get('цитата', '')!r} {збої or ''}")
    if кликати:
        ВІДПОВІДІ.write_text("".join(json.dumps(р, ensure_ascii=False) + "\n" for р in нові), encoding="utf-8")
    print(f"викликів {len(нові)}, не за очікуванням {хиби}")
    return 1 if хиби else 0


if __name__ == "__main__":
    sys.exit(main())
