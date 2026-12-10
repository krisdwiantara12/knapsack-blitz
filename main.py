#!/usr/bin/env python3
"""0/1 Knapsack Blitz — exact solver, fastest-first hybrid.

Reads a batch from stdin: first line T, then per case a line N W,
then N lines of weight value. Writes one line per case: the maximum
achievable total value within capacity W. Exact optimal integer.

Strategy (chosen by benchmarking, see README.md):
  1. Preprocess: free (w==0, v>0) items, drop useless items.
  2. Branch-and-bound first, items sorted by value density, with a
     fractional-knapsack upper bound computed from prefix sums
     (O(log N) per node via bisect). On the random / correlated /
     subset-sum regimes we tested it is 10-1000x faster than DP
     because the greedy bound is almost tight and prunes everything.
  3. Safety valve: if B&B exceeds its node/time budget (adversarial
     instance), abort it and fall back to an exact DP — by weight
     when N*W is small, meet-in-the-middle when N <= 42, by value
     when N*sumV is small, else a sparse Pareto frontier.
     So the worst case is a bounded DP, never an exponential blow-up.

Pure standard library. No network, no numpy, no recursion.
"""
import sys
import time
from bisect import bisect_right

# B&B safety valve: abort a case after this many expansions or seconds,
# then fall back to an exact DP. Easy cases use a few hundred nodes.
_BB_NODE_LIMIT = 400_000
_BB_TIME_LIMIT = 0.8


def _solve_bnb(items, W, total_value):
    """Branch-and-bound. items: list of (w, v) sorted by density desc.
    Returns optimal value, or None if the node/time budget is exceeded."""
    n = len(items)
    cum_w = [0] * (n + 1)
    cum_v = [0] * (n + 1)
    for i, (w, v) in enumerate(items):
        cum_w[i + 1] = cum_w[i] + w
        cum_v[i + 1] = cum_v[i] + v

    # Greedy lower bound (density order).
    cap = W
    best = 0
    for w, v in items:
        if w <= cap:
            cap -= w
            best += v
    if best == total_value:
        return best

    ws = [w for w, _ in items]
    vs = [v for _, v in items]
    start = time.perf_counter()
    nodes = 0
    # Stack of (idx, cap, value). Push skip first so take is explored first.
    stack = [(0, W, 0)]
    while stack:
        idx, c, val = stack.pop()
        nodes += 1
        if nodes & 1023 == 0:
            if nodes > _BB_NODE_LIMIT:
                return None
            if time.perf_counter() - start > _BB_TIME_LIMIT:
                return None
        if idx >= n or c == 0:
            continue
        # Fractional upper bound from idx with capacity c, via prefix sums.
        target = cum_w[idx] + c
        k = bisect_right(cum_w, target, idx + 1, n + 1) - 1
        # k is the last index fully taken; cum_w[k] - cum_w[idx] <= c
        bound = val + (cum_v[k] - cum_v[idx])
        if k < n:
            rem = c - (cum_w[k] - cum_w[idx])
            if rem:
                bound += vs[k] * rem / ws[k]
        # floor(bound) <= best  =>  no integer value > best is possible.
        if int(bound) <= best:
            continue
        w = ws[idx]
        v = vs[idx]
        if w <= c:
            nv = val + v
            if nv > best:
                best = nv
                if best == total_value:
                    return best
            stack.append((idx + 1, c, val))
            stack.append((idx + 1, c - w, nv))
        else:
            stack.append((idx + 1, c, val))
    return best


def _dp_weight(items, W):
    dp = [0] * (W + 1)
    for w, v in items:
        if w > W:
            continue
        for c in range(W, w - 1, -1):
            nv = dp[c - w] + v
            if nv > dp[c]:
                dp[c] = nv
    return dp[W]


