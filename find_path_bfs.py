import feeder_graph
from collections import deque
from feeder_graph import canon_edge_id

def find_path_bfs(graph, CURRENT_STATE, target_edge):
    
    visited = set()
    queue = deque()

#    for node, is_src in feeder_graph.feeder["source"].items():
#        if is_src:
    node = "HB11.Bus"
    queue.append(node)
    source = "HB11.Bus"
            
    
    boundary = []
    sources = []
    parent_pointer = {}
    u, v = target_edge.split("|",1)
    start = None

    while queue:
        node = queue.popleft()

        if node not in visited:
            visited.add(node)
        if node == u or node == v:
            start = node
            break

        if feeder_graph.feeder["source"].get(node) is True:
            sources.append(node)
        
        for neighbor in graph[node]:
            eid = canon_edge_id(node, neighbor)
            if CURRENT_STATE.get(eid, "closed") == "open":
                boundary.append(eid)
            elif neighbor not in visited:
                queue.append(neighbor)
                parent_pointer[neighbor] = node
    
    if start is None:
        return {"path": None}

    current = start
    path = []

    while current != source:
        path.append(current)
        current = parent_pointer[current]
    
    path.append(source)
    
    
    return {
        "path": path,
        "boundary_edges": boundary,
        "sources_hit": sources
    }