"""Preserve a visible detail, change whose shoes it describes."""
from collections import Counter
from pathlib import Path
import sys

from evidence import Encoder, Pointer, inspect


def pairs():
    for colour in ("black", "red", "white"):
        for feature, name, value in [
            ("a pointed toe", "toe_contour", "pointed"),
            ("a broad square toe", "toe_contour", "square"),
            ("a rounded toe", "toe_contour", "round"),
            ("an open toe showing the toes", "toe_opening", "open"),
            ("a fully enclosed toe box", "toe_opening", "closed"),
            ("an open back with a slingback strap", "heel_opening", "open"),
            ("a closed back covering the heel", "heel_opening", "closed"),
        ]:
            for other in (False, True):
                owner = "different" if other else "featured"
                text = (f"The featured shoes are {colour}. A different pair is visible in the background. "
                        f"The {owner} pair has {feature}.")
                yield name, value, other, text


def run(encoder, model):
    results = Counter()
    for field, expected, other, text in pairs():
        guess = inspect(text, encoder, model)["review"][field]
        if not other:
            correct = bool(guess and guess["candidate"] == expected and guess["sentence"] == 2)
            results["right_owner"] += correct
        else:
            results["pairs"] += 1
            results["wrong_owner"] += bool(guess)
            results["both_right"] += correct and not guess
    print(dict(results))


if __name__ == "__main__":
    run(Encoder(Path(sys.argv[1])), Pointer(Path(sys.argv[2])))
