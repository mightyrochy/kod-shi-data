"""Міняємо предмет і віддаляємо його від займенника. Зберігаємо токени для повторення без spaCy."""
from itertools import permutations
import json


def пари():
    for а, б in permutations(("coat", "blouse", "dress", "skirt", "bag", "boot"), 2):
        for фраза in ("The {а} is black. It has a metal zipper.",
                      "The {а} lies beside the {б}. The {а} has a metal zipper.",
                      "The {а} lies beside the {б}. The {б} has a metal zipper.",
                      "Unlike the {б}, the {а} has a metal zipper on its front."):
            yield фраза.format(а=а, б=б)


if __name__ == "__main__":
    from аналіз import дерево, мережа, відбиток
    модель = мережа()
    for н, текст in enumerate(dict.fromkeys(пари())):
        print(json.dumps([н, відбиток(текст), дерево(модель(текст))]))
