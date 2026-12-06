"""Побайтовий вихід протоколу для однієї сцени з приладу суд-вікно-0612."""
from pathlib import Path
import runpy
import sys

джерела, сцена, шлях = sys.argv[1:]
джерела = str(Path(джерела).resolve())
шлях = Path(шлях).resolve()
корінь = Path(__file__).resolve().parents[2]
запис = корінь / "джерела/фікстури/к8_сцени_запис.json"
прилад = корінь / "джерела/фікстури/к8_сцени_вимір.py"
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
