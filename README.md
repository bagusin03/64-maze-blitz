[![make.fun](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/competitions/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bagusin03/64-maze-blitz/rank.svg)](https://make.fun/competitions/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/bagusin03/64-maze-blitz/reward.svg)](https://make.fun/competitions/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

# 64-Maze Blitz: Fastest Python Solver

A fast, exact Python 3.13 solver for batches of 2D grid mazes, for the
make.fun bounty "64-Maze Blitz: Fastest Python Solver Wins".

**Entrypoint:** `main.py` (stdlib only) reads the batch from
`/input/<id>.in` and writes one line per maze to `/output/<id>.out`:
the fewest 4-directional steps from `S` to `E`, or `-1` if unreachable.
Offline and deterministic — every run produces byte-identical output.

**Method (hybrid, chosen per maze):** open mazes are solved with a
single-int bitset BFS (the whole maze is one Python int; one layer is a
dozen big-int ops), otherwise with a bidirectional BFS over a flat grid
padded with walls (one signed distance array, smaller frontier first,
proven-optimal meeting test). The bitset search carries a 512-layer cap
with a bidirectional fallback, so it can never blow up on a long
winding corridor.

**Local results:** correct on all 3 public examples and on 28 synthetic
hidden-like test packs (two seeds, all 12 hidden-test shapes); slowest
full-process wall time 108 ms against the 750 ms cap.
