import importlib.util, os, sys, json
from pathlib import Path
spec = importlib.util.spec_from_file_location("scene_5328", Path("аудит/проби/записати_сцену.py"))
scene = importlib.util.module_from_spec(spec); spec.loader.exec_module(scene)
base = scene.сцена_реєстру
ТЕКСТ = os.environ["TEKST_JII"]
def своя(identifier, mode=None):
    s = base("ж1_робота", "розмова")
    s["назва"] = identifier
    s["змінні"].update(MODEL="", MODEL_MOVA="mamaylm-gemma-3-12b-it-v2.0", FOTO="0", YADRO="1", OTSINKA="0",
                       CHAT_TEXT=ТЕКСТ, SCENA=identifier)
    return s
scene.сцена_реєстру = своя
for name in ("MIST","MODEL_TEMP","MODEL_TEMP_MOVA","FOTO_RECHI","FOTO_STEND","PORTRET","ROZMOVA","PRODUKT","PLYTKY"):
    os.environ.pop(name, None)
raise SystemExit(scene.виконати())
