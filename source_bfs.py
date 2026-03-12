import feeder_graph
from collections import deque
from feeder_graph import canon_edge_id

def source_bfs(graph, CURRENT_STATE):
    
    visited = set()
    queue = deque()
    source_of = {}
    for node, is_src in feeder_graph.feeder["source"].items():
        if is_src:
            queue.append(node)
            source_of.update({node:node})
            
    traversal_order = []
    boundary = []
    sources = []
    
    while queue:
        node = queue.popleft()

        if node not in visited:
            visited.add(node)
            traversal_order.append(node)

            if feeder_graph.feeder["source"].get(node) is True:
                sources.append(node)
        
            for neighbor in graph[node]:
                eid = canon_edge_id(node, neighbor)
                if CURRENT_STATE.get(eid, "closed") == "open":
                    boundary.append(eid)
                elif neighbor not in visited:
                    queue.append(neighbor)
                    src_of = source_of[node]
                    source_of.update({neighbor:src_of})
    
      
    return {
        "energized_nodes": traversal_order,
        "boundary_edges": boundary,
        "sources_hit": sources,
        "source_of": source_of
    }