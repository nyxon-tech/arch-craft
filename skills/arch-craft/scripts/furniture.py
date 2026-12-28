"""Furniture as a few boxes and cylinders, shared by the 2D plan symbols and the 3D scene.

prims(item) -> list of dicts {s: box|cyl|ball, x, y, z, w, d, h, m, rot} in world coordinates
(z is relative to the floor; x, y is the centre of the prim).
"""
import math


def B(x, y, z, w, d, h, m, r=0, plan=True):
    return dict(s="box", x=x, y=y, z=z, w=w, d=d, h=h, m=m, r=r, plan=plan)


def C(x, y, z, dia, h, m, plan=True):
    return dict(s="cyl", x=x, y=y, z=z, w=dia, d=dia, h=h, m=m, r=0, plan=plan)


def S(x, y, z, dia, m, sq=1, plan=True):
    return dict(s="ball", x=x, y=y, z=z, w=dia, d=dia, h=dia * sq, m=m, r=0, plan=plan)


def _seat(w, d, cush, m):
    a = 0.16
    o = [B(0, 0, .08, w, d, .24, m, .05), B(0, d / 2 - .11, .32, w, .22, .46, m, .07),
         B(-w / 2 + a / 2, 0, .32, a, d, .24, m, .05), B(w / 2 - a / 2, 0, .32, a, d, .24, m, .05)]
    cw = (w - 2 * a) / cush
    return o + [B(-w / 2 + a + cw * (i + .5), -.1, .32, cw - .02, d - .24, .15, m, .05) for i in range(cush)]


def _chair(x=0, y=0, rot=0, m="fabric2"):
    o = [B(0, 0, .42, .46, .46, .07, m, .02), B(0, .21, .5, .44, .05, .42, m, .02)]
    o += [B(i * .19, j * .19, 0, .035, .035, .42, "dark", plan=False) for i in (-1, 1) for j in (-1, 1)]
    return _turn(o, x, y, rot)


def _turn(o, x, y, rot):
    a = math.radians(rot)
    c, s = math.cos(a), math.sin(a)
    return [dict(p, x=x + p["x"] * c - p["y"] * s, y=y + p["x"] * s + p["y"] * c, rot=p.get("rot", 0) + rot) for p in o]


def _table(w, d, n, round_=False):
    if round_:
        o = [C(0, 0, .72, w, .035, "wood"), C(0, 0, 0, .09, .72, "dark", False), C(0, 0, 0, w * .5, .03, "dark", False)]
        for i in range(n):
            a = 2 * math.pi * i / max(n, 1)
            r = w / 2 + .18
            o += _chair(r * math.cos(a), r * math.sin(a), math.degrees(a) - 90)
        return o
    o = [B(0, 0, .71, w, d, .04, "wood", .01)] + [B(i * (w / 2 - .08), j * (d / 2 - .08), 0, .06, .06, .71, "dark", plan=False) for i in (-1, 1) for j in (-1, 1)]
    ends = 2 if n % 2 == 0 and n >= 6 and d >= .9 else 0
    side = (n - ends) // 2
    for i in range(side):
        x = -w / 2 + w * (i + .5) / side
        o += _chair(x, d / 2 + .15, 0) + _chair(x, -d / 2 - .15, 180)
    if ends:
        o += _chair(w / 2 + .15, 0, -90) + _chair(-w / 2 - .15, 0, 90)
    if (n - ends) % 2:
        o += _chair(0, d / 2 + .15, 0) if side == 0 else _chair(w / 2 + .15, 0, -90)
    return o


def _desk(w, d):
    return [B(0, 0, .71, w, d, .04, "wood", .01), B(-w / 2 + .02, 0, 0, .04, d - .06, .71, "wood", plan=False), B(w / 2 - .2, 0, .1, .38, d - .1, .6, "wood", plan=False),
            B(0, d * .18, .76, .06, .06, .12, "dark", plan=False), B(0, d * .2, .86, .6, .03, .35, "screen")] + _chair(0, -d / 2 - .2, 180, "dark")


