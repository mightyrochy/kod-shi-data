# -*- coding: utf-8 -*-
"""Архівна проба палітри зберігає кольорову роль темної основи тональної схеми."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import палітра_для_моделі as Б
from колір_простір_перетворення import hx, lch

ціль, _ = Б.колір_слота(dict(L=[2, 18], C=[14.0, 34.0], дуга_тону=(110.0, 134.0)))
L, C, h = lch(hx(ціль))
print("ціль верху темної «хвої» (L 2–18, C 14–34): %s — L* %.0f C* %.0f (ДО #181d0e: C* 10)" % (ціль, L, C))
assert C >= 14, ціль
