---
name: arch-craft
description: >-
  Draw and present buildings. From one data file (project.json) it makes furnished plans, axis and column plans (آکس‌بندی و ستون‌گذاری), sections, elevations, a site plan, titled A3 to A0 PDF sheets, a room schedule with counts and net areas (برنامه‌ی فیزیکی، جدول فضاها), layered DXF files for AutoCAD, daylight and dusk renders, an exterior and interior walkthrough film (MP4), GLB and OBJ models for 3ds Max or Blender, and a one-page presentation board (شیت‌بندی، پوستر، بروشور معماری). It checks ramps, stairs, doors, columns and levels against design rules. Use it when someone wants a floor plan, wants a plan traced from a PDF, photo or sketch, wants columns or grid axes placed, needs a ramp or stair worked out, asks for an architectural render, animation or tour (پلان، نقشه‌کشی، برش، نما، رندر، انیمیشن معماری، فیلم سه‌بعدی ساختمان), or has an architecture assignment to hand in, in Persian or English. Not a structural calculation, not a permit set, and not for mechanical parts.
license: MIT
compatibility: Needs Python 3.10+ with shapely and ezdxf (pypdf to read PDF plans), Node.js 22+, and Chrome or Edge. Tested on Windows 11.
metadata:
  author: nyxon-tech
  version: "1.1.0"
---

# Arch Craft

You describe the building once, in `project.json`, in metres. Scripts derive every output from it, so the plan, the section, the DXF, the render and the film cannot disagree. When something is wrong in an output, fix `project.json` and run again. Never retouch an output.

`<skill>` below is the absolute path of the folder holding this file.

## Language · زبان

Answer in the user's language, and translate findings of `check` for them. `"lang": "fa"` or `"en"` sets the language of sheets, captions and board; when someone wants both, make two project files and two `--out` folders.

این مهارت دوزبانه است. اگر کاربر فارسی می‌نویسد، پرسش‌ها، گزارش و نتیجه‌ی کنترل را به فارسی ساده بنویس، `"lang": "fa"` بگذار، نام فضاها را فارسی بنویس و این اصطلاح‌ها را به کار ببر: آکس‌بندی، ستون‌گذاری، برش، نما، تراز، پاگرد، زیربنا، برنامه‌ی فیزیکی، شیت‌بندی.

## Set up once

```bash
python -m pip install shapely ezdxf pypdf openpyxl
npm install --prefix "<skill>"
```

Ask before installing anything. Chrome or Edge is found by itself; `CHROME_PATH` and `PYTHON` override the search.

## 1. Separate the jobs

People often send several things at once: a plan to put columns on, a sample board to imitate, photos of a facade. List them back as separate jobs, each with its own folder and its own `project.json`, and do not carry content from one into another unless asked.

Then collect what the job needs. Ask in one message, only for what is missing and changes the result:

| Needed | If it is missing |
| --- | --- |
| Plan with real dimensions or a scale | ask; one known length is enough to scale a photo |
| Storey levels or floor-to-floor heights | read them from a section; otherwise propose 3.6 m for public buildings, 3.2 m for homes |
| North, and which side is the entrance | ask |
| Structure: steel or concrete | ask only when columns are part of the job |
| Room names | propose them from the furniture and say so |
| Names for the title block, language, paper size | ask once; default to the user's language and A2 |
| Which deliverables | plan set, room schedule, columns, board, renders, film, model files |

## 2. Get the geometry

- **CAD-exported PDF**: `python "<skill>/scripts/pdfvec.py" plan.pdf --scale 200` gives the real lines in metres and the strongest wall coordinates.
- **Photo, scan or sketch**: read it at full size and trace the wall centrelines from the written dimensions.
- **Only a brief**: design it. Start from a grid of 5 to 8 m bays, put entrance, stair, lift and wet rooms first, then the rooms.

[references/tracing.md](references/tracing.md) has the method and the traps. Write `project.json` following [references/project-format.md](references/project-format.md). Start from the complete project in [references/example.json](references/example.json).

