# Axes and columns

An axis plan shows the grid with bubbles and two rows of dimensions: bay by bay, then overall. A column plan adds the columns, their types and the main beams. Make one of each **per storey**.

## Method

1. Take the outer walls and the walls that repeat on every storey. Their centrelines are the candidate axes.
2. Letters run along x, numbers along y. Skip I, O and Q. One grid serves the whole building; a storey shows only the axes it uses.
3. Put columns where axes meet inside a wall, and at every outer corner. 4 to 8 m between columns is economical in steel and concrete.
4. Start from the **top** storey if it is the smallest: its columns must reach the ground.
5. Move a column along its axis before you move the axis. Rename nothing that the user already named.
6. A wing at an angle gets its own axes (W1, W2 …) and its own dimensions. The tool draws straight axes only; place rotated columns with `rot`, and say in the notes that the wing has a local grid.

## Then look for

- a column in a door, in the swing of a door, in a window or in the middle of a room;
- a column that starts on a beam: mark it `"planted": true` and tell the engineer about the transfer beam;
- halls without inner columns: spans over 8 to 10 m need a truss or a plate girder;
- buildings longer than about 40 to 50 m: ask the engineer about an expansion joint;
- columns on both sides of the stair and the lift.

`suggest` handles straight grids. It ignores walls thinner than 18 cm and axes with less than 4 m of wall. Change the smallest bay with `--min-bay`. It lists every crossing it skipped and why; often moving a window by half a metre brings the column back.

Column sizes on the sheet are placeholders for a person to calculate. Say that every time.
