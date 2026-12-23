"""Без моделі: сцена зі сценарною заглушкою стенда. argv[1] = бік."""
import json, os, shutil, subprocess, sys
бік = sys.argv[1]
корінь = f"/tmp/дерево-{бік}"; о = f"/tmp/роб/заглушка-{бік}"
for шлях in ("/tmp/стенд", о):
    shutil.rmtree(шлях, ignore_errors=True)
shutil.copytree(f"/tmp/збірка-{бік}", "/tmp/стенд"); os.makedirs(о + "/знімки")
зм = json.loads(subprocess.check_output([sys.executable, "аудит/проби/записати_сцену.py", "--сцена", "ж1_робота_дощ_замша",
    "--режим", "повне", "--лише-змінні"], cwd=корінь, text=True))
env = dict(os.environ, **зм)
for к in ("MODEL", "MODEL_MOVA", "ZHYVA"):
    env.pop(к, None)
env.update(ZNIMKY=о + "/знімки", ZVIT_OUT=о + "/вердикти.txt", CHROMIUM="/opt/pw-browsers/chromium", NODE_PATH="/opt/node-tools/node_modules")
with open(о + "/лог.txt", "w") as л:
    р = subprocess.run(["node", "аудит/проби/рв6_стенд.js", "http://127.0.0.1:8765", "/tmp/стенд", "/tmp/pyodide", "3"],
                       cwd=корінь, env=env, stdout=л, stderr=subprocess.STDOUT, timeout=270)
print("rc", р.returncode)
