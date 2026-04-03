# plan_path_bfs.py
# Plans backfeed paths from alternate sources to both endpoints of a faulted edge.
#
# FIX: previously hardcoded alternate_feed = ["HB11.Tie1", "HB11.Tie2"].
# Now derives alternate sources dynamically:
#   - All nodes connected to the faulted edge's energized zone via a
#     currently-OPEN tie switch are candidates.
#   - This naturally captures cross-feeder ties because they are open edges
#     in CURRENT_STATE whose endpoints live in the full unified graph.
#
# The approach: collect every node that is adjacent to the faulted-zone
# via an open edge (the "frontier"), then treat each such neighbor as a
# potential alternate feed entry point.  We BFS outward from each to find
# isolation devices between it and the fault endpoints.

import feeder_graph
from collections import deque
from feeder_graph import canon_edge_id


def _get_open_neighbors(graph, CURRENT_STATE, energized_set):
    """
    Return a set of all nodes reachable across exactly one open (or faulted)
    edge in the graph.  These are the potential alternate-source entry points
    — the far side of every normally-open tie switch.
    """
    candidates = set()
    for node in graph:
        for neighbor in graph[node]:
            eid = canon_edge_id(node, neighbor)
            state = CURRENT_STATE.get(eid, "closed")
            if state == "open":
                candidates.add(node)
                candidates.add(neighbor)
    return candidates


def plan_path_bfs(graph, CURRENT_STATE, target_edge, energized_set):
    u, v = target_edge.split("|", 1)
    fault_boundary = set()
    path_alt_source = {}

    # feeder namespace of the faulted edge
    feeder_u = u.split(".")[0]
    feeder_v = v.split(".")[0]

    # sanity check: target edge should normally stay within one feeder namespace
    target_feeder = feeder_u if feeder_u == feeder_v else feeder_u

    normal_sources = {
        n for n, val in feeder_graph.feeder["source"].items() if val
    }

    open_neighbors = _get_open_neighbors(graph, CURRENT_STATE, energized_set)

    # only keep energized nodes
    energized_open_neighbors = [
        n for n in open_neighbors
        if n in energized_set
    ]

    # only keep nodes on the same feeder as the target edge
    same_feeder_neighbors = [
        n for n in energized_open_neighbors
        if n.split(".")[0] == target_feeder
    ]

    # remove true source buses
    alternate_feed = [
        n for n in same_feeder_neighbors
        if n not in normal_sources
    ]

    for altsrc in alternate_feed:
        queue = deque()
        queue.append((altsrc, 0))

        visited = set()
        visited.add((altsrc, 0))

        parent_pointer = {}

        startu = None
        startv = None

        while queue:
            node, used_open = queue.popleft()
            if node == u:
                startu = (node, used_open)
            if node == v:
                startv = (node, used_open)

            for neighbor in graph[node]:
                eid = canon_edge_id(node, neighbor)
                state = CURRENT_STATE.get(eid, "closed")

                if state == "faulted":
                    fault_boundary.add((node, eid))
                    continue

                if state == "open":
                    if used_open == 1:
                        continue
                    next_state = (neighbor, 1)
                else:
                    next_state = (neighbor, used_open)

                if next_state not in visited:
                    visited.add(next_state)
                    queue.append(next_state)
                    parent_pointer[next_state] = (node, used_open)

        root_state = (altsrc, 0)

        if startu is not None:
            currentu = startu
            pathu = []
            while currentu != root_state:
                pathu.append(currentu[0])
                currentu = parent_pointer[currentu]
            pathu.append(altsrc)
            path_alt_source[altsrc] = {"pathu": pathu}

        if startv is not None:
            currentv = startv
            pathv = []
            while currentv != root_state:
                pathv.append(currentv[0])
                currentv = parent_pointer[currentv]
            pathv.append(altsrc)
            if altsrc in path_alt_source:
                path_alt_source[altsrc]["pathv"] = pathv
            else:
                path_alt_source[altsrc] = {"pathv": pathv}
    
    return {
        "path_alt_source": path_alt_source,
        "boundary_edges": fault_boundary,
    }
