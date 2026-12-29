# Handing over

One folder per job, names in the user's language:

```text
1_columns/   sheets PDF, DXF per sheet
2_board/     PDF, PNG at 300 dpi
3_film/      MP4
4_drawings/  sheets PDF, DXF per sheet
5_3d/        GLB, OBJ + MTL + textures
6_report/    PDF or MD
7_program/   room schedule: PDF, XLSX
```

## A light copy to send

When the user wants one file for a messenger or a teacher, pack only the latest version of each thing:

- films at 1080p and 5 to 6 Mbps; at 3 Mbps foliage and stone turn soft
- pictures as JPG at quality 88 to 93, and no PNG beside the same picture as JPG or PDF
- either OBJ with its textures or GLB, not both
- no earlier versions, silent copies or masters

Move the heavy files to a folder beside the delivery; do not delete them. Update the file list in the report. Then test the zip: open it, compare the number and size of the files, and say how big it is. Offer a short caption that names the project, the people and what is inside.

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
