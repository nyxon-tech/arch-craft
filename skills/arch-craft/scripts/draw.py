"""A small 2D display list with two back ends: SVG (for PDF sheets) and DXF (for CAD)."""
import html, math
from geom import parts

# layer: colour, line mm, dash, DXF colour index, linetype
LAYERS = {
    "AXIS": ("#c0392b", .13, "6 1.2 1 1.2", 1, "CENTER"), "AXIS_BUBBLE": ("#c0392b", .25, None, 1, "CONTINUOUS"),
    "DIM": ("#1f4e79", .13, None, 5, "CONTINUOUS"), "COLUMN": ("#000", .2, None, 7, "CONTINUOUS"),
    "COLUMN_PLANTED": ("#0a7a3d", .35, None, 3, "CONTINUOUS"), "COLUMN_TEXT": ("#7a1f12", .1, None, 30, "CONTINUOUS"),
    "WALL": ("#1c1c1c", .4, None, 7, "CONTINUOUS"), "WALL_LIGHT": ("#9a9a9a", .13, None, 8, "CONTINUOUS"),
    "DOOR": ("#555", .13, None, 4, "CONTINUOUS"), "WINDOW": ("#1f6f9c", .18, None, 140, "CONTINUOUS"),
    "STAIR": ("#444", .15, None, 8, "CONTINUOUS"), "FURNITURE": ("#666", .1, None, 9, "CONTINUOUS"),
    "PLANT": ("#3c8d40", .1, None, 94, "CONTINUOUS"), "SLAB": ("#1c1c1c", .4, None, 7, "CONTINUOUS"),
    "BEAM": ("#8a8a8a", .13, "2.2 1.2", 8, "DASHED"), "TEXT": ("#111", .1, None, 7, "CONTINUOUS"),
    "RAMP": ("#1b5fae", .2, None, 5, "CONTINUOUS"), "SECTION": ("#c0392b", .4, None, 1, "CONTINUOUS"),
    "LEVEL": ("#111", .18, None, 7, "CONTINUOUS"), "FACADE": ("#222", .22, None, 7, "CONTINUOUS"),
    "GROUND": ("#333", .5, None, 7, "CONTINUOUS"), "SITE": ("#7a8a5a", .13, None, 94, "CONTINUOUS"),
}
FA = str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫")


