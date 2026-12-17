"""Re-evaluate frozen readings, including abstentions and failures to quote the source."""
from collections import Counter
import hashlib
import json

from data import HERE, read_records, questions, records
from encode import sentences

DIRECTORY = HERE / "readings"
OPTIONS = dict(questions())


def source_rows(examples):
    wanted = {row["key"]: row["sha256"] for row in examples}
    result = {}
    for key, row in read_records():
        if key not in wanted:
            continue
        if hashlib.sha256(row["опис"].encode()).hexdigest() != wanted[key]:
            raise ValueError(f"Changed source: {key}")
        result[key] = row
    if result.keys() != wanted.keys():
        raise ValueError("Missing sources")
    return result


def answers(name):
    with (DIRECTORY / (name + ".txt")).open() as f:
        for i, line in enumerate(f):
            number, value, index, *quote = line.strip().split(maxsplit=3)
            if int(number) != i:
                raise ValueError(f"Wrong order for {name} at {i}")
            yield value, index, quote[0] if quote else ""


def parse(reply, proposal, text, *, quoted=False, claim=False, short=False):
    answer, at, phrase = reply
    if claim:
        answer = proposal["candidate"] if answer == "yes" else "?"
    if answer == "?":
        return None
    if answer not in OPTIONS[proposal["field"]] or not at.isdigit() or int(at) >= len(text):
        return False
    n = int(at)
    if short and n not in (0, proposal["sentence"]):
        return False
    if quoted and (not phrase or phrase not in text[n]):
        return False
    return answer, n


def report(group):
    with (DIRECTORY / (group + ".jsonl")).open() as f:
        sample = list(map(json.loads, f))
    sources = source_rows(sample)
    pilot = group == "pilot"
    names = ["pilot-sol", "pilot-luna"] if pilot else ["full-sol", "full-terra", "short-luna", "full-luna", "claim-luna"]
    totals = Counter()
    for i, (s, *responses) in enumerate(zip(sample, *(answers(n) for n in names), strict=True)):
        source = sources[s["key"]]
        text = sentences(source["опис"])
        proposed = s["candidate"], s["sentence"]
        left, right, *readings = [parse(r, s, text, quoted=j>=2, claim=j==4, short=j==2)
                                  for j, r in enumerate(responses)]
        totals["items"] += 1
        totals["both_abstain"] += left is None and right is None
        totals["same_code"] += bool(left and right and left[0] == right[0])
        totals["same_code_as_model"] += bool(left and right and left[0] == right[0] == proposed[0])
        totals["same_code_and_sentence"] += left == right == proposed
        for name, reply in zip(names[2:], readings):
            totals[name + " invalid"] += reply is False
            totals[name + " valid"] += bool(reply)
            if reply == proposed:
                totals[name + " matched"] += 1
                totals[name + " supported"] += left == right == proposed
        if not pilot and readings[0] == readings[2] == proposed:
            totals["two_stages"] += 1
            totals["two_supported"] += left == right == proposed
            if left == right == proposed:
                code = records._readable(s["field"], s["candidate"], source["місце"])
                totals["core_readable"] += code == s["candidate"]
            else:
                print("disputed", i, s["field"], proposed)
    print(group, dict(totals))


if __name__ == "__main__":
    report("pilot")
    report("test")
