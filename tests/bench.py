"""Candidate benchmark on kit-scale generated mixes, interleaved timing.

Candidates:
  ref-tuples   adjacency of (v, w) tuples, heap of (distance, node)
  packed       packed-integer adjacency + packed heap entries only
  flat         counting-sort flat arrays + packed heap
  bucket-dict  packed adjacency, heap over distinct distances only
  final        main.solve: packed + dense matrix + Dial tiny weights

Run: python3 tests/bench.py
"""
import os
import random
import statistics
import sys
import time
from heapq import heappush, heappop, heapify

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from main import solve as solve_final

INF = 1 << 62


def gen(kind, rng):
    maps = []

    def rand_map(n, m, s, wlo, whi):
        return (n, rng.sample(range(n), min(s, n)),
                [(rng.randrange(n), rng.randrange(n), rng.randint(wlo, whi))
                 for _ in range(m)])

    if kind == "practice-like":
        for _ in range(20):
            maps.append(rand_map(rng.randint(200, 1700), rng.randint(600, 6500),
                                 rng.randint(1, 10), 0,
                                 rng.choice([10, 100, 1000, 60000, 1000000])))
    elif kind == "largest":
        maps.append(rand_map(5000, 25000, 10, 0, 1000000))
        maps.append(rand_map(4800, 24000, 10, 0, 1000000))
    elif kind == "dense":
        for n, m in [(20, 11000), (50, 15000), (100, 25000),
                     (200, 20000), (300, 25000), (300, 11000)]:
            maps.append(rand_map(n, m, 3, 0, 1000000))
    elif kind == "zero":
        for _ in range(15):
            maps.append(rand_map(rng.randint(500, 3000),
                                 rng.randint(2000, 5000),
                                 rng.randint(1, 10), 0, 5))
    elif kind == "chain":
        for _ in range(4):
            n = 4000
            edges = [(i, i + 1, rng.randint(1, 100)) for i in range(n - 1)]
            for _ in range(12000):
                u = rng.randrange(n - 1)
                edges.append((u, min(n - 1, u + rng.randint(1, 50)),
                              rng.randint(1, 5000)))
            rng.shuffle(edges)
            maps.append((n, [0, 1, 2], edges))
    elif kind == "grid":
        for _ in range(3):
            side = 70
            n = side * side
            edges = []
            for r in range(side):
                for c in range(side):
                    u = r * side + c
                    if c + 1 < side:
                        edges.append((u, u + 1, rng.randint(1, 1000)))
                        edges.append((u + 1, u, rng.randint(1, 1000)))
                    if r + 1 < side:
                        edges.append((u, u + side, rng.randint(1, 1000)))
                        edges.append((u + side, u, rng.randint(1, 1000)))
            rng.shuffle(edges)
            maps.append((n, rng.sample(range(n), 5), edges))
    elif kind == "sparse32":
        for _ in range(32):
            n = rng.randint(200, 1200)
            maps.append(rand_map(n, rng.randint(n, 2 * n),
                                 rng.randint(1, 10), 0, 100000))
    return maps


def encode(maps):
    parts = [str(len(maps))]
    for n, hubs, edges in maps:
        parts.append(f"{n} {len(edges)} {len(hubs)}")
        parts.append(" ".join(map(str, hubs)))
        parts.extend(f"{u} {v} {w}" for u, v, w in edges)
    return ("\n".join(parts) + "\n").encode()


def parse(data):
    return list(map(int, data.split()))


def solve_ref(data):
    nums = parse(data)
    i = 1
    out = []
    for _ in range(nums[0]):
        n, m, s = nums[i], nums[i + 1], nums[i + 2]
        i += 3
        hubs = nums[i:i + s]
        i += s
        adj = [[] for _ in range(n)]
        for _ in range(m):
            adj[nums[i]].append((nums[i + 1], nums[i + 2]))
            i += 3
        dist = [INF] * n
        heap = []
        for h in hubs:
            dist[h] = 0
            heappush(heap, (0, h))
        count = total = 0
        while heap:
            d, u = heappop(heap)
            if d != dist[u]:
                continue
            count += 1
            total += d
            for v, w in adj[u]:
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    heappush(heap, (nd, v))
        out.append(f"{count} {total}")
    return out


