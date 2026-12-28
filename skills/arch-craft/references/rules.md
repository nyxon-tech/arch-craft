# Design rules used by `check`

These numbers are common Iranian guidance, gathered from secondary web sources in December 2026. They are a sensible default, **not the legal text**. Before a real submission, compare them with the National Building Regulations (Part 3 fire, Part 4 general requirements, Part 15 lifts), the accessibility code and the rules of the municipality. For another country, put that country's numbers under `rules` in `project.json`.

| Key | Default | Meaning |
| --- | --- | --- |
| `ramp_slopes` | `[[3, .08], [5, .07], [8, .06], [9, .05]]` | steepest slope for a run up to this length (m); longer runs need a landing |
| `ramp_width` | 1.2 | clear width |
| `ramp_landing` | 1.5 | landing, both ways |
| `riser_max` | 0.17 | |
| `tread_min` | 0.30 | |
| `two_r_t` | `[0.60, 0.65]` | 2 risers + 1 tread |
| `stair_run_max` | 12 | risers in one flight |
| `stair_width` | 1.1 | |
| `door_min` | 0.9 | |
| `entrance_min` | 1.0 | |
| `span_max` | 8.0 | column spacing before a warning |
| `accessible` | true | steps need a ramp, upper storeys need a lift |
| `lift` | true | set to false for a private house without a lift; the ramp rule stays |

Not checked by the script, so look yourself:

- two pieces of furniture on the same spot, and passage widths between them;
- ramp handrails at 85 and 60 cm on both sides, a kerb of at least 5 cm;
- guards 110 cm high (90 on stairs inside), gaps up to 11 cm;
- a 1.5 m turning circle in the accessible toilet, a lift cabin of at least 1.1 × 1.4 m;
- accessible parking 3.5 × 5 m near a step-free entrance (2 spaces for 26 to 50 cars), a 3.5 × 12 m drop-off;
- escape distance, a second exit from large halls, daylight and ventilation of rooms;
- setbacks, site coverage and height limits of the plot.

## Working out an entrance

Rise ÷ 0.15 gives the steps. For the ramp, take the rise and find the shortest legal run:

| Rise | Ramp |
| --- | --- |
| up to 0.24 m | one run, 8 %, up to 3 m |
| up to 0.35 m | one run, 7 %, up to 5 m |
| up to 0.48 m | one run, 6 %, up to 8 m |
| 0.60 m | two runs of 6 m at 5 % with a 1.5 m landing |
| 0.90 m | two runs of 9 m at 5 % with a 1.5 m landing |

## Sources

Ramps and accessibility: eshel59.blogfa.com/post/73, hamyarnazer.com. Stairs: noavarpub.com. Guards: ramanwin.com. Parking: 23gane.com, ahanjam.com.
