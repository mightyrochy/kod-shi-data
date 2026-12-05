import importlib.util, os, sys, tarfile, subprocess
from pathlib import Path
REPO = Path(os.environ["REPO"])
os.chdir(REPO)
spec = importlib.util.spec_from_file_location("scene_5324", REPO / "аудит/проби/записати_сцену.py")
scene = importlib.util.module_from_spec(spec); spec.loader.exec_module(scene)
base = scene.сцена_реєстру
HERE = Path(__file__).parent
def сцена(id_, режим=None):
    s = base(id_, режим)
    s["змінні"]["ROZMOVA"] = str(HERE / "ходи.json")
    return s
scene.сцена_реєстру = сцена
СТАРЕ = "      const відповідь = (await сказатиВЧат(стор, вона)).filter(р => р.хто !== 'людина');\n"
def корінь(sha, node, тека):
    тека.mkdir(parents=True)
    арх = subprocess.Popen(["git", "archive", "--format=tar", "HEAD", "--", "джерела", "аудит/проби/жінки", ":(glob)аудит/проби/*"], cwd=REPO, stdout=subprocess.PIPE)
    with tarfile.open(fileobj=арх.stdout, mode="r|") as t:
        t.extractall(тека)
    assert арх.wait() == 0
    f = тека / "аудит/проби/рв6_стенд.js"
    текст = f.read_text(encoding="utf-8")
    assert текст.count(СТАРЕ) == 1
    f.write_text(текст.replace(СТАРЕ, (HERE / "патч.js.txt").read_text(encoding="utf-8")), encoding="utf-8")
    return тека, ["патч обгортки: заміна взуття й «прибери аксесуар»"]
scene.корінь_стенда = корінь
for n in ("MIST", "MODEL_TEMP", "MODEL_TEMP_MOVA", "FOTO_RECHI", "FOTO_STEND", "PORTRET", "ROZMOVA", "PRODUKT", "PLYTKY"):
    os.environ.pop(n, None)
sys.argv = ["x"] + sys.argv[1:]
raise SystemExit(scene.виконати())
