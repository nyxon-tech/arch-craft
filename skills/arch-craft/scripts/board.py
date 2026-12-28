"""One-page presentation board (portrait): hero, plans, elevations, sections, renders."""
import html, os, base64, mimetypes
from draw import FA
import sheets


def _img(path):
    m = mimetypes.guess_type(path)[0] or "image/jpeg"
    return f"data:{m};base64,{base64.b64encode(open(path, 'rb').read()).decode()}"


def _hex(c, k):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(x + ((255 - x) * k if k > 0 else x * k)):02x}" for x in v)


def build(P, base, out):
    B = P.d.get("board", {})
    fa = P.fa
    t = sheets.tr(P)
    c = P.d.get("theme", {}).get("primary", "#5b391d")
    paper = P.d.get("theme", {}).get("paper", "#fbf7ee")
    W, H = 420, 594
    M = 12
    e = html.escape
    n = lambda v: str(v).translate(FA) if fa else str(v)

    def find(name):
        for q in (os.path.join(base, name), os.path.join(out, name), os.path.join(out, f"view_{name}.jpg")):
            if os.path.isfile(q):
                return q
        raise SystemExit(f"board: image '{name}' was not found. Render the views first (studio.mjs views) or give a path relative to project.json")
    hero = B.get("hero") or (P.d.get("views") or [{}])[0].get("name")
    ren = B.get("renders") or [v["name"] for v in P.d.get("views", [])[1:]]

    def group(items, width, height, gap):
        """Same scale for a whole row: the largest standard scale at which every drawing fits."""
        for sc in sheets.SCALES:
            q = [(nm, *mk(sc).svg()) for nm, mk in items]
            if sum(x[2] for x in q) + gap * (len(q) - 1) <= width and max(x[3] for x in q) <= height:
                return sc, q
        return sc, q
    plain = {k: P.d[k] for k in ("grid",) if k in P.d}
    P.d["grid"] = {}
    try:
        plans = [(s.name, lambda sc, s=s: sheets.plan(P, s, sc)) for s in P.st]
        secs = [(f"{t['sec']} {q['name']}", lambda sc, q=q: sheets.section(P, q, sc)) for q in P.d.get("sections", [])]
        els = [(f"{t['el']} {P.d.get('elevationNames', {}).get(d) or t[d]}", lambda sc, d=d: sheets.elevation(P, d, sc)) for d in P.d.get("elevations", ["south", "east", "north", "west"])]
        inner = W - 2 * M
        blocks = []
        # heights of the drawing bands; what is absent gives its room to the others
        free = H - 2 * M - 24 - (118 if hero else 0) - (74 if ren else 0) - 16
        bands = [("plans", plans, 1.35)] + ([("secs", secs, .8)] if secs else []) + [("els", els[i:i + 2], .62) for i in range(0, len(els), 2)]
        tot = sum(b[2] for b in bands)
        for _, items, wt in bands:
            h = free * wt / tot
            sc, q = group(items, inner, h - 11, 8)
            blocks.append(f'<div class="row" style="height:{h:.1f}mm">' + "".join(f'<figure>{svg}<figcaption><bdi>{e(nm)}</bdi> <small>{n(1)}:{n(sc)}</small></figure>' for nm, svg, w, hh in q) + "</div>")
    finally:
        P.d.pop("grid", None)
        P.d.update(plain)
    cred = " · ".join(f"{e(str(a))}: {e(str(b))}" for a, b in P.d.get("credits", []))
    area = sum(s.outline.difference(s.voids).area for s in P.st)
    facts = B.get("facts") or [[t["area"], f"{n(round(area))} {t['m2']}"]]
    css = sheets.fonts() + f"""@page{{size:{W}mm {H}mm;margin:0}}*{{box-sizing:border-box}}body{{margin:0;font-family:ArchFa,Vazirmatn,Tahoma,sans-serif;-webkit-print-color-adjust:exact}}
.sh{{width:{W}mm;height:{H - .5}mm;background:{paper};position:relative;overflow:hidden;padding:{M}mm;color:{_hex(c, -.35)}}}
header{{height:24mm;display:flex;align-items:flex-start;justify-content:space-between}}h1{{margin:0;font-size:15mm;line-height:1.1;color:{c}}}header p{{margin:0;font-size:4.2mm;line-height:1.6}}.hd2{{text-align:end}}
.hero{{height:114mm;margin-bottom:4mm;position:relative;border-radius:2mm;overflow:hidden}}.hero img,.ph img{{width:100%;height:100%;object-fit:cover;display:block}}
.facts{{position:absolute;bottom:4mm;inset-inline-start:4mm;background:{c}e6;color:#fff;border-radius:1.5mm;padding:2mm 4mm;font-size:4mm;display:flex;gap:6mm}}.facts b{{display:block;font-size:5.4mm}}
.row{{display:flex;justify-content:space-evenly;align-items:flex-end;direction:{'rtl' if fa else 'ltr'}}}figure{{margin:0;display:flex;flex-direction:column;align-items:center}}figure svg{{display:block}}
figcaption{{background:{c};color:#fff;border-radius:1.6mm;padding:.8mm 4mm;font-size:3.8mm;font-weight:700;margin-top:2mm}}figcaption small{{font-weight:500;margin-inline-start:2.5mm;opacity:.8}}
.ph{{display:flex;gap:4mm;height:68mm;margin-top:4mm}}.ph div{{flex:1;border-radius:2mm;overflow:hidden;min-width:0}}footer{{position:absolute;left:{M}mm;right:{M}mm;bottom:{M - 4}mm;border-top:.4mm solid {_hex(c, .4)};padding-top:1.5mm;font-size:3.6mm;display:flex;justify-content:space-between}}"""
    body = f"""<div class="sh" dir="{'rtl' if fa else 'ltr'}"><header><div><h1>{e(P.d.get('title', ''))}</h1><p>{e(P.d.get('subtitle', ''))}</p></div><div class="hd2">{f"<p><b>{e(P.d['organisation'])}</b></p>" if P.d.get('organisation') else ''}<p>{cred}</p></div></header>
{f'<div class="hero"><img src="{_img(find(hero))}"><div class="facts">' + "".join(f"<span>{e(str(a))}<b>{e(str(b))}</b></span>" for a, b in facts) + '</div></div>' if hero else ''}{''.join(blocks)}
{'<div class="ph">' + "".join(f'<div><img src="{_img(find(r))}"></div>' for r in ren) + '</div>' if ren else ''}<footer><span>{cred}</span><span>{e(P.d.get('date', ''))}</span></footer></div>"""
    return f'<!doctype html><html lang="{P.d.get("lang", "en")}"><meta charset="utf-8"><title>{e(P.d.get("title", ""))}</title><style>{css}</style>{body}</html>', (W, H)
