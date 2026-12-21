"""Відтворювані факти барви пропозиції для індексу й суду."""
import base64
import hashlib
import html
import json
import re


def факти_барви_пропозиції(офер, запис):
    """Барва в пошуку й у суді. Третій елемент стосується лише джерел і кодів барви."""
    параметри = офер.get("параметри") or {}
    мітки = запис.get("мітки_речі") or {}

    def частини(склад):
        if isinstance(склад, list):
            return [[частина.get("kind"), барви(частина)] for частина in склад if isinstance(частина, dict)]
        if isinstance(склад, dict) and isinstance(склад.get("не_певний"), list):
            return {"не_певний": [частини(варіант) for варіант in склад["не_певний"]]}
        return []

    def барви(код):
        if not isinstance(код, dict):
            return None
        return [код.get("colour"), частини(код.get("parts"))]

    def текст(значення):
        if isinstance(значення, (list, tuple)):
            return ", ".join(filter(None, map(текст, значення)))
        return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", значення)).split()) if isinstance(значення, str) else ""

    слово = текст(запис.get("колір_назва") or офер.get("колір_назва"))
    if слово.lower() in {"не названо", "невідомо", "невідомий", "не визначено", "не вказано", "відсутній", "уточнюйте"}:
        слово = ""
    свотч = next((в.strip().lower() for в in (запис.get("колір_hex_фото"), параметри.get("свотч_hex"))
                  if isinstance(в, str) and re.fullmatch(r"#[a-fA-F0-9]{6}", в.strip())), "")
    джерела = [офер.get("колір_сирий"), параметри.get("колір_джерело"),
               запис.get("колір_назва_крамниці"), запис.get("колір_назва_сира"),
               барви(мітки.get("код")), барви(мітки.get("крамниця_каже"))]
    дані = json.dumps(джерела, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
    відбиток = base64.urlsafe_b64encode(hashlib.sha256(дані).digest()[:12]).decode()
    return [слово, свотч, відбиток]
