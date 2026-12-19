"""Tests: kit examples, edge cases, branch-forcing fuzz vs a reference.

Run: python3 tests/test.py
"""
import heapq
import os
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from main import solve

ROOT = os.path.join(os.path.dirname(__file__), "..")
KIT = os.path.join(
    ROOT, "kitwork",
    "u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5-kit",
    "examples")
checks = 0


def encode(maps):
    parts = [str(len(maps))]
    for n, hubs, edges in maps:
        parts.append(f"{n} {len(edges)} {len(hubs)}")
        parts.append(" ".join(map(str, hubs)))
        parts.extend(f"{u} {v} {w}" for u, v, w in edges)
    return ("\n".join(parts) + "\n").encode()


def reference(maps):
    out = []
    for n, hubs, edges in maps:
        adj = [[] for _ in range(n)]
        for u, v, w in edges:
            adj[u].append((v, w))
        dist = [None] * n
        heap = []
        for h in hubs:
            dist[h] = 0
            heapq.heappush(heap, (0, h))
        while heap:
            d, u = heapq.heappop(heap)
            if d != dist[u]:
                continue
            for v, w in adj[u]:
                nd = d + w
                if dist[v] is None or nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
        reached = [d for d in dist if d is not None]
        out.append(f"{len(reached)} {sum(reached)}")
    return out


def expect(maps, wanted=None):
    global checks
    got = solve(encode(maps))
    want = wanted if wanted is not None else reference(maps)
    assert got == want, (maps, got, want)
    checks += 1


# Kit examples, exact bytes.
for name in ("ex1-brief", "ex2-edges", "p1-practice"):
    with open(os.path.join(KIT, "input", name + ".in"), "rb") as fh:
        data = fh.read()
    with open(os.path.join(KIT, "reference", name + ".out")) as fh:
        want = fh.read().splitlines()
    assert solve(data) == want, name
    checks += 1

# Brief sample.
expect([(5, [0, 3], [(0, 1, 4), (1, 2, 2), (3, 2, 1), (2, 4, 5),
                     (0, 4, 10), (3, 1, 10)])], ["5 11"])

# Edge cases.
expect([(1, [0], [])], ["1 0"])                       # one node, no roads
expect([(8, [3], [])], ["1 0"])                       # no roads at all
expect([(4, [0, 1, 2, 3], [])], ["4 0"])              # every node a hub
expect([(3, [0], [(0, 0, 5), (1, 1, 0), (2, 2, 7)])], ["1 0"])  # self-loops
expect([(3, [2], [(0, 1, 4), (1, 2, 4)])], ["1 0"])   # hub has no road out
expect([(4, [0], [(0, 1, 0), (1, 2, 0), (2, 3, 0)])], ["4 0"])  # zero roads
expect([(2, [0], [(0, 1, 9), (0, 1, 3), (0, 1, 7)])], ["2 3"])   # parallel
expect([(5, [0], [(0, 1, 1000000), (1, 2, 1000000),
                  (2, 3, 1000000), (3, 4, 1000000)])],
       ["5 10000000"])                                # long roads
expect([(3, [0], [(1, 2, 1)])], ["1 0"])              # unreachable part
# Directed: the road back does not exist.
expect([(2, [1], [(0, 1, 4)])], ["1 0"])
# Improvement by exactly the Dial bucket width (stale-entry trap):
# node 2 first reached at 7, then improved to 1 (max weight 5, width 6).
expect([(4, [0], [(0, 1, 5), (1, 2, 2), (0, 3, 0), (3, 2, 1)])], ["4 6"])
# Dense branch: many parallel roads on few nodes.
rng = random.Random(20261219)
dense = [(20, [0, 5], [(rng.randrange(20), rng.randrange(20),
                         rng.randint(0, 1000000)) for _ in range(11000)])]
expect(dense)
# 32 maps at once, mixed kinds.
maps = []
for _ in range(32):
    n = rng.randint(1, 300)
    maps.append((n, rng.sample(range(n), min(n, rng.randint(1, 10))),
                 [(rng.randrange(n), rng.randrange(n),
                   rng.randint(0, rng.choice([5, 10, 100, 1000000])))
                  for _ in range(rng.randint(0, 2000))]))
expect(maps)

# Fuzz vs reference, forcing each branch: tiny weights (Dial), dense
# small (matrix), general (packed heap), chains, grids, sparse.
for trial in range(600):
    kind = trial % 6
    if kind == 0:
        n = rng.randint(1, 200)
        edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 10))
                 for _ in range(rng.randint(0, 1500))]
    elif kind == 1:
        n = rng.randint(2, 60)
        edges = [(rng.randrange(n), rng.randrange(n),
                  rng.randint(0, 1000000)) for _ in range(rng.randint(500, 3000))]
    elif kind == 2:
        n = rng.randint(1, 500)
        edges = [(rng.randrange(n), rng.randrange(n),
                  rng.randint(0, 1000000)) for _ in range(rng.randint(0, 3000))]
    elif kind == 3:  # chain with shortcuts
        n = rng.randint(2, 400)
        edges = [(i, i + 1, rng.randint(0, 100)) for i in range(n - 1)]
        edges += [(rng.randrange(n), rng.randrange(n), rng.randint(0, 5000))
                  for _ in range(n)]
        rng.shuffle(edges)
    elif kind == 4:  # grid
        side = rng.randint(2, 25)
        n = side * side
        edges = []
        for r in range(side):
            for c in range(side):
                u = r * side + c
                if c + 1 < side:
                    edges.append((u, u + 1, rng.randint(0, 1000)))
                if r + 1 < side:
                    edges.append((u, u + side, rng.randint(0, 1000)))
        rng.shuffle(edges)
    else:  # sparse, mostly unreachable
        n = rng.randint(50, 800)
        edges = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 100000))
                 for _ in range(n // 2)]
    hubs = rng.sample(range(n), min(n, rng.randint(1, 10)))
    expect([(n, hubs, edges)])

# Program form: /input -> /output via env override, exit 0; a read-only
# output directory also exits 0.
with tempfile.TemporaryDirectory() as tmp:
    in_dir = os.path.join(tmp, "in")
    out_dir = os.path.join(tmp, "out")
    os.makedirs(in_dir)
    with open(os.path.join(in_dir, "case.in"), "wb") as fh:
        fh.write(encode([(5, [0, 3], [(0, 1, 4), (1, 2, 2), (3, 2, 1),
                                       (2, 4, 5), (0, 4, 10), (3, 1, 10)])]))
    env = dict(os.environ, MAKEFUN_INPUT_DIR=in_dir, MAKEFUN_OUTPUT_DIR=out_dir)
    run = subprocess.run([sys.executable, "-P", "-s",
                          os.path.join(ROOT, "main.py")],
                         env=env, capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    with open(os.path.join(out_dir, "case.out")) as fh:
        assert fh.read() == "5 11\n"
    checks += 1
    os.chmod(out_dir, 0o500)
    try:
        run = subprocess.run([sys.executable, "-P", "-s",
                              os.path.join(ROOT, "main.py")],
                             env=env, capture_output=True, text=True)
        assert run.returncode == 0, run.stderr
        checks += 1
    finally:
        os.chmod(out_dir, 0o700)

print(f"all {checks} checks passed")
