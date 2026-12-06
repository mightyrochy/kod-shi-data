"""Побайтовий вихід протоколу для однієї сцени з приладу суд-вікно-0612."""
from pathlib import Path
import runpy
import sys

джерела, сцена, шлях = sys.argv[1:]
джерела = str(Path(джерела).resolve())
шлях = Path(шлях).resolve()
тека = Path(__file__).resolve().parent
запис = (тека / "Перегляд-Sonnet-0512/ж8_зима__1/VIDPOVIDI/обмін/00006.json")
прилад = тека / "суд-вікно-0612/вимір.py"
sys.path.insert(0, джерела)

from ядро import протокол

виклик = протокол.виклик
відповіді = []


def зняти(запит):
    вихід = виклик(запит)
    відповіді.append(вихід.encode("utf-8"))
    return вихід


протокол.виклик = зняти
sys.argv = [str(прилад), джерела, str(запис), сцена]
runpy.run_path(str(прилад), run_name="__main__")
if len(відповіді) < 2:
    raise RuntimeError(f"{сцена}: замало відповідей протоколу")
шлях.write_bytes(b"\n".join(відповіді))
print(f"{сцена}: відповідей {len(відповіді)}, байтів {шлях.stat().st_size}")
