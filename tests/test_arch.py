"""Run: python -m unittest discover tests   (needs shapely and ezdxf; no browser)"""
import copy, json, os, sys, tempfile, unittest
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(R, "skills", "arch-craft", "scripts"))
import checks, program, scene, sheets  # noqa: E402
from geom import Project, stair, parts  # noqa: E402

BASE = json.load(open(os.path.join(R, "examples", "book-house", "project.json"), encoding="utf-8"))


def find(d, text, sev=None):
    return [f for f in checks.run(Project(d)) if text in f[2] and (sev is None or f[0] == sev)]


class Example(unittest.TestCase):
    def setUp(s):
        s.d = copy.deepcopy(BASE)

    def test_example_is_clean(s):
        s.assertEqual([f for f in checks.run(Project(s.d)) if f[0] != "info"], [])

    def test_room_area_is_net(s):
        # reading room: 6 x 9 m axes, minus half of a 0.3, 0.3, 0.2 and 0.15 m wall
        r = next(r for r in Project(s.d).st[0].rooms if r["at"] == [3, 5.2])
        s.assertAlmostEqual(r["area"], (6 - .15 - .1) * (9 - .15 - .075), places=3)

    def test_steep_ramp(s):
        s.d["site"]["ramps"][0]["runs"][0]["a"] = [17, -2.25]
        s.assertTrue(find(s.d, "slope is 11.2 %", "error"))

    def test_long_ramp_needs_landing(s):
        s.d["site"]["ramps"][0]["runs"][0]["a"] = [25, -2.25]
        s.assertTrue(find(s.d, "split it with a landing", "error"))

    def test_steps_without_ramp(s):
        s.d["site"]["ramps"] = []
        s.assertTrue(find(s.d, "has steps but no ramp", "error"))

    def test_high_riser(s):
        s.d["storeys"][0]["stairs"][0]["n"] = 20
        s.assertTrue(find(s.d, "Use at least 23 risers", "error"))

    def test_level_mismatch(s):
        s.d["storeys"][1]["level"] = 4.2
        s.assertTrue(find(s.d, "ends at +3.90", "error"))

    def test_column_in_opening_and_floating(s):
        s.d["storeys"][1]["columns"].append({"at": [9, 0], "type": "C1"})
        s.assertTrue(find(s.d, "blocked by the column", "error"))
        s.assertTrue(find(s.d, "no column below", "error"))

    def test_room_without_door(s):
        s.d["storeys"][0]["openings"] = [o for o in s.d["storeys"][0]["openings"] if o["at"] != [1.5, 9]]
        s.assertTrue(find(s.d, "has no door", "error"))

    def test_single_object_instead_of_list(s):
        s.d["site"]["steps"] = s.d["site"]["steps"][0]
        s.assertEqual(len(Project(s.d).steps), 1)

    def test_stair_outside_and_in_wall(s):
        at = s.d["storeys"][0]["stairs"][0]["at"]
        s.d["storeys"][0]["stairs"][0]["at"] = [40, 40]
        s.assertTrue(find(s.d, "outside the building", "error"))
        s.d["storeys"][0]["stairs"][0]["at"] = [at[0] - .2, at[1]]
        s.assertTrue(find(s.d, "runs into a wall", "error"))

    def test_steps_and_ramp_must_arrive(s):
        s.d["site"]["steps"][0]["at"] = [50, 50]
        r = s.d["site"]["ramps"][0]["runs"][0]
        r["a"][1] = r["b"][1] = 60
        s.assertTrue(find(s.d, "does not end at the building", "error"))
        s.assertTrue(find(s.d, "does not reach the building", "error"))

    def test_lift_rule_can_be_switched_off(s):
        s.d["storeys"][0]["lifts"] = []
        s.assertTrue(find(s.d, "no lift", "warn"))
        s.d["rules"] = {"lift": False}
        s.assertFalse(find(s.d, "no lift"))

    def test_suggest_names_what_it_skips(s):
        s.d["storeys"][1]["openings"].append({"type": "window", "at": [6, 12], "w": 1})
        L = []
        checks.suggest(Project(s.d), skipped=L)
        s.assertTrue(any("is in the way" in m for m in L))

    def test_shared_format_example(s):
        ref = os.path.join(R, "skills", "arch-craft", "references", "example.json")
        s.assertEqual(json.load(open(ref, encoding="utf-8")), BASE)

    def test_unknown_names_are_reported(s):
        s.d["storeys"][0]["furniture"].append({"kind": "spaceship", "at": [1, 1]})
        with s.assertRaisesRegex(ValueError, "spaceship"):
            Project(s.d)

    def test_suggest_stacks_columns(s):
        g, c = checks.suggest(Project(s.d))
        s.assertEqual(list(g["x"].values()), [0, 6, 12, 18])
        low = {tuple(q["at"]) for q in c[0]}
        s.assertTrue({tuple(q["at"]) for q in c[1]} <= low)

    def test_stair_reaches_the_floor(s):
        for k, n in (("straight", 24), ("dogleg", 24), ("dogleg", 23)):
            q = stair({"kind": k, "at": [0, 0], "n": n, "w": 1.2}, 0, 3.9)
            top = max(z for _, z in q["steps"] + q["landings"])
            s.assertAlmostEqual(top + q["r"], 3.9, places=6)
            s.assertEqual(len(q["steps"]) + len(q["landings"]), n - 1)

    def test_sheets_and_dxf(s):
        import ezdxf
        with tempfile.TemporaryDirectory() as t:
            doc, rec, _ = sheets.build(Project(s.d), t)
            s.assertEqual(len(rec), 13)
            s.assertTrue(all(r["fits"] for r in rec))
            s.assertEqual(doc.count('class="sh"'), 13)
            for r in rec:
                f = ezdxf.readfile(os.path.join(t, "dxf", f"{r['no']}_{r['slug']}.dxf"))
                s.assertEqual(len(f.audit().errors), 0)
                s.assertEqual(f.units, 6)

    def test_scene_solids(s):
        q = scene.build(Project(s.d))
        for st in q["storeys"]:
            for p in st["solids"]:
                s.assertGreater(p["h"], 0)
                s.assertGreaterEqual(len(p["r"][0]), 3)
        json.dumps(q)

    def test_program_counts_and_areas(s):
        P = Project(s.d)
        D = program.build(P)
        rows = {q["name"]: q for q in D["rows"]}
        s.assertEqual(sum(sum(q["n"]) for q in D["rows"] + D["shafts"]), sum(len(q.rooms) for q in P.st))
        s.assertEqual({q["name"]: q["n"] for q in D["shafts"]}, {"پله": [1, 1], "آسانسور": [1, 1]})
        s.assertEqual(rows["سالن مطالعه"]["areas"], [50])
        for f, st in zip(D["floors"], P.st):
            s.assertEqual(f["rooms"] + f["other"] + f["rest"], f["gross"])
            s.assertGreater(f["rest"], 0)
        s.assertIn('class="sh"', program.page(P, D))

    def test_program_groups_numbered_rooms(s):
        walls = [{"path": [[0, 0], [9, 0], [9, 4], [0, 4]], "closed": True}, {"path": [[3, 0], [3, 4]]}, {"path": [[6, 0], [6, 4]]}]
        rooms = [{"name": "Class 1", "at": [1, 2], "zone": "A"}, {"name": "Class 2", "at": [4, 2], "zone": "A"}, {"name": "=Hall", "at": [7, 2]}, {"name": "Desk", "at": [8, 2]}]
        P = Project({"storeys": [{"level": 0, "height": 3, "walls": walls, "rooms": rooms}]})
        D = program.build(P)
        s.assertEqual([(q["name"], q["n"], q["areas"]) for q in D["rows"]], [("Class", [2], [11, 11]), ("=Hall", [1], [11]), ("Desk", [1], [])])
        s.assertEqual([program.base(x) for x in ("نمازخانه‌ی ۱", "کلاس ۲", "Studio 54", "12")], ["نمازخانه", "کلاس", "Studio", "12"])
        with tempfile.TemporaryDirectory() as t:
            f = program.write_table(P, D, os.path.join(t, "p"))
            if f.endswith(".xlsx"):
                import openpyxl
                w = openpyxl.load_workbook(f).active
                s.assertEqual((w["E2"].value, w["C3"].data_type, w["G5"].value), ("=SUM(D2:D2)", "s", "=SUM(G2:G4)"))

    def test_minimal_project(s):
        d = {"storeys": [{"level": 0, "height": 3, "walls": [{"path": [[0, 0], [5, 0], [5, 4], [0, 4]], "closed": True}], "openings": [{"at": [2, 0]}], "rooms": [{"name": "Room", "at": [2, 2]}]}]}
        P = Project(d)
        s.assertEqual([f for f in checks.run(P) if f[0] == "error"], [])
        scene.build(P)
        with tempfile.TemporaryDirectory() as t:
            s.assertEqual(len(sheets.build(P, t)[1]), 5)


if __name__ == "__main__":
    unittest.main()
