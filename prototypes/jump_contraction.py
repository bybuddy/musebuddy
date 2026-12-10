"""PROTOTYPE: memchr-jump corridor contraction.

Nodes = open cells with degree != 2 (+ S, E). Corridors (deg-2 chains, straight or
turning) are walked with C-speed `bytes.find`/`rfind` jumps along straight runs, so the
build touches O(#straight-runs) Python steps instead of O(#cells). Dijkstra over nodes.

Exact for 4-direction shortest paths. Geared for low-node ("corridor/comb/spiral") mazes;
a high-junction ("open") maze is left to the bitboard solver.
"""
import os, sys, time, heapq, random, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "mazebench"))
_sp = importlib.util.spec_from_file_location("cur", os.path.join(ROOT, "main.py"))
cur = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(cur)
_border, _wl, _fb = cur._border, cur._walls, cur._flat_bfs
HASH = 35


def solve_jump(rows, R, C):
    g, W = _border(rows, C)
    N = len(g)
    s = g.find(b"S"); e = g.find(b"E")
    if s == e:
        return 0
    walls = _wl(g); O = ((1 << N) - 1) ^ walls
    L = O & (O << 1); Rr = O & (O >> 1); U = O & (O << W); D = O & (O >> W)
    deg2 = ((L & Rr & ~U & ~D) | (L & U & ~Rr & ~D) | (L & D & ~Rr & ~U)
            | (Rr & U & ~L & ~D) | (Rr & D & ~L & ~U) | (U & D & ~L & ~Rr))
    nodes = O & ~deg2
    # per-cell node bytearray
    IS = bytearray(N)
    nb = nodes
    while nb:
        low = nb & -nb
        IS[low.bit_length() - 1] = 1
        nb ^= low
    IS[s] = 1; IS[e] = 1
    cols = [g[c::W] for c in range(W)]
    ISc = [IS[c::W] for c in range(W)]

    def follow(u, d0):
        prev = u; curp = u + d0
        if g[curp] == HASH:
            return None
        steps = 1; dcur = d0
        while True:
            if IS[curp]:           # node or S/E
                return curp, steps
            # forward neighbour of curp (open, != prev)
            fwd = -1
            for dd in (-1, 1, -W, W):
                q = curp + dd
                if q != prev and g[q] != HASH:
                    fwd = q; break
            if fwd < 0:
                return curp, steps
            if fwd - curp == dcur:      # straight -> jump
                if dcur == 1:
                    wall = g.find(b"#", curp)
                    np = IS.find(b"\x01", curp, wall)
                    stop = np if np >= 0 else wall - 1
                    steps += stop - curp; prev = stop - 1; curp = stop
                elif dcur == -1:
                    wall = g.rfind(b"#", 0, curp)
                    np = IS.rfind(b"\x01", wall + 1, curp)
                    stop = np if np >= 0 else wall + 1
                    steps += curp - stop; prev = stop + 1; curp = stop
                elif dcur == W:
                    c = curp % W; wr = curp // W; cb = cols[c]; isc = ISc[c]
                    wallr = cb.find(b"#", wr)
                    np = isc.find(b"\x01", wr, wallr)
                    stopr = np if np >= 0 else wallr - 1
                    stop = stopr * W + c; steps += stopr - wr; prev = stop - W; curp = stop
                else:  # dcur == -W
                    c = curp % W; wr = curp // W; cb = cols[c]; isc = ISc[c]
                    wallr = cb.rfind(b"#", 0, wr)
                    np = isc.rfind(b"\x01", wallr + 1, wr)
                    stopr = np if np >= 0 else wallr + 1
                    stop = stopr * W + c; steps += wr - stopr; prev = stop + W; curp = stop
            else:                       # corner -> single step
                prev, curp = curp, fwd; steps += 1; dcur = fwd - prev
        return None

    INF = float("inf")
    dist = {s: 0}; pq = [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, INF):
            continue
        if u == e:
            return d
        for d0 in (-1, 1, -W, W):
            res = follow(u, d0)
            if res is None:
                continue
            v, st = res
            nd = d + st
            if nd < dist.get(v, INF):
                dist[v] = nd; heapq.heappush(pq, (nd, v))
    return dist.get(e, -1)


def _fuzz(n=1500):
    import baseline
    from fuzz_bench import gen_case
    rnd = random.Random(55); bad = 0
    for k in range(n):
        kind = rnd.choice(["perfect", "braid", "open", "snake"])
        R = rnd.choice([5, 9, 15, 31, 55, 77, 99, 119]); C = rnd.choice([5, 11, 21, 37, 51, 73, 97, 120])
        if kind in ("perfect", "braid"):
            if R % 2 == 0: R -= 1
            if C % 2 == 0: C -= 1
        try: g, s, e, R2, C2 = gen_case(kind, R, C, k, rnd.random() < 0.5)
        except Exception: continue
        if baseline.ref_solve(g, R2, C2) != solve_jump(g, R2, C2):
            bad += 1
            if bad <= 6: print("FAIL", kind, R2, C2)
    print(f"jump fuzz {n}: {'OK' if bad == 0 else str(bad)+' FAILS'}")


if __name__ == "__main__":
    from analyze_practice import parse
    P = os.path.join(os.path.dirname(ROOT), "mazebench")
    mz = parse(os.path.join(P, "p1-practice.in"))
    ref = [int(x) for x in open(os.path.join(P, "p1-practice.out")).read().split()]
    _fuzz(1500)
    got = [solve_jump(r, R, C) for r, R, C in mz]
    print("practice exact:", got == ref)

    def bench(fn, reps=7):
        b = 1e9
        for _ in range(reps):
            t0 = time.perf_counter(); fn(); b = min(b, time.perf_counter() - t0)
        return b * 1e6
    print(f"{'#':>2} {'cells':>6} {'len':>5} {'cur':>7} {'flat':>7} {'jump':>7}")
    for i in (5, 20, 14, 17, 2, 11, 30, 22, 24, 9):
        rows, R, C = mz[i]
        g, W = _border(rows, C); N = len(g); s = g.find(b"S"); e = g.find(b"E")
        tc = bench(lambda: cur.solve(rows, R, C)); tf = bench(lambda: _fb(g, N, W, s, e)); tj = bench(lambda: solve_jump(rows, R, C))
        print(f"{i:2d} {R*C:6d} {ref[i]:5d} {tc:7.0f} {tf:7.0f} {tj:7.0f}")
