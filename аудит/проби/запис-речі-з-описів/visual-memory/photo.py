"""One image and the target slot, with no text prompt or network."""
import argparse
import json
from pathlib import Path

from encode import load_model, encode
from replay import TASKS, propose, quantize

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("slot", choices=TASKS)
    parser.add_argument("photo", type=Path)
    args = parser.parse_args()
    vector = quantize(encode(load_model(args.model), args.photo))
    print(json.dumps({"slot": args.slot, "suggestions": propose(args.slot, vector)}, indent=2))
