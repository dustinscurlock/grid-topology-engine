import copy

import feeder_graph
from feeder_graph import canon_edge_id
from source_bfs import source_bfs


def rank_restore(graph, fault_isolation, alt_isolation, CURRENT_STATE, energized_list):
    BASE_STATE = copy.deepcopy(CURRENT_STATE)
    results = {}
    switching = []

    fault_isol_edges = fault_isolation.get("isolation_edges", [])
    if not fault_isol_edges:
        print("No normal-path isolation edges found.")
        return results, switching

    first_isol_edge = fault_isol_edges[0]
    BASE_STATE[first_isol_edge] = "open"
    results["base_case"] = source_bfs(graph, BASE_STATE)

    sources = set(feeder_graph.feeder["source"])

    base = set(results["base_case"]["energized_nodes"])
    energized_set = set(energized_list)
    base_node_diff = len(energized_set - base)

    switching.append(f"OPEN {first_isol_edge}, de-energizing {base_node_diff} nodes.")

    fault_path = fault_isolation.get("path", [])

    if len(fault_path) >= 2:
        CANDIDATE_STATE = copy.deepcopy(BASE_STATE)
        fault_line_cut_edge = canon_edge_id(fault_path[0], fault_path[1])
        CANDIDATE_STATE[fault_line_cut_edge] = "open"
        CANDIDATE_STATE[first_isol_edge] = "closed"

        bus_action_text = f"LINE-CUT (de-energized) {fault_line_cut_edge}, CLOSE {first_isol_edge}"
        results["Bus"] = source_bfs(graph, CANDIDATE_STATE)

        norm_eng_nodes = results["Bus"]["energized_nodes"]
        norm_eng_set = set(norm_eng_nodes)
        norm_rank_diff = len(norm_eng_set - base)

        switching.append(f"{bus_action_text}, picking up {norm_rank_diff} nodes.")

    for alt_src, side_dict in alt_isolation.items():
        for side_name, side in side_dict.items():
            if not side.get("reached_source"):
                continue

            alt_edges = side.get("isolation_edges", [])
            path = side.get("path", [])

            if not alt_edges:
                print(f"Skipping {alt_src} {side_name}: no alternate isolation edges.")
                continue

            first_alt_edge = alt_edges[0]
            last_alt_edge = alt_edges[-1]

            CANDIDATE_STATE = copy.deepcopy(BASE_STATE)

            u, v = first_alt_edge.split("|", 1)

            if u in sources or v in sources:
                if len(path) < 2:
                    print(f"Skipping {alt_src} {side_name}: path too short for line cut.")
                    continue

                line_cut_edge = canon_edge_id(path[0], path[1])
                CANDIDATE_STATE[line_cut_edge] = "open"
                CANDIDATE_STATE[first_alt_edge] = "closed"

                action_text = f"LINE-CUT (de-energized) {line_cut_edge}, CLOSE {first_alt_edge}"
            else:
                CANDIDATE_STATE[first_alt_edge] = "open"
                CANDIDATE_STATE[last_alt_edge] = "closed"

                action_text = f"OPEN {first_alt_edge}, CLOSE {last_alt_edge}"

            result_key = f"{alt_src}_{side_name}"
            results[result_key] = source_bfs(graph, CANDIDATE_STATE)

            eng_nodes = results[result_key]["energized_nodes"]
            eng_set = set(eng_nodes)
            rank_diff = len(eng_set - base)

            switching.append(f"{action_text}, picking up {rank_diff} nodes.")

    

    return results, switching