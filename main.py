#!/usr/bin/env python3
# Scheme: bitboard_reflect -- bidirectional big-int BFS with the E-side reflected (bit-reverse meet)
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


def bitboard_reflect(rows, R, C):
    g, W = border(rows, C); N = len(g)
    s = g.find(b"S"); e = g.find(b"E")
    L = (N + 7) // 8; sh = 8 * L - N
    def rev(x):
        return int.from_bytes(x.to_bytes(L, "little")[::-1].translate(_BR), "little") >> sh
    gr = g[::-1]
    o = ((1 << N) - 1) ^ walls(g)
    fa = 1 << s; fb = 1 << (N - 1 - e)          # a=S normal frame, b=E reflected frame
    ava = o ^ fa; avb = rev(o) ^ fb
    va, vb = fa, fb; da = db = 0; Wm1 = W - 1
    while fa and fb:
        if fa & rev(vb): return da + db
        gg = fa | (fa << Wm1); nx = ((gg << 1) | (gg >> W)) & ava
        ava ^= nx; va |= nx; fa = nx; da += 1
        if fb & rev(va): return da + db
        gg = fb | (fb << Wm1); nx = ((gg << 1) | (gg >> W)) & avb
        avb ^= nx; vb |= nx; fb = nx; db += 1
    return -1


solve_maze = bitboard_reflect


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