def _rows(rows, cols, sx=.56, sy=.95, aisle=1.2):
    o, half = [], cols // 2
    W = cols * sx + aisle
    for r in range(rows):
        for c in range(cols):
            x = -W / 2 + sx * (c + .5) + (aisle if c >= half else 0)
            y = r * sy - (rows - 1) * sy / 2
            o += [B(x, y, .4, .5, .48, .1, "fabric", .03), B(x, y + .24, .42, .5, .09, .52, "fabric", .03), B(x, y, 0, .08, .3, .4, "dark", plan=False)]
    return o


def _bed(w, d):
    o = [B(0, 0, 0, w, d, .3, "wood", .02), B(0, -.02, .3, w - .06, d - .1, .22, "white", .06), B(0, d / 2 - .03, 0, w + .06, .06, 1.05, "wood", .01), B(0, -d * .16, .5, w - .02, d * .62, .05, "fabric", .02)]
    k = 2 if w > 1.2 else 1
    return o + [B((i - (k - 1) / 2) * w / k, d / 2 - .35, .52, w / k - .15, .38, .12, "white", .05) for i in range(k)]


def _plant(h):
    o = [C(0, 0, 0, .38, .4, "pot")]
    for i in range(7):
        a = i * 2.399
        r = .06 + .035 * i
        o.append(S(r * math.cos(a), r * math.sin(a), .36 + h * (.05 + .08 * i), h * .3, "leaf", .9, plan=i > 4))
    return o


def _tree(h, dia):
    o = [C(0, 0, 0, .22, h * .5, "bark")]
    for i in range(9):
        a = i * 2.399
        r = dia * .30 * math.sqrt(i / 8)
        o.append(S(r * math.cos(a), r * math.sin(a), h * (.38 + .05 * (i % 4)), dia * (.62 - .02 * i), "leaf", .92))
    return o


def _shelf(w, d, h):
    o = [B(-w / 2 + .015, 0, 0, .03, d, h, "wood", plan=False), B(w / 2 - .015, 0, 0, .03, d, h, "wood", plan=False), B(0, d / 2 - .01, 0, w, .02, h, "wood", plan=False), B(0, 0, h - .03, w, d, .03, "wood")]
    n = max(2, round(h / .38))
    for i in range(n):
        z = .06 + i * (h - .1) / n
        o += [B(0, 0, z, w - .06, d, .025, "wood", plan=False), B(0, .02, z + .025, w - .08, d - .1, (h - .1) / n * .72, "books", plan=False)]
    return o


def _car(w, d):
    o = [B(0, 0, .28, w, d, .55, "car", .16), B(0, -d * .04, .8, w - .22, d * .52, .55, "glassd", .2)]
    return o + [dict(C(i * (w / 2 - .1), j * d * .31, 0, .64, .2, "dark", False), axis="x") for i in (-1, 1) for j in (-1, 1)]


def _wc():
    return [B(0, .27, .38, .4, .18, .42, "white", .03), C(0, -.05, 0, .38, .4, "white"), C(0, -.05, .4, .4, .03, "white")]


