"""Числові звірки до РОЗБІР.md. Python 3, стандартна бібліотека і код цього дерева."""
import json
import math
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "джерела"))

from колір_простір_перетворення import de00, hx, lab_з_lch, lch, to_oklab, to_xyz


def світлота(відносний_y):
    if відносний_y > (6 / 29) ** 3:
        return 116 * відносний_y ** (1 / 3) - 16
    return (29 / 3) ** 3 * відносний_y


def поліном(value, coefficients):
    return sum(coefficient * value ** degree for degree, coefficient in enumerate(coefficients, 1))


def манселл():
    # Newhall–Nickerson–Judd (1943) і окремий поліном ASTM D1535 з Colour.
    nnj = (1.2219, -0.23111, 0.23951, -0.021009, 0.0008404)
    astm = (1.1914, -0.22533, 0.23352, -0.020484, 0.00081939)
    print("Манселл, цілі V=1…9, SD популяції")
    for назва, coefficients, divisor in (
        ("NNJ/MgO", nnj, 100),
        ("NNJ, біле V=10", nnj, поліном(10, nnj)),
        ("ASTM", astm, 100),
    ):
        зсуви = [світлота(поліном(v, coefficients) / divisor) / 10 - v for v in range(1, 10)]
        print(f"  {назва}: Y(10)={поліном(10, coefficients):.6f}, "
              f"середнє {statistics.mean(зсуви):+.4f}, SD {statistics.pstdev(зсуви):.4f}, "
              f"пік {max(зсуви):+.4f} при V={зсуви.index(max(зсуви)) + 1}")


def кут(a, b):
    return abs((a - b + 180) % 360 - 180)


def напрямок(skin, colour):
    da, db = (s - c for s, c in zip(skin[1:], colour[1:]))
    length = math.hypot(da, db)
    return da / length, db / length


def індукція():
    print("R-CHEV-07, тільки геометрія CIELAB, компоненти одиничного вектора")
    skin = (66, 12, 18.5)
    cases = (
        ("пудра / оливкова", 12.6, 35, (62, 6, 20)),
        ("пудра / світла рожева", 12.6, 35, (72, 14, 12)),
        ("кемел / оливкова", 34.3, 79, (62, 6, 20)),
        ("олива / темна холодна", 19.1, 111, (32, 11, 13)),
        ("хакі / засмагла", 21.8, 106, (52, 13, 22)),
    )
    for name, chroma, hue, other_skin in cases:
        colour = lab_з_lch(50, chroma, hue)  # L* ігнорується в цій площині.
        a, b = напрямок(skin, colour)
        c, d = напрямок(other_skin, colour)
        angle = кут(math.degrees(math.atan2(b, a)), math.degrees(math.atan2(d, c)))
        print(f"  {name}: ({a:+.3f}, {b:+.3f}) → ({c:+.3f}, {d:+.3f}), {angle:.2f}°")
    _, _, hue = lch(skin)
    a, b = напрямок(skin, lab_з_lch(55, 60, hue))
    r = math.radians(hue)
    radial = a * math.cos(r) + b * math.sin(r)
    tangent = -a * math.sin(r) + b * math.cos(r)
    print(f"  помаранчевий на тому самому промені h={hue:.2f}°: радіальна {radial:+.3f}, "
          f"тангенціальна {tangent:.3f}")


def облік_і_межі():
    корпус = (ROOT / "джерела" / "тема-2_колір.md").read_text(encoding="utf-8")
    statuses = корпус.split("## Status audit", 1)[1].split("## Chevreul audit", 1)[0]
    working = statuses.split("**The 12 working rules:**", 1)[1].split("**The 6 vocabulary rules**", 1)[0]
    audited = корпус.split("# Source audit status", 1)[1].split("# What was NOT done", 1)[0]
    counts = [int(row.split("|")[2].strip().split()[0]) for row in audited.splitlines()
              if re.match(r"^\| .+ \| \d", row)]
    ids = tuple(re.findall(r"R-[A-Z]+-\d+", working))
    registry = json.loads((ROOT / "джерела" / "ядро" / "дані" / "відтінки.json").read_text(
        encoding="utf-8"))["відтінки"]
    widths = [r["межі"][1] - r["межі"][0] for r in registry.values()]
    print(f"Облік: статуси 12+6+26={12+6+26}, у списку робочих {len(ids)}, "
          f"за сімействами {len(counts)} рядків, сума {sum(counts)}")
    print(f"Реєстр: {len(registry)} кодів, вікно L* ширше за 10 у {sum(w > 10 for w in widths)}; "
          f"медіана ширини {statistics.median(widths):.1f}")


def метрики():
    # Контрольна пара №1 Sharma–Wu–Dalal (2005), таблиця 1.
    reference = de00((50, 2.6772, -79.7751), (50, 0, -82.7485))
    assert abs(reference - 2.0425) < 0.00005, reference
    first, second = (60, 16, 18), (60, 5, 18)
    ita = [math.degrees(math.atan((light - 50) / b)) for light, _, b in (first, second)]
    print(f"Однаковий ITA {ita[0]:.2f}° і {ita[1]:.2f}°, ΔE00 {de00(first, second):.4f}")
    graphite, black = (30, 0, 0), (12, 0, 0)
    print(f"Чиста світлота: ΔE00(kL=1) {de00(graphite, black):.4f}, "
          f"(kL=2) {de00(graphite, black, kL=2):.4f}")
    white, gray, black = (100, 0, 0), (50, 0, 0), (0, 0, 0)
    print(f"Нерівність трикутника: {de00(white, gray) + de00(gray, black):.4f} "
          f"проти {de00(white, black):.4f}")


def геометрія():
    print("Задані тут sRGB-зразки, не реконструкція секторів огляду")
    for red, green in (("#ff0000", "#00ff00"), ("#c53042", "#248444")):
        colors = [hx(hexcode) for hexcode in (red, green)]
        xy_angles = []
        for lab in colors:
            x, y, z = to_xyz(lab)
            xy_angles.append(math.degrees(math.atan2(y / (x + y + z) - .3290, x / (x + y + z) - .3127)))
        print(f"  {red}/{green}: CIE xy від D65 {кут(*xy_angles):.2f}°, "
              f"Lab {кут(*(lch(c)[2] for c in colors)):.2f}°, "
              f"OKLab {кут(*(lch(to_oklab(c))[2] for c in colors)):.2f}°")
    red, cyan = map(hx, ("#ff0000", "#00ffff"))
    white = to_xyz(hx("#ffffff"))
    assert max(abs(a + b - w) for a, b, w in zip(to_xyz(red), to_xyz(cyan), white)) < 1e-9
    print("  лінійна сума sRGB red + cyan відтворює білу точку sRGB")
    rose, sage = (52.5, 22.7, 24.8), (55.0, 28.0, 17.0)
    print(f"  пильна троянда/шавлія: дистанція поданих векторів {math.dist(rose, sage):.4f}")
    for weights in ((0.5, 0.5), (0.6, 0.3, 0.1), (0.55, 0.3, 0.15)):
        areas = sorted(weights, reverse=True)
        hhi = sum(weight ** 2 for weight in areas)
        print(f"  площі {areas}: HHI {hhi:.4f}, відрив першої від другої {areas[0] - areas[1]:.2f}")


if __name__ == "__main__":
    облік_і_межі()
    манселл()
    індукція()
    метрики()
    геометрія()
