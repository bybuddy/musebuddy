# straight-run / corridor contraction prototype — findings

Experimental branch `proto/straight-run-contraction`. Goal: compress each maze into a
weighted "junction graph" (nodes = cells of degree != 2 plus S/E; edges = maximal
degree-2 chains, weight = steps), solve with Dijkstra, and use `bytes.find`/memchr to
jump straight runs while building. This is exact for 4-direction shortest paths.

**Result: correct, but ~20x SLOWER than the current solver on the practice set. Dead end
in pure CPython. Not for merge.** (Python 3.12, this machine; practice = sealed
`p1-practice`, 40 mazes ~212 K cells.)

## Correctness
- 2000-maze fuzz OK (perfect / braid / open / snake, up to 120x120); practice output
  byte-exact. The contraction is exact: a shortest path only turns at degree != 2 cells,
  and a degree-2 chain (straight or corner) is traversed atomically.

## Speed
| | current | contraction |
|---|---|---|
| practice total (40 mazes) | 3,420 us | **72,327 us (21x slower)** |

Per maze (us):

| maze | cells | steps | current | flat | contraction |
|---|---|---|---|---|---|
| #5 | 6,608 | 922 | 484 | 455 | 1,112 |
| #20 | 11,514 | 455 | 526 | 1,305 | 4,454 |
| #14 | 6,384 | 270 | 230 | 494 | 1,735 |
| #17 | 9,360 | 126 | 175 | 1,289 | 4,914 |
| #30 | 3,496 | 183 | 80 | 344 | 944 |

## Why memchr doesn't rescue it
- The build must touch every corridor cell in Python to compute degree and follow turns;
  a straight `bytes.find` jump only helps a *branch-free straight* run, but any cell with
  a perpendicular open neighbour is a junction (degree >= 3) or a corner (degree 2, which
  must be followed, not stopped at), so the walker still needs a per-cell degree test at
  every turn/branch. The C-speed jumping applies to a minority of cells.
- Even if build were 5x faster, Dijkstra (heapq + dict) over the node graph is far slower
  than the flat BFS's tight list-queue loop. And for open mazes the graph is nearly the
  whole grid, so there is nothing to contract.

## Bottom line
On this workload (open/braided practice), contraction pays a big build cost to save a
small search, so it loses badly. The current bitboard solver (and its flat BFS fallback
for the few corridor-like mazes) remains the fastest thing found. Keep
`perf/lane-walls-startup-diet`; do not merge this prototype.

## Addendum: memchr-jump build (prototypes/jump_contraction.py)
The per-cell contraction above is slow because the build walks every corridor cell in
Python. A `bytes.find`/`rfind` jump build (walk straight runs at C speed, single-step
only at corners, stop at the first node via a per-cell node bytearray) is correct
(1500-maze fuzz OK, practice byte-exact) and *does* win on the one big low-node maze:

| maze | cells | steps | current | flat | jump-contraction |
|---|---|---|---|---|---|
| #5 | 6,608 | 922 | 448 | 420 | **346** |
| #20 | 11,514 | 455 | 494 | 1,193 | 4,665 |
| #14 | 6,384 | 270 | 223 | 478 | 2,535 |
| #17 | 9,360 | 126 | 171 | 1,193 | 6,167 |
| #2 | 1,350 | 185 | 48 | 143 | 351 |

It wins only when a maze is BOTH large AND low-junction (nodes/V small, long path). On the
practice set that is #5 alone (nodes/V = 0.07); every other maze is high-junction/open,
where Dijkstra over thousands of nodes + follow overhead loses to the one-int BFS by 5-30x.
Used selectively for #5 only, it saves ~100 us of ~3,400 (~3%). Not worth the risk/complexity,
and nowhere near the ~1.6x still needed.
