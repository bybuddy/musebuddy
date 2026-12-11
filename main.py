#!/usr/bin/env python3
# main_opt + 5-op + visited-mask meeting + gated classifier + 8-lane walls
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

def _walk_corridor(grid, N, s, e, W):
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

def _contract(grid, W, N, s, e, openm):
    """Collapse degree-2 corridors into weighted edges, then Dijkstra.

    Exact: every degree-2 cell lies on exactly one corridor run between two
    nodes, and the run's length is its edge weight, so the node graph's
    shortest path equals the grid's shortest path.
    """
    import heapq
    has_l = openm & (openm << 1)
    has_r = openm & (openm >> 1)
    has_u = openm & (openm << W)
    has_d = openm & (openm >> W)
    deg2 = ((has_l & has_r & ~has_u & ~has_d)
            | (has_l & has_u & ~has_r & ~has_d)
            | (has_l & has_d & ~has_r & ~has_u)
            | (has_r & has_u & ~has_l & ~has_d)
            | (has_r & has_d & ~has_l & ~has_u)
            | (has_u & has_d & ~has_l & ~has_r))
    nodes = openm & ~deg2
    is_node = bytearray(N)
    m = nodes
    while m:
        b = m & -m
        is_node[b.bit_length() - 1] = 1
        m ^= b
    is_node[s] = 1
    is_node[e] = 1
    col_grid = [grid[c::W] for c in range(W)]
    col_node = [is_node[c::W] for c in range(W)]
    WALL = 35

    def walk(u, d):
        cur = u + d
        if grid[cur] == WALL:
            return None
        steps = 1
        prev = u
        while not is_node[cur]:
            nxt = -1
            for q in (cur - 1, cur + 1, cur - W, cur + W):
                if q != prev and grid[q] != WALL:
                    nxt = q
                    break
            if nxt < 0:
                return cur, steps
            if nxt - cur == cur - prev:
                dd = nxt - cur
                if dd == 1:
                    wall = grid.find(WALL, cur)
                    hit = is_node.find(1, cur, wall)
                    stop = hit if hit >= 0 else wall - 1
                    steps += stop - cur
                    prev, cur = stop - 1, stop
                elif dd == -1:
                    wall = grid.rfind(WALL, 0, cur)
                    hit = is_node.rfind(1, wall + 1, cur)
                    stop = hit if hit >= 0 else wall + 1
                    steps += cur - stop
                    prev, cur = stop + 1, stop
                elif dd == W:
                    c = cur % W
                    r = cur // W
                    wallr = col_grid[c].find(WALL, r)
                    hitr = col_node[c].find(1, r, wallr)
                    stopr = hitr if hitr >= 0 else wallr - 1
                    stop = stopr * W + c
                    steps += stopr - r
                    prev, cur = stop - W, stop
                else:
                    c = cur % W
                    r = cur // W
                    wallr = col_grid[c].rfind(WALL, 0, r)
                    hitr = col_node[c].rfind(1, wallr + 1, r)
                    stopr = hitr if hitr >= 0 else wallr + 1
                    stop = stopr * W + c
                    steps += r - stopr
                    prev, cur = stop + W, stop
            else:
                prev, cur = cur, nxt
                steps += 1
        return cur, steps

    INF = float("inf")
    best = {s: 0}
    pq = [(0, s)]
    while pq:
        du, u = heapq.heappop(pq)
        if du > best.get(u, INF):
            continue
        if u == e:
            return du
        for d in (-1, 1, -W, W):
            got = walk(u, d)
            if got is not None:
                v, st = got
                nd = du + st
                if nd < best.get(v, INF):
                    best[v] = nd
                    heapq.heappush(pq, (nd, v))
    return best.get(e, -1)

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
    # gated classifier: only compute degree if enough open cells
    oc = openm.bit_count()
    if oc > 3000:
        hasL = openm & (openm << 1)
        hasR = openm & (openm >> 1)
        hasU = openm & (openm << W)
        hasD = openm & (openm >> W)
        deg2 = (hasL & hasR & ~hasU & ~hasD) | (hasU & hasD & ~hasL & ~hasR)
        nc = (openm & ~deg2).bit_count()
        if nc * 100 < 15 * oc:
            return _contract(grid, W, N, s, e, openm)
        if nc * 100 < 42 * oc:
            return _flat_bfs(grid, N, W, s, e)
    # avail-XOR + visited-mask meeting + 5-op expansion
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
        g = fs | (fs << Wm1)
        nx = ((g << 1) | (g >> W)) & avs
        avs ^= nx
        vs |= nx
        fs = nx
        ds += 1
        if fe & vs:
            return ds + de
        g = fe | (fe << Wm1)
        nx = ((g << 1) | (g >> W)) & ave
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
