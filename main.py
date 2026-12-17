"""Exact minimum vertex cover for batches of small undirected graphs.

The cover size is n minus the size of a maximum independent set (MIS),
so the solver hunts independent sets with integer bitmasks:

1. Kernel folding.  An isolated vertex or a leaf always belongs to some
   maximum independent set, and so does a degree-2 vertex whose two
   neighbours are adjacent.  Taking such a vertex and deleting its
   closed neighbourhood shrinks trees, crowns and planted instances
   before any branching happens.
2. Sparse cores (average degree at most 3.2) go to a branch-and-reduce
   search: fold leaves, otherwise branch on a highest-degree vertex,
   taking it or dropping it.
3. Denser cores go to a Tomita-style maximum-clique search on the
   complement graph.  Candidates are coloured greedily with bitset
   operations -- a colour class in the complement is a clique in the
   original graph, extracted by intersecting adjacency masks -- and the
   colour numbers bound how much any branch can still add.  A
   minimum-degree greedy independent set seeds the incumbent so the
   bound bites from the first node.

Input:  /input/<id>.in   (MAKEFUN_INPUT_DIR overrides the directory)
Output: /output/<id>.out (MAKEFUN_OUTPUT_DIR overrides the directory)
With no input directory present, the batch is read from stdin and the
answers are printed, which is how the public sample is checked.
"""

import os
import sys


def cover_size(n, adj):
    """Minimum vertex cover size of the graph given by adjacency masks."""
    mask = (1 << n) - 1
    taken = 0

    # --- kernel folding -------------------------------------------------
    while mask:
        hit = -1
        rest = mask
        while rest:
            bit = rest & -rest
            v = bit.bit_length() - 1
            rest ^= bit
            nbrs = adj[v] & mask
            deg = nbrs.bit_count()
            if deg <= 1:
                hit = v
                break
            if deg == 2:
                x = (nbrs & -nbrs).bit_length() - 1
                y = (nbrs ^ (1 << x)).bit_length() - 1
                if (adj[x] >> y) & 1:
                    hit = v
                    break
        if hit < 0:
            break
        taken += 1
        mask &= ~(adj[hit] | (1 << hit))

    if not mask:
        return n - taken

    core = mask
    core_n = core.bit_count()
    degree_sum = 0
    rest = core
    while rest:
        bit = rest & -rest
        rest ^= bit
        degree_sum += (adj[bit.bit_length() - 1] & core).bit_count()

    if degree_sum * 5 <= core_n * 16:  # average degree <= 3.2: sparse
        return n - taken - _sparse_mis(adj, core)
    return n - taken - _dense_mis(n, adj, core)


def _sparse_mis(adj, mask):
    """MIS size by leaf folding plus branching on a busiest vertex."""
    add = 0
    while mask:
        rest = mask
        branch = -1
        branch_deg = -1
        leaf = -1
        while rest:
            bit = rest & -rest
            v = bit.bit_length() - 1
            rest ^= bit
            deg = (adj[v] & mask).bit_count()
            if deg <= 1:
                leaf = v
                break
            if deg > branch_deg:
                branch_deg = deg
                branch = v
        if leaf >= 0:
            add += 1
            mask &= ~(adj[leaf] | (1 << leaf))
            continue
        bit = 1 << branch
        take = _sparse_mis(adj, mask & ~(adj[branch] | bit)) + 1
        drop = _sparse_mis(adj, mask ^ bit)
        return add + (take if take > drop else drop)
    return add


def _dense_mis(n, adj, core):
    """MIS size as a maximum clique of the complement, colour-bounded."""
    comp = [0] * n
    degree = [0] * n
    verts = []
    rest = core
    while rest:
        bit = rest & -rest
        v = bit.bit_length() - 1
        rest ^= bit
        verts.append(v)
        inside = adj[v] & core
        degree[v] = inside.bit_count()
        comp[v] = core ^ inside ^ bit

    # Greedy incumbent: sweep vertices from quietest to busiest.
    verts.sort(key=degree.__getitem__)
    free = core
    best = 0
    for v in verts:
        if (free >> v) & 1:
            best += 1
            free &= ~(adj[v] | (1 << v))
    best = [best]

    def expand(cands, depth):
        # Greedy colouring of the complement graph.  One colour class is
        # a clique of the original graph: keep intersecting the pool of
        # vertices that may still join the class with each pick's
        # neighbourhood.
        order = []
        colours = []
        append_v = order.append
        append_c = colours.append
        remaining = cands
        colour = 0
        while remaining:
            colour += 1
            pool = remaining
            while pool:
                bit = pool & -pool
                v = bit.bit_length() - 1
                append_v(v)
                append_c(colour)
                remaining ^= bit
                pool &= adj[v]
        # Branch from the largest colour number down; the colour of a
        # vertex caps what its branch can add to the clique.
        for i in range(len(order) - 1, -1, -1):
            if depth + colours[i] <= best[0]:
                return
            v = order[i]
            nxt = cands & comp[v]
            if nxt:
                expand(nxt, depth + 1)
            elif depth + 1 > best[0]:
                best[0] = depth + 1
            cands ^= 1 << v

    expand(core, 0)
    return best[0]


def solve_batch(data):
    nums = iter(map(int, data.split()))
    answers = []
    try:
        total = next(nums)
    except StopIteration:
        return ""
    for _ in range(total):
        n = next(nums)
        m = next(nums)
        adj = [0] * n
        for _ in range(m):
            u = next(nums)
            v = next(nums)
            adj[u] |= 1 << v
            adj[v] |= 1 << u
        answers.append(str(cover_size(n, adj)))
    return "\n".join(answers) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = [name for name in os.listdir(in_dir) if name.endswith(".in")]
    except OSError:
        names = []
    if not names:
        sys.stdout.write(solve_batch(sys.stdin.buffer.read()))
        return
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as handle:
        result = solve_batch(handle.read())
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as handle:
        handle.write(result)


if __name__ == "__main__":
    main()
