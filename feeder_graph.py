# Current Working Capabilities
#   - BFS implemented and functioning for:
#       1) Feeder topology traversal
#       2) Source reachability / energized tracing
#       3) Island (de-energized section) identification
#
# Next Deterministic Milestones
#   1) Backfeed feasibility / ampacity check
#       - For any candidate tie or backfeed scenario:
#           - Traverse path from tie-node back to active source
#           - Identify the most limiting component along the path
#           - Compare available ampacity / thermal rating vs expected load
#       - Output should include:
#           - Limiting component
#           - Limiting rating
#           - Available headroom / margin
#
#   2) Expand Hunterwood substation model
#       - Add additional feeders:
#           - B12, B13, B14
#       - Keep feeders small but structurally distinct:
#           - Laterals, fuses, at least one alternate source or tie
#
#   3) Substation modeling (critical)
#       - Model bus work and substation transformers
#       - Enable substation-side switching, not just field switching
#       - Consider high-side bus modeling and potential auto-throwover logic
#
#   4) Visualization (after ratings logic is in place)
#       - Insert schematic-style graphics:
#           - Breakers, switches, fuses, regulators
#       - Prioritize correctness over visual fidelity
#
# Known Deterministic Hurdles Ahead
#   - Competing objectives:
#       - Maximize restored load vs minimize switching vs avoid overloads
#   - Combinatorial explosion of valid switching sequences
#   - Constraint propagation:
#       - A single switch operation can change feasibility system-wide
#   - Assumed-normal model state vs uncertain or partial telemetry
#   - Ensuring radial operation and avoiding inadvertent paralleling
#   - Cold-load pickup / inrush effects (optional, later-stage realism)
#
# 

import networkx as nx
import matplotlib.pyplot as plt
import component_dictionary

feeder = {
    "Substation": "Hunterwood",
    "edges": [
        ("HB11.Bus", "HB11.A"),
        ("HB11.A", "HB11.B"),
        ("HB11.B", "HB11.C"),
        ("HB11.C", "HB11.D"),
        ("HB11.D", "HB11.E"),
        ("HB11.E", "HB11.F"),
        ("HB11.F", "HB11.G"),
        ("HB11.G", "HB11.Tie1")
    ],
    "branch_edges": [
        ("HB11.E", "HB11.E1"),
        ("HB11.E1", "HB11.E2"),
        ("HB11.E2", "HB11.E3"),
        ("HB11.E3", "HB11.E4"),
        ("HB11.E4", "HB11.E5"),
        ("HB11.E5", "HB11.Tie2")
    ],
    "component_triples": [
        ("HB11.Bus", "HB11.A", "brk"),
        ("HB11.A", "HB11.B", "disc"),
        ("HB11.C", "HB11.D", "reg"),
        ("HB11.E", "HB11.E1", "rec"),
        ("HB11.E5", "HB11.Tie2", "disc"),
        ("HB11.G", "HB11.Tie1", "disc")
    ],
    "state" : {
        "HB11.A|HB11.Bus": "closed",
        "HB11.A|HB11.B": "closed",
        "HB11.B|HB11.C": "closed",
        "HB11.C|HB11.D": "closed",
        "HB11.D|HB11.E": "closed",
        "HB11.E|HB11.E1": "closed",
        "HB11.E1|HB11.E2": "closed",
        "HB11.E2|HB11.E3": "closed",
        "HB11.E3|HB11.E4": "closed",
        "HB11.E4|HB11.E5": "closed",
        "HB11.E5|HB11.Tie2": "open",
        "HB11.E|HB11.F": "closed",
        "HB11.F|HB11.G": "closed",
        "HB11.G|HB11.Tie1": "open"
    },
    "source": {
        "HB11.Bus": True,
        "HB11.Tie1": True,
        "HB11.Tie2": True
    }
}

# Build a graph from the nodes list
G = nx.Graph()
G.add_edges_from(feeder["edges"])
G.add_edges_from(feeder["branch_edges"])

neighbor_dict = {n: list(G.neighbors(n)) for n in G.nodes()}

def canon_edge_id(u: str, v: str) -> str:
    return "|".join(sorted([u,v]))

def build_components_by_eid():
    d = {}
    for u, v, code in feeder["component_triples"]:
        eid = canon_edge_id(u,v)
        if eid in d:
            raise ValueError(f"Duplicate component assignment for edge {eid}")
        d[eid] = code
    return d

components_by_eid = build_components_by_eid()



total_nodes = list(G.nodes())
total_nodes_set = set(total_nodes)
# print("Neighbors of E:", neighbor_dict["E"])
# print("All adjacency:")
# for n in sorted(neighbor_dict):
#     print(n, "->", neighbor_dict[n])

# Build a simple left-to-right layout (A–B–C–D in a straight line)
unique_nodes = []

for left, right in feeder["edges"]:
    if left not in unique_nodes:
        unique_nodes.append(left)
    if right not in unique_nodes:
        unique_nodes.append(right)

pos = {}
for index, node in enumerate(unique_nodes):
    pos[node] = (1, -index)  # x = index, y = 0 → straight horizontal line

unique_branches = []

for leftb, rightb in feeder["branch_edges"]:
    if leftb not in unique_branches:
        unique_branches.append(leftb)
    if rightb not in unique_branches:
        unique_branches.append(rightb)

#need code to search thru pos and match unique_branches[:1] to pos letter that ==
#matchb = pos y position of matching letter
matchb = pos["HB11.E"][1]
for index, branch in enumerate(unique_branches):
    pos[branch] = (index + 2, matchb)

labels = {}    
for x, y, z in feeder["component_triples"]:
    labels[y] = component_dictionary.components[z]["type"]

# print(labels)

# Draw the graph
fig, ax = plt.subplots()
fig.patch.set_facecolor("black")
ax.set_facecolor("black")


# Black background like EMS
ax.set_facecolor("black")

nx.draw(
    G,
    pos=pos,
    with_labels=True,
    labels=labels,
    node_color="#00FFFF",   # cyan nodes
    edge_color="#00FF00",   # green lines
    font_color="white",
    node_size=400,
#  face_color="black",
    width=2,
)
#print(pos)
ax.set_title(feeder["source"], color="white")
ax.margins(0.2)
ax.set_facecolor("black")
plt.savefig("feeder.png", facecolor="black", bbox_inches="tight")