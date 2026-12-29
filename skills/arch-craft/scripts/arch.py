#!/usr/bin/env python3
"""arch-craft command line.

  arch.py check    project.json            contradictions and design rules
  arch.py suggest  project.json [--write]  axes and columns from the wall layout
  arch.py sheets   project.json [--out D]  titled PDF sheets, PNG previews, one DXF per sheet
  arch.py program  project.json [--out D]  room schedule: storey, count and net area of every space
  arch.py board    project.json [--out D]  one A2 presentation board (render the views first)
  arch.py scene    project.json [--out D]  scene.json for the 3D studio
  arch.py report   project.json [--out D]  areas, columns, findings as Markdown
"""
import argparse, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import shapely, ezdxf  # noqa: F401
except ImportError as e:
    sys.exit(f"Missing Python package: {e.name}. Install with: python -m pip install shapely ezdxf")
from geom import Project, ProjectError

HERE = os.path.dirname(os.path.abspath(__file__))


def show(f):
    n = dict(error=0, warn=0, info=0)
    for s, w, m in f:
        n[s] += 1
        print(f"{s.upper():5}  {w}: {m}")
    print(f"{n['error']} errors, {n['warn']} warnings, {n['info']} notes")
    return n["error"]


def compact(d):
    """JSON with short arrays on one line, so project.json stays readable."""
    s = json.dumps(d, ensure_ascii=False, indent=1)
    s = re.sub(r"\[\s+([^\[\]{}]*?)\s+\]", lambda m: "[" + re.sub(r"\s*\n\s*", " ", m[1]) + "]", s)
    s = re.sub(r"\[\s+((?:\[[^\[\]]*\],?\s*)+)\]", lambda m: "[" + re.sub(r"\s*\n\s*", " ", m[1]).strip() + "]", s)
    return re.sub(r"\{\s+([^{}]*?)\s+\}", lambda m: "{" + re.sub(r"\s*\n\s*", " ", m[1]) + "}" if len(m[1]) < 260 else m[0], s) + "\n"


def report(P, f):
    from checks import RULES
    o = [f"# {P.d.get('title', 'Project')}", "", "## Areas", "", "| Storey | Level (m) | Gross area with stairs and shafts (m²) | Columns |", "| --- | --- | --- | --- |"]
    tot = 0
    for s in P.st:
        a = s.outline.difference(s.voids).area
        tot += a
        o.append(f"| {s.name} | {s.level:+.2f} | {a:.0f} | {len(s.columns)} |")
    o += [f"| Total | | {tot:.0f} | |", "", "## Rooms", "", "| Storey | Room | Net area (m²) |", "| --- | --- | --- |"]
    o += [f"| {s.name} | {r['name']} | {r['area']:.1f} |" for s in P.st for r in s.rooms if r["area"]]
    o += ["", "## Findings", ""] + ([f"- **{a}** {w}: {m}" for a, w, m in f] or ["None."])
    r = {**RULES, **P.d.get("rules", {})}
    o += ["", "## Rules used", "", "```json", json.dumps(r, indent=1), "```", "", "Column sizes are an architect's proposal, not a structural calculation. Confirm every rule against the code that applies to the site.", ""]
    return "\n".join(o)


def main():
    for st in (sys.stdout, sys.stderr):
        st.reconfigure(encoding="utf-8")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("cmd", choices=["check", "suggest", "sheets", "program", "board", "scene", "report"])
    a.add_argument("project")
    a.add_argument("--out", default=None)
    a.add_argument("--write", action="store_true", help="suggest: write the result into project.json")
    a.add_argument("--min-bay", type=float, default=2.4)
    a.add_argument("--no-pdf", action="store_true")
    q = a.parse_args()
    out = q.out or os.path.join(os.path.dirname(os.path.abspath(q.project)), "out")
    try:
        P = Project(q.project)
    except (ProjectError, ValueError, KeyError, TypeError, AttributeError, OSError) as e:
        sys.exit(f"Cannot read {q.project}: {type(e).__name__}: {e}")
    import checks
    if q.cmd == "check":
        sys.exit(1 if show(checks.run(P)) else 0)
    if q.cmd == "suggest":
        skipped = []
        grid, cols = checks.suggest(P, q.min_bay, skipped=skipped)
        print("x axes", grid["x"], "\ny axes", grid["y"])
        for s, c in zip(P.st, cols):
            print(f"{s.name}: {len(c)} columns")
        for m in skipped:
            print("skipped ", m)
        if q.write:
            P.d["grid"] = grid
            P.d.setdefault("columnTypes", {"C1": {"w": .4, "d": .4}})
            for s, c in zip(P.d["storeys"], cols):
                s["columns"] = c
            open(q.project, "w", encoding="utf-8").write(compact(P.d))
            print("written to", q.project)
            show(checks.run(Project(P.d)))
        return
    os.makedirs(out, exist_ok=True)
    if q.cmd == "scene":
        import scene
        f = os.path.join(out, "scene.json")
        json.dump(scene.build(P), open(f, "w", encoding="utf-8"), ensure_ascii=False)
        print(f)
    elif q.cmd == "report":
        f = os.path.join(out, "report.md")
        open(f, "w", encoding="utf-8").write(report(P, checks.run(P)))
        print(f)
    elif q.cmd == "program":
        import program
        D = program.build(P)
        f = os.path.join(out, "program.html")
        open(f, "w", encoding="utf-8").write(program.page(P, D))
        t = program.write_table(P, D, os.path.join(out, "program"))
        print(t if t.endswith(".xlsx") else f"{t}  (install openpyxl for an .xlsx file)")
        for x in D["floors"]:
            print(f"{x['name']}: {x['rooms']} m2 in named spaces, {x['other']} unnamed, {x['gross']} gross")
        if not q.no_pdf:
            subprocess.run(["node", os.path.join(HERE, "pdf.mjs"), f, os.path.join(out, "program.pdf"), "210", "297", "1.6"], check=True)
    elif q.cmd == "board":
        import board
        doc, (w, h) = board.build(P, os.path.dirname(os.path.abspath(q.project)), out)
        f = os.path.join(out, "board.html")
        open(f, "w", encoding="utf-8").write(doc)
        if not q.no_pdf:
            subprocess.run(["node", os.path.join(HERE, "pdf.mjs"), f, os.path.join(out, "board.pdf"), str(w), str(h), "1.6"], check=True)
    else:
        import sheets
        doc, rec, (w, h) = sheets.build(P, out)
        f = os.path.join(out, "sheets.html")
        open(f, "w", encoding="utf-8").write(doc)
        for r in rec:
            print(f"{r['no']}  1:{r['scale']}  {r['mm'][0]}x{r['mm'][1]} mm  {'' if r['fits'] else 'DOES NOT FIT  '}{r['title']}")
        json.dump(rec, open(os.path.join(out, "sheets.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if not q.no_pdf:
            subprocess.run(["node", os.path.join(HERE, "pdf.mjs"), f, os.path.join(out, "sheets.pdf"), str(w), str(h), "1.2"], check=True)


if __name__ == "__main__":
    main()