class Drawing:
    def __init__(s, scale, fa=False):
        s.o, s.scale, s.S, s.fa = [], scale, 1000 / scale, fa  # S: paper mm per metre

    def num(s, v, d=2):
        t = f"{v:.{d}f}"
        return t.translate(FA) if s.fa else t

    def line(s, la, p, close=False):
        s.o.append(("l", la, [tuple(map(float, a[:2])) for a in p], close))

    def area(s, la, g, fill=None, stroke=True):
        for q in parts(g):
            s.o.append(("f", la, [[tuple(a[:2]) for a in r.coords] for r in [q.exterior, *q.interiors]], fill, stroke))

    def circle(s, la, x, y, r, fill=None):
        s.o.append(("c", la, x, y, r, fill))

    def text(s, la, x, y, t, mm, rot=0, anchor="middle", bold=False, halo=False):
        s.o.append(("t", la, x, y, str(t), mm, rot, anchor, bold, halo))

    def dim(s, a, b, off):
        s.o.append(("d", "DIM", tuple(a), tuple(b), off))

    # -- geometry of a dimension: feet, line, text point and angle
    def _dim(s, a, b, off):
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = -uy, ux
        p, q = (a[0] + nx * off, a[1] + ny * off), (b[0] + nx * off, b[1] + ny * off)
        an = math.degrees(math.atan2(uy, ux))
        k = 1.5 / s.S
        fl = not -89 < an <= 91
        t = ((p[0] + q[0]) / 2 + nx * k * (-1 if fl else 1), (p[1] + q[1]) / 2 + ny * k * (-1 if fl else 1))
        return L, p, q, (nx, ny), t, an + 180 if fl else an

    def bounds(s):
        X, Y = [], []
        for q in s.o:
            if q[0] == "l":
                pts = q[2]
            elif q[0] == "f":
                pts = q[2][0]
            elif q[0] == "c":
                pts = [(q[2] - q[4], q[3] - q[4]), (q[2] + q[4], q[3] + q[4])]
            elif q[0] == "t":
                w, h = len(q[4]) * q[5] * .3 / s.S, q[5] * .6 / s.S
                an = {"middle": (-w, w), "start": (0, 2 * w), "end": (-2 * w, 0)}[q[7]]
                pts = [(q[2] + an[0], q[3] - h), (q[2] + an[1], q[3] + h)] if not q[6] else [(q[2] - h, q[3] - w), (q[2] + h, q[3] + w)]
            else:
                _, p, r, *_ = s._dim(*q[2:5])
                pts = [q[2], q[3], p, r]
            X += [p[0] for p in pts]
            Y += [p[1] for p in pts]
        m = 2 / s.S
        return min(X) - m, min(Y) - m, max(X) + m, max(Y) + m

    def svg(s, box=None):
        x0, y0, x1, y1 = box or s.bounds()
        S = s.S
        P = lambda p: f"{(p[0] - x0) * S:.2f} {(y1 - p[1]) * S:.2f}"
        out = []

        def st(la, fill="none", stroke=True):
            c, w, ds, *_ = LAYERS[la]
            return f'fill="{fill or "none"}" ' + (f'stroke="{c}" stroke-width="{w}" stroke-linejoin="round"' + (f' stroke-dasharray="{ds}"' if ds else "") if stroke else 'stroke="none"')

        def tx(la, x, y, t, mm, rot, an, bold, halo):
            X, Y = (x - x0) * S, (y1 - y) * S
            h = ' stroke="#fff" stroke-width=".9" paint-order="stroke" stroke-linejoin="round"' if halo else ""
            r = f' transform="rotate({-rot:.2f} {X:.2f} {Y:.2f})"' if rot else ""
            ar = any("\u0600" <= c <= "\u06ff" and not c.isdigit() and c not in "٫٪" for c in t)
            if ar and an != "middle":  # start and end swap sides in right-to-left text
                an = "start" if an == "end" else "end"
            d = ' direction="rtl"' if ar else ""
            return f'<text{d} x="{X:.2f}" y="{Y + mm * .35:.2f}" font-size="{mm}" text-anchor="{an}" fill="{LAYERS[la][0]}" font-weight="{700 if bold else 500}"{h}{r}>{html.escape(t)}</text>'
        for q in s.o:
            if q[0] == "l":
                out.append(f'<path d="M{"L".join(P(p) for p in q[2])}{"Z" if q[3] else ""}" {st(q[1])}/>')
            elif q[0] == "f":
                out.append('<path fill-rule="evenodd" d="' + "".join("M" + "L".join(P(p) for p in r[:-1]) + "Z" for r in q[2]) + f'" {st(q[1], q[3], q[4])}/>')
            elif q[0] == "c":
                out.append(f'<circle cx="{(q[2] - x0) * S:.2f}" cy="{(y1 - q[3]) * S:.2f}" r="{q[4] * S:.2f}" {st(q[1], q[5])}/>')
            elif q[0] == "t":
                out.append(tx(*q[1:]))
            else:
                L, p, r, n, t, an = s._dim(*q[2:5])
                k = 1.1 / S
                sg = 1 if q[4] > 0 else -1
                e = lambda a, b: f"M{P((a[0] + n[0] * sg * 1.2 / S, a[1] + n[1] * sg * 1.2 / S))}L{P((b[0] + n[0] * sg * 1.2 / S, b[1] + n[1] * sg * 1.2 / S))}"
                tk = lambda c: f"M{P((c[0] - k * .7, c[1] - k * .7))}L{P((c[0] + k * .7, c[1] + k * .7))}"
                out.append(f'<path d="M{P(p)}L{P(r)}{e(q[2], p)}{e(q[3], r)}" {st("DIM")}/><path d="{tk(p)}{tk(r)}" stroke="#1f4e79" stroke-width=".35"/>')
                if L * S > 6:
                    out.append(tx("DIM", *t, s.num(L), 2.3, an, "middle", False, True))
        W, H = (x1 - x0) * S, (y1 - y0) * S
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}mm" height="{H:.2f}mm" viewBox="0 0 {W:.2f} {H:.2f}" direction="ltr">{"".join(out)}</svg>', W, H

    def dxf(s, path):
        import ezdxf
        from ezdxf.enums import TextEntityAlignment as TA
        doc = ezdxf.new("R2013", setup=True)
        doc.units = 6
        doc.header["$MEASUREMENT"] = 1
        doc.header["$LTSCALE"] = .5
        doc.styles.add("ARCH", font="arial.ttf")
        for k, (_, w, _, aci, lt) in LAYERS.items():
            la = doc.layers.add(k, color=aci, linetype=lt)
            la.dxf.lineweight = min([9, 13, 18, 25, 35, 40, 50], key=lambda v: abs(v - w * 100))
        ds = doc.dimstyles.duplicate_entry("EZDXF", "ARCH")
        for k, v in dict(dimtxt=2.3 / s.S, dimasz=1 / s.S, dimtsz=.8 / s.S, dimexe=1.2 / s.S, dimexo=1.2 / s.S, dimgap=.6 / s.S, dimdec=2, dimtad=1, dimlfac=1, dimscale=1, dimzin=0, dimtxsty="ARCH").items():
            setattr(ds.dxf, k, v)
        ms = doc.modelspace()
        for q in s.o:
            at = {"layer": q[1]}
            if q[0] == "l":
                ms.add_lwpolyline(q[2], close=q[3], dxfattribs=at)
            elif q[0] == "f":
                if q[4]:
                    for r in q[2]:
                        ms.add_lwpolyline(r[:-1], close=True, dxfattribs=at)
                if q[3] and q[3] not in ("#fff", "none"):
                    h = ms.add_hatch(color=256, dxfattribs=at)
                    for i, r in enumerate(q[2]):
                        h.paths.add_polyline_path(r[:-1], is_closed=True, flags=1 if i == 0 else 16)
            elif q[0] == "c":
                ms.add_circle((q[2], q[3]), q[4], dxfattribs=at)
            elif q[0] == "t":
                ms.add_text(q[4], height=q[5] / s.S, rotation=q[6], dxfattribs={**at, "style": "ARCH"}).set_placement(
                    (q[2], q[3]), align={"middle": TA.MIDDLE_CENTER, "start": TA.MIDDLE_LEFT, "end": TA.MIDDLE_RIGHT}[q[7]])
            else:
                ms.add_aligned_dim(p1=q[2], p2=q[3], distance=q[4], dimstyle="ARCH", dxfattribs={"layer": "DIM"}).render()
        doc.saveas(path)
