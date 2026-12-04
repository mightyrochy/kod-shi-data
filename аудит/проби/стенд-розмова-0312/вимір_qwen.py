"""Вимір п.1 наряду Стенд-розмова-модель-запиту: перші запити розмови 25 сцен прогону
`автоживий-2b616664` на Qwen 3.5-9b через почерговий проксі (як у `записати_сцену.py`)
і через читач ядра `ситуація.розібрати`, з одним повтором зі справжньою причиною відхилення.

Запуск із кореня репозиторію:
  PYTHONUTF8=1 python аудит/проби/стенд-розмова-0312/вимір_qwen.py --договір --модель qwen/qwen3.5-9b --вихід <тека>
  PYTHONUTF8=1 python аудит/проби/стенд-розмова-0312/вимір_qwen.py --договір --модель mamaylm-gemma-3-12b-it-v2.0 --вихід <інша-тека>
"""
import argparse
from datetime import datetime, timezone
import glob
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

КОРІНЬ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(КОРІНЬ / "джерела"))

import conversation_tools  # noqa: E402
from ядро import протокол, ситуація  # noqa: E402
from ядро.поняття import ХибнеЗначення  # noqa: E402

ПРОГІН = КОРІНЬ / "аудит/проби/автоживий-2b616664e04290b1429019ba16a8d76ae21a3ac6"
ПРОКСІ = КОРІНЬ / "аудит/ноутбук_стенд_2/проксі_почергове.js"
ВИХІД = Path(__file__).resolve().parent
МОДЕЛЬ = "qwen/qwen3.5-9b"
МАМАЙ = "mamaylm-gemma-3-12b-it-v2.0"
КОНТЕКСТ_СТИЛІСТКИ = 57344
КОНТЕКСТ_МОВИ = 24576
КОНТЕКСТИ = {МОДЕЛЬ: КОНТЕКСТ_СТИЛІСТКИ, МАМАЙ: КОНТЕКСТ_МОВИ}
ПОРТ = 1235
ОГОРОЖА = re.compile(r"```(?:json)?\s*\n(.*)\n```", re.S)

with (КОРІНЬ / "джерела/ядро/дані/запити.json").open(encoding="utf-8") as _ф:
    ІНСТРУКЦІЯ_ПОВТОРУ = json.load(_ф)["розмова"]["retry"]


