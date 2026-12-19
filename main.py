"""32 Road Networks: multi-source shortest paths, fastest Python.

Each test holds T (1..32) directed weighted maps.  A map is 'N M S'
(N <= 5000 nodes, M <= 25000 one-way roads of length 0..10^6, S <= 10
hubs), the S hub indices, then M lines 'u v w'.  The answer per map is
the count of nodes reachable from any hub and the sum of their shortest
distances from the nearest hub.  Input is /input/<id>.in, output is
/output/<id>.out, one line per map; 0.75 s per test, least CPU wins.

Three exact solvers share one fast parse (all integers at once, roads
read from strided slices):

1. Packed Dijkstra (the general case).  Adjacency lists hold one packed
   integer per road, (v << 20) | w, and heap entries are packed too,
   (distance << 13) | node, so the inner loop unpacks with a shift and
   a mask instead of tuple indexing.  Self-loops are dropped while
   building (they can never shorten a distance), stale heap entries
   are skipped by comparing against the distance array, and the count
   and sum accumulate as nodes settle.  All hubs seed one Dijkstra, so
   ten hubs cost one run, not ten.
2. Dense small maps (M >= 1.5 * N^2): parallel roads are collapsed to
   their minimum in an N x N matrix while parsing, then a heap-free
   O(N^2) Dijkstra scans for the nearest unsettled node.  At 20-100
   nodes with 11,000-25,000 roads this removes most roads before the
   search starts.
3. Tiny weights (every road <= 10, e.g. the zero-length maps): Dial's
   algorithm with a circular bucket array of width max_w + 1.  Pending
   distances always lie within [d, d + max_w], so no heap is needed;
   a stale entry is recognised because its bucket is only revisited
   at its own (larger) distance.  heapq is imported lazily, only when
   a map actually needs it, so a test of nothing but tiny-weight and
   dense maps never pays its compile time in the read-only sandbox.

Distances and sums are exact Python integers (sums pass 10^13).
Standard library only, no network.
"""

import os

_INF = 1 << 62


def solve(data):
    """data: input bytes.  Returns the list of answer lines."""
    nums = list(map(int, data.split()))
    if not nums:
        return []
    push = pop = heapify = None
    out = []
    i = 1
    for _ in range(nums[0]):
        n, m, s = nums[i], nums[i + 1], nums[i + 2]
        i += 3
        hubs = nums[i:i + s]
        i += s
        end = i + 3 * m
        us = nums[i:end:3]
        vs = nums[i + 1:end:3]
        ws = nums[i + 2:end:3]
        i = end
        dist = [_INF] * n
        count = 0
        total = 0
        if n <= 400 and 2 * m >= 3 * n * n:
            # Dense small map: collapse parallel roads, heap-free search.
            # (M <= 25000 already forces N <= 129 here; the explicit bound
            # keeps the N x N matrix small whatever the brief allows.)
            rows = [[_INF] * n for _ in range(n)]
            for u, v, w in zip(us, vs, ws):
                if u != v and w < rows[u][v]:
                    rows[u][v] = w
            for h in hubs:
                dist[h] = 0
            used = bytearray(n)
            for _ in range(n):
                u = -1
                best = _INF
                for k, dk in enumerate(dist):
                    if not used[k] and dk < best:
                        best = dk
                        u = k
                if u < 0:
                    break
                used[u] = 1
                count += 1
                total += best
                for v, w in enumerate(rows[u]):
                    nd = best + w
                    if nd < dist[v]:
                        dist[v] = nd
            out.append(f"{count} {total}")
            continue
        adj = [[] for _ in range(n)]
        for u, v, w in zip(us, vs, ws):
            if u != v:
                adj[u].append((v << 20) | w)
        max_w = max(ws) if ws else 0
        if max_w <= 10:
            # Dial's algorithm: circular buckets, no heap.
            width = max_w + 1
            buckets = [[] for _ in range(width)]
            for h in hubs:
                dist[h] = 0
                buckets[0].append(h)
            pending = len(hubs)
            d = 0
            idx = 0
            while pending:
                bucket = buckets[idx]
                while bucket:
                    u = bucket.pop()
                    pending -= 1
                    if dist[u] != d:
                        continue
                    count += 1
                    total += d
                    for ed in adj[u]:
                        w = ed & 1048575
                        nd = d + w
                        v = ed >> 20
                        if nd < dist[v]:
                            dist[v] = nd
                            j = idx + w
                            if j >= width:
                                j -= width
                            buckets[j].append(v)
                            pending += 1
                d += 1
                idx += 1
                if idx == width:
                    idx = 0
        else:
            if push is None:
                from heapq import heappush as push, heappop as pop, heapify
            heap = []
            for h in hubs:
                dist[h] = 0
                heap.append(h)
            heapify(heap)
            while heap:
                e = pop(heap)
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
                        push(heap, (nd << 13) | v)
        out.append(f"{count} {total}")
    return out


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = sorted(name for name in os.listdir(input_dir)
                       if name.endswith(".in"))
    except OSError:
        return
    if not names:
        return
    name = names[0]
    with open(os.path.join(input_dir, name), "rb") as handle:
        data = handle.read()
    if not data:
        return
    text = "\n".join(solve(data)) + "\n"
    try:
        os.makedirs(output_dir, exist_ok=True)
        out_name = name[:-3] + ".out"
        with open(os.path.join(output_dir, out_name), "w") as handle:
            handle.write(text)
    except OSError:
        # A read-only output directory is not an error worth failing on.
        return


if __name__ == "__main__":
    main()
