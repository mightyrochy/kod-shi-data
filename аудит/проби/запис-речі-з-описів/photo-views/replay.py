"""Measure the visible silhouette relative to the leg, never extrapolate a cropped edge."""
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent


def load():
    sources = json.loads((ROOT / "sources.json").read_text())
    frames = dict(map(json.loads, (ROOT / "geometry.jsonl").read_text().splitlines()))
    assert set(frames) == {f"{key}-{i}" for key, (_, urls) in sources.items()
                           for i in range(1, len(urls) + 1)}
    return frames, sources


def profile(frame):
    # These are conservative sampling choices for this experiment, not product rules.
    if frame["person"] < .5 or frame["area"] < .03 or not frame["hem"] or frame["bottom_pixels"]:
        return None
    landmarks = [frame["body"][k] for k in ("hips", "knees", "ankles")]
    for pair in landmarks:
        if any(not (0 < x < 1 and 0 < y < 1 and score >= .5) for x, y, score in pair):
            return None
    for hip, knee, ankle in zip(*landmarks):
        if not hip[1] < knee[1] < ankle[1]:
            return None
    _, knee, ankle = [mean(point[1] for point in pair) for pair in landmarks]
    if ankle - knee < .1:
        return None
    # The median and lower tail are distinct. A train or side panel can reach below the ankle.
    return tuple((edge - knee) / (ankle - knee) for edge in (frame["hem"][1], frame["hem"][3]))


def summarize(key, frames, sources):
    if "dress" not in key:
        raise ValueError("Leg coordinates apply only to the dress sample")
    usable = {}
    for i in range(1, len(sources[key][1]) + 1):
        measurement = profile(frames[f"{key}-{i}"])
        if measurement is not None:
            usable[i] = measurement
    if not usable:
        return None
    result = {"frames": list(usable)}
    for name, positions in zip(("middle", "lower"), zip(*usable.values())):
        result[name] = [round(min(positions), 3), round(max(positions), 3)]
    return result


if __name__ == "__main__":
    frames, sources = load()
    accepted = []
    for key in sorted(sources):
        if "dress" in key:
            result = summarize(key, frames, sources)
            print(key, sources[key][0], result)
            if result:
                accepted.append(result["frames"])
    print("usable views", sum(map(len, accepted)), "items with first", sum(1 in v for v in accepted),
          "items with any", len(accepted))
