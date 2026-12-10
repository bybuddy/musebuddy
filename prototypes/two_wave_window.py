"""PROTOTYPE (experimental, not for merge): two-wave / rebased-window bit-int BFS.

Findings on the real p1-practice set and a 120x120 stress family are in RESULTS.md.
Summary: correct, but NOT faster than the current bidirectional solver on this
workload. Kept here as a reproducible experiment.

Run:  python3 prototypes/two_wave_window.py
"""
import os
import time
import random
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
import sys
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "mazebench"))

_sp = importlib.util.spec_from_file_location("cur", os.path.join(ROOT, "main.py"))
cur = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(cur)

_border, _wl, _fb = cur._border, cur._walls, cur._flat_bfs


def window_single(g, W, s, e):
    """Single-direction BFS whose working integers are rebased to a sliding window
    [lo, lo+width): the frontier and availability masks are shifted down by `lo`,
    and `lo` advances past settled cells so the ints span only the search's spread.
    Correct (see fuzz); ~1.4x slower than bidirectional here because it needs 2x layers."""
    N = len(g)
    walls = _wl(g); openm = ((1 << N) - 1) ^ walls
    lo = 0; F = 1 << s; av = openm ^ F; d = 0; Wm1 = W - 1
    while F:
        ep = e - lo
        if ep >= 0 and (F >> ep) & 1:
            return d
        gg = F | (F << Wm1)
        t = ((gg << 1) | (gg >> W)) & av
        av ^= t; F = t; d += 1
        if F:
            low = (F & -F).bit_length() - 1
            cand = low - 2 * W
            if cand > 0:
                avl = (av & -av).bit_length() - 1 if av else 10 ** 9
                drop = cand if cand < avl else avl
                if drop > 0:
                    F >>= drop; av >>= drop; lo += drop
    return -1


def solve_window(rows, R, C):
    g, W = _border(rows, C); N = len(g)
    s = g.find(b"S"); e = g.find(b"E")
    if e < s:
        g = g[::-1]; s = N - 1 - s; e = N - 1 - e
    return window_single(g, W, s, e)


def _fuzz(n=2000):
    import baseline, mazegen
    from fuzz_bench import gen_case
    rnd = random.Random(7); bad = 0
    for k in range(n):
        kind = rnd.choice(["perfect", "braid", "open", "snake"])
        R = rnd.choice([5, 9, 15, 31, 55, 77, 99, 119]); C = rnd.choice([5, 11, 21, 37, 51, 73, 97, 120])
        if kind in ("perfect", "braid"):
            if R % 2 == 0: R -= 1
            if C % 2 == 0: C -= 1
        try: g, s, e, R2, C2 = gen_case(kind, R, C, k, rnd.random() < 0.5)
        except Exception: continue
        if baseline.ref_solve(g, R2, C2) != solve_window(g, R2, C2):
            bad += 1
    print("window fuzz", n, "->", "OK" if bad == 0 else f"{bad} FAILS")


def _bench(fn, reps=9):
    b = 1e9
    for _ in range(reps):
        t0 = time.perf_counter(); fn(); b = min(b, time.perf_counter() - t0)
    return b * 1e6


if __name__ == "__main__":
    from analyze_practice import parse
    mz = parse(os.path.join(os.path.dirname(ROOT), "mazebench", "p1-practice.in"))
    ref = [int(x) for x in open(os.path.join(os.path.dirname(ROOT), "mazebench", "p1-practice.out")).read().split()]
    _fuzz(2000)
    got = [solve_window(r, R, C) for r, R, C in mz]
    print("practice exact:", got == ref)
    print("practice current:", round(_bench(lambda: [cur.solve(r, R, C) for r, R, C in mz])), "us")
    print("practice window :", round(_bench(lambda: [solve_window(r, R, C) for r, R, C in mz])), "us")
