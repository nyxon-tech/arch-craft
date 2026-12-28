"""Checks a project for contradictions and against design rules.

The default numbers are common Iranian design guidance collected from secondary sources
(references/rules.md). Override any of them under "rules" in project.json.
"""
import math
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from geom import swing, parts

RULES = dict(
    ramp_slopes=[[3, .08], [5, .07], [8, .06], [9, .05]], ramp_width=1.2, ramp_landing=1.5,
    riser_max=.17, tread_min=.30, two_r_t=[.60, .65], stair_run_max=12, stair_width=1.1,
    door_min=.9, entrance_min=1.0, span_max=8.0, accessible=True, lift=True)


def slope_limit(L, table):
    for m, s in table:
        if L <= m + 1e-6:
            return s
    return None


def run(P):
    """-> list of (severity, place, message). severity: error, warn, info."""
    R = {**RULES, **P.d.get("rules", {})}
    out = []
    E = lambda s, w, m: out.append((s, w, m))
    for a, b in zip(P.st, P.st[1:]):
        if abs(a.level + a.height - b.level) > .005:
            E("error", b.name, f"level is {b.level:+.2f} but {a.name} ends at {a.level + a.height:+.2f}")
        over = b.outline.difference(a.outline.buffer(.05)).area
        if over > .5:
            E("warn", b.name, f"{over:.1f} m² overhangs the storey below; it needs cantilevers or transfer beams")
    for s in P.st:
        for i, o in enumerate(s.openings):
            w = f"{s.name}, {o['type']} at ({o['at'][0]}, {o['at'][1]})"
            if o["off"] > .5:
                E("error", w, f"is {o['off']:.2f} m away from the nearest wall")
            if o["pos"] - o["w"] / 2 < -.01 or o["pos"] + o["w"] / 2 > o["len"] + .01:
                E("error", w, "runs past the end of its wall")
            if o["sill"] + o["h"] > s.height - s.slab + .01:
                E("error", w, "is taller than the storey's clear height")
            lim = R["entrance_min"] if o.get("entrance") else R["door_min"]
            if o["type"] == "door" and o["w"] < lim - 1e-6 and not o.get("minor"):
                E("warn", w, f"is {o['w']:.2f} m wide; the rule is at least {lim:.2f}")
            for q in s.openings[i + 1:]:
                if o["cut"].intersection(q["cut"]).area > .01 and o["sill"] < q["sill"] + q["h"] and q["sill"] < o["sill"] + o["h"]:
                    E("error", w, "overlaps another opening")
            for c in s.columns:
                if o["cut"].intersection(c["poly"]).area > .01:
                    E("error", w, f"is blocked by the column at ({c['at'][0]}, {c['at'][1]})")
            for *_, z in swing(o):
                for c in s.columns:
                    if z.buffer(-.03).intersection(c["poly"]).area > .004:
                        E("warn", w, f"swings into the column at ({c['at'][0]}, {c['at'][1]})")
                for f in s.furniture:
                    if f["kind"] in ("rug", "pendant"):
                        continue
                    if any(z.buffer(-.05).contains(Point(p["x"], p["y"])) for p in f["prims"] if p["plan"]):
                        E("warn", w, f"swings into a {f['kind']}")
                        break
        solid = s.walls.buffer(-.02)
        for f in s.furniture:
            if f["kind"] in ("rug", "art", "screen"):
                continue
            if any(solid.contains(Point(p["x"], p["y"])) for p in f["prims"]):
                E("warn", f"{s.name}, {f['kind']} at ({f['at'][0]}, {f['at'][1]})", "stands inside a wall")
            elif not s.outline.contains(Point(f["at"])) and not f.get("outside"):
                E("warn", f"{s.name}, {f['kind']} at ({f['at'][0]}, {f['at'][1]})", "is outside the building")
        doors = [o for o in s.openings if o["type"] in ("door", "opening")]
        seen = []
        for r in s.rooms:
            w = f"{s.name}, {r['name']}"
            if r["geom"] is None:
                E("error", w, "its point is in a wall or outside, so the room was not found")
                continue
            if any(r["geom"] is g for g, _ in seen) and not r.get("poly"):
                E("warn", w, f"shares one open space with {next(n for g, n in seen if g is r['geom'])}; give each a 'poly' for separate areas")
            seen.append((r["geom"], r["name"]))
            if not r.get("poly") and not any(o["cut"].buffer(.15).intersects(r["geom"]) for o in doors) and not r.get("closed"):
                E("error", w, "has no door")
        for c in s.cells:
            if c.area > 1.5 and not any(r["geom"] is c for r in s.rooms) and not any(r.get("poly") for r in s.rooms):
                p = c.representative_point()
                E("info", s.name, f"a {c.area:.1f} m² space near ({p.x:.1f}, {p.y:.1f}) has no name")
        _stairs(P, R, s.name, s.stairs, E)
        for q in s.stairs:
            w = f"{s.name}, stair at ({q['at'][0]}, {q['at'][1]})"
            if q["poly"].difference(s.outline.buffer(.01)).area > .05:
                E("error", w, "is partly or fully outside the building")
            else:
                for g, n in ((s, s.name), (P.st[s.i + 1] if s.i + 1 < len(P.st) else s, "the storey above")):
                    a = q["poly"].buffer(-.02).intersection(g.walls).area
                    if a > .03:
                        E("error", w, f"runs into a wall of {n}; keep it between the wall faces, not the centrelines")
                        break
        if s.i:
            below = P.st[s.i - 1]
            for c in s.columns:
                if not any(math.dist(c["at"], q["at"]) < .15 for q in below.columns) and not c.get("planted"):
                    E("error", f"{s.name}, column at ({c['at'][0]}, {c['at'][1]})", "has no column below; move it or mark it \"planted\": true and give it a transfer beam")
        if s.columns:
            for g in ([v for _, v in P.gx()], 0), ([v for _, v in P.gy()], 1):
                for v in g[0]:
                    ln = sorted(c["at"][1 - g[1]] for c in s.columns if abs(c["at"][g[1]] - v) < .06)
                    for a, b in zip(ln, ln[1:]):
                        mid = Point((v, (a + b) / 2) if g[1] == 0 else ((a + b) / 2, v))
                        if b - a > R["span_max"] + 1e-6 and s.outline.buffer(.1).contains(mid):
                            E("warn", s.name, f"a {b - a:.2f} m span on the axis at {v:.2f} is longer than {R['span_max']:.1f} m; it needs a truss, plate girder or another column")
    if len(P.st) > 1:
        for s in P.st[:-1]:
            if not s.stairs:
                E("error", s.name, "has a storey above but no stair")
            if R["accessible"] and R["lift"] and not s.lifts:
                E("warn", s.name, "has a storey above but no lift, so upper floors are not step-free")
    _stairs(P, R, "Site", P.steps, E)
    near = unary_union([P.st[0].outline] + [g for g, _ in P.platforms]).buffer(.35)
    for q in P.steps:
        if abs(q["z1"] - P.st[0].level) < .02 and not near.intersects(Point(q["arrow"][-1])):
            E("error", f"Site, stair at ({q['at'][0]}, {q['at'][1]})", "does not end at the building or a platform; the last riser is the edge of the floor, so n risers have n - 1 treads")
    if P.steps and not P.ramps and R["accessible"]:
        E("error", "Site", "has steps but no ramp")
    if P.st[0].level - P.ground > .02 and not P.steps and not P.ramps:
        E("error", "Site", f"the entrance is {P.st[0].level - P.ground:.2f} m above the ground with no steps or ramp")
    for i, q in enumerate(P.ramps):
        w = f"Site, ramp {i + 1}"
        if q["w"] < R["ramp_width"] - 1e-6:
            E("error", w, f"is {q['w']:.2f} m wide; the rule is at least {R['ramp_width']:.2f}")
        for u in q["runs"]:
            lim = slope_limit(u["L"], R["ramp_slopes"])
            if lim is None:
                E("error", w, f"one run is {u['L']:.1f} m; split it with a landing every {R['ramp_slopes'][-1][0]} m")
            elif u["slope"] > lim + 5e-4:
                E("error", w, f"slope is {u['slope'] * 100:.1f} % over {u['L']:.1f} m; the limit is {lim * 100:.0f} %")
        if len(q["runs"]) > 1 and not q["landings"]:
            E("error", w, "has several runs but no landing")
        for g, z in q["landings"]:
            x0, y0, x1, y1 = g.bounds
            if min(x1 - x0, y1 - y0) < R["ramp_landing"] - .01:
                E("warn", w, f"a landing is smaller than {R['ramp_landing']:.2f} m")
        ends = [e for u in q["runs"] for e, z in ((u["a"], u["z0"]), (u["b"], u["z1"])) if abs(z - P.st[0].level) < .02]
        if ends and not any(near.intersects(Point(e)) for e in ends) and not any(g.intersects(near) for g, _ in q["landings"]):
            E("error", w, "its top does not reach the building or a platform")
        zs = [q["runs"][0]["z0"], q["runs"][-1]["z1"]]
        if abs(min(zs) - P.ground) > .02 or abs(max(zs) - P.st[0].level) > .02:
            E("error", w, f"runs from {min(zs):+.2f} to {max(zs):+.2f}, not from the ground {P.ground:+.2f} to the floor {P.st[0].level:+.2f}")
    order = dict(error=0, warn=1, info=2)
    return sorted(out, key=lambda t: order[t[0]])


