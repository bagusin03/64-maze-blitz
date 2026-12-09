"""64-Maze Blitz: fastest Python solver (make.fun).

Reads a batch of 2D grid mazes from /input/<id>.in and writes one line
per maze to /output/<id>.out: the fewest 4-directional steps from 'S'
to 'E', or -1 if unreachable. Python 3.13, stdlib only, offline,
deterministic: no wall clock, no randomness, no network, no stdin/stdout.

Method (hybrid, chosen per maze):
- Open mazes (few walls): single-int bitset BFS. The whole maze is one
  Python int (one bit per cell); one layer is a dozen big-int ops, so a
  whole row/column is processed in parallel. Fast when answers are short.
- Otherwise: bidirectional BFS over a flat grid padded with walls, with
  one signed distance array (positive = reached from S, negative = from
  E), expanding the smaller frontier first and stopping as soon as the
  best meeting distance is proven optimal (best <= a + b + 1, where a, b
  are the deepest levels fully expanded from each side). Fast on
  corridors and on unreachable mazes where one side sits in a pocket.
- Bitset search carries a layer cap (512); if it is exceeded the maze is
  solved with the bidirectional search instead, so the bitset can never
  blow up on a long winding corridor.
- Input validation (_validate): malformed mazes raise ValueError before
  solving; valid mazes (exactly one S and one E per RULES) are unaffected.
"""

import os

_WALL = 35  # ord('#')
_OPEN = 46  # ord('.')

# '#' -> '0', '.'/'S'/'E' -> '1' (for int(row, 2) bitsets).
_T = bytes.maketrans(b"#.", b"01")
_T = bytearray(_T)
_T[ord("S")] = ord("1")
_T[ord("E")] = ord("1")
_T = bytes(_T)

_OPEN_RATIO = 0.55  # bitset when open cells are at least this share
_BITSET_LAYER_CAP = 512


class _TooLong(Exception):
    """Bitset search exceeded its layer cap; caller falls back."""


def _bitset(rows, R, C, cap):
    """Shortest S->E steps by single-int bitset BFS. Bit (r, c) sits at
    position r*C + (C-1-c). Raises _TooLong if more than cap layers."""
    open_mask = 0
    sr = sc = er = ec = -1
    for r in range(R):
        row = rows[r]
        open_mask |= int(row.translate(_T), 2) << (r * C)
        j = row.find(b"S")
        if j >= 0:
            sr, sc = r, j
        j = row.find(b"E")
        if j >= 0:
            er, ec = r, j
    all_mask = (1 << (R * C)) - 1
    rep = all_mask // ((1 << C) - 1)  # one bit at r*C for every row r
    clear_col0 = all_mask ^ (rep << (C - 1))  # clear col-0 bits (after >>1)
    clear_col_last = all_mask ^ rep  # clear col-(C-1) bits (after <<1)
    sbit = 1 << (sr * C + (C - 1 - sc))
    ebit = 1 << (er * C + (C - 1 - ec))
    unvisited = open_mask & ~sbit
    front = sbit
    d = 0
    while True:
        d += 1
        if d > cap:
            raise _TooLong()
        nxt = (((front << 1) & clear_col_last)
               | ((front >> 1) & clear_col0)
               | (front << C)
               | (front >> C)) & unvisited
        if nxt & ebit:
            return d
        if not nxt:
            return -1
        unvisited &= ~nxt
        front = nxt


