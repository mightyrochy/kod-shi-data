"""Журнал крамниці з останнього GitHub artifact цього workflow/ref, поза git і без нових секретів.

  журнал_артефакт.py                 # job крамниці `HARVEST_SHOP`: її журнал → $RUNNER_TEMP/жнива-журнал
  журнал_артефакт.py --усі <тека>    # job каталогу: журнал кожної крамниці рецептів → <тека>/<домен>
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile


def розпакувати(архів, корінь, ідентичність):
    """Перевіряє походження й межі шляхів до запису файлів журналу."""
    with zipfile.ZipFile(архів) as запис:
        if json.loads(запис.read("ідентичність.json")) != ідентичність:
            raise ValueError("ARTIFACT_IDENTITY_MISMATCH")
        for ім in запис.namelist():
            шлях = (корінь / ім).resolve()
            if not шлях.is_relative_to(корінь.resolve()) or ім.split('/')[0] not in {
                    "ідентичність.json", "сирі", "проходи", "зведення_жнив.tsv", "жнива_лог.txt"}:
                raise ValueError("ARTIFACT_INVALID_PATH")
            if not ім.endswith('/') and Path(ім).suffix not in {".json", ".jsonl", ".sqlite3", ".gz", ".tsv", ".txt"}:
                raise ValueError("ARTIFACT_INVALID_TYPE")
        запис.extractall(корінь)


def походження(домен):
    """Крамниця, workflow і гілка → (ідентичність журналу, назва його artifact)."""
    ідентичність = {к: os.environ[к] for к in ("GITHUB_REPOSITORY", "GITHUB_WORKFLOW_REF", "GITHUB_REF")}
    ідентичність.update(HARVEST_SHOP=домен, schema=2)
    відбиток = hashlib.sha256(json.dumps(ідентичність, sort_keys=True).encode()).hexdigest()[:24]
    return ідентичність, "zhnyva-journal-%s-%s" % (домен, відбиток)


def відновити(домен, корінь):
    """Розпаковує останній не прострочений журнал крамниці в `корінь`. → назва artifact або None, коли журналу нема."""
    ідентичність, назва = походження(домен)
    артефакти = f"repos/{ідентичність['GITHUB_REPOSITORY']}/actions/artifacts"
    дані = json.loads(subprocess.check_output(["gh", "api", артефакти, "--method", "GET", "-f", "name=" + назва, "-f", "per_page=100"]))
    кандидати = [р for р in дані["artifacts"] if р["name"] == назва and not р["expired"]]
    if not кандидати:
        print("NO_CURRENT_JOURNAL:", домен)
        return None
    останній = max(кандидати, key=lambda р: р["id"])
    with tempfile.TemporaryFile() as архів:
        subprocess.run(["gh", "api", f"{артефакти}/{останній['id']}/zip"], stdout=архів, check=True)
        архів.seek(0)
        корінь.mkdir(parents=True, exist_ok=True)
        розпакувати(архів, корінь, ідентичність)
    print("RESTORED", домен, останній["id"])
    return назва


def main(argv):
    """Одна крамниця — для її обходу, усі — для зведення; чий журнал не дістався, та у зведення не йде."""
    if argv[:1] == ["--усі"]:
        from виконавець import читати_рецепти
        for р in читати_рецепти(Path(__file__).with_name("рецепти.tsv")):
            try:
                відновити(р["домен"], Path(argv[1]) / р["домен"])
            except Exception as e:                      # noqa: BLE001 — решта крамниць зводиться далі
                print("JOURNAL_FAILED:", р["домен"], type(e).__name__, str(e)[:120])
                shutil.rmtree(Path(argv[1]) / р["домен"], ignore_errors=True)
        return
    домен, корінь = os.environ["HARVEST_SHOP"], Path(os.environ["RUNNER_TEMP"]) / "жнива-журнал"
    корінь.mkdir(parents=True, exist_ok=True)
    відновити(домен, корінь)
    ідентичність, назва = походження(домен)
    (корінь / "ідентичність.json").write_text(json.dumps(ідентичність, ensure_ascii=False), encoding="utf-8")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as вихід:
        вихід.write("artifact=" + назва + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
