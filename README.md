# 32 Road Networks: Packed Dijkstra + Dense Matrix + Dial Buckets, Practice Example in 86 ms

[![Bounty](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![Rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/chimu1234/makefun-road-networks/rank.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![Reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/chimu1234/makefun-road-networks/reward.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

Entry for the make.fun bounty [32 Road Networks: Fastest Python Shortest Paths](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5): for each of up to 32 directed weighted maps (N <= 5000 nodes, M <= 25000 roads of length 0..10^6, up to 10 hubs), print the count of nodes reachable from any hub and the sum of their shortest distances from the nearest hub, in pure Python (standard library only); least CPU time wins. Free entry ($0 fee, verified in the official kit), $2 across 3 places, deadline December 20, 2026, 09:00 Beijing time.

## How it works

`main.py` parses every integer at once and reads roads from strided slices, then picks one of three exact solvers per map:

1. **Packed Dijkstra** (the general case). Adjacency lists hold one packed integer per road, `(v << 20) | w`; heap entries are packed too, `(distance << 13) | node`, so the inner loop unpacks with a shift and a mask instead of tuple indexing. Self-loops are dropped while building, stale heap entries are skipped against the distance array, the count and sum accumulate as nodes settle, and all hubs seed a single Dijkstra — ten hubs cost one run, not ten.
2. **Dense small maps** (`M >= 1.5 * N^2`, e.g. 20-100 nodes with 11,000-25,000 mostly parallel roads): parallel roads collapse to their minimum in an N x N matrix while parsing, then a heap-free O(N^2) Dijkstra scans for the nearest unsettled node.
3. **Tiny weights** (every road <= 10, e.g. the zero-length maps): Dial's algorithm on a circular bucket array of width `max_w + 1` — pending distances always lie within `[d, d + max_w]`, so no heap is needed. `heapq` is imported lazily, only when a map actually needs it, so a test of nothing but dense and tiny-weight maps never pays its compile time in the read-only sandbox.

Distances and sums are exact Python integers (sums pass 10^13).

Measured on the build machine (Python 3.12, shared CPU; full tables in [candidates.md](candidates.md)): across seven kit-scale generated mixes (practice-like, largest, dense, zero-weight, chain, grid, 32 sparse maps) the final solver totals 428 ms of medians against 467 ms for a reference-style tuple Dijkstra, 463 ms for flat counting-sort arrays and 442 ms for a distinct-distance bucket heap. All three kit examples match the reference outputs exactly, the practice example runs in 86 ms median including process start against the 750 ms cap, and 619 test checks pass.

## Run

```sh
python3 -P -s main.py   # reads /input/<id>.in, writes /output/<id>.out
python3 tests/test.py   # kit examples, edges, branch-forcing fuzz
python3 tests/bench.py  # candidate benchmark on kit-scale mixes
```

`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` override the input/output directories for local runs. A read-only output directory exits 0. Python standard library only, no network, no dependencies.

## License

MIT — see [LICENSE](LICENSE).
