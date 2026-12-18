import gc
import os

import _json
from _heapq import heapify, heappop, heappush


class _ScannerContext:
    pass


_context = _ScannerContext()
_context.object_hook = None
_context.object_pairs_hook = None
_context.parse_int = int
_context.parse_float = float
_context.parse_constant = lambda _word: 0
_context.strict = True
_context.memo = {}
_scan_once = _json.make_scanner(_context)

_SWAP = bytes(44 if code == 32 or code == 10 else code for code in range(256))
_INFINITY = 1 << 62


def _parse_ints(data):
    try:
        text = data.translate(_SWAP).decode("ascii")
        return _scan_once("[" + text + "0]", 0)[0]
    except Exception:
        return list(map(int, data.split()))


def _matrix_answer(values, start, n, m, hubs):
    grid = [[_INFINITY] * n for _ in range(n)]
    cursor = iter(values[start : start + 3 * m])
    for tail, head, weight in zip(cursor, cursor, cursor):
        row = grid[tail]
        if weight < row[head]:
            row[head] = weight
    dist = [_INFINITY] * n
    for hub in hubs:
        dist[hub] = 0
    settled = bytearray(n)
    reached = 0
    total = 0
    for _round in range(n):
        nearest = min(dist)
        if nearest >= _INFINITY:
            break
        node = dist.index(nearest)
        settled[node] = 1
        dist[node] = _INFINITY
        reached += 1
        total += nearest
        row = grid[node]
        dist = [
            current if (done or current <= nearest + weight) else nearest + weight
            for current, weight, done in zip(dist, row, settled)
        ]
    return reached, total


def _reach_answer(adjacency, hubs):
    seen = bytearray(len(adjacency))
    stack = []
    for hub in hubs:
        if not seen[hub]:
            seen[hub] = 1
            stack.append(hub)
    reached = 0
    while stack:
        node = stack.pop()
        reached += 1
        for edge in adjacency[node]:
            nxt = edge >> 20
            if not seen[nxt]:
                seen[nxt] = 1
                stack.append(nxt)
    return reached, 0


def _bucket_answer(adjacency, hubs, n):
    mask = (1 << 20) - 1
    dist = [_INFINITY] * n
    for hub in hubs:
        dist[hub] = 0
    buckets = {0: list(hubs)}
    pending = [0]
    push = heappush
    pop = heappop
    lookup = buckets.get
    reached = 0
    total = 0
    while pending:
        level = pop(pending)
        bucket = buckets.pop(level, None)
        if bucket is None:
            continue
        for node in bucket:
            if dist[node] != level:
                continue
            reached += 1
            total += level
            for edge in adjacency[node]:
                candidate = level + (edge & mask)
                nxt = edge >> 20
                if candidate < dist[nxt]:
                    dist[nxt] = candidate
                    if candidate == level:
                        bucket.append(nxt)
                    else:
                        waiting = lookup(candidate)
                        if waiting is None:
                            buckets[candidate] = [nxt]
                            push(pending, candidate)
                        else:
                            waiting.append(nxt)
        if reached == n:
            break
    return reached, total


def _heap_answer(adjacency, hubs, n):
    mask = (1 << 20) - 1
    dist = [_INFINITY] * n
    queue = []
    push = heappush
    pop = heappop
    for hub in hubs:
        dist[hub] = 0
        queue.append(hub)
    heapify(queue)
    reached = 0
    total = 0
    while queue:
        key = pop(queue)
        node = key & 8191
        level = key >> 13
        if level != dist[node]:
            continue
        reached += 1
        total += level
        if reached == n:
            break
        for edge in adjacency[node]:
            candidate = level + (edge & mask)
            nxt = edge >> 20
            if candidate < dist[nxt]:
                dist[nxt] = candidate
                push(queue, candidate * 8192 + nxt)
    return reached, total


def _map_answer(values, start, n, m, hubs):
    hubs = list(dict.fromkeys(hubs))
    if m == 0:
        return len(hubs), 0
    if len(hubs) == n:
        return n, 0
    if n <= 400 and m * 10 >= n * n * 9:
        return _matrix_answer(values, start, n, m, hubs)
    adjacency = [[] for _ in range(n)]
    widest = 0
    cursor = iter(values[start : start + 3 * m])
    for tail, head, weight in zip(cursor, cursor, cursor):
        adjacency[tail].append((head << 20) | weight)
        if weight > widest:
            widest = weight
    if widest == 0:
        return _reach_answer(adjacency, hubs)
    if widest <= 16:
        return _bucket_answer(adjacency, hubs, n)
    return _heap_answer(adjacency, hubs, n)


def solve_bytes(data):
    values = _parse_ints(data)
    lines = []
    position = 1
    for _map in range(values[0]):
        n = values[position]
        m = values[position + 1]
        hub_count = values[position + 2]
        position += 3
        hubs = values[position : position + hub_count]
        position += hub_count
        reached, total = _map_answer(values, position, n, m, hubs)
        position += 3 * m
        lines.append(f"{reached} {total}")
    return "\n".join(lines) + "\n"


def main():
    gc.disable()
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    for name in os.listdir(input_dir):
        if name.endswith(".in"):
            with open(os.path.join(input_dir, name), "rb") as handle:
                payload = handle.read()
            answer = solve_bytes(payload)
            with open(os.path.join(output_dir, name[:-3] + ".out"), "w") as handle:
                handle.write(answer)


if __name__ == "__main__":
    main()
