"""Replay two photo prompts without interpreting a single word of free prose."""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHOICES = json.loads((ROOT / "choices.json").read_text())
CLOTHES = {
    "Hem": {"under bust": "H1", "waist": "H2", "high hip": "H3", "full hip": "H4",
            "mid thigh": "H5", "palm above knee": "H6", "kneecap": "H7", "just below knee": "H8",
            "widest calf": "H9", "lower calf": "H10", "ankle": "H11", "instep": "H12", "floor": "H13"},
    "Sleeves": {"thin straps": "S1", "bare arms": "S2", "upper half of upper arm": "S3",
                "lower half of upper arm": "S4", "elbow": "S5", "forearm": "S6", "wrist": "S7", "hand": "S8"},
    "Front neckline": {"collar": "N1", "round": "N2", "V": "N3", "deep U": "N4", "square": "N5",
                       "boat": "N6", "sweetheart": "N7", "halter": "N8", "one shoulder": "N9",
                       "off shoulder": "N10", "draped": "N11", "straight": "N12"},
    "Pattern": {"plain": "P1", "stripes": "P2", "checks": "P3", "polka dots": "P4", "flowers": "P5",
                "foliage": "P6", "animal skin": "P7", "geometric": "P8", "abstract": "P9", "lettering": "P10"},
}
SHOES = {
    "Toes": {"covered": "T2", "exposed": "T1"},
    "Toe outline": {"round": "C1", "almond": "C2", "pointed": "C3", "square": "C4"},
    "Back of heel": {"enclosed": "B2 R1", "strap only": "B1 R2", "entirely bare": "B1 R3"},
    "Upper edge": {"mid thigh": "U1", "palm above knee": "U2", "kneecap": "U3", "just below knee": "U4",
                   "widest calf": "U5", "lower calf": "U6", "ankle bone": "U7", "below ankle": "U8"},
}


def groups(target):
    return {"dress": "HSNP", "top": "HSNP", "shoes": "TBCRU"}[target]


def prompt(target):
    lines = [key + " " + entry[2] for key, entry in CHOICES.items() if key[0] in groups(target)]
    return (ROOT / "instruction.txt").read_text() + "\n" + "\n".join(lines) + "\n"


def compatible(keys):
    return len(keys) == 1 or (len(set(keys)) == len(keys) and "P1" not in keys
                              and all(key.startswith("P") for key in keys))


def numbered(text, target):
    line, _, rest = text.partition("\n")
    parts = defaultdict(list)
    errors = []
    for key in line.split() if line.strip() != "-" else []:
        if key in CHOICES and key[0] in groups(target):
            parts[key[0]].append(key)
        else:
            errors.append(key)
    if "B" in parts and "R" in parts and (("B2" in parts["B"]) != ("R1" in parts["R"])):
        errors.append("B/R")
        del parts["B"], parts["R"]
    chosen = []
    for name, keys in parts.items():
        if compatible(keys):
            chosen.extend(keys)
        else:
            errors.append(name)
    sentences = [CHOICES[key][2] for key in chosen]
    return " ".join(sentences + [rest]), chosen, errors


def inline(text, target):
    labels = SHOES if groups(target) == "TBCRU" else CLOTHES
    parts = defaultdict(list)
    for name, value in re.findall(r"\[([^\[\]\n:]+):\s*([^\[\]\n]*)\]", text):
        parts[name].append(value.strip())
    chosen = []
    errors = sorted(parts.keys() - labels.keys())
    for name, mapping in labels.items():
        if len(parts[name]) != 1:
            errors.append(name)
            continue
        value, = parts[name]
        if value in ("hidden", "unclear"):
            continue
        values = [v.strip() for v in value.split("+")]
        if any(v not in mapping for v in values) or not compatible([mapping[v] for v in values]):
            errors.append(name)
            continue
        for v in values:
            chosen.extend(mapping[v].split())
    return text, chosen, errors


def project(chosen):
    code = {}
    for key in chosen:
        field, value, _ = CHOICES[key]
        if field == "print.motif":
            if value == "none":
                code["print"] = "none"
            else:
                code.setdefault("print", []).append({"motif": value})
        elif field == "neckline.shape":
            code["neckline"] = {"shape": value}
        else:
            code[field] = value
    return code
