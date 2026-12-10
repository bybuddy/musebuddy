#!/usr/bin/env python3
# Scheme: deadend_prune -- iterative dead-end pruning then flat BFS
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


def deadend_prune(rows, R, C):
    g, W = border(rows, C); N = len(g)
    s = g.find(b"S"); e = g.find(b"E")
    G = bytearray(g); op = [i for i in range(N) if g[i] != 35]
    opn = set(op)
    stack = []
    for i in op:
        if i != s and i != e:
            dg = sum(1 for q in (i-1, i+1, i-W, i+W) if q in opn)
            if dg <= 1: stack.append(i)
    while stack:
        i = stack.pop()
        if i not in opn or i == s or i == e: continue
        opn.discard(i); G[i] = 35
        for q in (i-1, i+1, i-W, i+W):
            if q in opn and q != s and q != e:
                dg = sum(1 for z in (q-1, q+1, q-W, q+W) if z in opn)
                if dg <= 1: stack.append(q)
    # BFS on pruned G
    dist = [-1] * N; dist[s] = 0; q = [s]; qi = 0
    while qi < len(q):
        p = q[qi]; qi += 1; d = dist[p]
        if p == e: return d
        for nq in (p-1, p+1, p-W, p+W):
            if dist[nq] < 0 and G[nq] != 35:
                dist[nq] = d + 1; q.append(nq)
    return -1


solve_maze = deadend_prune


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