def _stairs(P, R, name, L, E):
    for q in L:
        w = f"{name}, stair at ({q['at'][0]}, {q['at'][1]})"
        r, t = abs(q["r"]), q["tr"]
        if r > R["riser_max"] + 5e-4:
            E("error", w, f"riser is {r * 100:.1f} cm; the limit is {R['riser_max'] * 100:.0f}. Use at least {math.ceil(abs(q['z1'] - q['z0']) / R['riser_max'] - 1e-6)} risers")
        if t < R["tread_min"] - 1e-6:
            E("warn", w, f"tread is {t * 100:.0f} cm; the rule is at least {R['tread_min'] * 100:.0f}")
        if not R["two_r_t"][0] - 1e-6 <= 2 * r + t <= R["two_r_t"][1] + 1e-6:
            E("warn", w, f"2R+T is {(2 * r + t) * 100:.1f} cm; comfort is {R['two_r_t'][0] * 100:.0f} to {R['two_r_t'][1] * 100:.0f}")
        if max(q["runs"]) > R["stair_run_max"]:
            E("warn", w, f"one flight has {max(q['runs'])} risers; the limit is {R['stair_run_max']}")
        if q["w"] < R["stair_width"] - 1e-6:
            E("warn", w, f"is {q['w']:.2f} m wide; the rule is at least {R['stair_width']:.2f}")


