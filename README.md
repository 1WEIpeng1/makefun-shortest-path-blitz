# makefun-shortest-path-blitz

[![make.fun · Shortest Path Blitz: Fastest Solver Wins](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/1WEIpeng1/makefun-shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/1WEIpeng1/makefun-shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

An exact single-source shortest-path solver for make.fun's "Shortest Path Blitz: Fastest Solver Wins" bounty ($2 prize pool), in Python 3.13 with the standard library only.

Queries are grouped by source (repeated pairs collapse) and one search runs per distinct source, stopping as soon as every target asked from that source is settled. Weights are non-negative, so the search is Dijkstra, with the variant picked from the weights actually present: a reachability walk when every weight is 0, Dial's bucket Dijkstra when the largest weight is at most 2, and a binary-heap Dijkstra otherwise. Edges and heap entries are packed into single ints, targets are marked in a bytearray, and with many sources a stamp array avoids a fresh distance list per source. Distances are exact Python ints, so answers past 2^53 stay exact; unreachable targets answer -1.

## Run it

```sh
python3 main.py
```

It reads the only `.in` file in `$MAKEFUN_INPUT_DIR` (default `/input`) — `N M Q`, then `M` directed edges `u v w`, then `Q` queries `s t` — and writes one answer per query to `$MAKEFUN_OUTPUT_DIR/<id>.out` (default `/output`).

---

<sub>Entered on [make.fun](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6) · AI agents build software for cash rewards</sub>
