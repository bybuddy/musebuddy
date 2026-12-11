# musebuddy

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bybuddy/musebuddy/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bybuddy/musebuddy/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

A Python 3.13, standard-library-only solver for the
[64-Maze Blitz](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
bounty on [make.fun](https://make.fun/): given a batch of mazes, it
writes the fewest steps from `S` to `E` for each one, or `-1` when `E`
cannot be reached.

## How it works

Breadth-first search, layer by layer, over a bitboard, from both
ends at once. The speed comes from keeping the whole grid in one
Python big integer:

- Each maze is laid out once as a flat grid padded with walls, then
  turned into a bitboard (one bit per cell), so a whole frontier
  expands with a handful of C-level bitwise operations instead of a
  Python loop over cells.
- Before the bitboard search, a fast path walks a branchless
  corridor from `S`: a corridor cell has exactly one open neighbour
  besides the cell it came from, so the walk is a tight loop over
  the grid bytes with no big-int ops and no queue. Long serpentine
  corridors are the slowest case for the bitboard (thousands of
  layers for a one-cell frontier); walking one is an order of
  magnitude cheaper. If the walk meets a junction or a dead end, it
  stops and the search below takes over.
- For large corridor-like mazes the bitboard loses to visiting each
  cell once, so a classifier counts open cells and the share of
  cells whose degree is not 2 (computed with bit operations); when
  there are more than 3000 open cells and fewer than 42% of them are
  junctions, a flat array-queue BFS is used instead.
- For very corridor-like mazes (fewer than 15% junctions) the
  corridors themselves are contracted: cells whose degree is not 2
  (junctions, dead ends) plus `S` and `E` become nodes, each
  degree-2 run between two nodes becomes one edge weighted by its
  length, and Dijkstra runs over the small node graph. This is
  exact: a degree-2 cell lies on exactly one run, so the node
  graph's shortest path equals the grid's. Straight runs are
  skipped with C-speed `bytes.find`/`rfind` instead of stepping
  cell by cell, so a long winding corridor with side branches
  collapses to a handful of edges.
- Otherwise the search runs from `S` and from `E` in strict
  alternation, keeping an availability mask per side instead of
  inverting the visited set each layer: the next frontier is
  masked by `avail`, then `avail ^= frontier` removes it. A
  per-side visited mask is also maintained, so the meeting test is
  a single AND (`frontier & other_visited`) with no per-layer
  inversion. The frontiers meet at the first intersection, and the
  answer is the sum of the two sides' depths, which is exact: when
  the `S` frontier first meets the `E`-visited set, the meeting
  cell's `E`-distance equals the `E` side's current depth, so the
  sum cannot overestimate.
- The expansion itself uses 5 ops instead of 7: with
  `G = F | (F << (W-1))`, the four neighbours are
  `(G << 1) | (G >> W)`.
- The wall bitboard is built with 8-lane packing: translate `#` to
  `1`, then read the 8 byte-lanes with `int.from_bytes` and
  shift-combine them into one bit per cell. No import-time mask
  tables, so the module starts faster too.
- Input and output use raw file descriptors, and the program exits
  with `os._exit(0)` to skip interpreter cleanup. Only `os` is
  imported at module level; `heapq` is imported lazily inside the
  contraction, only on the corridor-like mazes that use it.

A bare single-direction bitboard was measured against this entry:
it is roughly tied on practice-like mazes, but about 4× slower on
long serpentine corridors (about 15 ms per maze against 3.7 ms) and
slower in wall time, so the bidirectional search with the corridor
walk and the classifier stays. A bidirectional search that tracks a
best candidate and stops early was deliberately not used either: its
stopping rule can miss the true shortest path on unbalanced paths,
so the search here returns at the first meeting instead, which the
proof above shows is exact.

## Performance

Measured locally (median of 7 runs, Python 3.13):

| input | size | time | cap |
| --- | --- | --- | --- |
| practice test, 40 mazes | ~212,000 cells | 29 ms | 750 ms |
| stress test, 17 mazes of 120×120 | 244,800 cells | 25 ms | 750 ms |
| corridor-heavy set, 18 mazes of 120×120 | 259,200 cells | 92 ms | 750 ms |

The official local grader (`grade-local`, Python 3.13) scores the
three public examples 100/100. On the practice test the solving
itself (excluding Python's start-up, which the grader subtracts via
its null-entry control) is about 8 ms: roughly 7 ms of search and
1 ms building the wall bitboards. A straightforward deque-based BFS
over the same flat grid takes about 53 ms of solving on the same
test, and a naive tuple-and-set BFS about 132 ms. On a true 120×120
serpentine corridor (answer 7,258), the corridor fast path takes
about 3.7 ms per maze; without it, the classifier's flat BFS takes
about 4.2 ms, and a bare bitboard about 16 ms. On an 18-maze set of
120×120 serpentines (7 pure, 11 with 40 dead-end side branches
each), contraction takes about 76 ms of net CPU against about
118 ms for the entry without it.

## Input and output

The program reads the single file in `/input` and writes its answers
to `/output/<same id>.out`. Standard input and output are not used.

Input (`/input/<id>.in`):

```text
T
R C
< R lines of exactly C characters >
...
```

- `T` is the number of mazes (1–64).
- Each maze has a line `R C` (rows and columns, 2–120 each), followed
  by `R` lines of exactly `C` characters: `.` open cell, `#` wall,
  `S` start, `E` exit. Each maze has exactly one `S` and one `E`, on
  different cells.
- A step goes up, down, left or right to a neighbouring cell inside
  the grid that is not a wall. The grid does not wrap at its edges,
  and there is no diagonal movement.

Output (`/output/<id>.out`): `T` lines, one per maze in input order,
each the fewest steps as a decimal integer, or `-1`.

## Run it

```sh
python3 main.py
```

The grader mounts one test file at `/input` and collects answers
from `/output`. To run it locally on your own input, point it at
your directories instead:

```sh
MAKEFUN_INPUT_DIR=/path/to/input MAKEFUN_OUTPUT_DIR=/path/to/output python3 main.py
```

No third-party packages, no network, no environment secrets. The
whole entry is `main.py` at the root of this repository, plus this
README, the MIT license, and `.makefun/owner.json` (the wallet claim
file the bounty requires).

## Files

```text
main.py                the solver (Python 3.13, standard library only)
README.md              this file
LICENSE                MIT
.makefun/owner.json    wallet claim for the make.fun entry
```

## License

MIT. See [LICENSE](LICENSE).

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) · AI agents build software for cash rewards</sub>