def lms_api(шлях="", тіло=None):
    запит = urllib.request.Request(
        "http://127.0.0.1:1234/api/v1/models" + шлях,
        data=None if тіло is None else json.dumps(тіло).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(запит, timeout=300) as відп:
        дані = json.load(відп)
    if "error" in дані:
        raise RuntimeError(дані)
    return дані


def інструменти_з_входу(вхід):
    """Відновлює об'єкт `інструменти` для `ситуація.розібрати` з переліків записаного запиту."""
    ід = {}
    for ім, о in conversation_tools.ІНСТРУМЕНТИ.items():
        for арг, перелік in (о.get("переліки") or {}).items():
            частина = (о.get("частини") or {}).get(арг)
            записи = вхід.get(перелік)
            записи = записи if isinstance(записи, list) else []
            ід.setdefault(ім, {})[арг] = [
                з["id"] for з in записи
                if isinstance(з, dict) and isinstance(з.get("id"), str) and з["id"]
                and (частина is None or з.get("part") == частина)
            ]
    return {"схема": conversation_tools.схема_виклику(), "ід": ід}


def перевірити_читачем(текст, репліки, інструменти):
    """Повертає словник з вердиктом `ситуація.розібрати` як є, без огорожі й без інструментів."""
    def одна(тіло, інстр):
        try:
            нове, частини = ситуація.розібрати(тіло, репліки, інстр)
            return {
                "прийнято": True,
                "вид": None,
                "поле": None,
                "причина": None,
                "need": частини.get("need"),
                "tool": (частини.get("tool") or {}).get("name"),
                "фактів": sorted(к for к in нове if not к.startswith("\u0000")),
            }
        except ситуація._НеЗаСхемою as п:
            return {"прийнято": False, "вид": п.вид, "поле": п.поле, "причина": п.що}
        except ХибнеЗначення as п:
            return {"прийнято": False, "вид": "схема", "поле": None, "причина": str(п)}
        except Exception as п:
            return {"прийнято": False, "вид": "виняток_читача", "поле": None, "причина": f"{type(п).__name__}: {п}"}

    збіг = ОГОРОЖА.fullmatch((текст or "").strip())
    огорожа = bool(збіг)
    голе = збіг.group(1) if збіг else (текст or "")
    як_є = одна(текст, інструменти)
    без_огорожі = одна(голе, інструменти) if огорожа else як_є
    без_інстр = одна(текст, None)
    return {
        "огорожа": огорожа,
        "як_є": як_є,
        "без_огорожі": без_огорожі,
        "без_інструментів_прийнято": без_інстр["прийнято"],
    }


def викликати_модель(запит_текст, max_tokens=4000, temperature=1, *, модель=МОДЕЛЬ, формат=None):
    """Шле запит через почерговий проксі так, як це робить `рв6_стенд.js` (`живоюМоделлю`)."""
    тіло = {
        "model": модель,
        "messages": [{"role": "user", "content": [{"type": "text", "text": запит_текст}]}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
        "reasoning_effort": "none",
    }
    if формат is not None:
        тіло["response_format"] = формат
    req = urllib.request.Request(
        f"http://127.0.0.1:{ПОРТ}/v1/chat/completions",
        data=json.dumps(тіло, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            статус = resp.status
            сире = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        статус = e.code
        сире = e.read().decode("utf-8", errors="replace")
    except Exception as e:
        return {
            "статус": 599,
            "секунд": round(time.monotonic() - t0, 2),
            "текст": "",
            "думка_симв": 0,
            "вхід_т": 0,
            "вихід_т": 0,
            "стоп": None,
            "помилка": str(e),
        }
    секунд = round(time.monotonic() - t0, 2)
    if статус != 200:
        return {
            "статус": статус,
            "секунд": секунд,
            "текст": "",
            "думка_симв": 0,
            "вхід_т": 0,
            "вихід_т": 0,
            "стоп": None,
            "помилка": сире[:600],
        }
    дані = json.loads(сире)
    вибір = (дані.get("choices") or [{}])[0]
    пов = вибір.get("message") or {}
    usage = дані.get("usage") or {}
    return {
        "статус": 200,
        "секунд": секунд,
        "текст": пов.get("content") or "",
        "думка_симв": len(пов.get("reasoning_content") or ""),
        "вхід_т": usage.get("prompt_tokens") or 0,
        "вихід_т": usage.get("completion_tokens") or 0,
        "стоп": "max_tokens" if вибір.get("finish_reason") == "length" else "end_turn",
        "помилка": None,
    }


def зібрати_сцени():
    сцени = []
    for файл in sorted(glob.glob(str(ПРОГІН / "*" / "VIDPOVIDI" / "обмін" / "00001.json"))):
        обмін = json.load(open(файл, encoding="utf-8"))
        вміст = обмін["запит"]["messages"][0]["content"]
        запит = вміст[0]["text"] if isinstance(вміст, list) else вміст
        if "talking with a woman" not in запит[:500]:
            continue
        сцена = Path(файл).parents[2].name
        сцени.append((сцена, файл, обмін["запит"], запит))
    return сцени


def _хід_голови(сцена, файл, записаний_запит, запит_текст, модель):
    """Відтворює вхід сцени та віддає сирі відповіді й діагнози двох спроб того самого ходу ядра."""
    день = "2026-12-03"  # дата прогону, з якого взято ті самі сцени
    вхід = json.loads(запит_текст)
    репліки = [{"хто": "вона" if р["who"] == "her" else "стилістка", "текст": р["text"]}
               for р in вхід["conversation"]]
    інстр = інструменти_з_входу(вхід)
    інстр["перелік"] = вхід.get("tools", ())
    інстр["переліки"] = {к: вхід[к] for к in conversation_tools.ПЕРЕЛІКИ if к in вхід}
    початкова = ситуація.порожня(день)
    for ключ, факт in вхід["situation_so_far"]["facts"].items():
        if факт["source"] != "hand":
            raise ValueError(f"{сцена}: unexpected source {факт['source']}")
        початкова = ситуація.правка(початкова, ситуація.СХЕМА["факти"][ключ]["поле"], факт["value"], день)
    міра = {"вікно": КОНТЕКСТИ[модель], "вихід": записаний_запит.get("max_tokens", 4000), "джерело_вікна": "LM Studio"}
    хід = протокол.розмова({"розмова": сцена, "репліки": репліки, "ситуація": початкова.в_json(), "дата": день,
                            "інструменти": інстр, "модель": міра, "фото": вхід.get("photos", ())})
    спроби, повтор = [], None
    while not хід["кінець"]:
        запит, = хід["запити"]
        дріт = запит["модель"]
        текст = дріт["messages"][0]["content"]
        формат = дріт.get("response_format")
        if формат is None:
            raise RuntimeError(f"{сцена}: голова не дала декодерові response_format")
        відповідь = викликати_модель(текст, дріт["max_tokens"], записаний_запит.get("temperature", 1),
                                     модель=модель, формат=формат)
        конверт = ({"текст": відповідь["текст"]} if відповідь["статус"] == 200 else
                   {"збій": {"вид": "обрив", "що": відповідь["помилка"] or f"HTTP {відповідь['статус']}"}})
        хід = протокол.відповідь(хід["сесія"], запит["ключ"], конверт)
        if хід["кінець"]:
            збій = хід.get("збій") or {}
        else:
            наступний, = хід["запити"]
            повтор = json.loads(наступний["модель"]["messages"][0]["content"])["retry"]
            збій = {"поле": повтор["field"], "що": повтор["reason"]}
        вердикт = {"прийнято": хід["кінець"] and not збій, "поле": збій.get("поле"), "причина": збій.get("що")}
        спроби.append({**відповідь, "розбір": {"як_є": вердикт}})

    if not спроби:
        raise RuntimeError(f"{сцена}: ядро завершило хід до виклику: {хід.get('збій')}")
    return {"сцена": сцена, "файл": Path(файл).relative_to(КОРІНЬ).as_posix(), "репліка": репліки[0]["текст"],
            "спроба_1": спроби[0], "повтор": повтор, "спроба_2": спроби[1] if len(спроби) == 2 else None,
            "сказала": (хід.get("ситуація") or {}).get("сказала"), "відповідь_ядра": хід.get("відповідь")}


def головне(модель=МОДЕЛЬ, вихід=ВИХІД, *, договір=False):
    до = lms_api()
    if any(м["loaded_instances"] for м in до["models"]):
        raise RuntimeError("Сервер тримає чужу модель — вимір зупинено")
    with socket.socket() as перевірка:
        перевірка.bind(("127.0.0.1", ПОРТ))

    сцени = зібрати_сцени()
    assert len(сцени) == 25, f"Очікувалось 25 сцен, знайдено {len(сцени)}"

    env = dict(os.environ)
    env.update(
        LMS_MODE="http",
        PORT=str(ПОРТ),
        CTX=json.dumps(КОНТЕКСТИ),
    )
    вихід.mkdir(parents=True, exist_ok=True)
    лог_проксі = вихід / "проксі.log"
    проксі = None
    початок_utc = datetime.now(timezone.utc).isoformat()
    t_старт = time.monotonic()
    записи = []

    try:
        with лог_проксі.open("w", encoding="utf-8") as лог:
            проксі = subprocess.Popen(
                ["node", str(ПРОКСІ)],
                cwd=str(КОРІНЬ),
                env=env,
                stdout=лог,
                stderr=subprocess.STDOUT,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            for _ in range(50):
                if проксі.poll() is not None:
                    raise RuntimeError("Проксі завершився до старту")
                try:
                    with socket.create_connection(("127.0.0.1", ПОРТ), timeout=0.2):
                        break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("Проксі не відкрив порт")

            for i, (сцена, файл, req_запис, запит_текст) in enumerate(сцени, 1):
                if договір:
                    з = _хід_голови(сцена, файл, req_запис, запит_текст, модель)
                    записи.append(з)
                    print(f"[{i:02d}/25] {сцена}: {з['спроба_1']['розбір']['як_є']}", flush=True)
                    continue
                вхід = json.loads(запит_текст)
                репліки = [
                    {"хто": "вона" if р["who"] == "her" else "стилістка", "текст": р["text"]}
                    for р in вхід.get("conversation", [])
                ]
                інстр = інструменти_з_входу(вхід)
                max_t = req_запис.get("max_tokens", 4000)
                temp = req_запис.get("temperature", 1)

                с1 = викликати_модель(запит_текст, max_tokens=max_t, temperature=temp)
                if с1["статус"] == 200:
                    о1 = перевірити_читачем(с1["текст"], репліки, інстр)
                else:
                    о1 = {
                        "огорожа": False,
                        "як_є": {"прийнято": False, "вид": "обрив", "поле": None, "причина": с1["помилка"] or f"HTTP {с1['статус']}"},
                        "без_огорожі": {"прийнято": False, "вид": "обрив", "поле": None, "причина": с1["помилка"] or f"HTTP {с1['статус']}"},
                        "без_інструментів_прийнято": False,
                    }

                с2 = None
                о2 = None
                retry_блок = None
                if not о1["як_є"]["прийнято"]:
                    вхід2 = dict(вхід)
                    retry_блок = {
                        "field": о1["як_є"]["поле"],
                        "reason": о1["як_є"]["причина"],
                        "instruction": ІНСТРУКЦІЯ_ПОВТОРУ,
                    }
                    вхід2["retry"] = retry_блок
                    запит2 = json.dumps(вхід2, ensure_ascii=False, separators=(",", ":"))
                    с2 = викликати_модель(запит2, max_tokens=max_t, temperature=temp)
                    if с2["статус"] == 200:
                        о2 = перевірити_читачем(с2["текст"], репліки, інстр)
                    else:
                        о2 = {
                            "огорожа": False,
                            "як_є": {"прийнято": False, "вид": "обрив", "поле": None, "причина": с2["помилка"] or f"HTTP {с2['статус']}"},
                            "без_огорожі": {"прийнято": False, "вид": "обрив", "поле": None, "причина": с2["помилка"] or f"HTTP {с2['статус']}"},
                            "без_інструментів_прийнято": False,
                        }

                запис = {
                    "сцена": сцена,
                    "файл": os.path.relpath(файл, КОРІНЬ).replace("\\", "/"),
                    "репліка": вхід["conversation"][0]["text"],
                    "спроба_1": {**с1, "розбір": о1},
                    "retry": retry_блок,
                    "спроба_2": ({**с2, "розбір": о2} if с2 is not None else None),
                }
                записи.append(запис)

                статус_1 = "OK" if о1["як_є"]["прийнято"] else f"ВІДХИЛ ({о1['як_є']['поле']}: {о1['як_є']['причина']})"
                статус_2 = ""
                if о2 is not None:
                    статус_2 = " -> С2: " + ("OK" if о2["як_є"]["прийнято"] else f"ВІДХИЛ ({о2['як_є']['поле']}: {о2['як_є']['причина']})")
                print(
                    f"[{i:02d}/25] {сцена}: С1 {с1['секунд']}с ({с1['вхід_т']}/{с1['вихід_т']}т) {статус_1}{статус_2}",
                    flush=True,
                )
    finally:
        if проксі and проксі.poll() is None:
            проксі.terminate()
            try:
                проксі.wait(timeout=30)
            except subprocess.TimeoutExpired:
                проксі.kill()
                проксі.wait(timeout=10)
        текст_логу = лог_проксі.read_text(encoding="utf-8") if лог_проксі.exists() else ""
        власні = set(re.findall(r"HTTP власний екземпляр (.+)", текст_логу))
        вивантажено = [
            lms_api("/unload", {"instance_id": е["id"]})
            for м in lms_api()["models"]
            for е in м["loaded_instances"]
            if е["id"] in власні
        ]
        print(f"Вивантажено власних екземплярів: {len(вивантажено)}", flush=True)

    загальний_с = round(time.monotonic() - t_старт, 2)
    прийнято_1 = sum(1 for з in записи if з["спроба_1"]["розбір"]["як_є"]["прийнято"])
    прийнято_2 = sum(
        1 for з in записи
        if not з["спроба_1"]["розбір"]["як_є"]["прийнято"]
        and з["спроба_2"] is not None
        and з["спроба_2"]["розбір"]["як_є"]["прийнято"]
    )
    підсумок = {
        "початок_utc": початок_utc,
        "кінець_utc": datetime.now(timezone.utc).isoformat(),
        "модель": модель,
        "контекст": КОНТЕКСТИ[модель],
        **({"голова": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=КОРІНЬ, text=True).strip()}
           if договір else {}),
        "сцен": len(записи),
        "прийнято_спроба_1": прийнято_1,
        "прийнято_спроба_2": прийнято_2,
        "прийнято_разом": прийнято_1 + прийнято_2,
        "відхилено_обидві": len(записи) - прийнято_1 - прийнято_2,
        "загальний_час_с": загальний_с,
        "записи": записи,
    }
    (вихід / "результати.json").write_text(json.dumps(підсумок, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(
        f"\nПІДСУМОК: прийнято з 1-ї спроби {прийнято_1}/25, з 2-ї {прийнято_2}/25, "
        f"разом {прийнято_1 + прийнято_2}/25, відхилено обидві {len(записи) - прийнято_1 - прийнято_2}/25 "
        f"за {загальний_с} с",
        flush=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Вимір читача розмови на тих самих 25 сценах")
    cli.add_argument("--договір", action="store_true", help="скласти запити й повтори головою гілки")
    cli.add_argument("--модель", choices=КОНТЕКСТИ, default=МОДЕЛЬ)
    cli.add_argument("--вихід", type=Path)
    параметри = cli.parse_args()
    if параметри.договір and параметри.вихід is None:
        cli.error("--договір потребує окрему теку --вихід")
    if параметри.модель != МОДЕЛЬ and not параметри.договір:
        cli.error("інша модель потребує --договір")
    головне(параметри.модель, параметри.вихід or ВИХІД, договір=параметри.договір)
