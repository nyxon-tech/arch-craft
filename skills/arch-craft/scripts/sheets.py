"""Plans, axis and column plans, sections and elevations as Drawings, then as titled sheets."""
import math, html, os, base64
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from draw import Drawing, FA, LAYERS
from geom import swing, parts, place

T = {
 "en": dict(plan="Furnished plan", axis="Axis plan", cols="Column plan", sec="Section", el="Elevation", up="UP", down="DN", ramp="Ramp", landing="Landing", scale="Scale", unit="Dimensions", metre="metres",
            types="Column types", ty="Type", size="Section (mm)", n="No.", total="Total", notes="Notes", lvl="Level", area="Gross floor area", rooms="Rooms", m2="m²", planted="planted on a transfer beam",
            note=["Dimensions run from axis to axis.", "Dashed grey lines are the main beams.", "Column sizes are an architect's first proposal. A structural engineer has to calculate them."],
            south="South", north="North", east="East", west="West", site="Site plan"),
 "fa": dict(plan="پلان مبلمان", axis="پلان آکس‌بندی", cols="پلان ستون‌گذاری", sec="برش", el="نمای", up="بالا", down="پایین", ramp="رمپ", landing="پاگرد", scale="مقیاس", unit="واحد اندازه‌ها", metre="متر",
            types="تیپ‌بندی ستون‌ها", ty="تیپ", size="مقطع (mm)", n="تعداد", total="جمع", notes="راهنما", lvl="تراز کف", area="زیربنای ناخالص", rooms="فضاها", m2="متر مربع", planted="کاشته روی تیر انتقالی",
            note=["اندازه‌ها آکس تا آکس است.", "خط‌چین خاکستری: تیر اصلی", "مقاطع پیشنهاد معماری است و باید با محاسبات سازه نهایی شود."],
            south="جنوبی", north="شمالی", east="شرقی", west="غربی", site="سایت پلان"),
}
PAPER = {"A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}
SCALES = [20, 25, 50, 75, 100, 125, 150, 200, 250, 300, 400, 500, 750, 1000, 1500, 2000]
FILL = {"WALL": "#2b2b2b"}


def tr(P):
    return T["fa" if P.fa else "en"]


def lvl(dr, v):
    s = "±" if abs(v) < .005 else "+" if v > 0 else "-"
    return s + dr.num(abs(v))


def prim_poly(p):
    if p["s"] == "box":
        r = min(p["r"], p["w"] / 2.1, p["d"] / 2.1)
        g = box(-p["w"] / 2, -p["d"] / 2, p["w"] / 2, p["d"] / 2)
        if r > .02:
            g = g.buffer(-r).buffer(r, 4)
        return place(g, (p["x"], p["y"]), p["rot"])
    if p.get("axis") == "x":
        return place(box(-p["h"] / 2, -p["w"] / 2, p["h"] / 2, p["w"] / 2), (p["x"], p["y"]), p["rot"])
    return Point(p["x"], p["y"]).buffer(p["w"] / 2, 12)


def _stair(dr, q, label=None, down=False):
    for g, _ in q["steps"]:
        dr.area("STAIR", g, "#fff")
    for g, _ in q["landings"]:
        dr.area("STAIR", g, "#fff")
    a = q["arrow"][::-1] if down else q["arrow"]
    dr.line("STAIR", a)
    (x0, y0), (x1, y1) = a[-2:]
    L = math.dist(a[-2], a[-1]) or 1
    ux, uy, k = (x1 - x0) / L, (y1 - y0) / L, 2 / dr.S
    dr.line("STAIR", [(x1 - ux * k * 1.4 - uy * k * .6, y1 - uy * k * 1.4 + ux * k * .6), (x1, y1), (x1 - ux * k * 1.4 + uy * k * .6, y1 - uy * k * 1.4 - ux * k * .6)])
    dr.circle("STAIR", *a[0], .6 / dr.S, "#444")
    if label:
        m = math.dist(a[0], a[1]) or 1
        dr.text("STAIR", a[0][0] - (a[1][0] - a[0][0]) / m * 2.4 / dr.S, a[0][1] - (a[1][1] - a[0][1]) / m * 2.4 / dr.S, label, 1.9, bold=True, halo=True)


def _openings(dr, s, light=False):
    for o in s.openings:
        q, w, t = o["q"], o["w"] / 2, o["t"] / 2
        if o["type"] in ("window", "curtain"):
            dr.area("WINDOW", Polygon([q(-w, -t), q(w, -t), q(w, t), q(-w, t)]), "#fff" if light else "#e4f0f7")
            dr.line("WINDOW", [q(-w, 0), q(w, 0)])
            if o["type"] == "curtain":
                n = max(2, round(o["w"] / 1.2))
                for i in range(1, n):
                    dr.line("WINDOW", [q(-w + i * 2 * w / n, -t), q(-w + i * 2 * w / n, t)])
        else:
            for a in (-w, w):
                dr.line("DOOR", [q(a, -t), q(a, t)])
            if o["type"] == "door" and o.get("swing") == "slide":
                dr.line("DOOR", [q(-w, t * .3), q(w * .1, t * .3)])
                dr.line("DOOR", [q(-w * .1, -t * .3), q(w, -t * .3)])
            for h, e, c, g in swing(o):
                dr.line("DOOR", [h, e])
                dr.line("DOOR", list(g.exterior.coords)[1:-1])


def _site(dr, P, s):
    t = tr(P)
    for g, _ in P.platforms:
        dr.area("STAIR", g, "#fff")
    for r in P.ramps:
        for u in r["runs"]:
            dr.area("RAMP", u["poly"], "#f2f7fc")
            lo, hi = (u["a"], u["b"]) if u["z1"] > u["z0"] else (u["b"], u["a"])
            m = lambda k: (lo[0] + (hi[0] - lo[0]) * k, lo[1] + (hi[1] - lo[1]) * k)
            dr.line("RAMP", [m(.08), m(.92)])
            a = math.atan2(hi[1] - lo[1], hi[0] - lo[0])
            dr.line("RAMP", [(m(.92)[0] - .35 * math.cos(a + z), m(.92)[1] - .35 * math.sin(a + z)) if z else m(.92) for z in (.45, 0, -.45)])
            an = (math.degrees(a) + 90) % 180 - 90
            dr.text("RAMP", *m(.5), f"{t['ramp']} {dr.num(u['slope'] * 100, 0 if abs(u['slope'] * 100 - round(u['slope'] * 100)) < .05 else 1)}{'٪' if P.fa else '%'}", 2.1, an, halo=True)
        for g, _ in r["landings"]:
            dr.area("RAMP", g, "#f2f7fc")
    for q in P.steps:
        _stair(dr, q)


def siteplan(P, scale):
    dr = Drawing(scale, P.fa)
    # long roads are cut to the area around the building and its objects
    keep = [Point(f["at"]).buffer(f.get("w", 2) / 2) for f in P.site.get("objects", [])] + [Polygon(g) for g in P.site.get("paving", [])]
    if P.site.get("boundary"):
        keep.append(Polygon(P.site["boundary"]))
    view = box(*unary_union([s.outline for s in P.st] + keep).bounds).buffer(3, join_style=2)
    for k, fi in (("lawn", "#f3f6ec"), ("paving", "#f7f4ee"), ("roads", "#e4e4e4")):
        for g in P.site.get(k, []):
            dr.area("SITE", Polygon(g).intersection(view), fi)
    if P.site.get("boundary"):
        dr.line("SECTION", P.site["boundary"], True)
        x0, y0, x1, y1 = Polygon(P.site["boundary"]).bounds
        dr.dim((x0, y0), (x1, y0), -6 / dr.S)
        dr.dim((x0, y0), (x0, y1), 6 / dr.S)
    _site(dr, P, P.st[0])
    for (i, g, z), s in zip(P.roofs(), P.st):
        dr.area("WALL", s.outline, "#fff")
        dr.area("WALL_LIGHT", s.outline.buffer(-.25, join_style=2))
        if g.area > 4:
            c = max(parts(g), key=lambda q: q.area).representative_point()
            dr.text("LEVEL", c.x, c.y, lvl(dr, z), 2.6, bold=True, halo=True)
    for f in P.site.get("objects", []):
        _furn(dr, f)
    return dr


def _furn(dr, f):
    from furniture import prims
    for p in f.get("prims") or prims(f):
        if not p["plan"]:
            continue
        g = f["kind"] in ("plant", "tree", "shrub")
        dr.area("PLANT" if g else "FURNITURE", prim_poly(p), None if g else "#fff")


def _axes(dr, P, s):
    X, Y = P.gx(), P.gy()
    if not X or not Y:
        return
    bx = s.outline.bounds
    if not s.i:
        g = [bx] + [u["poly"].bounds for r in P.ramps for u in r["runs"]] + [q["poly"].bounds for q in P.steps] + [p.bounds for p, _ in P.platforms]
        bx = (min(b[0] for b in g), min(b[1] for b in g), max(b[2] for b in g), max(b[3] for b in g))
    S = dr.S
    r, D1, D2, G = 4.2 / S, 5 / S, 10.5 / S, 3 / S
    x0, y0, x1, y1 = bx[0] - 5 / S, bx[1] - 5 / S, bx[2] + 5 / S, bx[3] + 5 / S
    used = lambda ax, v: s.outline.buffer(.2).intersects(LineString([(v, -1e4), (v, 1e4)] if ax == 0 else [(-1e4, v), (1e4, v)]))
    X, Y = [q for q in X if used(0, q[1])], [q for q in Y if used(1, q[1])]
    def bub(x, y, t):
        dr.circle("AXIS_BUBBLE", x, y, r, "#fff")
        dr.text("TEXT", x, y, t, 3.2 if len(t) < 2 else 2.6, bold=True)
    def stagger(L):
        """Offsets that keep neighbouring bubbles apart."""
        out, last = [], None
        for _, v in L:
            k = 1 if last is not None and v - last[0] < 2.1 * r and not last[1] else 0
            out.append(k)
            last = (v, k)
        return out
    kx, ky = stagger(X), stagger(Y)
    for (n, v), k in zip(X, kx):
        e = D2 + G + k * 2.2 * r
        dr.line("AXIS", [(v, y0), (v, y1)])
        for y, sg in ((y1, 1), (y0, -1)):
            dr.line("AXIS_BUBBLE", [(v, y), (v, y + sg * e)])
            bub(v, y + sg * (e + r), n)
    for (n, v), k in zip(Y, ky):
        e = D2 + G + k * 2.2 * r
        dr.line("AXIS", [(x0, v), (x1, v)])
        for x, sg in ((x0, -1), (x1, 1)):
            dr.line("AXIS_BUBBLE", [(x, v), (x + sg * e, v)])
            bub(x + sg * (e + r), v, n)
    xs, ys = [v for _, v in X], [v for _, v in Y]
    for y, sg in ((y1, 1), (y0, -1)):
        for a, b in zip(xs, xs[1:]):
            dr.dim((a, y), (b, y), sg * D1)
        if len(xs) > 2:
            dr.dim((xs[0], y), (xs[-1], y), sg * D2)
    for x, sg in ((x0, 1), (x1, -1)):
        for a, b in zip(ys, ys[1:]):
            dr.dim((x, a), (x, b), sg * D1)
        if len(ys) > 2:
            dr.dim((x, ys[0]), (x, ys[-1]), sg * D2)


def plan(P, s, scale, kind="plan"):
    dr = Drawing(scale, P.fa)
    t = tr(P)
    light = kind != "plan"
    if s.i == 0:
        _site(dr, P, s)
    if s.i and kind == "plan":
        roof = P.st[s.i - 1].outline.difference(s.outline)
        dr.area("WALL_LIGHT", roof)
    dr.area("WALL_LIGHT" if light else "WALL", s.walls, "#e3e3e3" if light else FILL["WALL"])
    dr.area("WALL_LIGHT", s.voids)
    for g in parts(s.voids):
        if g.exterior.is_simple and len(g.exterior.coords) == 5:
            c = list(g.exterior.coords)
            dr.line("WALL_LIGHT", [c[0], c[2]])
            dr.line("WALL_LIGHT", [c[1], c[3]])
    for q in s.stairs:
        _stair(dr, q, t["up"])
    if s.i and not s.stairs:
        for q in P.st[s.i - 1].stairs:
            _stair(dr, q, t["down"], True)
    for q in s.lifts:
        g = q["poly"].buffer(-.12, join_style=2)
        dr.area("STAIR", g, "#fff")
        c = list(g.exterior.coords)
        dr.line("STAIR", [c[0], c[2]])
        dr.line("STAIR", [c[1], c[3]])
    _openings(dr, s, light)
    if kind == "plan":
        for f in s.furniture:
            if f["kind"] == "rug":
                _furn(dr, f)
        for f in s.furniture:
            if f["kind"] != "rug":
                _furn(dr, f)
    if s.columns and kind != "axis":
        if kind == "cols":
            for ax, G in ((0, P.gx()), (1, P.gy())):
                for _, v in G:
                    L = sorted((c["at"] for c in s.columns if abs(c["at"][ax] - v) < .06), key=lambda c: c[1 - ax])
                    for a, b in zip(L, L[1:]):
                        if s.outline.buffer(.1).contains(LineString([a, b])):
                            dr.line("BEAM", [a, b])
        for c in s.columns:
            pl = c.get("planted")
            dr.area("COLUMN_PLANTED" if pl else "COLUMN", c["poly"], "#7fd3a2" if pl else "#000")
            if kind == "cols":
                x0, y0, x1, _ = c["poly"].bounds
                dr.text("COLUMN_TEXT", x1 + .6 / dr.S, y0 - 1.3 / dr.S, c.get("type", "C1"), 1.9, anchor="start", bold=True, halo=True)
    if kind == "plan":
        for r in s.rooms:
            if r["geom"] is None:
                continue
            x, y = r.get("label") or r["at"]
            dr.text("TEXT", x, y + 1.5 / dr.S, r["name"], 2.6, bold=True, halo=True)
            dr.text("TEXT", x, y - 1.7 / dr.S, f"{dr.num(r['area'], 1)} {t['m2']}", 2.0, halo=True)
        near = box(*s.outline.bounds).buffer(4 / dr.S, join_style=2)
        for i, q in enumerate(P.d.get("sections", [])):
            hit = LineString([q["a"], q["b"]]).intersection(near)
            if hit.geom_type != "LineString" or hit.is_empty:
                continue
            a, e = hit.coords[0], hit.coords[-1]
            L = math.dist(a, e)
            ux, uy = (e[0] - a[0]) / L, (e[1] - a[1]) / L
            k = 3 / dr.S
            vx, vy = (-uy, ux)
            if q.get("look") == "right":
                vx, vy = -vx, -vy
            nm = q["name"].split("-")[0].strip()
            for p, sg in ((a, 1), (e, -1)):
                dr.line("SECTION", [(p[0] + vx * k, p[1] + vy * k), p, (p[0] + ux * k * 1.3 * sg, p[1] + uy * k * 1.3 * sg)])
                dr.text("SECTION", p[0] + vx * k * 1.7, p[1] + vy * k * 1.7, nm, 3, bold=True, halo=True)
    _axes(dr, P, s)
    return dr


def north_mark(deg):
    return f'<svg class="north" viewBox="-14 -17 28 33"><g transform="rotate({-(deg - 90):.1f})"><circle r="9" fill="none" stroke="#222" stroke-width=".8"/><path d="M0-12 3.2 0 0 12-3.2 0Z" fill="#fff" stroke="#222" stroke-width=".6"/><path d="M0-12 3.2 0H-3.2Z" fill="#222"/><text y="-13" font-size="5" text-anchor="middle" font-weight="700">N</text></g></svg>'


# ------------------------------------------------------------------ sections and elevations
def _levels(dr, zs, x0, x_line):
    last = None
    for z in sorted(set(round(v, 3) for v in zs)):
        # a level too close to the one below gets its mark further out
        if last is not None and (z - last) * dr.S < 3.4:
            x, last, left = x0 + 14 / dr.S, None, x0 + 11.5 / dr.S
        else:
            x, last, left = x0, z, x_line
        k = 1.5 / dr.S
        dr.line("LEVEL", [(left, z), (x + 11 / dr.S, z)])
        dr.area("LEVEL", Polygon([(x, z), (x - k, z + k * 1.3), (x + k, z + k * 1.3)]), "#111")
        dr.text("LEVEL", x + 3 / dr.S, z + 1.9 / dr.S, lvl(dr, z), 2.5, anchor="start")


def _tops(P):
    pr = float(P.d.get("parapet", .9))
    out = {}
    for i, g, z in P.roofs():
        if g.area > .5:
            out[i] = z + pr
    return out, pr


def section(P, q, scale):
    dr = Drawing(scale, P.fa)
    a, b = q["a"], q["b"]
    L = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    sg = -1 if q.get("look") == "right" else 1
    ln = LineString([a, b])
    # when looking right the drawing is mirrored so that the viewer's left stays left
    U = (lambda x, y: (x - a[0]) * ux + (y - a[1]) * uy) if sg == 1 else (lambda x, y: L - ((x - a[0]) * ux + (y - a[1]) * uy))
    V = lambda x, y: ((x - a[0]) * -uy + (y - a[1]) * ux) * sg
    def cuts(g):
        r = g.intersection(ln)
        for k in (r.geoms if hasattr(r, "geoms") else [r]):
            if k.geom_type == "LineString" and k.length > .01:
                c = [U(*p) for p in k.coords]
                yield min(c), max(c)
    R = lambda u0, u1, z0, z1: box(u0, z0, u1, z1)
    poche = []
    _, pr = _tops(P)
    roofs = {i: g for i, g, _ in P.roofs()}
    beyond = []
    for s in P.st:
        z0, z1 = s.level, s.level + s.height
        for u in cuts(s.outline):
            beyond.append((-1e9, R(*u, z0, s.ceil), "WALL_LIGHT", "#fff"))
        def seen(p, skin=0):
            """Is a point beyond the cut visible, i.e. no wall between it and the cut plane?"""
            v = V(*p)
            if v < .05:
                return False
            foot = (p[0] + uy * v * sg, p[1] - ux * v * sg)
            return ln.buffer(.01).intersects(Point(foot)) and s.outline.buffer(.01).contains(Point(foot)) and s.solid.intersection(LineString([p, foot])).length < skin + .02
        for o in s.openings:
            if abs(o["u"][0] * ux + o["u"][1] * uy) < .3 or not seen(o["c"], o["t"] / 2):
                continue
            c = [U(*o["q"](k * o["w"] / 2, 0)) for k in (-1, 1)]
            la = "WINDOW" if o["type"] in ("window", "curtain") or o.get("glass") else "DOOR"
            g = R(min(c), max(c), z0 + o["sill"], z0 + o["sill"] + o["h"])
            beyond.append((-V(*o["c"]) + .02, g, la, "#eef5f9" if la == "WINDOW" else "#f1f1ef" if o["type"] == "opening" else "#f5efe6"))
        for f in s.furniture:
            P2 = [(p, prim_poly(p)) for p in f["prims"]]
            if not any(g.intersects(ln) for _, g in P2) and not seen(f["at"]):
                continue
            for p, g in P2:
                if max(V(*k) for k in g.exterior.coords) < .02:
                    continue
                c = [U(*k) for k in g.exterior.coords]
                beyond.append((-V(p["x"], p["y"]) + .03, R(min(c), max(c), z0 + max(0, p["z"]), z0 + max(0, p["z"]) + p["h"]), "PLANT" if p["m"] == "leaf" else "FURNITURE", "#fff"))
        for st in s.stairs:
            for g, z in st["steps"] + st["landings"]:
                hit = list(cuts(g))
                th = .17
                if hit:
                    for u in hit:
                        poche.append(R(*u, z - st["r"] - th, z))
                elif V(*g.centroid.coords[0]) > 0:
                    c = [U(*k) for k in g.exterior.coords]
                    beyond.append((-V(*g.centroid.coords[0]) + .01, R(min(c), max(c), z - st["r"] - th, z), "STAIR", "#fff"))
        for u in cuts(s.walls):
            poche.append(R(*u, z0, s.ceil))
        for o in s.openings:
            for u in cuts(o["cut"]):
                w = (u[0] + .01, u[1] - .01)
                if o["sill"] > .02:
                    poche.append(R(*w, z0, z0 + o["sill"]))
                if z0 + o["sill"] + o["h"] < s.ceil - .01:
                    poche.append(R(*w, z0 + o["sill"] + o["h"], s.ceil))
                m = (u[0] + u[1]) / 2
                beyond.append((1e6, R(m - .025, m + .025, z0 + o["sill"], z0 + o["sill"] + o["h"]), "WINDOW" if o["type"] in ("window", "curtain") else "DOOR", "#fff"))
        up = P.st[s.i + 1] if s.i + 1 < len(P.st) else None
        holes = unary_union([s.voids] + ([up.voids] if up else []) + [k["poly"] for k in (s.stairs if up else [])])
        for u in cuts(s.outline.difference(holes)):
            poche.append(R(*u, z1 - s.slab, z1))
        for u in cuts(roofs[s.i].boundary.buffer(.15, join_style=2).intersection(s.outline)) if roofs[s.i].area > .5 else []:
            poche.append(R(*u, z1, z1 + pr))
    g0 = P.st[0]
    for u in cuts(g0.outline):
        poche.append(R(*u, g0.level - g0.slab, g0.level))
    for u in cuts(g0.solid):  # a footing under every bearing wall
        if u[1] - u[0] > .17:
            poche.append(R(u[0] - .15, u[1] + .15, P.ground - .9, g0.level - g0.slab + .01))
    for r in P.ramps:
        for k in r["runs"]:
            for u in cuts(k["poly"]):
                poche.append(R(*u, P.ground, max(k["z0"], k["z1"])))
    for g, z in P.platforms:
        for u in cuts(g):
            poche.append(R(*u, P.ground, z))
    for q2 in P.steps:
        for g, z in q2["steps"] + q2["landings"]:
            for u in cuts(g):
                poche.append(R(*u, P.ground, z))
    for _, g, la, fi in sorted(beyond, key=lambda t: t[0]):
        dr.area(la, g, fi)
    solid = unary_union(poche)
    dr.area("SLAB", solid, "#2b2b2b")
    x0, y0, x1, y1 = solid.bounds
    dr.line("GROUND", [(x0 - 2.5, P.ground), (x0, P.ground)])
    dr.line("GROUND", [(x1, P.ground), (x1 + 2.5, P.ground)])
    zs = [P.ground] + [s.level for s in P.st] + [y1]
    _levels(dr, zs, x1 + 3.2 + 2 / dr.S, x1 + 2.6)
    _sec_axes(dr, P, a, (ux, uy), U, y0 if y0 < P.ground else P.ground, ln)
    return dr


def _sec_axes(dr, P, a, u, U, z, ln):
    ax = 0 if abs(u[0]) > .99 else 1 if abs(u[1]) > .99 else None
    if ax is None:
        return
    G = P.gx() if ax == 0 else P.gy()
    r = 3.6 / dr.S
    L = []
    for n, v in G:
        p = (v, a[1]) if ax == 0 else (a[0], v)
        if ln.distance(Point(p)) > .05 or not P.st[0].outline.buffer(.2).intersects(Point(p)):
            continue
        x = U(*p)
        L.append(x)
        dr.line("AXIS", [(x, z), (x, z - 12 / dr.S)])
        dr.circle("AXIS_BUBBLE", x, z - 12 / dr.S - r, r, "#fff")
        dr.text("TEXT", x, z - 12 / dr.S - r, n, 2.7, bold=True)
    L.sort()
    for p, q in zip(L, L[1:]):
        dr.dim((p, z - 3 / dr.S), (q, z - 3 / dr.S), -4 / dr.S)


def elevation(P, side, scale):
    """side: south, east, north, west in PLAN axes (south looks along +y)."""
    dr = Drawing(scale, P.fa)
    d = {"south": (0, 1), "north": (0, -1), "east": (-1, 0), "west": (1, 0)}[side]
    r = (d[1], -d[0])  # viewer's right
    U = lambda p: p[0] * r[0] + p[1] * r[1]
    V = lambda p: p[0] * d[0] + p[1] * d[1]
    F = []
    _, pr = _tops(P)
    roofs = {i: g for i, g, _ in P.roofs()}
    R = lambda a, b, z0, z1: box(min(a, b), z0, max(a, b), z1)
    for s in P.st:
        for g in parts(s.outline):
            for ring in [g.exterior, *g.interiors]:
                c = list(ring.coords)
                ccw = ring.is_ccw
                for p, q in zip(c, c[1:]):
                    ex, ey = q[0] - p[0], q[1] - p[1]
                    n = (ey, -ex) if ccw else (-ey, ex)
                    if n[0] * d[0] + n[1] * d[1] >= -1e-6 or abs(U(p) - U(q)) < 1e-3:
                        continue
                    top = s.level + s.height
                    F.append(((V(p) + V(q)) / 2, R(U(p), U(q), s.level if s.i else P.ground, top), "FACADE", "#fbf8f2"))
                    if roofs[s.i].area > .5:
                        par = LineString([p, q]).intersection(roofs[s.i].buffer(.12, join_style=2))
                        for k in (par.geoms if hasattr(par, "geoms") else [par]):
                            if k.length > .3:
                                F.append(((V(p) + V(q)) / 2, R(U(k.coords[0]), U(k.coords[-1]), top, top + pr), "FACADE", "#fbf8f2"))
        for o in s.openings:
            c = o["c"]
            out = Point(c[0] - d[0] * (o["t"] / 2 + .1), c[1] - d[1] * (o["t"] / 2 + .1))
            if s.outline.buffer(.02).contains(out) or abs(o["u"][0] * r[0] + o["u"][1] * r[1]) < .2:
                continue
            a, b = U(o["q"](-o["w"] / 2, 0)), U(o["q"](o["w"] / 2, 0))
            z0, z1 = s.level + o["sill"], s.level + o["sill"] + o["h"]
            v = V(c) - .2
            gl = o["type"] in ("window", "curtain") or o.get("glass")
            F.append((v, R(a, b, z0, z1), "WINDOW" if gl else "DOOR", "#dbe9f1" if gl else "#c9ab84"))
            m = (a + b) / 2
            n = max(1, round(abs(b - a) / 1.2)) if gl else 2 if o["w"] > 1.35 else 1
            for i in range(1, n):
                x = min(a, b) + abs(b - a) * i / n
                F.append((v - .01, R(x - .025, x + .025, z0, z1), "FACADE", "#444"))
    for q in P.steps:
        for g, z in q["steps"] + q["landings"]:
            c = [U(k) for k in g.exterior.coords]
            F.append((V(g.centroid.coords[0]), R(min(c), max(c), P.ground, z), "FACADE", "#efe9df"))
    for g, z in P.platforms:
        c = [U(k) for k in g.exterior.coords]
        F.append((min(V(k) for k in g.exterior.coords), R(min(c), max(c), P.ground, z), "FACADE", "#efe9df"))
    for q in P.ramps:
        for u in q["runs"]:
            c = sorted([(U(u["a"]), u["z0"]), (U(u["b"]), u["z1"])])
            v = V(((u["a"][0] + u["b"][0]) / 2, (u["a"][1] + u["b"][1]) / 2))
            if abs(c[1][0] - c[0][0]) < .1:
                c = [(c[0][0] - q["w"] / 2, max(u["z0"], u["z1"])), (c[0][0] + q["w"] / 2, max(u["z0"], u["z1"]))]
            F.append((v - q["w"] / 2, Polygon([(c[0][0], P.ground), (c[1][0], P.ground), (c[1][0], c[1][1] + .001), (c[0][0], c[0][1] + .001)]), "RAMP", "#efe9df"))
            k = max(1, round((c[1][0] - c[0][0]) / 1.2))
            for i in range(k + 1):
                x, z = c[0][0] + (c[1][0] - c[0][0]) * i / k, c[0][1] + (c[1][1] - c[0][1]) * i / k
                F.append((v - q["w"] / 2 - .01, R(x - .02, x + .02, z, z + .84), "FACADE", "#444"))
            F.append((v - q["w"] / 2 - .01, Polygon([(c[0][0], c[0][1] + .84), (c[1][0], c[1][1] + .84), (c[1][0], c[1][1] + .88), (c[0][0], c[0][1] + .88)]), "FACADE", "#444"))
    near = Polygon()
    vis = []
    for v, g, la, fi in sorted(F, key=lambda t: t[0]):
        k = g.difference(near) if not near.is_empty else g
        if k.area > 1e-4:
            vis.append((la, k, fi))
        near = near.union(g)
    for la, k, fi in reversed(vis):
        dr.area(la, k, fi)
    x0, _, x1, y1 = near.bounds
    dr.line("GROUND", [(x0 - 3, P.ground), (x1 + 3, P.ground)])
    zs = [P.ground] + [s.level for s in P.st] + [p for p in _tops(P)[0].values()]
    _levels(dr, zs, x1 + 3.2 + 2 / dr.S, x1 + 3)
    return dr


# ------------------------------------------------------------------ sheets
def fit(make, W, H, fixed=None):
    """The largest standard scale whose drawing fits W x H mm."""
    for sc in ([fixed] if fixed else SCALES):
        dr = make(sc)
        svg, w, h = dr.svg()
        if fixed or (w <= W and h <= H):
            return dr, svg, w, h, sc
    raise SystemExit("the drawing does not fit the paper at 1:2000; use a larger 'paper'")


def _b64(p):
    with open(p, "rb") as f:
        return base64.b64encode(f.read()).decode()


def fonts():
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts")
    o = ""
    for w, n in ((400, "Regular"), (500, "Medium"), (700, "Bold")):
        p = os.path.join(here, f"Vazirmatn-{n}.ttf")
        if os.path.exists(p):
            o += f"@font-face{{font-family:ArchFa;font-weight:{w};src:url(data:font/ttf;base64,{_b64(p)})}}"
    return o


def css(P, W, H):
    c = P.d.get("theme", {}).get("primary", "#5b391d")
    s = W / 594
    return fonts() + f"""@page{{size:{W}mm {H}mm;margin:0}}*{{box-sizing:border-box}}body{{margin:0;font-family:ArchFa,Vazirmatn,Tahoma,sans-serif;color:#1a1a1a}}
.sh{{width:{W}mm;height:{H - .5}mm;position:relative;page-break-after:always;overflow:hidden;background:#fff}}.fr{{position:absolute;inset:{8 * s:.1f}mm;border:.6mm solid #222}}
.dw{{position:absolute;left:{8 * s:.1f}mm;top:{8 * s:.1f}mm;bottom:{8 * s:.1f}mm;right:{72 * s:.1f}mm;display:flex;align-items:center;justify-content:center;direction:ltr}}
.st{{position:absolute;right:{8 * s:.1f}mm;top:{8 * s:.1f}mm;bottom:{8 * s:.1f}mm;width:{64 * s:.1f}mm;border-left:.6mm solid #222;padding:{5 * s:.1f}mm {4 * s:.1f}mm;display:flex;flex-direction:column;gap:{3 * s:.1f}mm;font-size:{max(2.4, 3.1 * s):.2f}mm;line-height:1.6}}
.org{{text-align:center;font-weight:700;font-size:1.3em}}.pj{{background:{c};color:#fff;text-align:center;padding:.8em;font-size:1.1em}}.pj b{{display:block;font-size:1.9em;line-height:1.35}}
h4{{margin:.3em 0 0;font-size:1.15em;border-bottom:.3mm solid {c};color:{c}}}table{{width:100%;border-collapse:collapse}}td,th{{border:.2mm solid #999;padding:.3em .45em;text-align:center;font-weight:500}}th{{background:#f4eee5}}ul{{margin:0;padding-inline-start:1.3em}}
.tt{{margin-top:auto;border:.4mm solid {c};text-align:center;padding:.8em}}.tt small{{display:block;font-size:1.25em}}.tt b{{font-size:1.8em;color:{c};line-height:1.4}}.no{{text-align:center;font-size:3.4em;font-weight:700;direction:ltr;line-height:1.2}}.in td{{color:#666;width:38%}}.in th{{background:none;font-weight:700}}.north{{width:5.5em;margin:0 auto;display:block}}"""


def strip(P, no, kind, title, scale, extra=""):
    t = tr(P)
    n = lambda v: str(v).translate(FA) if P.fa else str(v)
    e = html.escape
    rows = list(map(tuple, P.d.get("credits", []))) + ([(t["scale"], f"{n(1)}:{n(scale)} ({P.d.get('paper', 'A2')})")] if scale else []) + [(t["unit"], t["metre"])]
    if P.d.get("date"):
        rows.append(("تاریخ" if P.fa else "Date", P.d["date"]))
    return f"""<div class="st" dir="{'rtl' if P.fa else 'ltr'}">{f'<div class="org">{e(P.d["organisation"])}</div>' if P.d.get("organisation") else ''}<div class="pj">{e(P.d.get('subtitle', ''))}<b>{e(P.d.get('title', 'Project'))}</b></div>{extra}
<div class="tt"><small>{e(kind)}</small><b>{e(title)}</b></div><table class="in">{''.join(f'<tr><td>{e(str(a))}</td><th>{e(str(b))}</th></tr>' for a, b in rows)}</table><div class="no">{no}</div></div>"""


def col_table(P, s):
    t = tr(P)
    n = lambda v: str(v).translate(FA) if P.fa else str(v)
    cnt = {}
    for c in s.columns:
        cnt[c.get("type", "C1")] = cnt.get(c.get("type", "C1"), 0) + 1
    rows = ""
    for k, v in sorted(cnt.items()):
        q = P.d.get("columnTypes", {}).get(k, {})
        sz = q.get("label") or f"{q.get('w', .4) * 1000:.0f}×{q.get('d', q.get('w', .4)) * 1000:.0f}"
        rows += f'<tr><td><b>{k}</b></td><td dir="auto">{html.escape(sz)}</td><td>{n(v)}</td></tr>'
    return f"<h4>{t['types']}</h4><table><tr><th>{t['ty']}</th><th>{t['size']}</th><th>{t['n']}</th></tr>{rows}<tr><td colspan=2>{t['total']}</td><td><b>{n(len(s.columns))}</b></td></tr></table><h4>{t['notes']}</h4><ul>{''.join(f'<li>{x}</li>' for x in t['note'])}</ul>"


def room_table(P, s, dr):
    t = tr(P)
    rows = "".join(f"<tr><td style='text-align:start'>{html.escape(r['name'])}</td><td>{dr.num(r['area'], 1)}</td></tr>" for r in s.rooms if r["area"])
    return f"{north_mark(P.d['north']) if P.d.get('north') is not None else ''}<table><tr><td>{t['lvl']}</td><th dir=ltr>{lvl(dr, s.level)}</th></tr><tr><td>{t['area']}</td><th>{dr.num(s.outline.difference(s.voids).area, 0)} {t['m2']}</th></tr></table>" + (f"<h4>{t['rooms']} ({t['m2']})</h4><table>{rows}</table>" if rows else "")


def build(P, out):
    """-> (html, list of sheet records). Writes one DXF per sheet."""
    os.makedirs(os.path.join(out, "dxf"), exist_ok=True)
    t = tr(P)
    pw, ph = PAPER[P.d.get("paper", "A2")]
    k = pw / 594
    W, H = pw - 84 * k, ph - 22 * k
    pages, rec = [], []

    def add(no, slug, kind, title, make, extra=None):
        dr, svg, w, h, sc = fit(make, W, H, P.d.get("scale") if "plan_" in slug else None)
        ex = extra(dr) if extra else ""
        pages.append(f'<div class="sh"><div class="fr"></div><div class="dw">{svg}</div>{strip(P, no, kind, title, sc, ex)}</div>')
        dr.dxf(os.path.join(out, "dxf", f"{no}_{slug}.dxf"))
        rec.append(dict(no=no, slug=slug, title=f"{kind} {title}", scale=sc, mm=[round(w), round(h)], fits=w <= W + 6 and h <= H + 6))
    i = 0
    if any(P.site.get(k) for k in ("objects", "paving", "roads", "lawn", "boundary")):
        i = 1
        add("A-01", "site", t["site"], P.d.get("title", ""), lambda sc: siteplan(P, sc), lambda dr: north_mark(P.d["north"]) if P.d.get("north") is not None else "")
    for s in P.st:
        i += 1
        add(f"A-{i:02d}", f"plan_{s.i}", t["plan"], s.name, lambda sc, s=s: plan(P, s, sc), lambda dr, s=s: room_table(P, s, dr))
    for q in P.d.get("sections", []):
        i += 1
        add(f"A-{i:02d}", "section_" + "".join(c for c in q["name"] if c.isalnum()), t["sec"], q["name"], lambda sc, q=q: section(P, q, sc))
    for sd in P.d.get("elevations", ["south", "east", "north", "west"]):
        i += 1
        nm = P.d.get("elevationNames", {}).get(sd) or t[sd]
        add(f"A-{i:02d}", f"elevation_{sd}", t["el"], nm, lambda sc, sd=sd: elevation(P, sd, sc))
    j = 0
    if P.gx():
        for s in P.st:
            for kd in ("axis", "cols"):
                if kd == "cols" and not s.columns:
                    continue
                j += 1
                add(f"S-{j:02d}", f"{'axis' if kd == 'axis' else 'columns'}_{s.i}", t[kd], s.name, lambda sc, s=s, kd=kd: plan(P, s, sc, kd), (lambda dr, s=s: col_table(P, s)) if s.columns else None)
    doc = f'<!doctype html><html lang="{P.d.get("lang", "en")}"><meta charset="utf-8"><title>{html.escape(P.d.get("title", "Project"))}</title><style>{css(P, pw, ph)}</style>{"".join(pages)}</html>'
    return doc, rec, (pw, ph)
