import importlib.util
import os
from pathlib import Path
import sys

spec = importlib.util.spec_from_file_location("scene_5298", Path("аудит/проби/записати_сцену.py"))
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
base = scene.сцена_реєстру

def only_conversation(identifier, mode=None):
    setup = base(identifier, "розмова")
    setup["змінні"].update(MODEL="", MODEL_MOVA="mamaylm-gemma-3-12b-it-v2.0", FOTO="0")
    return setup

scene.сцена_реєстру = only_conversation
for name in ("MIST", "MODEL_TEMP", "MODEL_TEMP_MOVA", "FOTO_RECHI", "FOTO_STEND", "PORTRET", "ROZMOVA", "PRODUKT", "PLYTKY"):
    os.environ.pop(name, None)
raise SystemExit(scene.виконати())
