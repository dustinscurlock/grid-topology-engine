import feeder_graph
graph = feeder_graph.neighbor_dict
from collections import deque
from feeder_graph import canon_edge_id

def energized_island_bfs(graph, start_node):
    """
    Performs a Breadth-First Search (BFS) on a graph.

    Args:
        graph: A dictionary representing the adjacency list of the graph.
        start_node: The node from which to start the BFS traversal.

    Returns:
        A list containing the nodes in the order they were visited.
    """
    if start_node not in graph:
        return {"error": "Invalid start node"}
    
    visited = set()  # Set to keep track of visited nodes to prevent cycles
    queue = deque([start_node])  # Initialize the queue with the starting node
    traversal_order = []
    boundary = []
    sources = []

    while queue:
        # Dequeue a node from the front of the queue
        node = queue.popleft()

        # Process the node if it hasn't been visited
        if node not in visited:
            visited.add(node)
            traversal_order.append(node)
            if feeder_graph.feeder["source"].get(node) == True:
                sources.append(node)
            
            # Enqueue all unvisited neighbors of the current node
            for neighbor in graph[node]:
                eid = canon_edge_id(node, neighbor)
                if feeder_graph.feeder["state"].get(eid,"closed") == "open":
                    boundary.append((node, neighbor))
                elif neighbor not in visited:
                        queue.append(neighbor)
    return {
        "islands": traversal_order,
        "boundary_edges": boundary,
        "sources_hit": sources
    }