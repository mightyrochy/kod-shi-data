#!/usr/bin/env python3
"""Одна сцена реєстру з іншим сідом (#7114 Б): спільний драйвер без змін, лише п'ятий аргумент стенда (сід, типово 3)
замінено. Стенд, реєстр і продукт не міняються. Тека результату — `<id>__сід<N>`.
Вжиток: сцена_сід.py <id реєстру> <сід> "<режим>\""""
import json, os, sys
from pathlib import Path
Т = Path(__file__).resolve().parent
К = Т.parents[2]
sys.path.insert(0, str(К / "аудит/проби"))
import драйвер_хмарного_прогону as д
назва, сід, режим = sys.argv[1:]
int(сід)
os.environ.update(ZHYVA="sonnet", ZHYVA_BIN=str(Т / "claude_обгортка.py"))
справжній_запуск = д.subprocess.run


def запуск(cmd, *а, **к):
    if cmd[0] == "node":
        assert cmd[-1] == "3", cmd
        cmd = [*cmd[:-1], сід]
    return справжній_запуск(cmd, *а, **к)


д.subprocess.run = запуск
файл = Path(f"/tmp/сцена_{назва}_{сід}.json")
файл.write_text(json.dumps([[назва, режим, f"сід{сід}"]], ensure_ascii=False), encoding="utf-8")
sys.argv = ["драйвер", str(Т), str(файл), "0", "1", Path("/tmp/штамп.txt").read_text().strip()]
д.main()
