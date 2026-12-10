#!/usr/bin/env python3
# 64-Maze Blitz -- optimized Python 3.13 solver (stdlib only, no numpy).
#
# Combines, in order of measured value:
#   1. SWAR bit-compaction for walls (one big int per maze).
#   2. "avail-XOR" bidirectional BFS: keeps an availability mask per side and
#      never inverts the growing visited set each layer (~1.18x, leaderboard's
#      "-15.6% by dropping the per-layer visited inversion").
#   3. Adaptive flat (array-queue) BFS fallback for large corridor-like mazes
#      (low node-fraction) where a big int's per-layer cost over O(path) layers
#      loses to visiting each cell once (~2x on perfect/corridor-heavy sets).
#   4. Startup diet: only `os`, no `struct`/`collections`, list-queue, os._exit.

import os

_WALL_T = bytes(0x80 if b == 35 else 0 for b in range(256))
_MAXN = 14884  # covers R<=120, C<=120 -> N = R*(C+2) <= 120*122 = 14640, and 122*122
_M2 = int.from_bytes(b"\x03\x00" * ((_MAXN + 1) // 2), "little")
_M4 = int.from_bytes(b"\x0f\x00\x00\x00" * ((_MAXN + 3) // 4), "little")
_M8 = int.from_bytes(b"\xff\x00\x00\x00\x00\x00\x00\x00" * ((_MAXN + 7) // 8), "little")


def _walls(grid):
    t = grid.translate(_WALL_T)
    n = len(t)
    b = int.from_bytes(t, "little") >> 7
    y = b | (b >> 7); y &= _M2
    y = y | (y >> 14); y &= _M4
    y = y | (y >> 28); y &= _M8
    return int.from_bytes(y.to_bytes(n, "little")[::8], "little")


def _border(rows, C):
    W = C + 2
    wall = b"#" * W
    parts = [wall]
    ap = parts.append
    for row in rows:
        ap(b"#" + row + b"#")
    ap(wall)
    return b"".join(parts), W


def _walk_corridor(grid, N, s, e, W):
    # Fast path: if S lies on a simple unbranched corridor all the way to E.
    pos = s
    prev = -1
    d = 0
    while d <= N:
        if pos == e:
            return d
        nxt = -1
        cnt = 0
        for q in (pos - 1, pos + 1, pos - W, pos + W):
            if q != prev and grid[q] != 35:
                cnt += 1
                nxt = q
                if cnt > 1:
                    return None
        if cnt == 0:
            return None
        prev, pos = pos, nxt
        d += 1
    return None


def _flat_bfs(grid, N, W, s, e):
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
            if dist[nq] < 0 and grid[nq] != 35:
                dist[nq] = nd
                q.append(nq)
    return -1


def solve_maze(rows, R, C):
    grid, W = _border(rows, C)
    N = len(grid)
    s = grid.find(b"S")
    e = grid.find(b"E")
    walked = _walk_corridor(grid, N, s, e, W)
    if walked is not None:
        return walked
    walls = _walls(grid)
    full = (1 << N) - 1
    openm = full ^ walls

    # node-fraction classifier: degree!=2 cells / open cells
    hasL = openm & (openm << 1)
    hasR = openm & (openm >> 1)
    hasU = openm & (openm << W)
    hasD = openm & (openm >> W)
    deg2 = (hasL & hasR & ~hasU & ~hasD) | (hasU & hasD & ~hasL & ~hasR)
    nc = (openm & ~deg2).bit_count()
    oc = openm.bit_count()
    if oc > 3000 and nc * 100 < 42 * oc:
        return _flat_bfs(grid, N, W, s, e)

    # avail-XOR bidirectional BFS (no per-layer visited inversion)
    fs = 1 << s
    fe = 1 << e
    avs = openm ^ fs
    ave = openm ^ fe
    ds = 0
    de = 0
    while fs and fe:
        if fs & (openm ^ ave):
            return ds + de
        nx = ((fs << 1) | (fs >> 1) | (fs << W) | (fs >> W)) & avs
        avs ^= nx
        fs = nx
        ds += 1
        if fe & (openm ^ avs):
            return ds + de
        nx = ((fe << 1) | (fe >> 1) | (fe << W) | (fe >> W)) & ave
        ave ^= nx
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
        out.append(str(solve_maze(lines[idx:idx + R], R, C)))
        idx += R
    os.makedirs(out_dir, exist_ok=True)
    fd = os.open(os.path.join(out_dir, stem + ".out"),
                 os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.write(fd, ("\n".join(out) + "\n").encode("ascii"))
    os.close(fd)
    os._exit(0)


if __name__ == "__main__":
    main()
