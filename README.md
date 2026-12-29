<p align="center">
  <img src="./assets/readme/hero.webp" width="100%" alt="arch-craft: describe a building once and get the plans, sections, CAD files, renders and film. Beside the title are a dusk render, a floor plan sheet, a section sheet and an interior render of the sample library.">
</p>

<p align="center"><b>English</b> · <a href="./README.fa.md">فارسی</a></p>

# arch-craft

**An agent skill that lets your coding agent draw and present a building.** You describe the building, or send a PDF, photo or sketch of a plan. The agent writes one data file in metres, and every output comes from it:

- furnished plans, axis plans and column plans
- a room schedule: storey, count and net area of every space, as PDF and Excel
- sections, elevations and a site plan, on titled A3 to A0 sheets
- one layered DXF per sheet for AutoCAD
- day and dusk renders, and a walkthrough film with captions
- GLB and OBJ models for Blender and 3ds Max
- a one-page A2 presentation board

It works in Persian and in English, and it checks ramps, stairs, doors, columns and levels before it draws.

<table>
  <tr>
    <td width="50%"><img src="./assets/readme/plan.webp" alt="Ground floor plan sheet with axes, dimensions, furniture, room names and areas in Persian"></td>
    <td width="50%"><img src="./assets/readme/columns.webp" alt="Column plan sheet with the column types table"></td>
  </tr>
  <tr>
    <td><img src="./assets/readme/view-street.webp" alt="Daylight render of a two-storey stone library with large windows, steps and a ramp"></td>
    <td><img src="./assets/readme/view-reading-room.webp" alt="Render of a reading room with wooden tables, brass lamps, bookshelves and a star lattice window"></td>
  </tr>
</table>

Everything on this page was made by the skill from [one file](./examples/book-house/project.json). No picture here comes from an image generator. [Watch the film it made](./examples/book-house/film.mp4) (44 s), or open the [sheets](./examples/book-house/sheets.pdf), the [room schedule](./examples/book-house/program.pdf) and the [board](./examples/book-house/board.pdf).

## Install

**Claude Code**, as a plugin:

```text
/plugin marketplace add nyxon-tech/arch-craft
/plugin install arch-craft@nyxon-arch
```

**Any agent that reads Agent Skills**, with the [`skills`](https://github.com/vercel-labs/skills) CLI:

```bash
npx skills add nyxon-tech/arch-craft
```

**By hand**: copy `skills/arch-craft` into your agent's skills folder, for example `~/.claude/skills/arch-craft`.

Then start a new session. The first time you use the skill, the agent asks to install four Python packages (`shapely`, `ezdxf`, `pypdf`, `openpyxl`) and two npm packages (`three`, `mp4-muxer`).

You need Python 3.10 or newer, Node.js 22 or newer, and Chrome or Edge. No CAD program, no Blender, no ffmpeg and no API key.

## What to send

> Put axes and columns on these three plans, steel structure, one sheet each. Then make a film of the inside. Student: …, professor: …, A2, Persian.

The more of this you send at the start, the fewer questions come back:

1. the plan, with its scale or one known dimension
2. floor levels or a section
3. north and the side of the entrance
4. steel or concrete, if you want columns
5. names for the title block, language and paper size
6. what you want: plans, room schedule, columns, board, renders, film, CAD and 3D files
7. a sample, if the result must look like one

If you have only an idea, give the plot size and the rooms. The agent proposes a plan.

## How it works

| Step | Command | Result |
| --- | --- | --- |
| Read a CAD PDF | `pdfvec.py plan.pdf --scale 200` | real lines in metres, likely walls |
| Check | `arch.py check project.json` | errors and warnings, each with its place |
| Axes and columns | `arch.py suggest project.json --write` | a first grid, columns that stack |
| Sheets | `arch.py sheets project.json` | PDF, previews, one DXF per sheet |
| Room schedule | `arch.py program project.json` | counts and net areas, PDF and XLSX |
| Pictures | `studio.mjs views project.json` | the cameras you named |
| Film | `studio.mjs film project.json` | MP4 with title, captions, end card |
| Models | `studio.mjs export project.json` | GLB, OBJ, textures |
| Board | `arch.py board project.json` | A2 PDF |

The agent runs these for you; they also work by hand. The format is in [`project-format.md`](./skills/arch-craft/references/project-format.md).

The smallest complete project:

```json
{"title": "Cabin", "lang": "en", "storeys": [{
  "level": 0, "height": 3,
  "walls": [{"path": [[0, 0], [5, 0], [5, 4], [0, 4]], "closed": true}],
  "openings": [{"type": "door", "at": [2, 0]}, {"type": "window", "at": [5, 2]}],
  "rooms": [{"name": "Room", "at": [2, 2]}]}]}
```

## Limits

- **Not engineering.** Column positions follow common practice and column sizes are placeholders. A structural engineer has to calculate them.
- **Not a permit set.** The default rules are common Iranian guidance from secondary sources. Compare them with the code for your site, and change them in the project file.
- **No native DWG or MAX.** AutoCAD opens the DXF and saves DWG. 3ds Max imports the OBJ.
- **Shapes.** Straight walls at any angle and flat roofs. Draw a curved wall as short segments. Domes and pitched roofs are not supported.
- **Renders** are clean architectural pictures with soft light, not photographs.
- **Platforms.** Tested on Windows 11 with Chrome. The macOS and Linux paths are written but have not been run.

What was tested, and what failed on the way, is in [`docs/TESTING.md`](./docs/TESTING.md).

## Works well with

- [image-craft](https://github.com/nyxon-tech/image-craft) for mood pictures and board backgrounds
- [nyxon-video-skill](https://github.com/nyxon-tech/nyxon-video-skill) for music, titles and social cuts of the film

## Credits

[three.js](https://threejs.org), [mp4-muxer](https://github.com/Vanilagy/mp4-muxer), [Shapely](https://shapely.readthedocs.io), [ezdxf](https://ezdxf.mozman.at), [pypdf](https://pypdf.readthedocs.io) and [openpyxl](https://openpyxl.readthedocs.io). The [Vazirmatn](https://github.com/rastikerdar/vazirmatn) font is included under the [SIL Open Font License](./skills/arch-craft/assets/fonts/OFL.txt).

## Licence

[MIT](./LICENSE)
