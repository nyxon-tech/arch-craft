# Testing

**English** · [فارسی](./TESTING.fa.md)

What was run, what was seen, and what was not tested. Dated 2026-12-28; the room schedule was added and tested on 2026-12-29.

**Machine.** Windows 11, Python 3, Node.js 22 or newer, Chrome with a hardware graphics card.

## Automatic tests

`python -m unittest discover tests`: 23 tests, all pass. They cover room areas, the room schedule, ramp, stair, door, column and level rules, stairs outside the building or inside a wall, steps and ramps that do not arrive, the axis proposal, and the sheets, DXF files and scene of the sample. They need `shapely` and `ezdxf` and no browser.

## Sample project

| Step | Result |
| --- | --- |
| `check` | no errors, warnings or notes |
| `sheets` | 13 sheets; all 13 DXF files pass the `ezdxf` audit with no errors |
| `program` | room schedule opened as PDF and XLSX; storeys add up to the gross area. A 60-room project was used to see the page break, and the CSV fallback was run without `openpyxl` |
| `views`, `board` | opened and judged by eye |
| `film` | 1280×720, 44 s, 1326 frames, about 40 s to render with 2 workers; 20 frames across its length looked at |
| `export` | GLB valid; OBJ with about 200,000 faces and no broken indices |
| `pdfvec` on its own sheet | wall faces found at the right coordinates |
| `pdfvec` on four plans exported from AutoCAD | the pairs of wall faces were found; the sheet frame also shows up as the longest lines |

The smallest project in the README was run as printed.

## A fresh agent

One agent got the path of `SKILL.md` and one request: a two-storey family house in English, with plans, axes, sections, elevations, DXF, four renders and a board. It delivered all of it with no errors in `check`, and was asked to report every problem. What it found, and what changed:

| Found | Change |
| --- | --- |
| a single object for `steps` crashed with a traceback | accepted, documented, tested |
| a stair in a wall or outside the building was not noticed; nor were steps and ramps away from it | four new checks |
| `suggest` dropped a column without a word | it now names each skipped crossing and the reason |
| facade stone inside rooms above and below windows | plaster inside |
| a 2 cm gap around the facade at each ceiling, bright at dusk | closed |
| rows of bright dots in window glass indoors | gone |
| the automatic tour put a camera in the next room, or behind a door | it picks the corner of the room with the widest open view |
| sections showed furniture through walls and lost furniture on the cut line | fixed both |
| no footing under inner walls, no ±0.00 mark next to a low plinth, no UP and DN on stairs, a floating handrail | fixed |
| door side, risers against treads, hero crop, no example in the skill folder | documented; example added |

Known and left as they are: plans on the board line up at the bottom, not by their axes; at small scales a room name can touch a wall (move it with `label`); the plan shows the whole stair without a break line; overlapping furniture is not checked.

## Not tested

- macOS and Linux
- DXF in AutoCAD itself, OBJ in 3ds Max (neither was installed)
- computers without a graphics card, where the film will be slow
- the skill against the same request without the skill
