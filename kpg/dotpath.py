"""Dot-to-dot from a "connect line" image: the lines the child should draw.

The image model redraws the drawing keeping only those lines (the outline, maybe a
door). Here they are thinned to one-pixel lines, turned into a graph (corners where
lines meet are nodes), and walked in one go where possible (an Euler path), so the
numbers run through every line once. Each walk is then cut down to about the asked
number of dots, always keeping the points where lines meet.
"""
import math

import numpy as np
from scipy import ndimage as ndi

_N8 = [(-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1)]


def thin(mask):
    """Zhang-Suen thinning: one-pixel wide centre lines of a binary image."""
    img = np.pad(mask.astype(np.uint8), 1)
    while True:
        changed = False
        for step in (0, 1):
            P = img
            p2, p3, p4 = P[:-2, 1:-1], P[:-2, 2:], P[1:-1, 2:]
            p5, p6, p7 = P[2:, 2:], P[2:, 1:-1], P[2:, :-2]
            p8, p9 = P[1:-1, :-2], P[:-2, :-2]
            seq = [p2, p3, p4, p5, p6, p7, p8, p9, p2]
            B = sum(seq[:8])
            A = sum(((seq[k] == 0) & (seq[k + 1] == 1)).astype(np.uint8) for k in range(8))
            if step == 0:
                c = (p2 * p4 * p6 == 0) & (p4 * p6 * p8 == 0)
            else:
                c = (p2 * p4 * p8 == 0) & (p2 * p6 * p8 == 0)
            core = P[1:-1, 1:-1]
            rm = (core == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if rm.any():
                core[rm] = 0
                changed = True
        if not changed:
            break
    return img[1:-1, 1:-1].astype(bool)


def graph(sk):
    """Nodes (line ends and meeting points) and edges (pixel paths between them).

    Returns node positions {id: (y, x)} and edges [(a, b, [(y, x), ...])].
    """
    ys, xs = np.nonzero(sk)
    on = set(zip(ys.tolist(), xs.tolist()))
    adj = {}
    for y, x in on:
        nb = []
        for dy, dx in _N8:
            q = (y + dy, x + dx)
            if q not in on:
                continue
            # A diagonal step that a two-step orthogonal path also makes is a
            # staircase, not a branch: skip it, so a pixel's degree counts branches.
            if dy and dx and ((y + dy, x) in on or (y, x + dx) in on):
                continue
            nb.append(q)
        adj[(y, x)] = nb
    # Meeting points can be a clump of pixels; each clump is one node.
    special = [p for p in on if len(adj[p]) != 2]
    node_of, nodes = {}, {}
    for p in special:
        if p in node_of:
            continue
        k = len(nodes) + 1
        clump, todo = [], [p]
        node_of[p] = k
        while todo:
            c = todo.pop()
            clump.append(c)
            for q in adj[c]:
                if q not in node_of and len(adj[q]) >= 3 and len(adj[c]) >= 3:
                    node_of[q] = k
                    todo.append(q)
        nodes[k] = (sum(c[0] for c in clump) / float(len(clump)),
                    sum(c[1] for c in clump) / float(len(clump)))
    edges, done = [], set()

    def follow(prev, cur):
        path = [prev]
        while cur not in node_of:
            path.append(cur)
            done.add(cur)
            nxt = [q for q in adj[cur] if q != prev]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            if cur == path[0] and cur not in node_of:
                break
        path.append(cur)
        return path

    for p in node_of:
        for q in adj[p]:
            if q in done or (q in node_of and node_of[q] == node_of[p]):
                continue
            path = follow(p, q)
            end = node_of.get(path[-1])
            if end is None:
                continue
            if q in node_of and (min(node_of[p], end), max(node_of[p], end), 0) in done:
                continue
            if q in node_of:
                done.add((min(node_of[p], end), max(node_of[p], end), 0))
            edges.append((node_of[p], end, [nodes[node_of[p]]] + path[1:-1] + [nodes[end]]))
    # Plain loops: no ends and no meeting points.
    for p in on:
        if p in done or p in node_of:
            continue
        k = len(nodes) + 1
        nodes[k] = (float(p[0]), float(p[1]))
        node_of[p] = k
        path = follow(p, adj[p][0]) if adj[p] else [p]
        if len(path) > 10:
            edges.append((k, k, [nodes[k]] + path[1:-1] + [nodes[k]]))
    return nodes, edges


def prune(nodes, edges, min_len):
    """Drop short spurs left by thinning (an edge to a dead end shorter than min_len)."""
    while True:
        deg = {}
        for a, b, _ in edges:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        keep = [e for e in edges if not ((deg[e[0]] == 1 or deg[e[1]] == 1) and e[0] != e[1]
                                         and len(e[2]) < min_len and len(edges) > 1)]
        if len(keep) == len(edges):
            return edges
        edges = keep


def walks(nodes, edges):
    """Cover every edge, lifting the pen as rarely as possible.

    Returns a list of walks; each is a list of (y, x) points and a set of the indices
    where it passes a node (those points always become dots), and whether it is closed.
    """
    adj = {}
    for k, (a, b, _) in enumerate(edges):
        adj.setdefault(a, []).append(k)
        adj.setdefault(b, []).append(k)
    used = [False] * len(edges)
    out = []

    def odd(v):
        return sum(1 for k in adj[v] if not used[k]) % 2 == 1

    while not all(used):
        live = [v for v in adj if any(not used[k] for k in adj[v])]
        odds = [v for v in live if odd(v)]
        start = min(odds or live, key=lambda v: (nodes[v][0], nodes[v][1]))  # topmost
        # Hierholzer: a closed or open trail from start covering its component.
        stack, trail = [(start, None)], []
        while stack:
            v, via = stack[-1]
            nxt = next((k for k in adj[v] if not used[k]), None)
            if nxt is None:
                trail.append(stack.pop())
            else:
                used[nxt] = True
                a, b, _ = edges[nxt]
                stack.append((b if a == v else a, (nxt, v)))
        trail.reverse()
        pts, keep = [nodes[trail[0][0]]], {0}
        for v, via in trail[1:]:
            k, frm = via
            a, b, path = edges[k]
            seg = path if a == frm and not (a == b and False) else path[::-1]
            pts.extend(seg[1:])
            keep.add(len(pts) - 1)
        closed = trail[0][0] == trail[-1][0] and len(trail) > 1
        out.append((np.array(pts, float), keep, closed))
    return out


def _dp(pts, eps):
    keep = [0, len(pts) - 1]
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        seg = pts[b] - pts[a]
        L = math.hypot(seg[0], seg[1])
        rel = pts[a + 1:b] - pts[a]
        d = np.hypot(rel[:, 0], rel[:, 1]) if L == 0 else np.abs(rel[:, 0] * seg[1] - rel[:, 1] * seg[0]) / L
        i = int(np.argmax(d))
        if d[i] > eps:
            m = a + 1 + i
            keep.append(m)
            stack += [(a, m), (m, b)]
    return set(keep)


def simplify(walk, eps, min_gap):
    """Indices of points kept on one walk: every node, plus corners above eps."""
    pts, nodes, closed = walk
    fixed = sorted(nodes | {0, len(pts) - 1})
    if closed and len(fixed) <= 2:
        # A plain loop: also split at the point farthest from the start.
        fixed = sorted(set(fixed) | {int(np.argmax(np.hypot(*(pts - pts[0]).T)))})
    idx = set(fixed)
    for a, b in zip(fixed, fixed[1:]):
        idx |= set(a + i for i in _dp(pts[a:b + 1], eps))
    idx = sorted(idx)
    # Merge dots closer than min_gap, never dropping a node.
    out = [idx[0]]
    for i in idx[1:]:
        if math.hypot(*(pts[i] - pts[out[-1]])) < min_gap:
            if out[-1] in nodes or out[-1] == 0:
                if i in nodes or i == len(pts) - 1:
                    out.append(i)
                continue
            out[-1] = i if (i in nodes or i == len(pts) - 1) else out[-1]
            continue
        out.append(i)
    return out


def fill(walk, idx, extra, min_gap):
    """Add `extra` dots on the longest stretches of a walk."""
    pts = walk[0]
    idx = list(idx)
    for _ in range(extra):
        gaps = [(idx[k + 1] - idx[k]) for k in range(len(idx) - 1)]
        if not gaps:
            break
        k = int(np.argmax(gaps))
        if math.hypot(*(pts[idx[k + 1]] - pts[idx[k]])) < 2 * min_gap:
            break
        idx.insert(k + 1, (idx[k] + idx[k + 1]) // 2)
    return idx


def choose(ws, n, min_gap, tolerance):
    """Dots for all walks, about n in total. Returns per walk (points, closed)."""
    lo, hi, best = 0.5, 400.0, None
    for _ in range(40):
        eps = (lo + hi) / 2
        sel = [simplify(w, eps, min_gap) for w in ws]
        total = sum(len(s) - (1 if w[2] else 0) for s, w in zip(sel, ws))
        if best is None or abs(total - n) < abs(best[1] - n):
            best = (sel, total)
        if total > n:
            lo = eps
        else:
            hi = eps
        if total == n:
            break
    sel, total = best
    if total < n - tolerance // 2:
        lens = [len(w[0]) for w in ws]
        for k, w in enumerate(ws):
            share = int(round((n - total) * lens[k] / float(sum(lens))))
            sel[k] = fill(w, sel[k], share, min_gap)
    out = []
    for s, w in zip(sel, ws):
        p = w[0][s]
        if w[2]:
            p = p[:-1]  # the last point of a closed walk is its first
        out.append((p, w[2]))
    return out