def _bidir(rows, R, C):
    """Shortest S->E steps by bidirectional BFS over a flat padded grid.
    dist holds distS+1 (positive) or -(distE+1) (negative), 0 unvisited."""
    W = C + 2
    grid = bytearray(b"#" * ((R + 2) * W))
    s = e = -1
    for r in range(R):
        row = rows[r]
        base = (r + 1) * W + 1
        grid[base:base + C] = row
        j = row.find(b"S")
        if j >= 0:
            s = base + j
        j = row.find(b"E")
        if j >= 0:
            e = base + j
    N = (R + 2) * W
    dist = [0] * N
    dist[s] = 1
    dist[e] = -1
    fA = [s]
    fB = [e]
    dA = 0
    dB = 0
    eA = -1
    eB = -1
    INF = 1 << 30
    best = INF
    while fA and fB:
        if len(fA) <= len(fB):
            nxt = []
            for x in fA:
                v0 = dist[x]
                n = x - 1
                v = dist[n]
                if v == 0:
                    if grid[n] != _WALL:
                        dist[n] = v0 + 1
                        nxt.append(n)
                elif v < 0:
                    cand = v0 - v - 1
                    if cand < best:
                        best = cand
                n = x + 1
                v = dist[n]
                if v == 0:
                    if grid[n] != _WALL:
                        dist[n] = v0 + 1
                        nxt.append(n)
                elif v < 0:
                    cand = v0 - v - 1
                    if cand < best:
                        best = cand
                n = x - W
                v = dist[n]
                if v == 0:
                    if grid[n] != _WALL:
                        dist[n] = v0 + 1
                        nxt.append(n)
                elif v < 0:
                    cand = v0 - v - 1
                    if cand < best:
                        best = cand
                n = x + W
                v = dist[n]
                if v == 0:
                    if grid[n] != _WALL:
                        dist[n] = v0 + 1
                        nxt.append(n)
                elif v < 0:
                    cand = v0 - v - 1
                    if cand < best:
                        best = cand
            eA = dA
            dA += 1
            fA = nxt
            if best <= eA + eB + 1:
                return best
            if not fA:
                return best if best < INF else -1
        else:
            nxt = []
            for x in fB:
                w0 = dist[x]
                n = x - 1
                v = dist[n]
                if v == 0:
                    if grid[n] != _WALL:
                        dist[n] = w0 - 1
                        nxt.append(n)
                elif v > 0:
                    cand = -w0 + v - 1
                    if cand < best:
                        best = cand
                n = x + 1
                v = dist[n]
                if v == 0:
                    if grid[n] != _WALL:
                        dist[n] = w0 - 1
                        nxt.append(n)
                elif v > 0:
                    cand = -w0 + v - 1
                    if cand < best:
                        best = cand
                n = x - W
                v = dist[n]
                if v == 0:
                    if grid[n] != _WALL:
                        dist[n] = w0 - 1
                        nxt.append(n)
                elif v > 0:
                    cand = -w0 + v - 1
                    if cand < best:
                        best = cand
                n = x + W
                v = dist[n]
                if v == 0:
                    if grid[n] != _WALL:
                        dist[n] = w0 - 1
                        nxt.append(n)
                elif v > 0:
                    cand = -w0 + v - 1
                    if cand < best:
                        best = cand
            eB = dB
            dB += 1
            fB = nxt
            if best <= eA + eB + 1:
                return best
            if not fB:
                return best if best < INF else -1
    return best if best < INF else -1


def _validate(rows, R, C):
    """Reject a malformed maze before solving: bad dimensions, ragged
    rows, illegal characters, or a missing/duplicate S or E. Only
    C-level byte counts, so the check costs nothing measurable on a
    valid maze; it never changes the answer of a well-formed maze
    (RULES guarantees exactly one S and one E, 2 <= R, C <= 120)."""
    if R < 1 or C < 1:
        raise ValueError("bad maze dimensions")
    if len(rows) != R:
        raise ValueError("row count does not match R")
    s = e = 0
    for row in rows:
        if len(row) != C:
            raise ValueError("ragged row")
        ns = row.count(b"S")
        ne = row.count(b"E")
        if row.count(b"#") + row.count(b".") + ns + ne != C:
            raise ValueError("illegal maze character")
        s += ns
        e += ne
    if s != 1 or e != 1:
        raise ValueError("maze needs exactly one S and one E")


def solve(data):
    tok = data.split()
    if not tok:
        raise ValueError("empty input")
    t = int(tok[0])
    if t < 0:
        raise ValueError("negative maze count")
    i = 1
    out = []
    for _ in range(t):
        if i + 1 >= len(tok):
            raise ValueError("truncated input")
        R = int(tok[i])
        C = int(tok[i + 1])
        i += 2
        if i + R > len(tok):
            raise ValueError("truncated input")
        rows = tok[i:i + R]
        i += R
        _validate(rows, R, C)
        walls = 0
        for row in rows:
            walls += row.count(b"#")
        if 1.0 - walls / (R * C) >= _OPEN_RATIO:
            try:
                out.append(str(_bitset(rows, R, C, _BITSET_LAYER_CAP)))
                continue
            except _TooLong:
                pass
        out.append(str(_bidir(rows, R, C)))
    return "\n".join(out) + ("\n" if out else "")


def main():
    names = sorted(f for f in os.listdir("/input") if f.endswith(".in"))
    if not names:
        names = sorted(os.listdir("/input"))
    name = names[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    out = solve(data)
    os.makedirs("/output", exist_ok=True)
    base = name[:-3] if name.endswith(".in") else name
    with open("/output/" + base + ".out", "w") as f:
        f.write(out)


if __name__ == "__main__":
    main()
