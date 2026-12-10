#!/usr/bin/env python3
# Scheme: contraction_memchr -- corridor contraction with bytes.find/rfind straight-run jump build
import os
import heapq
from collections import deque

_BR = bytes(int(f"{i:08b}"[::-1], 2) for i in range(256))


def border(rows, C):
    W = C + 2; wall = b"#" * W; p = [wall]
    for r in rows: p.append(b"#" + r + b"#")
    p.append(wall); return b"".join(p), W


def walls(g):
    t = g.translate(bytes(1 if b == 35 else 0 for b in range(256)))
    return (int.from_bytes(t[0::8], "little") | int.from_bytes(t[1::8], "little") << 1
            | int.from_bytes(t[2::8], "little") << 2 | int.from_bytes(t[3::8], "little") << 3
            | int.from_bytes(t[4::8], "little") << 4 | int.from_bytes(t[5::8], "little") << 5
            | int.from_bytes(t[6::8], "little") << 6 | int.from_bytes(t[7::8], "little") << 7)


def contraction_memchr(rows, R, C):
    g, W = border(rows, C); N = len(g)
    s = g.find(b"S"); e = g.find(b"E")
    if s == e: return 0
    O = ((1 << N) - 1) ^ walls(g)
    L = O & (O << 1); Rr = O & (O >> 1); U = O & (O << W); D = O & (O >> W)
    deg2 = ((L & Rr & ~U & ~D) | (L & U & ~Rr & ~D) | (L & D & ~Rr & ~U)
            | (Rr & U & ~L & ~D) | (Rr & D & ~L & ~U) | (U & D & ~L & ~Rr))
    nb = O & ~deg2; IS = bytearray(N)
    while nb:
        low = nb & -nb; IS[low.bit_length() - 1] = 1; nb ^= low
    IS[s] = 1; IS[e] = 1
    cols = [g[c::W] for c in range(W)]; ISc = [IS[c::W] for c in range(W)]
    def follow(u, d0):
        prev = u; cur = u + d0
        if g[cur] == 35: return None
        steps = 1; dc = d0
        while not IS[cur]:
            fwd = -1
            for dd in (-1, 1, -W, W):
                q = cur + dd
                if q != prev and g[q] != 35: fwd = q; break
            if fwd < 0: return cur, steps
            if fwd - cur == dc:
                if dc == 1:
                    wl = g.find(b"#", cur); np = IS.find(b"\x01", cur, wl)
                    st = np if np >= 0 else wl - 1; steps += st - cur; prev = st - 1; cur = st
                elif dc == -1:
                    wl = g.rfind(b"#", 0, cur); np = IS.rfind(b"\x01", wl + 1, cur)
                    st = np if np >= 0 else wl + 1; steps += cur - st; prev = st + 1; cur = st
                elif dc == W:
                    c = cur % W; wr = cur // W; wlr = cols[c].find(b"#", wr); np = ISc[c].find(b"\x01", wr, wlr)
                    sr = np if np >= 0 else wlr - 1; st = sr * W + c; steps += sr - wr; prev = st - W; cur = st
                else:
                    c = cur % W; wr = cur // W; wlr = cols[c].rfind(b"#", 0, wr); np = ISc[c].rfind(b"\x01", wlr + 1, wr)
                    sr = np if np >= 0 else wlr + 1; st = sr * W + c; steps += wr - sr; prev = st + W; cur = st
            else:
                prev, cur = cur, fwd; steps += 1; dc = fwd - prev
        return cur, steps
    INF = 1 << 60; dist = {s: 0}; pq = [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, INF): continue
        if u == e: return d
        for d0 in (-1, 1, -W, W):
            res = follow(u, d0)
            if res is not None:
                v, st = res; nd = d + st
                if nd < dist.get(v, INF): dist[v] = nd; heapq.heappush(pq, (nd, v))
    return dist.get(e, -1)


solve_maze = contraction_memchr


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = os.listdir(in_dir); name = names[0]
    stem = name[:-3] if name.endswith(".in") else os.path.splitext(name)[0]
    fd = os.open(os.path.join(in_dir, name), os.O_RDONLY); chunks = []
    while True:
        c = os.read(fd, 1 << 16)
        if not c: break
        chunks.append(c)
    os.close(fd); lines = b"".join(chunks).split(b"\n")
    t = int(lines[0]); idx = 1; out = []
    for _ in range(t):
        rc = lines[idx].split(b" "); idx += 1
        R = int(rc[0]); C = int(rc[1])
        out.append(str(solve_maze(lines[idx:idx + R], R, C))); idx += R
    os.makedirs(out_dir, exist_ok=True)
    fd = os.open(os.path.join(out_dir, stem + ".out"),
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.write(fd, ("\n".join(out) + "\n").encode("ascii")); os.close(fd); os._exit(0)


if __name__ == "__main__":
    main()
