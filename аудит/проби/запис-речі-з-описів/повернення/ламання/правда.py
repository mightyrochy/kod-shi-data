"""Правда оком на 32 цілі фото — записана ДО читання відповідей моделі.

«?» — не видно. «а|б» — на цьому фото за означенням коду чесні обидві відповіді (межа кодів), зараховуємо кожну.
Висота підбора — «від–до» см. Довжину «пласкої» речі без тіла означення коду велить лишати невідомою.
"""
ОДЯГ = ["length", "neckline", "depth", "sleeve_length", "front_closure", "lining", "print", "metal_tone", "thickness"]
НИЗ = ["length", "rise", "front_closure", "lining", "print", "metal_tone", "thickness"]
ВЗУТТЯ = ["toe_contour", "toe_opening", "heel_opening", "heel_height_by_eye", "tread", "lining", "metal_tone"]
_О = """
ж-01101; ?; collar; collarbone|bust; below_elbow; single_breasted; ?; none; white; medium|thick
ж-00226; mid_calf|below_knee; v; bust|collarbone; straps; closed|?; ?; none; none|?; thin|medium
ж-00438; ?; round|boat; collarbone|neck; sleeveless; closed; ?; none; none|?; medium
ж-11839; low_calf|ankle; collar|round; neck; elbow|above_elbow; single_breasted; ?; floral; none|?; thin
ж-15406; mid_calf|below_knee; off_shoulder; collarbone|bust; below_elbow|elbow; closed|wrap; ?; floral|botanical|abstract; none|?; thin|medium
ж-01590; ?; v; bust; above_elbow|elbow; closed; ?; botanical|floral; yellow; thin|medium
ж-00336; mid_calf; round; collarbone|neck; wrist; closed; ?; none; none; medium|?
ж-03265; hip|mid_thigh; collar|round; neck; hand|wrist; closed; ?; none; none; thick|medium
ж53-615412a2324700b3124a; ?|underbust; halter|v; bust|underbust|?; straps|sleeveless; closed; ?; ornament|floral|abstract; none|?; thin|medium|?
ж-04069; ?; collar; collarbone|neck; wrist|hand; closed|single_breasted; ?|none; none; none; medium|thin
ж-03723; ?; round; collarbone|neck; wrist|hand; closed; ?; none; none; thin|medium
ж-03456; waist|underbust; square; bust|collarbone; straps|sleeveless; closed; ?; none; none; medium|thick
ж53-982c326b491432b1d05a; mid_thigh; v; bust|collarbone; wrist; closed; ?; none; none; thick|medium
ж-04598; hip|mid_thigh; collar|round; neck; wrist|hand; closed; ?; none; none; medium|thick
ж-04929; low_calf|ankle; ?|v; ?|bust|waist; wrist; open; none|?; none; none; thin
ж-08385; mid_calf|below_knee; collar; collarbone|bust; wrist; single_breasted; ?|partial; none|ornament; yellow|?; medium
ж-05306; low_calf|mid_calf; collar; bust; wrist; double_breasted; ?; none; none; thick
ж53-0f1bf75710ab2060c8d5; low_calf|mid_calf; collar; bust|waist; wrist|below_elbow; open; ?|full; none; none|?; thick|medium
ж-05397; mid_thigh|hip; collar; bust; wrist; double_breasted; ?; none; none; thick|medium
ж-05041; ?; collar; bust; wrist|?; single_breasted|wrap; full|partial; none; none; thick|medium"""
_Н = """
ж-08514; ?; ?; ?; ?; ?; ?; ?
ж53-003e8a62e9a5c860c409; knee|above_knee; high; wrap|closed; ?; none; none; medium
ж-17412; ankle; mid|high; single_breasted|closed; ?; none; white; medium|thick
ж-06450; ?; ?; closed; ?; none; none; medium|thick
ж-08451; ?; high; ?; ?; none; ?|none; medium
ж-05772; foot|floor; ?; ?; ?; none; none|?; medium"""
_В = """
ж-11178; ?; closed; closed; 6.5–9.5; ?; ?; none
ж-09270; ?; closed; closed; 7–10; ?; ?; none
ж-10627; pointed; closed; closed; 3–5.5; ?; ?; none
ж-08854; round; closed; closed; 0–4.5; lug; full|partial; none
ж-09983; ?; closed; closed; 5–7.5; ?; ?; none
ж-09196; pointed|almond|square; closed; closed; 6–8.5; ?; full|partial; none"""


def _розбір(текст, поля):
    вихід = {}
    for рядок in текст.strip().splitlines():
        ід, *зн = [ч.strip() for ч in рядок.split(";")]
        assert len(зн) == len(поля), ід
        вихід[ід] = {п: з for п, з in zip(поля, зн)}
    return вихід


ПРАВДА = {**_розбір(_О, ОДЯГ), **_розбір(_Н, НИЗ), **_розбір(_В, ВЗУТТЯ)}
assert len(ПРАВДА) == 32
