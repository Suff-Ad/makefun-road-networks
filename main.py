# SPDX-License-Identifier: ISC
import sys
import os
import gc
from _heapq import heappush, heappop, heapify
from _json import make_scanner


class _Ctx:
    pass


_ctx = _Ctx()
_ctx.object_hook = None
_ctx.object_pairs_hook = None
_ctx.parse_int = int
_ctx.parse_float = float
_ctx.parse_constant = float
_ctx.memo = {}
_ctx.strict = True
_scan = make_scanner(_ctx)
_TR = {32: ",", 10: ","}
_INF = 1 << 62


def parse(data):
    try:
        s = data.decode("ascii").translate(_TR)
        return _scan("[" + s + "0]", 0)[0]
    except Exception:
        return list(map(int, data.split()))


def run_heap(n, adj, hubs):
    dist = [_INF] * n
    heap = []
    for h in hubs:
        dist[h] = 0
        heap.append(h)
    heapify(heap)
    push = heappush
    pop = heappop
    cnt = 0
    tot = 0
    while heap:
        k = pop(heap)
        u = k & 8191
        d = k >> 13
        if d != dist[u]:
            continue
        cnt += 1
        tot += d
        for e in adj[u]:
            vv = e >> 20
            nd = d + (e & 1048575)
            if nd < dist[vv]:
                dist[vv] = nd
                push(heap, (nd << 13) | vv)
    return cnt, tot


def run_dial_sparse(n, adj, hubs):
    dist = [_INF] * n
    buckets = {0: list(hubs)}
    for h in hubs:
        dist[h] = 0
    bheap = [0]
    push = heappush
    pop = heappop
    bget = buckets.get
    cnt = 0
    tot = 0
    while bheap:
        d = pop(bheap)
        b = buckets.pop(d, None)
        if b is None:
            continue
        i = 0
        nb_ = len(b)
        while i < nb_:
            u = b[i]
            i += 1
            if dist[u] != d:
                continue
            cnt += 1
            tot += d
            for e in adj[u]:
                vv = e >> 20
                nd = d + (e & 1048575)
                if nd < dist[vv]:
                    dist[vv] = nd
                    if nd == d:
                        b.append(vv)
                        nb_ += 1
                    else:
                        nb = bget(nd)
                        if nb is None:
                            buckets[nd] = [vv]
                            push(bheap, nd)
                        else:
                            nb.append(vv)
    return cnt, tot


def run_zero(n, adj, hubs):
    seen = bytearray(n)
    stack = []
    for h in hubs:
        seen[h] = 1
        stack.append(h)
    cnt = 0
    while stack:
        u = stack.pop()
        cnt += 1
        for e in adj[u]:
            vv = e >> 20
            if not seen[vv]:
                seen[vv] = 1
                stack.append(vv)
    return cnt, 0


def run_matrix(n, a, p, m, hubs):
    mat = [[_INF] * n for _ in range(n)]
    it = iter(a[p:p + 3 * m])
    for uu, vv, ww in zip(it, it, it):
        row = mat[uu]
        if ww < row[vv]:
            row[vv] = ww
    dist = [_INF] * n
    for h in hubs:
        dist[h] = 0
    done = bytearray(n)
    cnt = 0
    tot = 0
    INF = _INF
    for _ in range(n):
        d = min(dist)
        if d >= INF:
            break
        uu = dist.index(d)
        done[uu] = 1
        dist[uu] = INF
        cnt += 1
        tot += d
        row = mat[uu]
        dist = [x if (x := d + ww) < dv and not dn else dv for dv, ww, dn in zip(dist, row, done)]
    return cnt, tot


def solve_map(a, p):
    n = a[p]
    m = a[p + 1]
    s = a[p + 2]
    p += 3
    hubs = a[p:p + s]
    p += s
    if s == n:
        return n, 0, p + 3 * m
    if m == 0:
        return s, 0, p
    if m >= 2 * n * n and n <= 400:
        cnt, tot = run_matrix(n, a, p, m, hubs)
        return cnt, tot, p + 3 * m
    adj = [[] for _ in range(n)]
    wmax = 0
    it = iter(a[p:p + 3 * m])
    for uu, vv, ww in zip(it, it, it):
        adj[uu].append((vv << 20) | ww)
        if ww > wmax:
            wmax = ww
    p += 3 * m
    if wmax == 0:
        cnt, tot = run_zero(n, adj, hubs)
    elif wmax <= 192:
        cnt, tot = run_dial_sparse(n, adj, hubs)
    else:
        cnt, tot = run_heap(n, adj, hubs)
    return cnt, tot, p


def solve_bytes(data):
    if not data:
        return ""
    a = parse(data)
    if not a:
        return ""
    t = a[0]
    p = 1
    out = []
    for _ in range(t):
        cnt, tot, p = solve_map(a, p)
        out.append(str(cnt) + " " + str(tot))
    return "\n".join(out) + "\n"


def main():
    gc.disable()
    argv = sys.argv
    if len(argv) > 2:
        with open(argv[1], "rb") as f:
            data = f.read()
        with open(argv[2], "w") as f:
            f.write(solve_bytes(data))
        return
    indir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [x for x in os.listdir(indir) if x.endswith(".in")]
    for name in sorted(names):
        with open(indir + "/" + name, "rb") as f:
            data = f.read()
        with open(outdir + "/" + name[:-3] + ".out", "w") as f:
            f.write(solve_bytes(data))


main()
