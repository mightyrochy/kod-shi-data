#!/usr/bin/env -S python3 -I
"""Обгортка `ZHYVA_BIN` (#6988; копія для #7114): той самий `claude` з тими самими аргументами, вивід без змін; рядок `result` —
ще й у `ціна.jsonl` теки сцени (тека — батько `VIDPOVIDI`, яку ставить драйвер)."""
import ctypes, datetime, fcntl, json, os, signal, subprocess, sys

СПРАВЖНІЙ = "/opt/node22/bin/claude"


def зараз():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


поч = зараз()
# Стенд знімає завислий виклик SIGKILL-ом обгортки: дитя має померти разом із нею (PR_SET_PDEATHSIG).
дитя = subprocess.Popen([СПРАВЖНІЙ, *sys.argv[1:]], stdout=subprocess.PIPE,
                        preexec_fn=lambda: ctypes.CDLL(None).prctl(1, signal.SIGKILL))
результат = None
for рядок in iter(дитя.stdout.readline, b""):
    sys.stdout.buffer.write(рядок)
    sys.stdout.buffer.flush()
    if b'"type":"result"' in рядок:
        результат = рядок.decode("utf-8")
rc = дитя.wait()
куди = os.path.join(os.path.dirname(os.environ["VIDPOVIDI"].rstrip("/")), "ціна.jsonl")
with open(куди, "a", encoding="utf-8") as ф:
    fcntl.flock(ф, fcntl.LOCK_EX)
    ф.write(json.dumps({"початок": поч, "кінець": зараз(), "rc": rc,
                        "result": json.loads(результат) if результат else None}, ensure_ascii=False) + "\n")
sys.exit(rc if rc >= 0 else 128 - rc)
