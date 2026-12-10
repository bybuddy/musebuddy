# two-wave / rebased-window prototype — findings

Experimental branch `proto/two-wave-window`. Goal: cut solve time by (a) rebasing the
working integers to a sliding window so they span only the frontier's spread, and
(b) running the S and E waves inside one integer so one expansion advances both.

**Result: correct, but not faster than the current bidirectional solver on this
workload. Not for merge.** Python 3.12 measurements (this dev machine), practice set =
the sealed `p1-practice` (40 mazes, ~212 K cells).

## 1. Single-direction rebased window (`window_single`)
Correct: 2000-maze fuzz OK (perfect/braid/open/snake, sizes up to 120×120), practice
output byte-exact. But slower, because single-direction needs ~2× the layers of a
bidirectional search:

| maze | current | flat | window |
|---|---|---|---|
| #5 (922 steps, corridor-ish) | 505 µs | 472 µs | 545 µs |
| #14 (270) | 246 | 528 | 385 |
| #20 (455) | 570 | 1324 | 616 |
| practice total | 3727 | — | 5165 |

## 2. Two-wave in one integer (one expansion, then split)
Placing S in bits `[0,N)` and E in `[N+W+2, 2N+W+2)` lets one 4-neighbour expansion
advance both waves. Micro-cost of one iteration (expand + split back into the two
sides), vs the current two separate N-bit expansions:

| board | current (2×N-bit expand) | two-wave (1×2N-bit expand + split) | speedup |
|---|---|---|---|
| N=7000 bits | 1.890 µs | 1.757 µs | 1.08× |
| N=14640 bits (120×120) | 2.951 µs | 3.242 µs | **0.91×** |

The combined-int expansion is ~10–20% cheaper, but splitting the result back into the
two sides each iteration is O(2N) and eats it — net worse at the size that matters.

## 3. Why exact rebased-window bidirectional can't win here
A bidirectional search needs a shared coordinate to test the meeting, and the two
frontiers sit at opposite ends of the board, so any shared frame spans the whole gap
(~the board). Windowing each side separately doesn't work either: the amount of work
per layer is already localised *per side* by bidirectional expansion, and the
E-side visited set that the meeting test needs spans from its frontier back to `E`
(~full board). So the limb savings that "min-limb" implies don't materialise on an
open/braided practice set. (An incorrect window that silently drops unvisited cells
looks 2–52× faster but is wrong — reproduced 187/800 wrong in an earlier variant.)

## Recommendation
Keep the current solver; merge `perf/lane-walls-startup-diet` (8-lane walls, ~1.13×
solve, byte-exact, 2000-fuzz clean). The remaining large win, if any, is a **C-level
corridor/straight-run contraction** (memchr-style `bytes.find` jumps on straight runs
into a weighted junction graph), not a bit-int window.
