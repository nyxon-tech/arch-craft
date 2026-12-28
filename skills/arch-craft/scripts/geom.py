"""Geometry of a building described by project.json. Metres, x right, y up, z height.

Everything downstream (sheets, DXF, checks, 3D scene) is derived from the values computed
here, so a wall that moves in project.json moves in every output.
"""
import json, math
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
from furniture import prims

OPEN_DEFAULTS = {"door": (1.0, 2.2, 0.0), "window": (1.5, 1.5, 0.9), "opening": (1.2, 2.4, 0.0), "curtain": (3.0, 2.8, 0.1)}


def parts(g):
    if g is None or g.is_empty:
        return []
    return [p for p in (g.geoms if hasattr(g, "geoms") else [g]) if p.geom_type == "Polygon" and p.area > 1e-6]


def rings(g):
    return [[[(round(x, 4), round(y, 4)) for x, y in r.coords][:-1] for r in [p.exterior, *p.interiors]] for p in parts(g)]


def rot(x, y, deg):
    a = math.radians(deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def place(poly, at, deg):
    return affinity.translate(affinity.rotate(poly, deg, origin=(0, 0)), at[0], at[1])


class ProjectError(Exception):
    pass


class Storey:
    def __init__(s, d, i, prj):
        s.d, s.i, s.prj = d, i, prj
        s.name = d.get("name", f"Level {i}")
        s.level, s.height = float(d["level"]), float(d["height"])
        s.slab = float(d.get("slab", 0.3))
        s.ceil = s.level + s.height - s.slab
        s.segs, polys = [], []
        for w in d.get("walls", []):
            p = [tuple(q) for q in w["path"]]
            if w.get("closed"):
                p.append(p[0])
            t = float(w.get("t", 0.2))
            if len(p) < 2:
                raise ProjectError(f"{s.name}: a wall needs at least two points")
            polys.append(LineString(p).buffer(t / 2, cap_style=3, join_style=2))
            for a, b in zip(p, p[1:]):
                if math.dist(a, b) > 1e-6:
                    s.segs.append(dict(a=a, b=b, t=t, h=w.get("h")))
        s.solid = unary_union(polys) if polys else Polygon()
        if d.get("outline"):
            s.outline = Polygon(d["outline"]).buffer(0)
        elif polys:
            s.outline = unary_union([Polygon(p.exterior) for p in parts(s.solid)])
        else:
            raise ProjectError(f"{s.name}: give walls or an outline")
        s.voids = unary_union([Polygon(v) for v in d.get("voids", [])]) if d.get("voids") else Polygon()
        s.openings = [s._opening(o) for o in d.get("openings", [])]
        cut = unary_union([o["cut"] for o in s.openings]) if s.openings else Polygon()
        s.walls = s.solid.difference(cut)
        s.stairs = [stair(q, s.level, s.level + s.height) for q in d.get("stairs", [])]
        s.lifts = [dict(q, poly=place(box(0, 0, q.get("w", 1.8), q.get("d", 1.8)), q["at"], q.get("rot", 0))) for q in d.get("lifts", [])]
        s.furniture = []
        for f in d.get("furniture", []):
            items = prims(f)
            s.furniture.append(dict(f, prims=items))
        s.columns = []
        types = prj.get("columnTypes", {})
        for c in d.get("columns", []):
            ty = types.get(c.get("type", ""), {})
            w, dd = ty.get("w", 0.4), ty.get("d", ty.get("w", 0.4))
            shp = Point(0, 0).buffer(w / 2, 24) if ty.get("round") else box(-w / 2, -dd / 2, w / 2, dd / 2)
            s.columns.append(dict(c, poly=place(shp, c["at"], c.get("rot", 0))))
        free = s.outline.difference(s.solid)
        s.cells = parts(free)
        s.rooms = []
        for r in d.get("rooms", []):
            p = Polygon(r["poly"]) if r.get("poly") else next((q for q in s.cells if q.contains(Point(r["at"]))), None)
            s.rooms.append(dict(r, geom=p, area=p.area if p is not None else None))

    def _opening(s, o):
        k = o.get("type", "door")
        if k not in OPEN_DEFAULTS:
            raise ProjectError(f"{s.name}: unknown opening type '{k}' (use {', '.join(OPEN_DEFAULTS)})")
        w, h, sill = OPEN_DEFAULTS[k]
        w, h, sill = float(o.get("w", w)), float(o.get("h", h)), float(o.get("sill", sill))
        P = Point(o["at"])
        if not s.segs:
            raise ProjectError(f"{s.name}: an opening needs a wall")
        g = min(s.segs, key=lambda q: LineString([q["a"], q["b"]]).distance(P))
        line = LineString([g["a"], g["b"]])
        c = line.interpolate(line.project(P))
        L = line.length
        ux, uy = (g["b"][0] - g["a"][0]) / L, (g["b"][1] - g["a"][1]) / L
        q = lambda u, v: (c.x + ux * u - uy * v, c.y + uy * u + ux * v)
        e = g["t"] / 2 + 0.01
        return dict(o, type=k, w=w, h=h, sill=sill, c=(c.x, c.y), u=(ux, uy), t=g["t"], seg=g, off=line.distance(P),
                    pos=line.project(P), len=L, q=q, cut=Polygon([q(-w / 2, -e), q(w / 2, -e), q(w / 2, e), q(-w / 2, e)]))


def swing(o):
    """Quarter circles swept by a door: list of (hinge, end of leaf, closed end, polygon)."""
    if o["type"] != "door" or o.get("swing") in ("none", "slide"):
        return []
    side = -1 if o.get("flip") else 1
    w, v = o["w"], side * o["t"] / 2
    leaves = [(-w / 2, 1, w / 2), (w / 2, -1, w / 2)] if o.get("double") or w > 1.35 else \
             [(w / 2, -1, w)] if o.get("swing") == "R" else [(-w / 2, 1, w)]
    out = []
    for hinge, dr, r in leaves:
        pts = [o["q"](hinge + dr * r * math.cos(a), v + side * r * math.sin(a)) for a in [i * math.pi / 24 for i in range(13)]]
        out.append((o["q"](hinge, v), pts[-1], pts[0], Polygon([o["q"](hinge, v)] + pts)))
    return out


def stair(q, z0, z1):
    """Steps as (polygon, z of the tread). kinds: straight, dogleg."""
    z0, z1 = float(q.get("z0", z0)), float(q.get("z1", z1))
    n, tr, w = int(q["n"]), float(q.get("tread", 0.3)), float(q.get("w", 1.5))
    r = (z1 - z0) / n
    st, land, runs = [], [], []
    if q.get("kind", "straight") == "dogleg":
        gap = float(q.get("gap", 0.2))
        a = n // 2
        b = n - a
        for i in range(a - 1):
            st.append((box(0, i * tr, w, (i + 1) * tr), z0 + (i + 1) * r))
        y = (a - 1) * tr
        land.append((box(0, y, 2 * w + gap, y + w), z0 + a * r))
        for i in range(b - 1):
            st.append((box(w + gap, y - (i + 1) * tr, 2 * w + gap, y - i * tr), z0 + (a + i + 1) * r))
        runs = [a, b]
        arrow = [(w / 2, 0), (w / 2, y + w / 2), (1.5 * w + gap, y + w / 2), (1.5 * w + gap, y - (b - 1) * tr)]
        size = (2 * w + gap, y + w)
    else:
        lim = int(q.get("maxrun", 12))
        y = left = 0
        for i in range(n - 1):
            left += 1
            if left == lim and n - 1 - i > 1:
                land.append((box(0, y, w, y + max(1.2, tr)), z0 + (i + 1) * r))
                y += max(1.2, tr)
                runs.append(left)
                left = 0
            else:
                st.append((box(0, y, w, y + tr), z0 + (i + 1) * r))
                y += tr
        runs.append(left + 1)
        arrow = [(w / 2, 0), (w / 2, y)]
        size = (w, y)
    at, dg = q["at"], q.get("rot", 0)
    mv = lambda L: [(place(p, at, dg), z) for p, z in L]
    P = lambda p: (lambda a: (a[0] + at[0], a[1] + at[1]))(rot(*p, dg))
    return dict(q, steps=mv(st), landings=mv(land), r=r, tr=tr, w=w, n=n, z0=z0, z1=z1, runs=runs,
                arrow=[P(p) for p in arrow], poly=place(box(0, 0, *size), at, dg))


def ramp(q):
    w = float(q.get("w", 1.5))
    runs = []
    for u in q["runs"]:
        a, b = u["a"], u["b"]
        L = math.dist(a, b)
        runs.append(dict(u, L=L, slope=abs(u["z1"] - u["z0"]) / L if L else 9,
                         poly=LineString([a, b]).buffer(w / 2, cap_style=2)))
    return dict(q, w=w, runs=runs, landings=[(Polygon(l["poly"]), float(l["z"])) for l in q.get("landings", [])])


def aslist(v):
    return [v] if isinstance(v, dict) else v or []


class Project:
    def __init__(s, path_or_dict):
        d = path_or_dict if isinstance(path_or_dict, dict) else json.load(open(path_or_dict, encoding="utf-8"))
        s.d = d
        if not d.get("storeys"):
            raise ProjectError("project.json needs a non-empty 'storeys' list")
        s.st = [Storey(q, i, d) for i, q in enumerate(d["storeys"])]
        site = d.get("site", {})
        s.ground = float(site.get("level", s.st[0].level))
        s.ramps = [ramp(q) for q in aslist(site.get("ramps"))]
        s.steps = [stair(q, s.ground, s.st[0].level) for q in aslist(site.get("steps"))]
        s.platforms = [(Polygon(q["poly"]), float(q["z"])) for q in site.get("platforms", [])]
        s.site = site
        s.fa = d.get("lang", "en") == "fa"

    def gx(s):
        return sorted(s.d.get("grid", {}).get("x", {}).items(), key=lambda t: t[1])

    def gy(s):
        return sorted(s.d.get("grid", {}).get("y", {}).items(), key=lambda t: t[1])

    def roofs(s):
        """(storey index, roof polygon not covered by the storey above, z of its top)."""
        out = []
        for i, q in enumerate(s.st):
            up = s.st[i + 1].outline if i + 1 < len(s.st) else Polygon()
            g = q.outline.difference(up.buffer(0.001)).difference(q.voids)
            g = unary_union([p for p in parts(g.buffer(-0.05).buffer(0.05, join_style=2))]) if not g.is_empty else g
            out.append((i, g, q.level + q.height))
        return out
