# From a drawing to project.json

## A PDF exported from CAD

```bash
python "<skill>/scripts/pdfvec.py" plan.pdf --scale 200 --page 1 --rotate 0 --out lines.json
```

It prints the extent, the stroke widths and the coordinates with the most line length. Walls show up as **pairs** at the wall thickness: `6.10` and `6.40` are the two faces of a 30 cm wall whose centreline is `6.25`.

The strongest lines at 0 and at the full extent are usually the sheet frame, not the building.

1. Verify the scale first: measure one dimension that is written on the drawing. If it is off, correct `--scale` and run again.
2. Move the origin to an outer corner of the building.
3. Pick wall pairs by stroke width or colour. Doors are arcs or a short line plus a gap; windows are three or four parallel lines in a wall.
4. Read the levels from the section, not from the plan title.

Text comes out as shapes in many exports. Render the page to a picture and read it by eye.

## A photo, scan or sketch

Dimensions written on the drawing beat anything measured from pixels. Build the chains of dimensions from left to right, then check the total. Use one known length to scale what has no dimension, and round to 5 cm.

## Compare before going on

Put the generated plan next to the source at the same size and walk around the outer wall, then room by room: same doors, same side, same swing, same windows. Count doors and windows in both. Do this before any rendering.

## Contradictions to look for

- a chain of bays that does not add up to its total;
- different floor levels for the same storey in plan and section;
- a wall, patio or stair that exists in only one of the drawings;
- section letters or elevation names that do not match the north arrow;
- a ramp too short for its rise;
- spelling on signs in renders.

Keep them in a table: what the source says, what you used, why.
