# Views and film

Cameras use plan coordinates: `[x, y, z]`, z above level 0. Eye level is the storey level + 1.6.

## Views

```json
"views": [
 {"name": "street", "eye": [18.5, -16.5, 2.4], "look": [9.6, 2, 2.7], "fov": 50, "mood": "day"},
 {"name": "hall", "inside": 0, "eye": [7, 1, 1.6], "look": [17, 4, 1.2]}
]
```

`mood`: `day`, `evening`, `dusk`. `inside`: the storey index; it turns on room light and must be set for every indoor camera. `exposure` brightens or darkens one view (1 is neutral).

## Shots

```json
"film": {"shots": [
 {"kind": "orbit", "d": 7, "a": [-128, -62], "r": [27, 23], "h": [11, 7.5], "caption": "Overview"},
 {"kind": "path", "d": 6, "eye": [[25, -3, 1.4], [17, -5, 1.9]], "look": [[14, -1, 0.6], [10, 0, 1.4]], "caption": "Ramp"},
 {"kind": "model", "storey": 0, "d": 5, "caption": "Ground floor"},
 {"kind": "path", "inside": 0, "d": 5, "eye": [[7, 1, 1.6], [9.4, 1.2, 1.6]], "look": [[17, 4, 1.2]]}
]}
```

- `orbit`: circles `c` (default: the building) from angle `a[0]` to `a[1]` in degrees, distance `r`, height `h`.
- `path`: a smooth curve through the `eye` points, looking along the `look` points.
- `model`: the storey cut open from above, with room names (rooms under 6 m² have no label; `"labels": false` hides all).
- Shots cross-fade for 0.8 s, which is included in `d`. Title and end cards come from the project; `"title": false` drops them.

## What makes a tour good

- Start wide, come down to the entrance, show the ramp, then the cut-open plan, then the rooms in walking order, and end on the building at dusk.
- 5 to 7 s per shot. Indoors, move 1 to 3 m per shot and turn slowly; fast turns smear.
- Keep the camera 0.6 m from walls and furniture, and do not pass through closed walls. Doors stand open.
- Indoors keep the look point at 1.1 to 1.4 m so that floor and ceiling both show.
- Exterior and interior can be two films: two copies of the project file with different `film` blocks and `--out` folders.

## Quality and time

| | samples | size |
| --- | --- | --- |
| checking cameras | 8 | 960x540 |
| film | 16 | 1920x1080 |
| still | 64 | 2560x1440 or 3840x2160 |

`info` measures the time per frame on this machine. `--workers 2` helps on a strong graphics card; more rarely does. Each frame averages many slightly moved suns and lamps, which is where the soft shadows come from, so more samples mean smoother light.
