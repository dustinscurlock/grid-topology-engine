import feeder_graph
graph = feeder_graph.neighbor_dict
from collections import deque
from feeder_graph import canon_edge_id

def regions_bfs(graph, energized_set, CURRENT_STATE):
    """
    Performs a Breadth-First Search (BFS) on a graph.

    Args:
        graph: A dictionary representing the adjacency list of the graph.
        start_node: The node from which to start the BFS traversal.

    Returns:
        A list containing the nodes in the order they were visited.
    """
    # Set to keep track of visited nodes to prevent cycles
    assigned = set()
    regions = {}
    queue_list = energized_set
    region_id = 0
    while queue_list:
        region_id = region_id + 1
        queue_list = energized_set - assigned
        if len(queue_list) == 0:
            break
        seed = min(queue_list)
        queue = deque([seed])
        while queue:
            # Dequeue a node from the front of the queue
            node = queue.popleft()

            # Process the node if it hasn't been visited
            if node not in assigned:
                assigned.add(node)
                if region_id not in regions:
                    regions[region_id] = set()

                regions[region_id].add(node)
                
                # Enqueue all unvisited neighbors of the current node
                for neighbor in graph[node]:
                    eid = canon_edge_id(node, neighbor)
                    if CURRENT_STATE.get(eid,"closed") == "open":
                        continue
                    elif neighbor not in assigned:
                        if neighbor in energized_set:
                            queue.append(neighbor)
    
    return regions