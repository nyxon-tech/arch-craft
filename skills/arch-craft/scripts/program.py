"""Room schedule (برنامه‌ی فیزیکی): every space, its storey, how many there are, net areas.

Counts and areas come from the rooms of project.json, so they match the plans. Rooms that differ
only by a number at the end ("Class 1", "Class 2") are one line. Stairs and lifts serve every
storey, so they are listed apart and stay out of the totals.
"""
import csv, html, re
import sheets
from draw import FA

TX = dict(
    en=dict(t="Room schedule", zone="Zone", no="No.", room="Space", n="Count", each="Net area of each (m²)", sum="Net area (m²)", tot="All spaces",
            vert="Stairs and lifts", shared="shared", brk="Floor area (m²)", st="Storey", rooms="Spaces above", other="Unnamed spaces",
            rest="Walls, stairs, lifts, shafts", gross="Gross area", total="Total", sp="spaces", m2="m²", comma=", ", two=", ",
            notes=["Areas are net (inside the walls), measured from the plan and rounded to whole square metres.",
                   "Stairs and lifts serve every storey, so they are not counted in the total."]),
    fa=dict(t="برنامه‌ی فیزیکی", zone="بخش", no="ردیف", room="نام فضا", n="تعداد", each="مساحت هر فضا (م²)", sum="جمع مساحت (م²)", tot="جمع فضاها",
            vert="پله و آسانسور", shared="مشترک", brk="جمع‌بندی زیربنا (متر مربع)", st="طبقه", rooms="فضاهای جدول", other="فضاهای بی‌نام",
            rest="دیوار، پله، آسانسور و داکت", gross="زیربنای ناخالص", total="جمع", sp="فضا", m2="متر مربع", comma="، ", two=" و ",
            notes=["مساحت‌ها خالص (داخل دیوارها) هستند، از روی پلان اندازه گرفته و به عدد صحیح گرد شده‌اند.",
                   "پله و آسانسور میان طبقه‌ها مشترک‌اند و در جمع فضاها نیامده‌اند."]))
KEYS = ("rooms", "other", "rest", "gross")


def words(P):
    return TX["fa" if P.fa else "en"]


def base(name):
    """'Class 2' -> 'Class', 'نمازخانه‌ی ۱' -> 'نمازخانه'."""
    return re.sub(r"(?:\u200cی)?\s+[0-9۰-۹]+$", "", name).strip() or name


def is_shaft(P, s, r):
    """A room that is mostly a stair or a lift. "shared": true or false in the room overrides it."""
    if "shared" in r:
        return bool(r["shared"])
    below = P.st[s.i - 1].stairs if s.i else []  # a stair arrives in the storey above it
    return any(q["poly"].intersection(r["geom"]).area > .3 * r["geom"].area for q in [*s.stairs, *below, *s.lifts])


def build(P):
    """-> dict(storeys, rows, shafts, floors). A row is dict(zone, name, n per storey, areas)."""
    k = len(P.st)
    rows, shafts, floors = {}, {}, []
    for i, s in enumerate(P.st):
        seen, named, core = [], 0, 0
        for r in s.rooms:
            if r["geom"] is None:
                continue
            up, zone, name = is_shaft(P, s, r), r.get("zone", ""), base(r["name"])
            q = (shafts if up else rows).setdefault((zone, name), dict(zone=zone, name=name, n=[0] * k, areas=[]))
            q["n"][i] += 1
            if any(r["geom"] is g for g in seen):  # two names in one open space: count its area once
                continue
            seen.append(r["geom"])
            a = int(r["area"] + .5)
            if up:
                core += a
            else:
                q["areas"].append(a)
                named += a
        used = [g.buffer(.01) for g in seen]
        other = 0
        for c in s.cells:
            for g in used:
                c = c.difference(g)
            other += c.area if c.area > 1.5 else 0
        other, gross = int(other + .5), int(s.outline.difference(s.voids).area + .5)
        floors.append(dict(name=s.name, rooms=named, other=other, rest=gross - named - other, gross=gross))
    zones = list(dict.fromkeys(q["zone"] for q in rows.values()))
    return dict(storeys=[s.name for s in P.st], rows=sorted(rows.values(), key=lambda q: zones.index(q["zone"])), shafts=list(shafts.values()), floors=floors)


