"""Turns a Project into scene.json: ready-to-extrude solids for studio/studio.js."""
import math
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from geom import parts, rings, place
from furniture import prims


def build(P):
    pr = float(P.d.get("parapet", .9))
    roofs = {i: g for i, g, _ in P.roofs()}
    out = dict(title=P.d.get("title", ""), subtitle=P.d.get("subtitle", ""), credits=P.d.get("credits", []), organisation=P.d.get("organisation", ""),
               lang=P.d.get("lang", "en"), theme=P.d.get("theme", {}), ground=P.ground, storeys=[], film=P.d.get("film", {}), views=P.d.get("views", []))
    ex = lambda g, z, h, m: [dict(r=r, z=round(z, 4), h=round(h, 4), m=m) for r in rings(g)]
    for s in P.st:
        S = dict(name=s.name, level=s.level, height=s.height, ceil=s.ceil, solids=[], glass=[], prims=[], rooms=[], rails=[])
        A = S["solids"]
        up = P.st[s.i + 1] if s.i + 1 < len(P.st) else None
        ext = s.outline.exterior if s.outline.geom_type == "Polygon" else unary_union([g.exterior for g in s.outline.geoms])
        shell = ext.buffer(.14, join_style=2)
        # walls: outer skin and inner leaf get different materials
        A += [dict(q, part="wall") for q in ex(s.walls.difference(shell), s.level, s.ceil - s.level, "plaster")]
        A += [dict(q, part="wall") for q in ex(s.walls.intersection(shell), s.level, s.ceil + .02 - s.level, "facade")]

        def infill(g, z, h, m):
            """Wall below and above an opening: stone outside, plaster inside."""
            if m != "facade":
                return [dict(q, part="wall") for q in ex(g, z, h, m)]
            return [dict(q, part="wall") for a, k in ((g.intersection(shell), "facade"), (g.difference(shell), "plaster")) for q in ex(a, z, h, k)]

        for o in s.openings:
            w, t = o["w"] / 2, o["t"] / 2
            R = lambda a, b, c, d: Polygon([o["q"](a, c), o["q"](b, c), o["q"](b, d), o["q"](a, d)])
            m = "facade" if shell.buffer(.05).contains(LineString([o["q"](0, 0), o["q"](.01, 0)])) or ext.distance(LineString([o["q"](0, 0), o["q"](.01, 0)])) < o["t"] else "plaster"
            z0, z1 = s.level + o["sill"], s.level + o["sill"] + o["h"]
            full = R(-w, w, -t, t)
            if o["sill"] > .02:
                A += infill(full, s.level, o["sill"], m)
            top = s.ceil + (.02 if m == "facade" else 0)  # the slab edge starts 2 cm higher, above the ceiling finish
            if z1 < top - .01:
                A += infill(full, z1, top - z1, m)
            if o["type"] == "opening":
                continue
            f = .06
            gl = o["type"] in ("window", "curtain") or o.get("glass")
            fr = "frame" if gl or m == "facade" else "wood"
            for a, b in ((-w, -w + f), (w - f, w)):
                A += [dict(q, part="frame") for q in ex(R(a, b, -.05, .05), z0, z1 - z0, fr)]
            A += [dict(q, part="frame") for q in ex(R(-w, w, -.05, .05), z1 - f, f, fr)]
            if gl:
                if o["sill"] > .02 or o["type"] == "curtain":
                    A += [dict(q, part="frame") for q in ex(R(-w, w, -.05, .05), z0, f, fr)]
                n = max(1, round(o["w"] / 1.2))
                for i in range(1, n):
                    x = -w + o["w"] * i / n
                    A += [dict(q, part="frame") for q in ex(R(x - f / 2, x + f / 2, -.05, .05), z0, z1 - z0, fr)]
                if o["h"] > 2.8:
                    A += [dict(q, part="frame") for q in ex(R(-w, w, -.05, .05), z0 + 2.3, f, fr)]
                S["glass"] += ex(R(-w, w, -.01, .01), z0, z1 - z0, "glass")
                if o.get("screen"):
                    S["glass"] += ex(R(-w, w, t + .06, t + .08), z0 - .1, z1 - z0 + .2, "lattice")
            else:
                # the leaf stands open so that a camera can pass
                n = 2 if o.get("double") or o["w"] > 1.35 else 1
                side = -1 if o.get("flip") else 1
                L = (o["w"] - 2 * f) / n
                hinge = [(-w + f, 1), (w - f, -1)] if n == 2 else [(w - f, -1)] if o.get("swing") == "R" else [(-w + f, 1)]
                for h, d in hinge:
                    a = math.radians(82)
                    p, q = o["q"](h, side * t), o["q"](h + d * L * math.cos(a), side * (t + L * math.sin(a)))
                    A += [dict(k, part="door") for k in ex(LineString([p, q]).buffer(.022, cap_style=2), z0 + .01, o["h"] - f, "wood")]
        core = unary_union([q["poly"] for q in s.stairs]) if s.stairs and up else Polygon()
        holes = unary_union([s.voids, core] + ([up.voids] if up else []))
        top = s.outline.difference(holes)
        A += [dict(q, part="ceiling") for q in ex(top.difference(shell), s.ceil, .02, "ceiling")]
        A += [dict(q, part="slab") for q in ex(top, s.ceil + .02, s.slab - .04, "facade")]
        floor = s.outline.difference(s.voids if not s.i else unary_union([s.voids] + [q["poly"] for q in P.st[s.i - 1].stairs]))
        if not s.i:
            A += [dict(q, part="floor") for q in ex(s.outline, P.ground - .3, s.level - P.ground + .28, "plinth")]
        named = [r for r in s.rooms if r["geom"] is not None and r.get("floor", "stone") != "stone"]
        rest = floor.difference(unary_union([r["geom"].buffer(.02) for r in named])) if named else floor
        A += [dict(q, part="floor") for q in ex(rest, s.level - .02, .02, "stone")]
        for r in named:
            A += [dict(q, part="floor") for q in ex(r["geom"].buffer(.02).intersection(floor), s.level - .02, .021, r["floor"])]
        if roofs[s.i].area > .5:
            A += [dict(q, part="roof") for q in ex(roofs[s.i], s.level + s.height - .02, .04, "roof")]
            par = roofs[s.i].boundary.buffer(.12, join_style=2).intersection(s.outline)
            if up:
                par = par.difference(up.outline.buffer(.13, join_style=2))
            A += [dict(q, part="roof") for q in ex(par, s.level + s.height, pr, "facade")]
            A += [dict(q, part="roof") for q in ex(par.buffer(.03, join_style=2), s.level + s.height + pr, .06, "frame")]
        for c in s.columns:
            A += [dict(q, part="column") for q in ex(c["poly"].intersection(s.outline.buffer(-.02, join_style=2)), s.level, s.ceil - s.level, "column")]
        for q in s.stairs:
            _flight(S, q, solid=False)
        # guard rails around floor openings
        guard = ([q["poly"] for q in P.st[s.i - 1].stairs] if s.i else []) + parts(s.voids)
        for k, g in enumerate(guard):
            c = list(g.exterior.coords)
            for a, b in zip(c, c[1:]):
                m = LineString([a, b])
                if math.dist(a, b) < .3 or s.solid.buffer(.2).contains(m) or s.outline.boundary.distance(m.centroid) < .3:
                    continue
                if s.i and k < len(P.st[s.i - 1].stairs):
                    st = P.st[s.i - 1].stairs[k]
                    if m.distance(LineString([st["arrow"][-1], st["arrow"][-1]]).centroid) < .4 or (s.stairs and m.distance(LineString([st["arrow"][0], st["arrow"][0]]).centroid) < .3):
                        continue
                S["rails"].append(dict(a=[*a, s.level], b=[*b, s.level], h=1.1))
        for f in s.furniture:
            S["prims"] += [dict(p, z=p["z"] + s.level + f.get("lift", 0)) for p in f["prims"]]
        leaves = [Polygon(q["r"][0]) for q in A if q["part"] == "door"]
        for r in s.rooms:
            if r["geom"] is not None:
                S["rooms"].append(dict(name=r["name"], c=list(r.get("label") or r["at"]), box=[round(v, 2) for v in r["geom"].bounds], area=round(r["area"], 1), cam=_corner(r["geom"], leaves, s),
                                       core=any(q["poly"].intersection(r["geom"]).area > .5 for q in s.stairs + s.lifts + (P.st[s.i - 1].stairs if s.i else []))))
        S["bounds"] = [round(v, 3) for v in s.outline.bounds]
        S["area"] = round(s.outline.difference(s.voids).area, 1)
        out["storeys"].append(S)
    site = dict(solids=[], prims=[], rails=[])
    for g, z in P.platforms:
        site["solids"] += ex(g, P.ground - .2, z - P.ground + .2, "paving")
    for q in P.steps:
        _flight(site, q, solid=True, base=P.ground, mat="paving")
    for r in P.ramps:
        for g, z in r["landings"]:
            site["solids"] += ex(g, P.ground - .2, z - P.ground + .2, "paving")
        for u in r["runs"]:
            site.setdefault("ramps", []).append(dict(a=[*u["a"], u["z0"]], b=[*u["b"], u["z1"]], w=r["w"], base=P.ground - .2))
            (ax, ay), (bx, by) = u["a"], u["b"]
            L = u["L"]
            nx, ny = -(by - ay) / L, (bx - ax) / L
            for sd in (-1, 1):
                k = sd * (r["w"] / 2 - .04)
                site["rails"].append(dict(a=[ax + nx * k, ay + ny * k, u["z0"]], b=[bx + nx * k, by + ny * k, u["z1"]], h=.85, mid=.6))
    for f in P.site.get("objects", []):
        site["prims"] += [dict(p, z=p["z"] + P.ground + f.get("lift", 0)) for p in prims(f)]
    for k, m in (("paving", "paving"), ("roads", "asphalt"), ("lawn", "grass")):
        for g in P.site.get(k, []):
            site["solids"] += ex(Polygon(g).difference(P.st[0].outline), P.ground - .3, {"paving": .3, "asphalt": .27, "grass": .29}[m], m)
    out["site"] = site
    b = unary_union([s.outline for s in P.st]).bounds
    out["bounds"] = [round(v, 3) for v in b]
    out["top"] = P.st[-1].level + P.st[-1].height + pr
    return out


