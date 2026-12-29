# project.json

A complete project is in [example.json](example.json). Metres. `x` to the right, `y` up, `z` height; level 0 is the ground floor. Any item may be left out unless marked **required**. Unknown furniture or opening types stop with a message that lists the known ones.

## Top level

| Key | Meaning |
| --- | --- |
| `title`, `subtitle`, `organisation`, `date` | title block, film cards, board |
| `credits` | `[["Student", "…"], ["Professor", "…"]]`, shown in that order |
| `lang` | `"fa"` (right-to-left, Persian digits) or `"en"` |
| `paper` | `A3`, `A2` (default), `A1`, `A0`, landscape |
| `scale` | fixed plan scale such as `100`; without it the largest standard scale that fits |
| `north` | angle of north on the plan: 90 is up, 0 is right |
| `theme` | `{"primary": "#23483f", "paper": "#fbf7ee", "materials": {"facade": "#c9b48f"}}` |
| `parapet` | height above the roof, default 0.9 |
| `rules` | overrides for [rules.md](rules.md), for example `{"span_max": 9}` |
| `grid` | `{"x": {"A": 0, "B": 6}, "y": {"1": 0, "2": 6}}` |
| `columnTypes` | `{"C1": {"w": 0.35, "d": 0.35, "label": "HSS 350×350×16", "round": false}}` |
| `sections` | `[{"name": "A-A", "a": [x, y], "b": [x, y], "look": "right"}]`; looks to the left of a→b unless `"right"` |
| `elevations` | any of `south east north west`, in plan axes (`south` is the side at the bottom of the plan) |
| `elevationNames` | `{"south": "main (entrance)"}` when north is not up |
| `views`, `film` | cameras, see [film.md](film.md) |
| `board` | `{"hero": "street", "renders": ["dusk", "path/to/picture.jpg"], "facts": [["Area", "376 m²"]]}`; the hero is cropped to about 3.5:1, so keep the building in the middle half of the picture height |

## Storey (`storeys`, **required**, bottom to top)

`name`, `level` (**required**), `height` (**required**, floor to floor), `slab` (0.3).

- `walls`: `{"path": [[x, y], …], "t": 0.2, "closed": false}`. The path is the **centreline**. Joints are cleaned by themselves.
- `outline`: polygon of the floor. Without it, the outer edge of the walls.
- `voids`: polygons cut out of this floor (a hall open to below).
- `openings`: `{"type": "door", "at": [x, y], "w": 1.0, "h": 2.2, "sill": 0}`. `at` snaps to the nearest wall.
  - `door`: opens to the left of the wall as you walk along its `path`, with the hinge nearer the start of the path. `flip` opens to the right, `swing: "R"` moves the hinge to the other end; `swing` can also be `"slide"` or `"none"`, `double`, `glass`, `entrance` (stricter width), `minor` (skips the width rule).
  - `window` (1.5 × 1.5, sill 0.9), `curtain` (3.0 × 2.8, sill 0.1), `opening` (no leaf). `screen: true` adds a lattice outside.
- `rooms`: `{"name": "…", "at": [x, y], "floor": "stone|oak|carpet"}`. The area is measured from the walls around `at`. Add `poly` when several rooms share one open space, `label` to move the text, `zone` to group it in the room schedule ("Education", "اداری"). `arch.py program` counts names that differ only by a last number as one kind of space, and lists rooms that are mostly a stair or lift apart; `"shared": true` or `false` overrides that.
- `columns`: `{"at": [x, y], "type": "C1", "rot": 0, "planted": false}`; `suggest --write` fills these in.
- `stairs`: `{"kind": "dogleg", "at": [x, y], "rot": 0, "n": 24, "w": 1.2, "tread": 0.3, "gap": 0.2}`. `at` is the lower left corner of the first step, walking towards +y before `rot`. `straight` puts a landing after `maxrun` (12) risers. Size: dogleg is `2w + gap` by `(n/2 − 1) × tread + w`. It climbs from this storey to the next. Keep it between the wall **faces**, not the centrelines. The hole in the slab above is cut by itself; do not add a void for it.
- `lifts`: `{"at": [x, y], "w": 1.8, "d": 1.8}`, lower left corner of the shaft.
- `furniture`: `{"kind": "sofa", "at": [x, y], "rot": 0, "w": 2.4}`. `at` is the centre; the back faces +y before `rot`.

## Furniture kinds

`sofa` `armchair` `bench` `chair` `coffee` `table` (`seats`) `roundtable` (`seats`) `desk` `bed` `wardrobe` `shelf` (`h`) `counter` `kitchen` `wc` `basin` `piano` `vitrine` `screen` `art` `rug` `seats` (`rows`, `cols`: an auditorium block with a centre aisle) `stage` `plant` `pendant` (`z`, `drop`) `tree` (`h`) `shrub` `car` `pool` `box` (`z`, `h`, `m`)

`kitchen` has wall cabinets above the counter, so put a low window (sill 1.0, height 0.5) or none behind it. `w` and `d` change the size, `lift` raises an item. `box` with a material covers what is missing. Materials: `facade plaster ceiling stone oak wood carpet fabric fabric2 rug frame dark steel accent mirror column step paving asphalt grass roof plinth white leaf bark pot car water books art screen lattice glow glass`.

## Site (`site`)

- `level`: ground level, for example −0.45. Rise to the entrance = level of the first storey − this.
- `steps`: a list of straight stairs from the ground to the first storey: `[{"at": [x, y], "w": 3.6, "n": 3, "tread": 0.33}]`. `n` counts risers, so there are `n − 1` treads and the last riser is the edge of the platform or floor: start the stair `(n − 1) × tread` away from it. `z0` and `z1` set other levels.
- `platforms`: `{"poly": […], "z": 0}`.
- `ramps`: `{"w": 1.5, "runs": [{"a": [x, y], "b": [x, y], "z0": -0.45, "z1": 0}], "landings": [{"poly": […], "z": -0.2}]}`. `a` and `b` are on the centreline.
- `paving`, `roads`, `lawn`: lists of polygons. `boundary`: the plot. `objects`: furniture kinds placed outside.
