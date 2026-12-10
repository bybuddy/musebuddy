# bitboard_single

single-direction big-int BFS (avail-XOR, 6-op expansion)

- Runs: replaces `main.py` with a full stdlib-only program of this scheme.
- Correctness: practice `p1-practice` byte-exact, 400-maze fuzz clean (vs reference BFS).
- Practice solve (Python 3.12, this dev machine): **~3569 µs** for the 40 mazes.
