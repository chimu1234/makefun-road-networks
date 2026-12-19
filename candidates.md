# Candidates: 32 Road Networks

Gate (official kit, verified before building): free entry, $0 fee (no
`entry_fee`, no `handed_over_places` in `competition.yaml`; summary and
description both state "Free entry ($0 fee)"), $2 across 3 places
($1.00 / $0.60 / $0.40), deadline Dec 20, 2026, 01:00 UTC (09:00
Beijing). `main.py`, Python 3.13, standard library only, run as
`python3 -P -s main.py`; reads the one `/input/<id>.in`, writes
`/output/<id>.out`, one `count sum` line per map. T = 1..32 maps, each
N <= 5000 nodes, M <= 25000 directed roads of length 0..10^6 (parallel
roads and self-loops allowed), S = 1..10 hubs; answer is the reachable
count and the sum of nearest-hub shortest distances. Hidden tests:
14 tests, roughly 30,000-80,000 roads each, 0.75 s wall cap per test
including Python start; ranking is least CPU time (trimmed mean of 5
timed runs, net of a do-nothing control) among entries passing every
hidden test. Repo at most 1 MiB, source only.

## Approaches benchmarked

All candidates share the same parse (all integers at once via
`map(int, data.split())`, roads read from strided slices) except
ref-tuples, which builds by index. Generated mixes mirror the kit's
hidden-test descriptions at kit scale; timings are interleaved
medians of 7 on the build machine (Python 3.12, shared CPU), parse and
build included, process start excluded. Reproduce with
`python3 tests/bench.py`.

| mix | ref-tuples | packed | flat | bucket-dict | final |
|---|---:|---:|---:|---:|---:|
| practice-like (20 maps) | 75.3 | 77.3 | 78.7 | 75.1 | **74.0** |
| largest (5000/25000 + 4800/24000) | 63.4 | **54.3** | 59.2 | 59.8 | 57.5 |
| dense (20-300 nodes, 11k-25k roads) | 87.7 | 73.4 | 85.0 | 76.9 | **69.1** |
| zero (15 maps, weights 0-5) | 57.5 | 52.6 | 56.8 | **48.8** | 50.7 |
| chain (4 x 4000 nodes + shortcuts) | 85.9 | **77.5** | 82.5 | 82.8 | 80.9 |
| grid (3 x 70x70, both ways) | 67.8 | **60.6** | 67.3 | 66.1 | 63.8 |
| sparse32 (32 small maps) | **29.7** | 34.0 | 33.5 | 32.0 | 31.6 |
| **total of medians (ms)** | 467.3 | 429.7 | 463.0 | 441.5 | **427.6** |

- **ref-tuples**: adjacency lists of `(v, w)` tuples, heap of
  `(distance, node)` — the kit reference's shape. Wins only sparse32,
  where strided-slice building costs more than it saves.
- **packed**: adjacency as packed integers `(v << 20) | w`, heap
  entries packed `(distance << 13) | node`, self-loops dropped at
  build, all hubs seeding one Dijkstra. The general-case winner.
- **flat**: counting-sort flat edge array + packed heap (the shape the
  kit rules clock at 0.17 s vs the reference's 0.18 s on their test
  machine). Slower here: the index-range inner loop loses to direct
  list iteration.
- **bucket-dict**: heap over distinct distances only, nodes in dict
  buckets. Best on zero-weight maps, worse on chains/grids where
  distinct distances are many.
- **final** (`main.py`): packed core, plus two exact special cases
  chosen per map — dense small maps (`M >= 1.5 * N^2`, threshold swept
  at N = 20..300: matrix wins at ratio >= ~1.5, loses below) collapse
  parallel roads into a min-matrix and run a heap-free O(N^2)
  Dijkstra; tiny-weight maps (max road <= 10) run Dial's algorithm on
  a circular bucket array of width `max_w + 1`, no heap at all.
  `heapq` is imported lazily, so a test of only dense/tiny-weight maps
  never pays its compile time in the read-only sandbox (the kit rules
  put that at ~0.01 s of CPU). Bucket-dict edges out Dial on the zero
  mix in-process (48.8 vs 50.7 ms) but needs the heap import Dial
  avoids; Dial is the safer net win on the graders.

Also measured and rejected: `array('l')` number storage (slower on
every mix), index-loop and iterator-zip adjacency building, prebound
`append` methods, list-comprehension building, `[int(t) for t in ...]`
parsing — all slower than `map(int, ...)` plus strided-slice zip.

## Verification

- All 3 kit examples match the reference outputs exactly; as a
  program (`python3 -P -s main.py`, `/input` -> `/output`) the
  practice example runs in 86 ms median including process start on
  the build machine, against the 750 ms cap.
- `tests/test.py`: 619 checks — kit examples, edge cases (one node,
  no roads, all hubs, self-loops, hub with no road out, zero roads,
  parallel roads, long roads, unreachable parts, directedness, the
  Dial stale-entry width trap, a dense 20-node/11,000-road map, 32
  mixed maps), 600 fuzz maps forcing each branch against an
  independent heap reference, program-form run, read-only output
  directory exits 0.

Chris was unavailable for a judge pick; the top candidate (final) was
taken, per the compact one-round rule for 3-place bounties (quality
guide appendices AC/AH: brief anchor verbatim in the title, measured
proof after it).
