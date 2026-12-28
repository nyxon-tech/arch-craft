# Handing over

One folder per job, names in the user's language:

```text
1_columns/   sheets PDF, DXF per sheet
2_board/     PDF, PNG at 300 dpi
3_film/      MP4
4_drawings/  sheets PDF, DXF per sheet
5_3d/        GLB, OBJ + MTL + textures
6_report/    PDF or MD
```

## Verify the files, not the commands

- PDF: number of pages, page size, open every page as a picture.
- DXF: `ezdxf.readfile(f).audit()` has no errors, `units` is 6 (metres). Layers are named AXIS, COLUMN, WALL, DOOR, WINDOW, STAIR, FURNITURE, DIM, TEXT, RAMP, SLAB, LEVEL.
- Model: every texture named in the MTL exists; the size of the box around it is right in metres.
- Film: duration, and 20 to 40 frames spread across its length.
- Title block: spelling of every name, the same on every sheet and card.

## Report

`arch.py report` writes areas, rooms, findings and the rules used. Add by hand: the contradictions table, the assumptions, sources, what is AI-generated, what was not tested.

## Opening the files

- **AutoCAD**: open the DXF, then Save As DWG. Model space is in metres, one drawing per file.
- **3ds Max**: Import → OBJ, units metres, *Flip YZ* on. Save as MAX.
- **Blender**: Import → glTF 2.0.
