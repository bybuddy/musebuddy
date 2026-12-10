"""PROTOTYPE (experimental, not for merge): straight-run / corridor contraction.

Corridor contraction: nodes = open cells with degree != 2, plus S and E; edges =
maximal degree-2 chains (weight = steps). Dijkstra on that weighted graph equals the
grid shortest path exactly (a shortest path only turns at degree!=2 cells, and a
degree-2 chain is traversed atomically). Then we look at whether memchr (`bytes.find`)
can speed the build; see RESULTS.md.

Run: python3 prototypes/straight_run_contraction.py
"""
import os, sys, time, heapq, random, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), "mazebench"))
_sp = importlib.util.spec_from_file_location("cur", os.path.join(ROOT, "main.py"))
cur = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(cur)
_border, _wl, _fb = cur._border, cur._walls, cur._flat_bfs


def solve_contract(rows, R, C):
    g, W = _border(rows, C)
    N = len(g)
    s = g.find(b"S"); e = g.find(b"E")
    if s == e:
        return 0
    HASH = 35

    def deg(i):
        return (g[i - 1] != HASH) + (g[i + 1] != HASH) + (g[i - W] != HASH) + (g[i + W] != HASH)

    INF = float("inf")
    dist = {s: 0}
    pq = [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, INF):
            continue
        if u == e:
            return d
        for dd in (-1, 1, -W, W):
            prev = u
            curp = u + dd
            if g[curp] == HASH:
                continue
            steps = 1
            # walk the degree-2 chain until a node (or S/E)
            while curp != s and curp != e and deg(curp) == 2:
                nxt = -1
                for q in (curp - 1, curp + 1, curp - W, curp + W):
                    if q != prev and g[q] != HASH:
                        nxt = q
                        break
                if nxt < 0:
                    break
                prev = curp
                curp = nxt
                steps += 1
            if g[curp] == HASH:
                continue
            nd = d + steps
            if nd < dist.get(curp, INF):
                dist[curp] = nd
                heapq.heappush(pq, (nd, curp))
    return dist.get(e, -1)


def _fuzz(n=2000):
    import baseline
    from fuzz_bench import gen_case
    rnd = random.Random(123); bad = 0
    for k in range(n):
        kind = rnd.choice(["perfect", "braid", "open", "snake"])
        R = rnd.choice([5, 9, 15, 31, 55, 77, 99, 119]); C = rnd.choice([5, 11, 21, 37, 51, 73, 97, 120])
        if kind in ("perfect", "braid"):
            if R % 2 == 0: R -= 1
            if C % 2 == 0: C -= 1
        try: g, s, e, R2, C2 = gen_case(kind, R, C, k, rnd.random() < 0.5)
        except Exception: continue
        if baseline.ref_solve(g, R2, C2) != solve_contract(g, R2, C2):
            bad += 1
            if bad <= 5: print("FAIL", kind, R2, C2)
    print(f"contract fuzz {n}: {'OK' if bad == 0 else str(bad)+' FAILS'}")


def _bench(fn, reps=7):
    b = 1e9
    for _ in range(reps):
        t0 = time.perf_counter(); fn(); b = min(b, time.perf_counter() - t0)
    return b * 1e6


if __name__ == "__main__":
    from analyze_practice import parse
    P = os.path.join(os.path.dirname(ROOT), "mazebench")
    mz = parse(os.path.join(P, "p1-practice.in"))
    ref = [int(x) for x in open(os.path.join(P, "p1-practice.out")).read().split()]
    _fuzz(2000)
    got = [solve_contract(r, R, C) for r, R, C in mz]
    print("practice exact:", got == ref)
    print("practice total current:", round(_bench(lambda: [cur.solve(r, R, C) for r, R, C in mz])))
    print("practice total contract:", round(_bench(lambda: [solve_contract(r, R, C) for r, R, C in mz])))
    print(f"{'#':>2} {'cells':>6} {'len':>5} {'cur':>7} {'flat':>7} {'contract':>9}")
    for i in (5, 20, 14, 17, 2, 11, 30):
        rows, R, C = mz[i]
        g, W = _border(rows, C); N = len(g); s = g.find(b"S"); e = g.find(b"E")
        tc = _bench(lambda: cur.solve(rows, R, C)); tf = _bench(lambda: _fb(g, N, W, s, e)); tk = _bench(lambda: solve_contract(rows, R, C))
        print(f"{i:2d} {R*C:6d} {ref[i]:5d} {tc:7.0f} {tf:7.0f} {tk:9.0f}")
