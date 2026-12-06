"""Побайтовий вихід протоколу для однієї сцени з приладу суд-вікно-0612."""
from pathlib import Path
import os
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

джерела, сцена, шлях = sys.argv[1:]
джерела = str(Path(джерела).resolve())
шлях = Path(шлях).resolve()
корінь = Path(__file__).resolve().parents[2]
база = os.environ["FEED_BASE"]


def файл_з_бази(шлях_у_гіті, місце):
    місце.write_bytes(subprocess.check_output(["git", "show", f"{база}:{шлях_у_гіті}"], cwd=корінь))
    return str(місце)

sys.path.insert(0, джерела)

from ядро import протокол

виклик = протокол.виклик
відповіді = []


def зняти(запит):
    вихід = виклик(запит)
    відповіді.append(вихід.encode("utf-8"))
    return вихід


протокол.виклик = зняти
with TemporaryDirectory() as тимчасова:
    тека = Path(тимчасова)
    запис = файл_з_бази("аудит/проби/Перегляд-Sonnet-0512/ж8_зима__1/VIDPOVIDI/обмін/00006.json", тека / "запис.json")
    прилад = файл_з_бази("аудит/проби/суд-вікно-0612/вимір.py", тека / "вимір.py")
    sys.argv = [прилад, джерела, запис, сцена]
    runpy.run_path(прилад, run_name="__main__")
if len(відповіді) < 2:
    raise RuntimeError(f"{сцена}: замало відповідей протоколу")
шлях.write_bytes(b"\n".join(відповіді))
print(f"{сцена}: відповідей {len(відповіді)}, байтів {шлях.stat().st_size}")