def _corner(g, leaves, s, inset=.7):
    """Camera corner of a room: [[x, y] eye, [x, y] end of the move, [x, y] look from, [x, y] look to] with the widest open view."""
    x0, y0, x1, y1 = g.bounds
    tall = unary_union(leaves + [Point(c["at"]).buffer(.25) for c in s.columns] + [_foot(p) for f in s.furniture for p in f["prims"] if p["z"] < 1.6 < p["z"] + p.get("h", 0)])
    free, best = g.difference(tall.buffer(.35)), None
    mix = lambda a, b, k: a + (b - a) * k
    for sx in (0, 1):
        for sy in (0, 1):
            ax, bx = (x0 + inset, x1 - inset) if sx == 0 else (x1 - inset, x0 + inset)
            ay, by = (y0 + inset, y1 - inset) if sy == 0 else (y1 - inset, y0 + inset)
            eye, end = (ax, ay), (mix(ax, bx, .25), ay)
            if not free.contains(LineString([eye, end])):
                continue
            t0, see = math.atan2(by - ay, bx - ax), 0
            for k in range(-6, 7):
                t = t0 + math.radians(k * 5)
                ray = LineString([eye, (ax + 40 * math.cos(t), ay + 40 * math.sin(t))])
                hit = ray.intersection(unary_union([g.boundary, tall]))
                see += min(Point(eye).distance(hit), 12)
            if best is None or see > best[0] + .5:
                best = see, [eye, end, (bx, by), (mix(ax, bx, .8), by)]
    return [[round(v, 3) for v in p] for p in best[1]] if best else None


