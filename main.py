"""Exact single-source shortest paths on a sparse directed graph.

Input (the only .in file in $MAKEFUN_INPUT_DIR, default /input):
    N M Q, then M lines "u v w" (directed edge, 0 <= w <= 10**12),
    then Q lines "s t".  Nodes are 0..N-1.
Output ($MAKEFUN_OUTPUT_DIR/<id>.out, default /output):
    Q lines, the exact least weight from s to t, or -1 if unreachable.

Method: queries are grouped by source (repeated pairs collapse), and one
search runs per distinct source, stopping as soon as every target asked
from that source is settled.  Edge weights are non-negative, so the search
is Dijkstra; the variant follows the weights actually present:

  * all weights 0      -> plain reachability walk (every reached node is 0)
  * max weight <= 2    -> Dial's bucket Dijkstra (circular buckets)
  * otherwise          -> binary-heap Dijkstra

Edges are packed into single ints (v << 40 | w; w < 2**40 by the bounds)
and heap entries likewise (dist << shift | node), so the hot loops move
plain ints instead of tuples.  Distances are exact Python ints throughout,
so answers past 2**53 stay exact.  With many sources a stamp array avoids
allocating a fresh distance list of length N per source.
"""

import os
from heapq import heappop, heappush

WMASK = (1 << 40) - 1
INF = 1 << 62


def search_heap(adj, src, is_target, remaining, dist, shift, mask):
    """Heap Dijkstra from src until every target is settled. dist is fresh.

    Targets are marked in a bytearray: testing a byte beats hashing the
    node id into a dict on every heap pop (measured on the practice case).
    """
    dist[src] = 0
    heap = [src]
    push = heappush
    pop = heappop
    while heap:
        code = pop(heap)
        d = code >> shift
        u = code & mask
        if d != dist[u]:
            continue
        if is_target[u]:
            remaining -= 1
            if remaining == 0:
                return
        for e in adj[u]:
            v = e >> 40
            nd = d + (e & WMASK)
            if nd < dist[v]:
                dist[v] = nd
                push(heap, (nd << shift) | v)


def search_heap_stamp(adj, src, is_target, remaining, dist, seen, mark,
                      shift, mask):
    """Heap Dijkstra reusing dist/seen across sources via a stamp."""
    seen[src] = mark
    dist[src] = 0
    heap = [src]
    push = heappush
    pop = heappop
    while heap:
        code = pop(heap)
        d = code >> shift
        u = code & mask
        if d != dist[u]:
            continue
        if is_target[u]:
            remaining -= 1
            if remaining == 0:
                return
        for e in adj[u]:
            v = e >> 40
            nd = d + (e & WMASK)
            if seen[v] != mark or nd < dist[v]:
                seen[v] = mark
                dist[v] = nd
                push(heap, (nd << shift) | v)


def search_dial(adj, src, is_target, remaining, dist, max_w):
    """Dial's algorithm for tiny integer weights (max_w <= 2).

    Queued distances never exceed the current distance + max_w, so
    max_w + 1 circular buckets suffice.  A stale bucket entry is recognised
    because the node's distance no longer equals the bucket's distance.
    """
    size = max_w + 1
    buckets = [[] for _ in range(size)]
    dist[src] = 0
    buckets[0].append(src)
    queued = 1
    d = 0
    while queued:
        bucket = buckets[d % size]
        if not bucket:
            d += 1
            continue
        u = bucket.pop()
        queued -= 1
        if dist[u] != d:
            continue
        if is_target[u]:
            remaining -= 1
            if remaining == 0:
                return
        for e in adj[u]:
            v = e >> 40
            nd = d + (e & WMASK)
            if nd < dist[v]:
                dist[v] = nd
                buckets[nd % size].append(v)
                queued += 1


def search_zero(adj, src, is_target, remaining, dist):
    """All weights are 0: reachable means distance 0."""
    dist[src] = 0
    stack = [src]
    while stack:
        u = stack.pop()
        if is_target[u]:
            remaining -= 1
            if remaining == 0:
                return
        for e in adj[u]:
            v = e >> 40
            if dist[v] == INF:
                dist[v] = 0
                stack.append(v)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    if len(names) != 1:
        raise SystemExit("expected exactly one .in file in %s" % in_dir)
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))
    if len(nums) < 3:
        raise SystemExit("input too short")
    n, m, q = nums[0], nums[1], nums[2]
    if len(nums) != 3 + 3 * m + 2 * q:
        raise SystemExit("input length does not match N M Q header")

    answers = [-1] * q
    # Group queries by source; identical (s, t) pairs share one slot.
    by_source = {}
    base = 3 + 3 * m
    it = iter(nums[base:])
    for i, (s, t) in enumerate(zip(it, it)):
        if s == t:
            answers[i] = 0
        else:
            targets = by_source.get(s)
            if targets is None:
                by_source[s] = targets = {}
            slot = targets.get(t)
            if slot is None:
                targets[t] = [i]
            else:
                slot.append(i)

    if by_source and m:
        adj = [[] for _ in range(n)]
        max_w = 0
        it = iter(nums[3:base])
        for u, v, w in zip(it, it, it):
            if u == v:
                continue  # a self-loop of weight >= 0 never shortens a path
            adj[u].append((v << 40) | w)
            if w > max_w:
                max_w = w
        del nums

        shift = max(15, n.bit_length())
        mask = (1 << shift) - 1
        # Fresh distance lists are cheapest for a few sources; with many
        # sources the stamp arrays avoid O(sources * N) allocation.
        use_stamp = max_w > 2 and len(by_source) * n > 2_000_000
        if use_stamp:
            dist = [0] * n
            seen = [0] * n
            mark = 0
        is_target = bytearray(n)
        for src, targets in by_source.items():
            for t in targets:
                is_target[t] = 1
            if max_w == 0:
                dist = [INF] * n
                search_zero(adj, src, is_target, len(targets), dist)
                for t, idxs in targets.items():
                    if dist[t] == 0:
                        for i in idxs:
                            answers[i] = 0
            elif max_w <= 2:
                dist = [INF] * n
                search_dial(adj, src, is_target, len(targets), dist, max_w)
                for t, idxs in targets.items():
                    d = dist[t]
                    if d != INF:
                        for i in idxs:
                            answers[i] = d
            elif use_stamp:
                mark += 1
                search_heap_stamp(adj, src, is_target, len(targets), dist,
                                  seen, mark, shift, mask)
                for t, idxs in targets.items():
                    if seen[t] == mark:
                        d = dist[t]
                        for i in idxs:
                            answers[i] = d
            else:
                dist = [INF] * n
                search_heap(adj, src, is_target, len(targets), dist,
                            shift, mask)
                for t, idxs in targets.items():
                    d = dist[t]
                    if d != INF:
                        for i in idxs:
                            answers[i] = d
            for t in targets:
                is_target[t] = 0

    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, name[:-3] + ".out")
    with open(out_path, "w") as fh:
        fh.write("\n".join(map(str, answers)))
        fh.write("\n")


if __name__ == "__main__":
    main()
