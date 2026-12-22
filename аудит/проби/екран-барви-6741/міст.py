"""Справжній міст для проходу: рядок {ім, дані} на вході — відповідь `bridge.виклик` на виході."""
import io, json, sys
sys.path.insert(0, sys.argv[1])
import bridge
вихід, sys.stdout = sys.stdout, io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")
for рядок in sys.stdin:
    з = json.loads(рядок)
    try:
        в = bridge.виклик(з["ім"], json.dumps(з["дані"], ensure_ascii=False))
    except Exception as e:
        в = json.dumps({"помилка": f"{type(e).__name__}: {e}"}, ensure_ascii=False)
    вихід.write(json.dumps({"в": в}, ensure_ascii=False) + "\n"); вихід.flush()
