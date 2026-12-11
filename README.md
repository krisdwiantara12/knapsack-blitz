[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) [![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/krisdwiantara12/knapsack-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) [![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/krisdwiantara12/knapsack-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

# 0/1 Knapsack Blitz: Fastest Solver Wins

Entry for https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313

## Bounty (verified from the bounty page, 9 Dec 2026)

- Reward: **$2 USDC, 3 places paid — 1st $1.20, 2nd $0.50, 3rd $0.30**
  (escrow locked on Solana since 8 Dec 2026 08:29 UTC).
- Entry fee: **none stated on the page** — free, per the grinder rule.
- Ends: **Fri, 11 Dec 2026, 10:00 PM UTC (Sat, 12 Dec 2026, 05:00 WIB)**.
- Brief: one Python 3.13 program, standard library only, no network.
  Reads a batch from stdin: first line `T`, then per case a line `N W`,
  then `N` lines of `weight value`. Writes one line per case: the
  maximum achievable total value within capacity `W`. Every answer
  must be the exact optimal integer; approximate answers fail.
  Entries passing every hidden case are timed over repeated runs
  against a do-nothing control; least CPU time takes the top places.
- No sample input/output, no N/W limits, and no entry-fee field were
  shown on the page — so the solver is built to be exact and fast
  across regimes (small/large N, small/huge W, random/correlated/
  subset-sum), not tuned to one assumed size.

## Program

`main.py` — pure standard library (no numpy, no network, no recursion).

1. **Preprocess:** free items (`w==0, v>0`) are taken outright;
   useless items (`v<=0`, `w>W`) are dropped; if total weight fits,
   the answer is the sum of all values.
2. **Branch-and-bound first.** Items sorted by value density, greedy
   lower bound, fractional-knapsack upper bound computed from prefix
   sums in O(log N) per node (bisect). The bound is floored before
   pruning, so pruning can never discard the optimum.
3. **Safety valve.** If B&B exceeds 400,000 nodes or 0.8 s on a case
   (adversarial instance), it aborts and an exact DP takes over:
   DP by weight when `N*W` is small, meet-in-the-middle when `N<=42`,
   DP by value when `N*sumV` is small, else a sparse Pareto frontier.
   Worst case is a bounded DP, never an exponential blow-up.

## Measured performance (this VM, Python 3.12.3, shared 1.5 CPU)

In-process solver time (excluding interpreter startup), per batch:

| regime | B&B (this entry) | DP by weight | sparse frontier |
|---|---:|---:|---:|
| tiny, N=15, W=100, x20 | 0.51 ms | 1.53 ms | 1.83 ms |
| small, N=30, W=1000, x10 | 0.66 ms | 25.5 ms | 8.5 ms |
| med, N=100, W=1000, x5 | 1.48 ms | 40.6 ms | 46.1 ms |
| medW, N=100, W=10000, x5 | 3.22 ms | 517 ms | 153 ms |
| largeW, N=100, W=100000, x3 | 0.16 ms | 3,715 ms | 159 ms |
| largeN, N=500, W=1000, x3 | 2.31 ms | 116 ms | 430 ms |
| hugeW, N=30, W=1e9, x5 | 0.08 ms | — (W too big) | 7.6 ms |
| correlated, N=100, W=5000, x5 | 8.78 ms | 249 ms | 721 ms |
| N=200, W=20000, x3 | 4.23 ms | 1,281 ms | 616 ms |
| subset-sum `v=w`, N=50, W=25000, x2 | 1.44 ms | 257 ms | 846 ms |
| strongly correlated, N=100, W=20000, x2 | 84 ms | 517 ms | 1,766 ms |

End-to-end (`python3 main.py < input`, including ~30 ms interpreter
startup on this VM): **32–36 ms per batch on most regimes,
65 ms on the correlated regime** — vs 74 ms–3.4 s for a DP-by-weight
reference program on the same inputs. Startup dominates the total,
so the grader's do-nothing-control subtraction matters; in-process
the solver itself is under 10 ms on all but the strongly-correlated
regime.

Honest limits: B&B is fast because the greedy/fractional bound is
nearly tight on random and correlated instances. A deliberately
adversarial instance could still hit the safety valve; then the
fallback DP decides the time (bounded, exact). The hidden suite's
sizes are unknown, so no winning time is claimed — only that this
entry is exact everywhere tested and faster than DP on every
regime measured.

## Tests

- `test_correctness.py` — **500 random small cases vs brute force**
  (random, `v=w`, correlated, same-weight, tiny/duplicates, incl.
  `w=0` and `w>W` items), **18 larger cases vs DP-by-weight**,
  **50 huge-W cases (W up to 1e9, N<=20) vs brute force**.
  All pass, 0 mismatches.
- `test_fallback.py` — B&B budget forced to abort on every case;
  fallback path still returns exact answers on 60 cases. Pass.
- `bench.py` / `bench2.py` / `bench_final.py` — candidate comparison
  (DP list/comp, sparse frontier, DP by value, meet-in-the-middle,
  branch-and-bound) across 10+ regimes, incl. adversarial ones.
  Note: the sparse frontier timed out (>110 s) on subset-sum N=34,
  W=5e8 — that is why it is only a last-resort fallback, never the
  primary solver. A DP-by-weight reference on W=1e9 was OOM-killed
  in the bench (it tries to allocate a 1e9-entry list); `main.py`
  itself answered that batch in 32 ms.

## Run

```sh
python3 main.py < input.txt
```

## Status

Built and tested locally. **Not submitted.** Still needed for submit:
public GitHub repo under krisdwiantara12 (one commit) + session
transcript + Samson's Solana wallet signature via make.fun.
