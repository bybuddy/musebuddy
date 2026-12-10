# bitboard_twowave

S and E waves in one 2N-bit integer, one expansion, split per side

- Runs: replaces `main.py` with a full stdlib-only program of this scheme.
- Correctness: practice `p1-practice` byte-exact, 400-maze fuzz clean (vs reference BFS).
- Practice solve (Python 3.12, this dev machine): **~5106 µs** for the 40 mazes.