**Check the source against itself.** Add up dimension chains, compare levels between plan and section, compare names. Student drawings often contradict themselves. List every contradiction with the value you used and why; do not fix one silently.

## 3. Check, then draw

```bash
python "<skill>/scripts/arch.py" check   project.json
python "<skill>/scripts/arch.py" suggest project.json --write    # axes and columns; skip if the user has a grid
python "<skill>/scripts/arch.py" sheets  project.json            # out/sheets.pdf, previews, out/dxf/*.dxf
```

`check` exits with 1 while there are errors. Fix errors; for each warning, fix it or tell the user why it stays. The rules and where they come from are in [references/rules.md](references/rules.md). They are common guidance, not the code that applies to the site: say so when you hand over.

`suggest` is a first proposal. Read [references/columns.md](references/columns.md) and correct it by eye: columns belong in walls and corners, stack from storey to storey, and stay out of doors, windows and halls.

**Open every sheet preview yourself** (`out/sheets_N.png`), and zoom in on crops where text is dense. Look for labels over lines, a door that opens into furniture, a room nobody can enter, a missing stair or lift, dimensions that do not add up.

### Room schedule · برنامه‌ی فیزیکی

```bash
python "<skill>/scripts/arch.py" program project.json     # out/program.pdf, program.xlsx (.csv without openpyxl)
```

One line per kind of space: storey, count, net area of each, total, and a table that adds up to the gross area. Give rooms a `zone` first, so the lines are grouped. Where one open space holds several rooms (lobby and reception), draw a `poly` for each and tell the user where you put the border, because their areas depend on it. If you proposed the names, say so. Point out rooms that are small for their use.

## 4. Render and film

```bash
node "<skill>/scripts/studio.mjs" info   project.json     # shots, time per frame, estimated render time
node "<skill>/scripts/studio.mjs" stills project.json     # one frame from the middle of every shot
node "<skill>/scripts/studio.mjs" views  project.json     # the named views, high quality
node "<skill>/scripts/studio.mjs" film   project.json     # out/film.mp4
node "<skill>/scripts/studio.mjs" export project.json     # model.glb, model.obj + textures
```

Without a `film` block you get an automatic tour. For a real one, write the shots: [references/film.md](references/film.md). Look at `stills` and correct cameras before you start a film. Run the film in the background, and afterwards sample frames across its whole length.

For mood pictures beyond what the renderer gives, use an image generator if the user has one (NYXON's `image-craft` skill works with this one). Label such pictures as AI-made and never present them as views of the real plan. For titles, music, captions or social cuts of the finished film, `nyxon-video-skill` continues from `film.mp4`.

## 5. Board

```bash
python "<skill>/scripts/arch.py" board project.json       # out/board.pdf, A2 portrait; needs the views rendered
```

When the user sends a sample board, match that sample instead: keep its order, proportions, title style and colours, build it as an HTML page of `width × height` mm with one `.sh` element, and print it with `node "<skill>/scripts/pdf.mjs" board.html board.pdf 420 594 3`. The drawings to place in it are the SVGs inside `out/sheets.html`.

## 6. Hand over

Follow [references/delivery.md](references/delivery.md): one folder per job, files opened and verified, and a report (`arch.py report` writes the base of it) with areas, rules, contradictions and assumptions. Say plainly:

- column and beam sizes are an architect's proposal that a structural engineer has to calculate;
- there is no native `.dwg` or `.max` unless you really made one: DXF opens in AutoCAD and saves as DWG, OBJ and GLB import into 3ds Max;
- which pictures, if any, are AI-generated;
- what you could not check.

When something fails, see [references/troubleshooting.md](references/troubleshooting.md).

## Rules to keep

- Every set of steps gets a ramp or a lift beside it. Work the ramp out from the real rise; do not draw a symbolic one.
- Never put invented numbers on a drawing. A dimension is measured from the geometry or it is not there.
- Names, emails and photos of people stay on the user's machine; do not send them to an image generator.
- Keep the user's originals untouched.
