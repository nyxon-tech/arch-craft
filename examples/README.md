# Examples

## book-house

A two-storey neighbourhood library, invented for this repository. Persian, A2.

| File | Made with |
| --- | --- |
| [`project.json`](./book-house/project.json) | written by hand (the same file as `references/example.json` in the skill); `grid` and `columns` by `arch.py suggest --write` |
| [`sheets.pdf`](./book-house/sheets.pdf) | `arch.py sheets`: site plan, 2 plans, 2 sections, 4 elevations, 2 axis plans, 2 column plans |
| [`program.pdf`](./book-house/program.pdf) | `arch.py program`: room schedule with counts and net areas |
| [`board.pdf`](./book-house/board.pdf) | `studio.mjs views`, then `arch.py board` |
| [`film.mp4`](./book-house/film.mp4) | `studio.mjs film --size 1280x720 --mbps 2.6 --workers 2` |

Build all of it again into `examples/book-house/out`:

```bash
cd examples/book-house
python ../../skills/arch-craft/scripts/arch.py check  project.json
python ../../skills/arch-craft/scripts/arch.py sheets project.json
python ../../skills/arch-craft/scripts/arch.py program project.json
node   ../../skills/arch-craft/scripts/studio.mjs views project.json
python ../../skills/arch-craft/scripts/arch.py board  project.json
node   ../../skills/arch-craft/scripts/studio.mjs film project.json
```
