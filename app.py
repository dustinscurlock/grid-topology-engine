# app.py
# need to populate Islands, review/refresh on BFS

import copy
import operator

from flask import Flask, request, jsonify, send_from_directory, Response

import feeder_graph
from feeder_graph import canon_edge_id

import component_dictionary

from source_bfs import source_bfs
from regions_bfs import regions_bfs
from find_path_bfs import find_path_bfs
from plan_path_bfs import plan_path_bfs
from rank_restore import rank_restore
# from energized_island_bfs import energized_island_bfs  # optional if you actually use it
from svg import build_svg

graph = feeder_graph.neighbor_dict

DEFAULT_STATE = copy.deepcopy(feeder_graph.feeder["state"])
CURRENT_STATE = copy.deepcopy(DEFAULT_STATE)  # persisted across requests while server is running

app = Flask(__name__, static_folder="static")


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.get("/test.svg")
def feeder_svg():
    svg_text = build_svg()
    return Response(svg_text, mimetype="image/svg+xml")


@app.get("/state")
def initial_state():
    # If you want the UI to reflect the *current* in-memory state after edits, return CURRENT_STATE instead.
    return jsonify({"state": DEFAULT_STATE})


@app.post("/analyze")
def analyze():
    payload = request.get_json(force=True) or {}
    print("ANALYZE payload keys:", list(payload.keys()))
    print("ANALYZE target_edge raw:", repr(payload.get("target_edge")))

    edge_state = payload.get("edge_state", {})

    # If you *don't* want persistence across analyze calls, use:
    # local_state = copy.deepcopy(DEFAULT_STATE)
    # and write into local_state instead of CURRENT_STATE.
    open_edges = []
    for edge_id_str, state in edge_state.items():
        u, v = edge_id_str.split("|", 1)
        eid = canon_edge_id(u, v)
        CURRENT_STATE[eid] = state

        if state == "open":
            open_edges.append(tuple(sorted((u, v))))  # canonical tuple

    energized_result = source_bfs(graph, CURRENT_STATE)
    energized_list = energized_result.get("energized_nodes", [])
    energized_set = set(energized_list)

    deenergized = sorted(list(feeder_graph.total_nodes_set - energized_set))

    # Frontier = open edges where exactly one endpoint is energized
    frontier_edges = []
    for left, right in open_edges:
        if operator.xor(left in energized_set, right in energized_set):
            frontier_edges.append(f"{min(left, right)}|{max(left, right)}")

    # Regions among energized nodes (your current regions_bfs signature)
    regions = regions_bfs(graph, energized_set, CURRENT_STATE)
    json_regions = {str(rid): sorted(list(nodes)) for rid, nodes in regions.items()}

    # Trace path from faulted edge back to source
    target_edge = payload.get("target_edge") or {}
    find_path = None
    plan_path = None
    if target_edge:
        find_path = find_path_bfs(graph, CURRENT_STATE, target_edge)
        print(find_path)
        plan_path = plan_path_bfs(graph, CURRENT_STATE, target_edge)
        print(plan_path)
    else:
        print("No target_edge provided")

    path_nodes = (find_path or {}).get("path", [])
    path_alt_source = (plan_path or {}).get("path_alt_source", {})

    # Find first isolation device in path to source
    def isolation_on_path(path_nodes, label=""):
        isolation_edges = []
        sources = set(feeder_graph.feeder["source"])
        if not path_nodes or len(path_nodes) < 2:
            print(f"No path found (or trivial path). {label}")
            return isolation_edges, False

        reached_source = False
        for i in range(len(path_nodes) - 1):
            u = path_nodes[i]
            v = path_nodes[i + 1]

            if u in sources or v in sources:
                reached_source = True

            eid = canon_edge_id(u, v)
            comp = feeder_graph.components_by_eid.get(eid)
            if comp is None:
                continue

            meta = component_dictionary.components.get(comp, {})
            if meta.get("isolation") is True:
                isolation_edges.append(eid)

        if not reached_source:
            print(f"Warning: path did not reach a source node. {label}")

        if isolation_edges:
            print(f"Isolation devices on path (fault→source order): {label}")
            for e in isolation_edges:
                print("  ", e)
        else:
            print(f"No isolation devices found on the path. {label}")

        return isolation_edges, reached_source
    
    isolation_edges, reached_source = isolation_on_path(path_nodes, "")
    fault_isolation = {"isolation_edges": isolation_edges, "reached_source": reached_source, "path": path_nodes}
    
    alt_isolation = {}

    for altsrc, paths in path_alt_source.items():
        pathu = paths.get("pathu", [])
        pathv = paths.get("pathv", [])

        edges_u, reached_u = isolation_on_path(pathu, f"[plan {altsrc} u]")
        edges_v, reached_v = isolation_on_path(pathv, f"[plan {altsrc} v]")

        alt_isolation[altsrc] = {
            "u": {"isolation_edges": edges_u, "reached_source": reached_u, "path": pathu},
            "v": {"isolation_edges": edges_v, "reached_source": reached_v, "path": pathv},
        }

        
    if target_edge:
        rr, switching = rank_restore(graph, fault_isolation, alt_isolation, CURRENT_STATE, energized_list)
    else:
        rr, switching = None, []

    # OPTIONAL: "islands" output (energized regions + one de-energized bucket)
    # If you later implement a true island finder for de-energized components, swap this out.
    
    return jsonify({
    "energized_nodes": energized_result.get("energized_nodes", []),
    "boundary_edges": energized_result.get("boundary_edges", []),
    "sources_hit": energized_result.get("sources_hit", []),
    "source_of": energized_result.get("source_of", {}),
    "frontier_edges": frontier_edges,
    "deenergized": deenergized,
    "regions": json_regions,
    "fault_isolation": fault_isolation,
    "alt_isolation": alt_isolation,
    "rank_and_restore": rr,
    "switching": switching
})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=True)