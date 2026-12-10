# bitboard_5op

bidirectional big-int BFS, 6-op 4-neighbour identity + visited-mask meet

- Runs: replaces `main.py` with a full stdlib-only program of this scheme.
- Correctness: practice `p1-practice` byte-exact, 400-maze fuzz clean (vs reference BFS).
- Practice solve (Python 3.12, this dev machine): **~3543 µs** for the 40 mazes.
