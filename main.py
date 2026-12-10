#!/usr/bin/env python3
# 64-Maze Blitz -- optimized Python 3.13 solver (stdlib only, no numpy).
#
# Layered by measured value on the sealed practice set:
#   1. 8-lane wall packing: translate '#'->1, then read 8 byte-lanes with
#      int.from_bytes and shift-combine them into one bit per cell. Correct
#      for any width; ~1.5-1.7x faster than the SWAR shift/or/and version and
#      needs no import-time mask tables (less start-up work).
#   2. Branchless corridor walk from S (skips long serpentine corridors).
#   3. Adaptive flat array-queue BFS for corridor-like mazes (low node-fraction),
#      gated behind a cheap open-cell count.
#   4. Bidirectional avail-XOR BFS with a 6-op 4-neighbour expansion
#      (g = f | (f << (W-1)); nx = ((g<<1)|(g>>W)) & avail) and a per-side
#      visited mask so the meet test is a single AND (no per-layer inversion).
#   5. Startup diet: only `os`, list-queue, os._exit(0).

import os

_W = bytes(1 if b == 35 else 0 for b in range(256))


def _walls(g):
    t = g.translate(_W)
    return (int.from_bytes(t[0::8], "little")
            | int.from_bytes(t[1::8], "little") << 1
            | int.from_bytes(t[2::8], "little") << 2
            | int.from_bytes(t[3::8], "little") << 3
            | int.from_bytes(t[4::8], "little") << 4
            | int.from_bytes(t[5::8], "little") << 5
            | int.from_bytes(t[6::8], "little") << 6
            | int.from_bytes(t[7::8], "little") << 7)


def _border(rows, C):
    W = C + 2
    wall = b"#" * W
    parts = [wall]
    ap = parts.append
    for row in rows:
        ap(b"#" + row + b"#")
    ap(wall)
    return b"".join(parts), W


def _walk_corridor(g, N, s, e, W):
    pos = s
    prev = -1
    d = 0
    while d <= N:
        if pos == e:
            return d
        nxt = -1
        cnt = 0
        for q in (pos - 1, pos + 1, pos - W, pos + W):
            if q != prev and g[q] != 35:
                cnt += 1
                nxt = q
                if cnt > 1:
                    return None
        if cnt == 0:
            return None
        prev, pos = pos, nxt
        d += 1
    return None


def _flat_bfs(g, N, W, s, e):
    dist = [-1] * N
    dist[s] = 0
    q = [s]
    qi = 0
    while qi < len(q):
        p = q[qi]; qi += 1
        d = dist[p]
        if p == e:
            return d
        nd = d + 1
        for nq in (p - 1, p + 1, p - W, p + W):
            if dist[nq] < 0 and g[nq] != 35:
                dist[nq] = nd
                q.append(nq)
    return -1


def solve(rows, R, C):
    g, W = _border(rows, C)
    N = len(g)
    s = g.find(b"S")
    e = g.find(b"E")
    walked = _walk_corridor(g, N, s, e, W)
    if walked is not None:
        return walked
    walls = _walls(g)
    openm = ((1 << N) - 1) ^ walls
    oc = openm.bit_count()
    if oc > 3000:
        L = openm & (openm << 1)
        Rt = openm & (openm >> 1)
        U = openm & (openm << W)
        Dn = openm & (openm >> W)
        deg2 = (L & Rt & ~U & ~Dn) | (U & Dn & ~L & ~Rt)
        if (openm & ~deg2).bit_count() * 100 < 42 * oc:
            return _flat_bfs(g, N, W, s, e)
    fs = 1 << s
    fe = 1 << e
    avs = openm ^ fs
    ave = openm ^ fe
    vs = fs
    ve = fe
    ds = 0
    de = 0
    Wm1 = W - 1
    while fs and fe:
        if fs & ve:
            return ds + de
        gg = fs | (fs << Wm1)
        nx = ((gg << 1) | (gg >> W)) & avs
        avs ^= nx
        vs |= nx
        fs = nx
        ds += 1
        if fe & vs:
            return ds + de
        gg = fe | (fe << Wm1)
        nx = ((gg << 1) | (gg >> W)) & ave
        ave ^= nx
        ve |= nx
        fe = nx
        de += 1
    return -1


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = os.listdir(in_dir)
    name = names[0]
    stem = name[:-3] if name.endswith(".in") else os.path.splitext(name)[0]
    fd = os.open(os.path.join(in_dir, name), os.O_RDONLY)
    chunks = []
    while True:
        chunk = os.read(fd, 1 << 16)
        if not chunk:
            break
        chunks.append(chunk)
    os.close(fd)
    data = b"".join(chunks)
    lines = data.split(b"\n")
    t = int(lines[0])
    idx = 1
    out = []
    for _ in range(t):
        rc = lines[idx].split(b" ")
        idx += 1
        R = int(rc[0]); C = int(rc[1])
        out.append(str(solve(lines[idx:idx + R], R, C)))
        idx += R
    os.makedirs(out_dir, exist_ok=True)
    fd = os.open(os.path.join(out_dir, stem + ".out"),
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.write(fd, ("\n".join(out) + "\n").encode("ascii"))
    os.close(fd)
    os._exit(0)


if __name__ == "__main__":
    main()
