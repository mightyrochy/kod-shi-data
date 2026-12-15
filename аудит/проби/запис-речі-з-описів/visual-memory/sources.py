"""Rebuild the two image manifests from their catalog IDs. No network access."""
import gzip
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from replay import ROOT


def manifests(folder):
    wanted = {}
    for part in ("", "extra"):
        for line in (ROOT / part / "items.jsonl").read_text().splitlines():
            row = json.loads(line)
            wanted[row["id"].split("@")[0]] = (part, row)
    out = {"": {}, "extra": {}}
    with gzip.open(ROOT.parents[3] / "каталог_повний.xml.gz") as f:
        for _, offer in ET.iterparse(f):
            if offer.tag != "offer":
                continue
            if offer.attrib["id"] in wanted:
                part, row = wanted.pop(offer.attrib["id"])
                out[part][row["key"]] = [row["id"], offer.findtext("picture"), row["sha256"]]
            offer.clear()
    if wanted:
        raise ValueError("Use the original version of the XML catalog")
    for part, source in out.items():
        (folder / part).mkdir(parents=True, exist_ok=True)
        (folder / part / "sample.json").write_text(json.dumps(source, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    manifests(Path(sys.argv[1]))