def suggest(P, min_bay=2.4, touch=.12, min_wall=.18, min_length=4.0, skipped=None):
    """Axes from the wall layout, columns where axes meet on walls. Returns (grid, columns per storey)."""
    base = {0: {}, 1: {}}
    for s in P.st:
        for g in s.segs:
            if g["t"] < min_wall:  # partitions do not carry an axis
                continue
            for ax in (0, 1):
                if abs(g["a"][ax] - g["b"][ax]) < .01:
                    v = round(g["a"][ax], 2)
                    ext = 1.6 if LineString([g["a"], g["b"]]).distance(s.outline.exterior if s.outline.geom_type == "Polygon" else s.outline.convex_hull.exterior) < g["t"] else 1
                    base[ax][v] = base[ax].get(v, 0) + math.dist(g["a"], g["b"]) * ext
    ax_v = []
    for ax in (0, 1):
        keep = []
        for v, ln in sorted(base[ax].items(), key=lambda t: -t[1]):
            if ln >= min_length and all(abs(v - k) >= min_bay for k in keep):
                keep.append(v)
        ax_v.append(sorted(keep))
    let = [c for c in "ABCDEFGHJKLMNPRSTUVWXYZ"]
    names = let + [a + b for a in "AB" for b in let]
    skip = lambda s, x, y, n, why: skipped is not None and skipped.append(f"{s.name}, {n} at ({x}, {y}): {why}")
    grid = dict(x={names[i]: v for i, v in enumerate(ax_v[0])}, y={str(i + 1): v for i, v in enumerate(ax_v[1])})
    cols, low = [], None
    for s in P.st:
        w = s.solid.buffer(touch)
        L = []
        for xn, x in grid["x"].items():
            for yn, y in grid["y"].items():
                p = Point(x, y)
                if not w.contains(p):
                    continue
                hit = next((o for o in s.openings if o["cut"].buffer(.12).contains(p)), None)
                if hit:
                    skip(s, x, y, f"{xn}-{yn}", f"{hit['type']} at ({hit['at'][0]}, {hit['at'][1]}) is in the way")
                    continue
                c = dict(at=[x, y], axis=f"{xn}-{yn}", type="C1")
                if low is not None and not any(math.dist(c["at"], q["at"]) < .15 for q in low):
                    skip(s, x, y, f"{xn}-{yn}", "no column below")
                    continue
                L.append(c)
        cols.append(L)
        low = L
    return grid, cols