def _foot(p):
    w, d = p.get("w", .4), p.get("d", p.get("w", .4))
    return Point(p["x"], p["y"]).buffer(max(w, d) / 2)


def _flight(S, q, solid, base=0, mat="step"):
    for g, z in q["steps"] + q["landings"]:
        h = z - base + .1 if solid else q["r"] + .16
        for r in rings(g):
            S["solids"].append(dict(r=r, z=round(z - h, 4), h=round(h, 4), m=mat, part="stair"))
    if q.get("kind", "straight") == "straight":
        a = math.radians(q.get("rot", 0))
        X = lambda u, v: [q["at"][0] + u * math.cos(a) - v * math.sin(a), q["at"][1] + u * math.sin(a) + v * math.cos(a)]
        D = math.dist(q["arrow"][0], q["arrow"][-1])
        for u in (.05, q["w"] - .05):
            S["rails"].append(dict(a=[*X(u, 0), q["z0"] + q["r"]], b=[*X(u, D), q["z1"]], h=.9))
    else:
        a = math.radians(q.get("rot", 0))
        X = lambda u, v: [q["at"][0] + u * math.cos(a) - v * math.sin(a), q["at"][1] + u * math.sin(a) + v * math.cos(a)]
        w, n1, tr = q["w"], q["runs"][0], q["tr"]
        y = (n1 - 1) * tr
        zm = q["z0"] + n1 * q["r"]
        S["rails"].append(dict(a=[*X(w - .04, 0), q["z0"] + q["r"]], b=[*X(w - .04, y), zm], h=.9))
        S["rails"].append(dict(a=[*X(w - .04, y), zm], b=[*X(w + float(q.get("gap", .2)) + .04, y), zm], h=.9))
        S["rails"].append(dict(a=[*X(w + float(q.get("gap", .2)) + .04, y), zm + q["r"]], b=[*X(w + float(q.get("gap", .2)) + .04, y - (q["runs"][1] - 1) * tr), q["z1"]], h=.9))
