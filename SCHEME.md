# bitboard_bidi_2step

bidirectional big-int BFS, 2 layers per iteration

- Runs: replaces `main.py` with a full stdlib-only program of this scheme.
- Correctness: practice `p1-practice` byte-exact, 400-maze fuzz clean (vs reference BFS).
- Practice solve (Python 3.12, this dev machine): **~3618 µs** for the 40 mazes.
