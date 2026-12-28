# Troubleshooting

| Message or symptom | Cause and cure |
| --- | --- |
| `Missing Python package` | `python -m pip install shapely ezdxf pypdf` in the Python that runs the script; set `PYTHON` for the studio |
| `Missing packages. Run: npm install` | run it with the path it prints |
| `Chrome or Edge was not found` | set `CHROME_PATH` to the executable |
| `the room was not found` | its `at` point is in a wall or outside; move it |
| `shares one open space` | no wall between two rooms; give both a `poly` |
| a window is on the wrong wall | `at` snaps to the nearest centreline; put the point on the wall |
| door opens the wrong way | `flip` changes the side, `swing: "R"` the hinge |
| gap at a wall corner | the paths do not end on each other's centreline |
| black or very dark indoor view | `inside` is missing, or the eye is in a wall |
| a wall fills the picture | the camera is behind it; move the eye at least 0.6 m into the room |
| film render is slow | lower `--samples` or `--size`; `info` shows the effect; close other 3D programs |
| `only N of M frames were encoded` | the graphics driver stopped; run again with `--workers 1` |
| Persian text looks broken in AutoCAD | the DXF text style uses Arial; choose a font with Persian letters in the ARCH style |
| the drawing does not fit | a larger `paper`, or remove far `roads` and `objects` |
