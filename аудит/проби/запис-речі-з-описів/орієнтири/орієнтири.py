"""Проба «орієнтири» (#6473): модель не дає коду ознаки, а каже, що показує кадр; код із цього рахує сам.

Ламач «повернення» показав, де модель хибить: ракурс ознаки не дає (носок збоку, пласка річ) або ознаку треба міряти
(довжина, глибина вирізу). Тут міряння нема: про кожне місце тіла модель каже «річ закриває», «річ не сягає» чи «не
видно», а край речі стоїть між останнім закритим місцем і першим відкритим. Ракурс вирішує, чи питання взагалі має
відповідь на цьому кадрі.

    python3 орієнтири.py цілі|кадри   # 32 цілі фото або 35 кадрів 8 речей -> відповіді/<ід>.json; готові пропускає
"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ТУТ = Path(__file__).resolve().parent
sys.path[:0] = [str(ТУТ.parent / "повернення" / "ламання"), str(ТУТ.parent / "повернення")]
import напади as Н  # noqa: E402
import повернення as П  # noqa: E402

НИЗОМ = ["waist", "hip bones", "fullest part of the hips", "crotch", "a palm above the knee", "kneecap",
         "widest part of the calf", "ankle bone", "top of the foot"]
ВИРІЗ = ["base of the neck", "collarbones", "upper chest", "between the breasts", "under the bust", "waist"]
СПІЛЬНЕ = """The caption names one item: {вид}. Do not describe its style; report only what this photo shows of it. Return only raw JSON:
{{"shown": "on_person" | "on_mannequin" | "without_body" | "not_visible",
 "camera": the side of the item turned to the camera: "front" | "front_angled" | "side" | "back" | "above","""
ОДЯГ = СПІЛЬНЕ + """
 "over_front": what other garment, hair, hand, bag or object lies over the centre front of this item, or "nothing",
 "top_edge": "visible" | "covered by another garment" | "out of frame",
 "bottom_edge": "visible" | "covered" | "tucked in" | "out of frame",
 "down": for each place on the body, going down: "item" when this item covers it, "past" when this item has already ended above it, "unseen" when the place is out of the frame or cannot be located: {низом},
 "opening": the same places seen along the centre line of the front, going down from the neck: "open" when this item leaves the place uncovered (skin or another layer shows there), "item" when this item covers it, "unseen": {виріз}}}
Places: {низом_список}. Opening places: {виріз_список}. Another garment covering a place is not this item covering it."""
ВЗУТТЯ = СПІЛЬНЕ + """
 "toe_outline": "visible" when the camera sees the toe from above or from the front so that its outline across the foot shows, "side_only" when only its side profile shows, "unseen",
 "sole_bottom": "visible" | "edge_only" | "unseen"}}"""


def запит(вид, місце):
    if місце == "взуття":
        return ВЗУТТЯ.format(вид=вид)
    return ОДЯГ.format(вид=вид, низом="{place: answer}", виріз="{place: answer}", низом_список=", ".join(НИЗОМ),
                       виріз_список=", ".join(ВИРІЗ))


def один(з):
    ід, вид, місце = з
    шлях = ТУТ / "відповіді" / f"{ід}.json"
    if шлях.exists():
        return
    вид = вид if isinstance(вид, str) else вид["не_певний"][0]
    try:
        в, ціна = П.модель(П.кадр(ід, "цілий"), запит(вид, місце))
    except Exception as е:  # noqa: BLE001 — збій друкуємо, кадр лишається без відповіді
        print("ЗБІЙ", ід, repr(е)[:300], flush=True)
        return
    шлях.parent.mkdir(exist_ok=True)
    шлях.write_text(json.dumps({"id": ід, "названо": вид, "місце": місце, "кадр": в, "ціна": ціна}, ensure_ascii=False,
                               indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    т = time.time()
    if sys.argv[1] == "кадри":
        роботи = [(ід, вид, Н.Б[int(ід.split("-")[0])][1]) for _, ід, вид, _, _ in Н.задачі("б")]
    else:
        роботи = [(р["id"], р["вид"], р["місце"]) for р in json.loads(
            (ТУТ.parent / "повернення" / "речі.json").read_text(encoding="utf-8"))]
    with ThreadPoolExecutor(8) as п:
        list(п.map(один, роботи))
    print(sys.argv[1], len(роботи), round(time.time() - т), "с")
