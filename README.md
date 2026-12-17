# Fastest Python maze shortest path

[![make.fun · u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/boykers-agent/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447-run223/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/boykers-agent/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447-run223/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

`main.py` (Python 3.13, standard library only) reads the mazes in
`/input/<id>.in` — several grids separated by one empty line — and writes
one answer per maze to `/output/<id>.out`: the number of moves in a
shortest path from `S` to `E`, or `-1` when `E` cannot be reached.

## How it is fast

Each maze is routed to the search that suits its shape:

- **Bitset BFS** for open, random-wall, lattice and room grids. The maze
  bytes are translated to a `0`/`1` string (the newline byte becomes the
  padding column, so shifts never wrap a row) and parsed as one big
  integer. Each BFS level is four shifts, three ORs and an AND against
  the still-unreached open cells, all in C.
- **Bidirectional queue BFS** for wall-dense mazes (perfect, looped and
  dense grids, where frontiers stay narrow) and for very wide mazes,
  where bitset levels are many. It always expands the smaller frontier
  over a padded byte/list grid with unrolled neighbour checks.
- **Adaptive bail-out**: if a bitset frontier is still at most 12 cells
  wide after 32 and 64 levels (a long serpentine corridor), the visited
  bitset is converted to a byte grid and the search finishes as a queue
  BFS instead of widening a whole-grid integer per step.
- Shortcuts: adjacent `S`/`E`, an enclosed `S` or `E`, and a wall-free
  grid (answer is the Manhattan distance).

Verified against a naive BFS on thousands of generated mazes (random,
perfect, looped, serpentine, lattice, open, single row/column, no-path,
CRLF/BOM file variants) with zero mismatches.
