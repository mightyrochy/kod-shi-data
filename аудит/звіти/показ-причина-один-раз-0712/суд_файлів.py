"""Названі записи виклику тексту картки (`VIDPOVIDI/seed*.txt`) → суд межі тексту: відмови за причиною. На відміну від
`причини_записів.py` бере й виклики з `photo_check_item` (текст картки, перевірений за фото) і повтори — для записів
прогону, якого ще нема в `main`. Лише читання записів; модель не кличеться.

Запуск із кореня репозиторію: `python3 аудит/звіти/показ-причина-один-раз-0712/суд_файлів.py [--до <ревізія>] <файл>…`;
`--до` бере `джерела/межа_текстів.py` з названої ревізії git (ДО), без нього — нинішню межу (ПІСЛЯ)."""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

КОРІНЬ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(КОРІНЬ, "джерела"))


def межа(ревізія):
    if ревізія:
        код = subprocess.run(["git", "-C", КОРІНЬ, "show", f"{ревізія}:джерела/межа_текстів.py"], check=True,
                             capture_output=True).stdout
        шлях = os.path.join(tempfile.mkdtemp(), "межа_текстів.py")
        with open(шлях, "wb") as ф:
            ф.write(код)
        с = importlib.util.spec_from_file_location("межа_текстів", шлях)
        м = importlib.util.module_from_spec(с)
        sys.modules["межа_текстів"] = м
        с.loader.exec_module(м)
    from межа_текстів import Межа
    return Межа


def main():
    арг = sys.argv[1:]
    ревізія = None
    if арг[:1] == ["--до"]:
        ревізія, арг = арг[1], арг[2:]
    Межа = межа(ревізія)
    for шлях in арг:
        з = open(шлях, encoding="utf-8").read()
        п, в = з.split("── ВІДПОВІДЬ", 1)
        запит, _ = json.JSONDecoder().raw_decode(п[п.index('{"task"'):])
        назва = os.path.join(*шлях.split(os.sep)[-3:])
        мітки = [м for м, є in (("повтор", "Розбіжність попередньої відповіді" in п),
                                ("фото", "photo_check_item" in п)) if є]
        try:
            відповідь, _ = json.JSONDecoder().raw_decode(в[в.index("{"):])
        except ValueError as e:
            print(f"{назва} [{', '.join(мітки)}]: відповідь не JSON ({e})")
            continue
        м = Межа(лише_невідоме={"held"}, з_порадами=True, без_адрес_пулу=True, опора_номерами=True)
        м.факти = запит["facts"]
        відкинуто = [f"{р['чому']} {','.join(р.get('про') or [])}".strip() for р in м.судити(відповідь)["відкинуто"]]
        print(f"{назва} [{', '.join(мітки)}]: {'; '.join(відкинуто) or 'прийнято'}")


if __name__ == "__main__":
    main()