def _dp_value(items, W, total_value):
    inf = 10 ** 30
    dp = [inf] * (total_value + 1)
    dp[0] = 0
    cur = 0
    for w, v in items:
        for s in range(cur, -1, -1):
            nw = dp[s] + w
            if nw < dp[s + v]:
                dp[s + v] = nw
        cur += v
    for s in range(total_value, -1, -1):
        if dp[s] <= W:
            return s
    return 0


def _sparse(items, W):
    frontier = [(0, 0)]
    for w, v in items:
        if w > W:
            continue
        cand = [(wt + w, val + v) for wt, val in frontier if wt + w <= W]
        if not cand:
            continue
        merged = []
        i = j = 0
        nf, nc = len(frontier), len(cand)
        while i < nf or j < nc:
            if j >= nc or (i < nf and frontier[i][0] <= cand[j][0]):
                merged.append(frontier[i])
                i += 1
            else:
                merged.append(cand[j])
                j += 1
        pruned = []
        best = -1
        for wt, val in merged:
            if pruned and pruned[-1][0] == wt:
                if val > pruned[-1][1]:
                    pruned[-1] = (wt, val)
                    if val > best:
                        best = val
                continue
            if val > best:
                pruned.append((wt, val))
                best = val
        frontier = pruned
    return frontier[-1][1] if frontier else 0


def _mitm(items, W):
    n = len(items)
    half = n // 2
    # Pareto frontier per half (same merge as _sparse, on half the items).
    def half_frontier(part):
        fr = [(0, 0)]
        for w, v in part:
            if w > W:
                continue
            cand = [(wt + w, val + v) for wt, val in fr if wt + w <= W]
            if not cand:
                continue
            merged = []
            i = j = 0
            nf, nc = len(fr), len(cand)
            while i < nf or j < nc:
                if j >= nc or (i < nf and fr[i][0] <= cand[j][0]):
                    merged.append(fr[i])
                    i += 1
                else:
                    merged.append(cand[j])
                    j += 1
            pr = []
            best = -1
            for wt, val in merged:
                if pr and pr[-1][0] == wt:
                    if val > pr[-1][1]:
                        pr[-1] = (wt, val)
                        if val > best:
                            best = val
                    continue
                if val > best:
                    pr.append((wt, val))
                    best = val
            fr = pr
        return fr

    A = half_frontier(items[:half])
    B = half_frontier(items[half:])
    bw = [wt for wt, _ in B]
    best = 0
    for wt, val in A:
        idx = bisect_right(bw, W - wt) - 1
        if idx >= 0:
            tot = val + B[idx][1]
            if tot > best:
                best = tot
    return best


def solve_one(items, W):
    # Preprocess.
    free = 0
    kept = []
    total_w = 0
    total_v = 0
    for w, v in items:
        if w == 0:
            if v > 0:
                free += v
        elif w > 0 and v > 0 and w <= W:
            kept.append((w, v))
            total_w += w
            total_v += v
    if not kept:
        return free
    if total_w <= W:
        return free + total_v
    if len(kept) == 1:
        return free + kept[0][1]

    # Density order for branch-and-bound.
    kept.sort(key=lambda x: (-x[1] / x[0], x[0]))
    ans = _solve_bnb(kept, W, total_v)
    if ans is not None:
        return free + ans

    # Fallback (B&B budget exceeded): exact DP, cheapest applicable one.
    n = len(kept)
    if W * n <= 5_000_000:
        return free + _dp_weight(kept, W)
    if n <= 42:
        return free + _mitm(kept, W)
    if total_v * n <= 5_000_000:
        return free + _dp_value(kept, W, total_v)
    return free + _sparse(kept, W)


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    if not data:
        return
    t = data[0]
    pos = 1
    out = []
    for _ in range(t):
        if pos + 1 >= len(data):
            break
        n = data[pos]
        W = data[pos + 1]
        pos += 2
        items = []
        for _ in range(n):
            if pos + 1 >= len(data):
                break
            items.append((data[pos], data[pos + 1]))
            pos += 2
        out.append(str(solve_one(items, W)))
    sys.stdout.write("\n".join(out))


if __name__ == "__main__":
    main()
