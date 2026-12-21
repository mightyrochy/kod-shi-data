"""Друк відповідей нападу проти правди: python3 друк.py а|в"""
import json, sys
from pathlib import Path

from суд import вирок, коди

ТУТ = Path(__file__).resolve().parent
for ш in sorted((ТУТ / "відповіді").glob(sys.argv[1] + "_*.json")):
    д = json.loads(ш.read_text(encoding="utf-8"))
    print("##", д["ключ"], д["названо"])
    for п, правда in д["правда"].items():
        в = д["відповідь"].get(п, "НЕМА ПОЛЯ")
        а = в.get("answer") if isinstance(в, dict) else в
        в_ = в.get("seen", "") if isinstance(в, dict) else ""
        try:
            с = вирок(п, правда, коди(п, в))
        except Exception:  # noqa: BLE001 — складену відповідь судимо оком
            с = "ОКОМ"
        print(f"  {п}: {правда} << {json.dumps(а, ensure_ascii=False)} [{с}] — {в_}")