def write_table(P, D, path):
    """path without extension -> the file written: .xlsx with openpyxl, else a .csv that Excel opens."""
    t, k, n = words(P), len(D["storeys"]), len(D["rows"])
    R = [[t["zone"], t["no"], t["room"], *D["storeys"], t["n"], t["each"], t["sum"]]]
    for i, q in enumerate(D["rows"], 1):
        R.append([q["zone"], i, q["name"], *q["n"], sum(q["n"]), q["areas"][0] if len(q["areas"]) == 1 else " + ".join(map(str, q["areas"])), sum(q["areas"])])
    R.append([t["tot"], "", "", *[sum(q["n"][i] for q in D["rows"]) for i in range(k)], sum(sum(q["n"]) for q in D["rows"]), "", sum(sum(q["areas"]) for q in D["rows"])])
    for q in D["shafts"]:
        R.append([t["vert"], "", q["name"], *q["n"], f"{max(q['n'])} ({t['shared']})", "", ""])
    B = [[t[x] for x in ("st", *KEYS)]] + [[f[x] for x in ("name", *KEYS)] for f in D["floors"]]
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter as L
    except ImportError:
        with open(path + ".csv", "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows(R + [[]] + B)
        return path + ".csv"
    wb = Workbook()
    w = wb.active
    w.title = t["t"]
    w.sheet_view.rightToLeft = P.fa
    last, second = n + 2, len(R) + 2
    for y, row in enumerate(R + [[]] + B, 1):
        for x, v in enumerate(row, 1):
            c = w.cell(y, x)
            if isinstance(v, str):
                c.value, c.data_type = v, "s"  # a name that starts with "=" stays text
            else:
                c.value = v
    if n:
        for y in range(2, last):
            w.cell(y, 4 + k).value = f"=SUM(D{y}:{L(3 + k)}{y})"
        for x in [*range(4, 5 + k), 6 + k]:
            w.cell(last, x).value = f"=SUM({L(x)}2:{L(x)}{last - 1})"
    side = "right" if P.fa else "left"
    for row in w.iter_rows():
        for c in row:
            c.alignment = Alignment(horizontal=side if c.column in (1, 3) and c.row < second else "center", vertical="center", wrap_text=True)
    fill = PatternFill("solid", fgColor=P.d.get("theme", {}).get("primary", "#5b391d").lstrip("#"))
    for y, wide in ((1, 6 + k), (last, 6 + k), (second, 5)):
        for x in range(1, wide + 1):
            w.cell(y, x).font, w.cell(y, x).fill = Font(bold=True, color="FFFFFF"), fill
    for x, v in enumerate([22, 16, 30, *[16] * k, 14, 24, 18], 1):
        w.column_dimensions[L(x)].width = v
    w.freeze_panes = "A2"
    wb.save(path + ".xlsx")
    return path + ".xlsx"


def page(P, D, per=36):
    """A4 pages, one .sh each, for pdf.mjs."""
    e, t = html.escape, words(P)
    n = lambda v: str(v).translate(FA) if P.fa else str(v)
    num = lambda v: n(v) if v else "–"
    c = P.d.get("theme", {}).get("primary", "#5b391d")
    zoned = any(q["zone"] for q in D["rows"])
    cells = lambda L, tag="td": "".join(f"<{tag}>{x}</{tag}>" for x in L)
    head = "<tr>" + (f"<th>{t['zone']}</th>" if zoned else "") + f"<th>{t['no']}</th><th class='s'>{t['room']}</th>" + cells([*map(e, D["storeys"]), t["n"], t["each"], t["sum"]], "th") + "</tr>"
    chunks = [D["rows"][i:i + per] for i in range(0, len(D["rows"]), per)] or [[]]
    pages, no = [], 0
    for ch in chunks:
        o = [head]
        for i, q in enumerate(ch):
            no += 1
            z = ""
            if zoned and (i == 0 or ch[i - 1]["zone"] != q["zone"]):
                same = [x for x in D["rows"] if x["zone"] == q["zone"]]
                sub = f"{n(sum(sum(x['n']) for x in same))} {t['sp']}{t['comma']}{n(sum(sum(x['areas']) for x in same))} {t['m2']}"
                z = f"<td class='z' rowspan='{sum(x['zone'] == q['zone'] for x in ch)}'>{e(q['zone']) or '–'}<small>{sub}</small></td>"
            each = (t["two"] if len(q["areas"]) == 2 else t["comma"]).join(map(n, q["areas"])) or "–"
            o.append(f"<tr>{z}<td>{n(no)}</td><td class='s'>{e(q['name'])}</td>" + cells([*map(num, q["n"]), f"<b>{n(sum(q['n']))}</b>", each, f"<b>{num(sum(q['areas']))}</b>"]) + "</tr>")
        pages.append(o)
    o = pages[-1]
    o.append(f"<tr class='t'><td class='s' colspan='{3 if zoned else 2}'>{t['tot']}</td>" + cells(
        [*[num(sum(q["n"][i] for q in D["rows"])) for i in range(len(D["storeys"]))], n(sum(sum(q["n"]) for q in D["rows"])), "", n(sum(sum(q["areas"]) for q in D["rows"]))]) + "</tr>")
    for i, q in enumerate(D["shafts"]):
        o.append("<tr>" + (f"<td class='z' rowspan='{len(D['shafts'])}'>{t['vert']}</td>" if zoned and not i else "") + f"<td></td><td class='s'>{e(q['name'])}</td>" + cells([*map(num, q["n"]), f"{n(max(q['n']))} ({t['shared']})", "–", "–"]) + "</tr>")
    F = D["floors"] + [dict(name=t["total"], **{x: sum(f[x] for f in D["floors"]) for x in KEYS})]
    end = f"<h2>{t['brk']}</h2><table><tr>" + cells([t[x] for x in ("st", *KEYS)], "th") + "</tr>" + "".join(
        "<tr>" + cells([e(f["name"]), *[num(f[x]) for x in KEYS]]) + "</tr>" for f in F) + "</table><ul>" + "".join(f"<li>{x}</li>" for x in t["notes"]) + "</ul>"
    body = ["<table>" + "".join(x) + "</table>" for x in pages]
    if len(chunks[-1]) + len(D["shafts"]) + len(F) > per:  # no room left under a long table
        body.append(end)
    else:
        body[-1] += end
    cred = " | ".join([e(str(x)) for x in [P.d.get("organisation")] if x] + [f"{e(str(a))}: {e(str(b))}" for a, b in P.d.get("credits", [])])
    top = f"<h1>{t['t']} · {e(P.d.get('title', ''))}</h1><p>{cred}</p>"
    css = sheets.fonts() + f"""@page{{size:210mm 297mm;margin:0}}*{{box-sizing:border-box}}body{{margin:0;font-family:ArchFa,Vazirmatn,Tahoma,sans-serif;color:#2a211a;-webkit-print-color-adjust:exact}}
.sh{{width:210mm;height:296.5mm;padding:11mm 14mm;overflow:hidden}}h1{{font-size:16pt;line-height:1.4;margin:0;color:{c}}}h2{{font-size:11pt;margin:4mm 0 1.5mm;color:{c}}}p{{margin:0 0 3mm;font-size:8.6pt}}
table{{width:100%;border-collapse:collapse;font-size:8.4pt;line-height:1.3}}th,td{{border:.2mm solid {c}55;padding:.7mm 1.5mm;text-align:center}}th,.t td{{background:{c};color:#fff;font-weight:700}}td.s,th.s{{text-align:start}}
.z{{background:{c}18;color:{c};font-weight:700}}.z small{{display:block;font-weight:400}}ul{{font-size:8pt;line-height:1.7;margin:2.5mm 0 0;padding-inline-start:5mm}}"""
    return f'<!doctype html><html lang="{P.d.get("lang", "en")}"><meta charset="utf-8"><title>{t["t"]}</title><style>{css}</style>' + "".join(
        f'<div class="sh" dir="{"rtl" if P.fa else "ltr"}">{top}{b}</div>' for b in body) + "</html>"
