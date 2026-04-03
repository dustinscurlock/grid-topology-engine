# find_path_bfs.py
# Traces from a faulted edge back toward the normal (substation) source.
#
# FIX: previously hardcoded "HB11.Bus" as the seed and path terminus.
# Now seeds from ALL normal source buses simultaneously (multi-source BFS)
# so it works correctly for any feeder in the unified graph.
# The "primary source" is whichever bus BFS reaches the faulted edge from first.

import feeder_graph
from collections import deque
from feeder_graph import canon_edge_id


def find_path_bfs(graph, CURRENT_STATE, target_edge):
    visited = set()
    queue = deque()
    parent_pointer = {}   # node → parent node
    node_source = {}      # node → which source bus reached it

    # Seed from every normal source bus (all substation buses).
    # Tie-endpoint nodes that are NOT buses are intentionally excluded —
    # they are not energizing sources in normal operation.
    normal_sources = [n for n, v in feeder_graph.feeder["source"].items() if v]

    for src in normal_sources:
        queue.append(src)
        visited.add(src)
        node_source[src] = src

    boundary = []
    sources_hit = list(normal_sources)

    u, v = target_edge.split("|", 1)
    start = None
    reached_source = None

    while queue:
        node = queue.popleft()

        if node == u or node == v:
            start = node
            reached_source = node_source[node]
            break

        for neighbor in graph[node]:
            eid = canon_edge_id(node, neighbor)
            state = CURRENT_STATE.get(eid, "closed")
            if state == "open" or state == "faulted":
                boundary.append(eid)
            elif neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
                parent_pointer[neighbor] = node
                node_source[neighbor] = node_source[node]

    if start is None or reached_source is None:
        return {"path": None, "boundary_edges": boundary, "sources_hit": sources_hit}

    # Walk parent pointers back to the source bus
    current = start
    path = []
    while current != reached_source:
        path.append(current)
        current = parent_pointer[current]
    path.append(reached_source)

    return {
        "path": path,
        "boundary_edges": boundary,
        "sources_hit": sources_hit,
        "reached_source": reached_source,
    }
