import feeder_graph
from collections import deque
from feeder_graph import canon_edge_id


def plan_path_bfs(graph, CURRENT_STATE, target_edge):
    alternate_feed = ["HB11.Tie1", "HB11.Tie2"]
    fault_boundary = set()
    path_alt_source = {}
    u, v = target_edge.split("|", 1)

    for altsrc in alternate_feed:
        visited = set()
        queue = deque()
        parent_pointer = {}

        queue.append(altsrc)
        visited.add(altsrc)

        startu = None
        startv = None

        while queue:
            node = queue.popleft()
            if node == u:
                startu = node
            if node == v:
                startv = node
            for neighbor in graph[node]:
                eid = canon_edge_id(node, neighbor)
                if CURRENT_STATE.get(eid, "closed") == "faulted":
                    fault_boundary.add(eid)
                elif neighbor not in visited:
                    queue.append(neighbor)
                    visited.add(neighbor)
                    parent_pointer[neighbor] = node

        if startu is not None:
            currentu = startu
            pathu = []
            while currentu != altsrc:
                pathu.append(currentu)
                currentu = parent_pointer[currentu]
            pathu.append(altsrc)
            path_alt_source[altsrc] = {"pathu": pathu}

        if startv is not None:
            currentv = startv
            pathv = []
            while currentv != altsrc:
                pathv.append(currentv)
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