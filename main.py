# 64-Maze Blitz solver: exact shortest path (4-directional) per maze.
#
# Bidirectional BFS, always expanding the smaller frontier (a walled
# pocket on either side is exhausted without exploring the open side).
# First contact between the searches is at the other side's outermost
# layer, so the sum of the two depths at contact is the exact distance.
#
# Two engines share the search state:
#   * bitset engine -- the whole grid is one Python int (one bit per
#     cell, padded rows); a BFS level is a handful of C-implemented
#     big-int ops. Best when the frontier is wide (open / random /
#     room grids).
#   * cell engine -- flat padded grid, visited bytearray (walls
#     pre-marked), list queues. Best when the frontier stays at 1-2
#     cells for many levels (serpentine / perfect-maze corridors),
#     where the bitset engine would pay O(grid) per level.
# The search starts on the bitset engine; if the frontier is still
# tiny after _SWITCH_MIN_EXP expansions it hands over to the cell
# engine (visited set is still small then, so conversion is cheap).
import os
import sys

_TAB = bytes(48 if i == 35 else 49 for i in range(256))   # '#'->'0', else '1'
_TABW = bytes(3 if i == 35 else 0 for i in range(256))    # '#'->3, else 0

_SWITCH_MIN_EXP = 48
_SWITCH_MIN_CELLS = 3000
_SWITCH_EMA_MAX = 2.0
_SWITCH_MAX_VISITED = 800


def _solve_maze(R, C, rows, joined):
    W = ((C + 9) // 8) * 8          # padded row width, byte aligned
    nb = W >> 3
    mask = int.from_bytes(
        b''.join([((int(row.translate(_TAB), 2)) << 1).to_bytes(nb, 'little')
                  for row in reversed(rows)]),
        'little')
    sr, sc = divmod(joined.find(b'S'), C)
    er, ec = divmod(joined.find(b'E'), C)
    fa = 1 << ((R - 1 - sr) * W + 1 + (C - 1 - sc))
    fb = 1 << ((R - 1 - er) * W + 1 + (C - 1 - ec))
    va, vb = fa, fb
    da = db = 0
    ca = cb = 1
    cells = R * C
    Rm1 = R - 1

    # ---- bitset phase ----
    expansions = 0
    ema = 1.0
    to_cell = False
    while fa and fb:
        if cb < ca:
            fb = (((fb << 1) | (fb >> 1) | (fb << W) | (fb >> W))
                  & mask & ~vb)
            db += 1
            if fb & va:
                return da + db
            vb |= fb
            cb = fb.bit_count()
            new_count = cb
        else:
            fa = (((fa << 1) | (fa >> 1) | (fa << W) | (fa >> W))
                  & mask & ~va)
            da += 1
            if fa & vb:
                return da + db
            va |= fa
            ca = fa.bit_count()
            new_count = ca
        expansions += 1
        if cells >= _SWITCH_MIN_CELLS and expansions >= 24:
            ema = ema * 0.88 + new_count * 0.12
            if (expansions >= _SWITCH_MIN_EXP and ema <= _SWITCH_EMA_MAX
                    and expansions % 8 == 0
                    and va.bit_count() + vb.bit_count()
                    <= _SWITCH_MAX_VISITED):
                to_cell = True
                break
    if not to_cell:
        return -1

    # ---- convert to cell state ----
    W2 = C + 2
    border = b'#' * W2
    padded = border + b'#' + b'##'.join(rows) + b'#' + border
    vis = bytearray(padded.translate(_TABW))
    sides = []
    for visited, frontier, dist, mark in ((va, fa, da, 1), (vb, fb, db, 2)):
        v = visited
        while v:
            lsb = v & -v
            chunk, off = divmod(lsb.bit_length() - 1, W)
            vis[(R - chunk) * W2 + (C - off + 1)] = mark
            v ^= lsb
        queue = []
        f = frontier
        while f:
            lsb = f & -f
            chunk, off = divmod(lsb.bit_length() - 1, W)
            queue.append((R - chunk) * W2 + (C - off + 1))
            f ^= lsb
        sides.append([queue, 0, len(queue), dist, mark])
    cur, oth = sides

    # ---- cell phase ----
    while True:
        if oth[2] - oth[1] < cur[2] - cur[1]:
            cur, oth = oth, cur
        q, head, end, dist, mark = cur
        omark = oth[4]
        odist = oth[3]
        append = q.append
        for u in q[head:end]:
            n = u - 1
            v = vis[n]
            if v == 0:
                vis[n] = mark
                append(n)
            elif v == omark:
                return dist + 1 + odist
            n = u + 1
            v = vis[n]
            if v == 0:
                vis[n] = mark
                append(n)
            elif v == omark:
                return dist + 1 + odist
            n = u - W2
            v = vis[n]
            if v == 0:
                vis[n] = mark
                append(n)
            elif v == omark:
                return dist + 1 + odist
            n = u + W2
            v = vis[n]
            if v == 0:
                vis[n] = mark
                append(n)
            elif v == omark:
                return dist + 1 + odist
        if len(q) == end:
            return -1
        cur[1] = end
        cur[2] = len(q)
        cur[3] = dist + 1


def solve(data):
    toks = data.split()
    if not toks:
        return []
    t = int(toks[0])
    idx = 1
    out = []
    for _ in range(t):
        R = int(toks[idx])
        C = int(toks[idx + 1])
        idx += 2
        rows = toks[idx:idx + R]
        idx += R
        out.append(_solve_maze(R, C, rows, b''.join(rows)))
    return out


def main():
    indir = os.environ.get('MAKEFUN_INPUT_DIR') or '/input'
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR') or '/output'
    try:
        names = os.listdir(indir)
    except OSError:
        names = []
    files = [n for n in names if n.endswith('.in')] or names
    if files:
        name = files[0]
        with open(os.path.join(indir, name), 'rb') as fh:
            data = fh.read()
        text = '\n'.join(map(str, solve(data))) + '\n'
        out_name = (name[:-3] if name.endswith('.in') else name) + '.out'
        try:
            with open(os.path.join(outdir, out_name), 'w') as fh:
                fh.write(text)
        except OSError:
            os.makedirs(outdir, exist_ok=True)
            with open(os.path.join(outdir, out_name), 'w') as fh:
                fh.write(text)
    else:
        data = sys.stdin.buffer.read()
        if data:
            sys.stdout.write('\n'.join(map(str, solve(data))) + '\n')


if __name__ == '__main__':
    main()
