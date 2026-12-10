# contraction_plain

corridor contraction (deg!=2 nodes) + Dijkstra, per-cell walk build

- Runs: replaces `main.py` with a full stdlib-only program of this scheme.
- Correctness: practice `p1-practice` byte-exact, 400-maze fuzz clean (vs reference BFS).
- Practice solve (Python 3.12, this dev machine): **~67659 µs** for the 40 mazes.
