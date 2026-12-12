"""Save model readings with stable product IDs, source text and the exact shade order."""
import gzip
import json
import sys
from pathlib import Path

def save(source):
    rows = json.loads((source / "rows.json").read_text())
    seen = set()
    with open("readings.jsonl.gz", "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as output:
        for path in sorted(source.glob("*.out")):
            for line in path.read_text().splitlines():
                index, answer = line.split(maxsplit=1)
                n = int(index)
                assert 1 <= n <= len(rows) and n not in seen
                seen.add(n)
                key, kind, colours, regions, description = rows[n - 1]
                record = dict(id=key, kind=kind, colour=colours, evidence=regions or description,
                              source="colour_regions" if regions else "description", reading=answer)
                output.write((json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode())
    print(len(seen))

if __name__ == "__main__":
    save(Path(sys.argv[1]))
