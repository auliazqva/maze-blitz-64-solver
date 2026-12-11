# 64-Maze Blitz: Fastest Python Solver

[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/auliazqva/maze-blitz-64-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/auliazqva/maze-blitz-64-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the [make.fun bounty "64-Maze Blitz: Fastest Python Solver Wins"](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142):
for each maze in a batch, print the fewest 4-directional steps from `S` to
`E`, or `-1` if unreachable. Reads the batch from the single file in
`$MAKEFUN_INPUT_DIR` (fallback `/input`) and writes answers to the matching
`.out` file in `$MAKEFUN_OUTPUT_DIR` (fallback `/output`); with no input
file it falls back to stdin/stdout for the public sample check.

## Algorithm

Bidirectional BFS that always expands the smaller frontier first — a walled
pocket on either side is exhausted without exploring the open side, and
first contact is at the other side's outermost layer, so the sum of the two
depths at contact is the exact distance. Two engines share the search state:

- **Bitset engine** (default): the whole grid is one Python `int`, one bit
  per cell in padded rows, built with `bytes.translate` + `int(..., 2)` per
  row. A BFS level is four shifts/ORs plus two ANDs of C-implemented
  big-int ops, so a level costs O(grid words) regardless of frontier width
  — ideal for open, random-wall and room grids.
- **Cell engine**: flat padded grid, visited `bytearray` with walls
  pre-marked, list queues. If the frontier is still ~1–2 cells after 48
  expansions (serpentine / perfect-maze corridors), the search hands over
  to this engine, where a level costs O(frontier cells) instead of
  O(grid) — the visited set is still small at that point, so conversion
  is cheap.

Parsing is `bytes.split()` plus C-speed joins/translates; no per-cell
Python work happens before the search itself.

## Benchmarks (local, CPython 3.12, best of 10, solve only)

| batch | time |
|---|---|
| public practice (40 mazes, ~212k cells) | ~10 ms |
| 64 random-wall mazes 30–60² | ~6.8 ms |
| 19 open mazes 81–120² | ~19.5 ms |
| 29 room/door mazes | ~15.6 ms |
| 31 perfect mazes 61–119² | ~57 ms |
| 39 serpentine mazes (answer sum 145k) | ~107 ms |
| 17 open 120×120 (~245k cells) | ~26 ms |

For comparison, a plain deque BFS over `(row, col)`-free flat indices took
~39 ms on the practice batch, and the bitset engine alone ~12.4 ms.

## Correctness

Verified against the three public examples (including the practice batch)
and against a reference BFS on 894 generated mazes (random walls at several
densities, perfect/braided, serpentine, rooms, pockets, 2×N / N×2 edges,
boxed-in starts, diagonal-only exits), in default, bitset-only and
forced-cell-engine modes.