# kind: (default w, default d, builder(w, d, item))
KINDS = {
    "sofa": (2.1, .9, lambda w, d, f: _seat(w, d, max(2, round(w / .75)), f.get("m", "fabric"))),
    "armchair": (.85, .85, lambda w, d, f: _seat(w, d, 1, f.get("m", "fabric2"))),
    "bench": (1.6, .45, lambda w, d, f: [B(0, 0, .38, w, d, .08, "fabric", .02), B(0, 0, 0, w - .3, d - .15, .38, "wood", plan=False)]),
    "chair": (.46, .46, lambda w, d, f: _chair()),
    "coffee": (.9, .9, lambda w, d, f: [C(0, 0, .34, w, .04, "wood"), C(0, 0, 0, .1, .34, "dark", False), C(0, 0, 0, w * .5, .03, "dark", False)]),
    "table": (1.8, .9, lambda w, d, f: _table(w, d, int(f.get("seats", 6)))),
    "roundtable": (.9, .9, lambda w, d, f: _table(w, w, int(f.get("seats", 4)), True)),
    "desk": (1.4, .7, lambda w, d, f: _desk(w, d)),
    "bed": (1.6, 2.05, lambda w, d, f: _bed(w, d)),
    "wardrobe": (1.8, .6, lambda w, d, f: [B(0, 0, 0, w, d, 2.2, "wood", .01), B(0, -d / 2 - .005, .05, .015, .02, 2.1, "dark", plan=False)]),
    "shelf": (2.0, .35, lambda w, d, f: _shelf(w, d, f.get("h", 2.1))),
    "counter": (2.4, .65, lambda w, d, f: [B(0, 0, 0, w, d - .06, 1.0, "wood"), B(0, 0, 1.0, w + .06, d, .05, "stone")]),
    "kitchen": (2.4, .62, lambda w, d, f: [B(0, 0, .08, w, d, .8, "white"), B(0, 0, .88, w, d, .04, "stone"), B(-w * .22, 0, .925, .55, .4, .01, "steel"), B(w * .25, 0, .925, .55, .48, .01, "dark"), B(0, d / 2 - .17, 1.5, w, .34, .7, "white", plan=False)]),
    "wc": (.4, .7, lambda w, d, f: _wc()),
    "basin": (.6, .46, lambda w, d, f: [B(0, 0, .78, w, d, .12, "white", .04), C(0, -.02, .895, .34, .01, "steel"), B(0, d / 2 - .02, 1.15, w, .02, .8, "mirror", plan=False)]),
    "piano": (1.5, .62, lambda w, d, f: [B(0, .1, 0, w, .42, 1.2, "dark", .02), B(0, -.18, .62, w, .28, .1, "dark"), B(0, -.2, .72, w - .16, .15, .02, "white")] + [B(0, -.75, .42, .8, .34, .08, "fabric", .02), B(0, -.75, 0, .6, .2, .42, "dark", plan=False)]),
    "vitrine": (1.2, .5, lambda w, d, f: [B(0, 0, 0, w, d, .75, "wood"), B(0, 0, .75, w, d, .5, "glass"), S(0, 0, .75, .26, "accent", 1.1, False)]),
    "screen": (3.0, .08, lambda w, d, f: [B(0, 0, f.get("z", 1.1), w, d, w * .56, "screen")]),
    "art": (1.6, .05, lambda w, d, f: [B(0, 0, f.get("z", 1.2), w, d, w * .7, "art")]),
    "rug": (3.0, 2.0, lambda w, d, f: [B(0, 0, 0, w, d, .015, f.get("m", "rug"))]),
    "seats": (0, 0, lambda w, d, f: _rows(int(f.get("rows", 5)), int(f.get("cols", 8)))),
    "stage": (6.0, 3.0, lambda w, d, f: [B(0, 0, 0, w, d, f.get("h", .34), "oak")]),
    "plant": (.6, .6, lambda w, d, f: _plant(f.get("h", 1.5))),
    "pendant": (.4, .4, lambda w, d, f: [C(0, 0, f.get("z", 2.0), w, .22, "accent", False), C(0, 0, f.get("z", 2.0) - .01, w * .85, .012, "glow", False), C(0, 0, f.get("z", 2.0) + .22, .015, f.get("drop", .6), "dark", False)]),
    "tree": (4.0, 4.0, lambda w, d, f: _tree(f.get("h", 6.0), w)),
    "shrub": (1.0, 1.0, lambda w, d, f: [S(0, 0, -.1, w, "leaf", .85)]),
    "car": (1.8, 4.4, lambda w, d, f: _car(w, d)),
    "pool": (3.0, 3.0, lambda w, d, f: [B(0, 0, 0, w + .4, d + .4, .3, "stone"), B(0, 0, .22, w, d, .09, "water")]),
    "box": (1.0, 1.0, lambda w, d, f: [B(0, 0, f.get("z", 0), w, d, f.get("h", 1.0), f.get("m", "wood"), f.get("r", 0))]),
}


def prims(f):
    k = f.get("kind")
    if k not in KINDS:
        raise ValueError(f"unknown furniture kind '{k}'. Known: {', '.join(KINDS)}")
    w, d, fn = KINDS[k]
    x, y = f["at"]
    return _turn(fn(float(f.get("w", w)), float(f.get("d", d)), f), x, y, f.get("rot", 0))
