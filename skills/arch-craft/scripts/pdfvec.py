#!/usr/bin/env python3
"""Reads the vector lines of a CAD-exported PDF page in metres.

  pdfvec.py plan.pdf --scale 200 [--page 1] [--rotate 0|90|180|270] [--out lines.json]

Prints the extent, stroke widths, colours and the strongest wall coordinates, and writes
lines.json: [{"p": [[x, y], ...], "w": mm, "c": [r, g, b], "fill": bool}]. A scanned PDF has
no lines; trace it by eye from a rendered picture instead.
"""
import argparse, collections, json, math, sys


def mul(a, b):
    return [a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3],
            a[4] * b[0] + a[5] * b[2] + b[4], a[4] * b[1] + a[5] * b[3] + b[5]]


def curve(p0, p1, p2, p3, n=8):
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        yield tuple(u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3))


def walk(reader, content, res, ctm, out, depth=0):
    from pypdf.generic import ContentStream
    st = dict(c=(0, 0, 0), f=(0, 0, 0), w=1.0)
    stack, cur, pen = [], [], (0, 0)
    pt = lambda x, y: (x * ctm[0] + y * ctm[2] + ctm[4], x * ctm[1] + y * ctm[3] + ctm[5])
    grey = lambda v: (float(v),) * 3
    cmyk = lambda v: tuple((1 - float(k)) * (1 - float(v[3])) for k in v[:3])
    for a, op in ContentStream(content, reader).operations:
        op = op.decode("latin1")
        if op == "q":
            stack.append((ctm, dict(st)))
        elif op == "Q":
            if stack:
                ctm, st = stack.pop()
        elif op == "cm":
            ctm = mul([float(v) for v in a], ctm)
        elif op == "w":
            st["w"] = float(a[0])
        elif op in ("RG", "rg"):
            st["c" if op == "RG" else "f"] = tuple(map(float, a))
        elif op in ("G", "g"):
            st["c" if op == "G" else "f"] = grey(a[0])
        elif op in ("K", "k"):
            st["c" if op == "K" else "f"] = cmyk(a)
        elif op in ("SC", "SCN", "sc", "scn"):
            v = [float(k) for k in a if isinstance(k, (int, float)) or hasattr(k, "as_numeric")]
            if len(v) in (1, 3, 4):
                st["c" if op[0] == "S" else "f"] = grey(v[0]) if len(v) == 1 else tuple(v) if len(v) == 3 else cmyk(v)
        elif op == "m":
            pen = pt(*map(float, a))
            cur.append([pen])
        elif op == "l" and cur:
            pen = pt(*map(float, a))
            cur[-1].append(pen)
        elif op in ("c", "v", "y") and cur:
            v = [float(k) for k in a]
            q = [pt(*v[i:i + 2]) for i in range(0, len(v), 2)]
            q = [pen] + q if op == "v" else q + [q[-1]] if op == "y" else q
            cur[-1] += list(curve(pen, *q))
            pen = q[-1]
        elif op == "re":
            x, y, w, h = map(float, a)
            cur.append([pt(x, y), pt(x + w, y), pt(x + w, y + h), pt(x, y + h), pt(x, y)])
        elif op == "h" and cur:
            cur[-1].append(cur[-1][0])
        elif op in ("S", "s", "f", "F", "f*", "B", "B*", "b", "b*", "n"):
            if op in ("s", "b", "b*") and cur:
                cur[-1].append(cur[-1][0])
            fill = op[0] in "fFbB"
            if op != "n":
                k = math.sqrt(abs(ctm[0] * ctm[3] - ctm[1] * ctm[2]))
                out += [(p, st["w"] * k, st["f"] if fill else st["c"], fill) for p in cur if len(p) > 1]
            cur = []
        elif op == "Do" and depth < 6:
            x = (res.get("/XObject") or {}).get(a[0])
            x = x.get_object() if x is not None else None
            if x is not None and x.get("/Subtype") == "/Form":
                m = [float(v) for v in x.get("/Matrix", [1, 0, 0, 1, 0, 0])]
                r = x.get("/Resources")
                walk(reader, x, r.get_object() if r is not None else res, mul(m, ctm), out, depth + 1)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("pdf")
    a.add_argument("--scale", type=float, required=True, help="200 for a 1:200 drawing")
    a.add_argument("--page", type=int, default=1)
    a.add_argument("--rotate", type=int, default=0, choices=[0, 90, 180, 270], help="counter-clockwise")
    a.add_argument("--out", default="lines.json")
    q = a.parse_args()
    try:
        from pypdf import PdfReader
    except ImportError:
        sys.exit("Missing Python package. Install with: python -m pip install pypdf")
    r = PdfReader(q.pdf)
    if not 1 <= q.page <= len(r.pages):
        sys.exit(f"{q.pdf} has {len(r.pages)} page(s)")
    pg = r.pages[q.page - 1]
    raw = []
    if pg.get_contents() is not None:
        walk(r, pg.get_contents(), pg["/Resources"].get_object(), [1, 0, 0, 1, 0, 0], raw)
    if not raw:
        sys.exit("No vector lines on this page. It is probably a scan; trace it from a picture.")
    k = 25.4 / 72 / 1000 * q.scale * float(pg.get("/UserUnit", 1))
    an = math.radians(q.rotate + int(pg.rotation or 0) * -1)
    co, si = round(math.cos(an)), round(math.sin(an))
    L = [dict(p=[((x * co - y * si) * k, (x * si + y * co) * k) for x, y in p], w=round(w * 25.4 / 72, 3), c=[round(v, 2) for v in c], fill=f) for p, w, c, f in raw]
    X, Y = min(x for l in L for x, _ in l["p"]), min(y for l in L for _, y in l["p"])
    for l in L:
        l["p"] = [[round(x - X, 3), round(y - Y, 3)] for x, y in l["p"]]
    json.dump(L, open(q.out, "w"))
    print(f"{len(L)} paths, extent {max(x for l in L for x, _ in l['p']):.2f} x {max(y for l in L for _, y in l['p']):.2f} m, origin moved to the lower left")
    for nm, f in (("stroke mm", lambda l: l["w"]), ("colour", lambda l: tuple(l["c"]))):
        print(nm, [(v, n) for v, n in collections.Counter(f(l) for l in L).most_common(8)])
    for ax, nm in ((0, "x"), (1, "y")):
        h = collections.Counter()
        for l in L:
            for p, s in zip(l["p"], l["p"][1:]):
                if abs(p[ax] - s[ax]) < .004:
                    h[round(p[ax], 2)] += math.dist(p, s)
        print(f"longest lines at {nm} =", ", ".join(f"{v:.2f} ({d:.0f} m)" for v, d in h.most_common(14)))
    print("written to", q.out)


if __name__ == "__main__":
    main()