def solve_packed(data):
    nums = parse(data)
    i = 1
    out = []
    for _ in range(nums[0]):
        n, m, s = nums[i], nums[i + 1], nums[i + 2]
        i += 3
        hubs = nums[i:i + s]
        i += s
        adj = [[] for _ in range(n)]
        end = i + 3 * m
        for u, v, w in zip(nums[i:end:3], nums[i + 1:end:3], nums[i + 2:end:3]):
            if u != v:
                adj[u].append((v << 20) | w)
        i = end
        dist = [INF] * n
        heap = []
        for h in hubs:
            dist[h] = 0
            heap.append(h)
        heapify(heap)
        count = total = 0
        while heap:
            e = heappop(heap)
            d = e >> 13
            u = e & 8191
            if d != dist[u]:
                continue
            count += 1
            total += d
            for ed in adj[u]:
                nd = d + (ed & 1048575)
                v = ed >> 20
                if nd < dist[v]:
                    dist[v] = nd
                    heappush(heap, (nd << 13) | v)
        out.append(f"{count} {total}")
    return out


def solve_flat(data):
    nums = parse(data)
    i = 1
    out = []
    for _ in range(nums[0]):
        n, m, s = nums[i], nums[i + 1], nums[i + 2]
        i += 3
        hubs = nums[i:i + s]
        i += s
        end = i + 3 * m
        us = nums[i:end:3]
        deg = [0] * (n + 1)
        for u in us:
            deg[u + 1] += 1
        for k in range(n):
            deg[k + 1] += deg[k]
        flat = [0] * m
        cur = deg[:]
        for u, v, w in zip(us, nums[i + 1:end:3], nums[i + 2:end:3]):
            flat[cur[u]] = (v << 20) | w
            cur[u] += 1
        i = end
        dist = [INF] * n
        heap = []
        for h in hubs:
            dist[h] = 0
            heap.append(h)
        heapify(heap)
        count = total = 0
        while heap:
            e = heappop(heap)
            d = e >> 13
            u = e & 8191
            if d != dist[u]:
                continue
            count += 1
            total += d
            for k in range(deg[u], deg[u + 1]):
                ed = flat[k]
                nd = d + (ed & 1048575)
                v = ed >> 20
                if nd < dist[v]:
                    dist[v] = nd
                    heappush(heap, (nd << 13) | v)
        out.append(f"{count} {total}")
    return out


def solve_bucket(data):
    nums = parse(data)
    i = 1
    out = []
    for _ in range(nums[0]):
        n, m, s = nums[i], nums[i + 1], nums[i + 2]
        i += 3
        hubs = nums[i:i + s]
        i += s
        adj = [[] for _ in range(n)]
        end = i + 3 * m
        for u, v, w in zip(nums[i:end:3], nums[i + 1:end:3], nums[i + 2:end:3]):
            if u != v:
                adj[u].append((v << 20) | w)
        i = end
        dist = [INF] * n
        buckets = {0: list(hubs)}
        for h in hubs:
            dist[h] = 0
        heap = [0]
        count = total = 0
        while heap:
            d = heappop(heap)
            bucket = buckets.pop(d, None)
            if bucket is None:
                continue
            for u in bucket:
                if dist[u] != d:
                    continue
                count += 1
                total += d
                for ed in adj[u]:
                    nd = d + (ed & 1048575)
                    v = ed >> 20
                    if nd < dist[v]:
                        dist[v] = nd
                        b = buckets.get(nd)
                        if b is None:
                            buckets[nd] = [v]
                            heappush(heap, nd)
                        else:
                            b.append(v)
        out.append(f"{count} {total}")
    return out


CANDIDATES = [("ref-tuples", solve_ref), ("packed", solve_packed),
              ("flat", solve_flat), ("bucket-dict", solve_bucket),
              ("final", solve_final)]


def main():
    rng = random.Random(20261219)
    kinds = ["practice-like", "largest", "dense", "zero",
             "chain", "grid", "sparse32"]
    totals = {name: 0.0 for name, _ in CANDIDATES}
    for kind in kinds:
        data = encode(gen(kind, rng))
        expect = solve_ref(data)
        times = {name: [] for name, _ in CANDIDATES}
        for _ in range(7):  # interleaved, to cancel machine drift
            for name, fn in CANDIDATES:
                t0 = time.perf_counter()
                got = fn(data)
                times[name].append(time.perf_counter() - t0)
                assert got == expect, (kind, name)
        print(f"\n{kind}: {len(data)} bytes")
        for name, _ in CANDIDATES:
            med = statistics.median(times[name]) * 1000
            totals[name] += med
            print(f"  {name:12s} median {med:7.1f} ms")
    print("\ntotal of medians:")
    for name, _ in CANDIDATES:
        print(f"  {name:12s} {totals[name]:7.1f} ms")


if __name__ == "__main__":
    main()
