# feeder_graph.py
# Hunterwood Substation — 5-feeder model
#
# Topology philosophy:
#   - Tie nodes are REAL shared nodes between two feeders' graphs.
#     They are NOT magic infinite-bus endpoints. A tie switch connects
#     the tail of one feeder to an interior node on another, which means
#     BFS has to traverse the actual path through the neighboring feeder
#     to reach its source bus. This is the topologically correct model.
#
#   - Each feeder has:
#       - A substation bus (the normal energizing source)
#       - A main trunk with a breaker off the bus
#       - At least one lateral branch with a recloser or fuse
#       - 2-3 tie points to other feeders (normally-open disconnects)
#
#   - Tie points declared in "source" are the TRUE source buses only
#     (the substation buses). Tie switch endpoints are NOT sources —
#     they're just nodes that happen to connect two feeders.
#
# Feeder summary:
#   HB11  — original test feeder (preserved exactly)
#   HB12  — ties to HB11 and HB13
#   HB13  — ties to HB12 and HB14; has a longer lateral
#   HB14  — ties to HB13 and HB15; has two laterals
#   HB15  — ties to HB14 and HB11; closes the ring

import networkx as nx
import component_dictionary

# ---------------------------------------------------------------------------
# Feeder definitions
# Each feeder is a dict with the same schema as the original.
# They are merged below into the unified graph that the BFS modules consume.
# ---------------------------------------------------------------------------

feeders = {

    # ------------------------------------------------------------------
    # HB11  (original — preserved exactly)
    # Bus → A → B → C → D → E → F → G → Tie1 (NО to HB15)
    # Branch: E → E1 → E2 → E3 → E4 → E5 → Tie2 (NO to HB12)
    # ------------------------------------------------------------------
    "HB11": {
        "bus": "HB11.Bus",
        "edges": [
            ("HB11.Bus", "HB11.A"),
            ("HB11.A",   "HB11.B"),
            ("HB11.B",   "HB11.C"),
            ("HB11.C",   "HB11.D"),
            ("HB11.D",   "HB11.E"),
            ("HB11.E",   "HB11.F"),
            ("HB11.F",   "HB11.G"),
            ("HB11.G",   "HB11.Tie1"),   # NO tie → HB15.J
        ],
        "branch_edges": [
            ("HB11.E",   "HB11.E1"),
            ("HB11.E1",  "HB11.E2"),
            ("HB11.E2",  "HB11.E3"),
            ("HB11.E3",  "HB11.E4"),
            ("HB11.E4",  "HB11.E5"),
            ("HB11.E5",  "HB11.Tie2"),   # NO tie → HB12.D
        ],
        "component_triples": [
            ("HB11.Bus", "HB11.A",    "brk"),
            ("HB11.A",   "HB11.B",    "disc"),
            ("HB11.C",   "HB11.D",    "reg"),
            ("HB11.E",   "HB11.E1",   "rec"),
            ("HB11.E5",  "HB11.Tie2", "disc"),
            ("HB11.G",   "HB11.Tie1", "disc"),
        ],
        "state": {
            "HB11.A|HB11.Bus":   "closed",
            "HB11.A|HB11.B":     "closed",
            "HB11.B|HB11.C":     "closed",
            "HB11.C|HB11.D":     "closed",
            "HB11.D|HB11.E":     "closed",
            "HB11.E|HB11.E1":    "closed",
            "HB11.E1|HB11.E2":   "closed",
            "HB11.E2|HB11.E3":   "closed",
            "HB11.E3|HB11.E4":   "closed",
            "HB11.E4|HB11.E5":   "closed",
            "HB11.E5|HB11.Tie2": "open",
            "HB11.E|HB11.F":     "closed",
            "HB11.F|HB11.G":     "closed",
            "HB11.G|HB11.Tie1":  "open",
        },
    },

    # ------------------------------------------------------------------
    # HB12  Bus → A → B → C → D → E → F → Tie3 (NO to HB13)
    #        Branch: C → C1 → C2 → C3 → Tie4 (NO to HB11.Tie2 shared node)
    #
    # Cross-feeder tie:  HB11.Tie2 ←→ HB12.D  (edge declared in cross_ties)
    # ------------------------------------------------------------------
    "HB12": {
        "bus": "HB12.Bus",
        "edges": [
            ("HB12.Bus", "HB12.A"),
            ("HB12.A",   "HB12.B"),
            ("HB12.B",   "HB12.C"),
            ("HB12.C",   "HB12.D"),
            ("HB12.D",   "HB12.E"),
            ("HB12.E",   "HB12.F"),
            ("HB12.F",   "HB12.Tie3"),   # NO tie → HB13.E
        ],
        "branch_edges": [
            ("HB12.C",   "HB12.C1"),
            ("HB12.C1",  "HB12.C2"),
            ("HB12.C2",  "HB12.C3"),
            ("HB12.C3",  "HB12.Tie4"),   # NO tie → HB13.C2
        ],
        "component_triples": [
            ("HB12.Bus", "HB12.A",    "brk"),
            ("HB12.B",   "HB12.C",    "rec"),
            ("HB12.C",   "HB12.C1",   "fuse"),
            ("HB12.D",   "HB12.E",    "reg"),
            ("HB12.C3",  "HB12.Tie4", "disc"),
            ("HB12.F",   "HB12.Tie3", "disc"),
        ],
        "state": {
            "HB12.A|HB12.Bus":   "closed",
            "HB12.A|HB12.B":     "closed",
            "HB12.B|HB12.C":     "closed",
            "HB12.C|HB12.D":     "closed",
            "HB12.D|HB12.E":     "closed",
            "HB12.E|HB12.F":     "closed",
            "HB12.F|HB12.Tie3":  "open",
            "HB12.C|HB12.C1":    "closed",
            "HB12.C1|HB12.C2":   "closed",
            "HB12.C2|HB12.C3":   "closed",
            "HB12.C3|HB12.Tie4": "open",
        },
    },

    # ------------------------------------------------------------------
    # HB13  Bus → A → B → C → D → E → F → G → H → Tie5 (NO to HB14)
    #        Branch1: D → D1 → D2 → D3 → D4 → Tie6 (NO to HB12.Tie4 shared)
    #        Branch2: G → G1 → G2 → Tie7 (NO to HB14.C)
    #
    # Cross-feeder ties:
    #   HB12.Tie3 ←→ HB13.E   (edge declared in cross_ties)
    #   HB12.Tie4 ←→ HB13.D3  (edge declared in cross_ties)
    # ------------------------------------------------------------------
    "HB13": {
        "bus": "HB13.Bus",
        "edges": [
            ("HB13.Bus", "HB13.A"),
            ("HB13.A",   "HB13.B"),
            ("HB13.B",   "HB13.C"),
            ("HB13.C",   "HB13.D"),
            ("HB13.D",   "HB13.E"),
            ("HB13.E",   "HB13.F"),
            ("HB13.F",   "HB13.G"),
            ("HB13.G",   "HB13.H"),
            ("HB13.H",   "HB13.Tie5"),   # NO tie → HB14.D
        ],
        "branch_edges": [
            ("HB13.D",   "HB13.D1"),
            ("HB13.D1",  "HB13.D2"),
            ("HB13.D2",  "HB13.D3"),
            ("HB13.D3",  "HB13.D4"),
            ("HB13.D4",  "HB13.Tie6"),   # NO tie → HB14.B1
            ("HB13.G",   "HB13.G1"),
            ("HB13.G1",  "HB13.G2"),
            ("HB13.G2",  "HB13.Tie7"),   # NO tie → HB14.C
        ],
        "component_triples": [
            ("HB13.Bus", "HB13.A",    "brk"),
            ("HB13.A",   "HB13.B",    "disc"),
            ("HB13.C",   "HB13.D",    "rec"),
            ("HB13.D",   "HB13.D1",   "fuse"),
            ("HB13.E",   "HB13.F",    "reg"),
            ("HB13.D4",  "HB13.Tie6", "disc"),
            ("HB13.G",   "HB13.G1",   "fuse"),
            ("HB13.G2",  "HB13.Tie7", "disc"),
            ("HB13.H",   "HB13.Tie5", "disc"),
        ],
        "state": {
            "HB13.A|HB13.Bus":   "closed",
            "HB13.A|HB13.B":     "closed",
            "HB13.B|HB13.C":     "closed",
            "HB13.C|HB13.D":     "closed",
            "HB13.D|HB13.E":     "closed",
            "HB13.E|HB13.F":     "closed",
            "HB13.F|HB13.G":     "closed",
            "HB13.G|HB13.H":     "closed",
            "HB13.H|HB13.Tie5":  "open",
            "HB13.D|HB13.D1":    "closed",
            "HB13.D1|HB13.D2":   "closed",
            "HB13.D2|HB13.D3":   "closed",
            "HB13.D3|HB13.D4":   "closed",
            "HB13.D4|HB13.Tie6": "open",
            "HB13.G|HB13.G1":    "closed",
            "HB13.G1|HB13.G2":   "closed",
            "HB13.G2|HB13.Tie7": "open",
        },
    },

    # ------------------------------------------------------------------
    # HB14  Bus → A → B → C → D → E → F → Tie8 (NO to HB15.F)
    #        Branch1: B → B1 → B2 → B3 → Tie9 (NO to HB13.Tie6 shared)
    #        Branch2: D → D1 → D2 → Tie10 (NO to HB15.C1)
    #
    # Cross-feeder ties:
    #   HB13.Tie5 ←→ HB14.D  (edge in cross_ties)
    #   HB13.Tie6 ←→ HB14.B2 (edge in cross_ties)
    #   HB13.Tie7 ←→ HB14.C  (edge in cross_ties)
    # ------------------------------------------------------------------
    "HB14": {
        "bus": "HB14.Bus",
        "edges": [
            ("HB14.Bus", "HB14.A"),
            ("HB14.A",   "HB14.B"),
            ("HB14.B",   "HB14.C"),
            ("HB14.C",   "HB14.D"),
            ("HB14.D",   "HB14.E"),
            ("HB14.E",   "HB14.F"),
            ("HB14.F",   "HB14.Tie8"),   # NO tie → HB15.F
        ],
        "branch_edges": [
            ("HB14.B",   "HB14.B1"),
            ("HB14.B1",  "HB14.B2"),
            ("HB14.B2",  "HB14.B3"),
            ("HB14.B3",  "HB14.Tie9"),   # NO tie → HB15.D1
            ("HB14.D",   "HB14.D1"),
            ("HB14.D1",  "HB14.D2"),
            ("HB14.D2",  "HB14.Tie10"),  # NO tie → HB15.C1
        ],
        "component_triples": [
            ("HB14.Bus", "HB14.A",     "brk"),
            ("HB14.A",   "HB14.B",     "disc"),
            ("HB14.B",   "HB14.B1",    "rec"),
            ("HB14.C",   "HB14.D",     "reg"),
            ("HB14.D",   "HB14.D1",    "fuse"),
            ("HB14.B3",  "HB14.Tie9",  "disc"),
            ("HB14.D2",  "HB14.Tie10", "disc"),
            ("HB14.F",   "HB14.Tie8",  "disc"),
        ],
        "state": {
            "HB14.A|HB14.Bus":    "closed",
            "HB14.A|HB14.B":      "closed",
            "HB14.B|HB14.C":      "closed",
            "HB14.C|HB14.D":      "closed",
            "HB14.D|HB14.E":      "closed",
            "HB14.E|HB14.F":      "closed",
            "HB14.F|HB14.Tie8":   "open",
            "HB14.B|HB14.B1":     "closed",
            "HB14.B1|HB14.B2":    "closed",
            "HB14.B2|HB14.B3":    "closed",
            "HB14.B3|HB14.Tie9":  "open",
            "HB14.D|HB14.D1":     "closed",
            "HB14.D1|HB14.D2":    "closed",
            "HB14.D2|HB14.Tie10": "open",
        },
    },

    # ------------------------------------------------------------------
    # HB15  Bus → A → B → C → D → E → F → G → Tie11 (NO to HB11.Tie1 shared)
    #        Branch1: C → C1 → C2 → Tie12 (NO to HB14.Tie10 shared)
    #        Branch2: E → E1 → E2 → E3 → Tie13 (NO to HB11.G area)
    #
    # Cross-feeder ties:
    #   HB14.Tie8  ←→ HB15.F   (edge in cross_ties)
    #   HB14.Tie9  ←→ HB15.D1  (edge in cross_ties)
    #   HB14.Tie10 ←→ HB15.C1  (edge in cross_ties)
    #   HB15.Tie11 ←→ HB11.Tie1 (edge in cross_ties — closes the ring)
    # ------------------------------------------------------------------
    "HB15": {
        "bus": "HB15.Bus",
        "edges": [
            ("HB15.Bus", "HB15.A"),
            ("HB15.A",   "HB15.B"),
            ("HB15.B",   "HB15.C"),
            ("HB15.C",   "HB15.D"),
            ("HB15.D",   "HB15.E"),
            ("HB15.E",   "HB15.F"),
            ("HB15.F",   "HB15.G"),
            ("HB15.G",   "HB15.Tie11"),  # NO tie → HB11.Tie1
        ],
        "branch_edges": [
            ("HB15.C",   "HB15.C1"),
            ("HB15.C1",  "HB15.C2"),
            ("HB15.C2",  "HB15.Tie12"),  # NO tie → HB14.Tie10
            ("HB15.D",   "HB15.D1"),
            ("HB15.E",   "HB15.E1"),
            ("HB15.E1",  "HB15.E2"),
            ("HB15.E2",  "HB15.E3"),
            ("HB15.E3",  "HB15.Tie13"),  # NO tie → HB14.Tie9 (HB15 to HB14 second path)
        ],
        "component_triples": [
            ("HB15.Bus", "HB15.A",     "brk"),
            ("HB15.B",   "HB15.C",     "disc"),
            ("HB15.C",   "HB15.C1",    "fuse"),
            ("HB15.D",   "HB15.E",     "rec"),
            ("HB15.E",   "HB15.E1",    "fuse"),
            ("HB15.C2",  "HB15.Tie12", "disc"),
            ("HB15.E3",  "HB15.Tie13", "disc"),
            ("HB15.G",   "HB15.Tie11", "disc"),
        ],
        "state": {
            "HB15.A|HB15.Bus":    "closed",
            "HB15.A|HB15.B":      "closed",
            "HB15.B|HB15.C":      "closed",
            "HB15.C|HB15.D":      "closed",
            "HB15.D|HB15.E":      "closed",
            "HB15.E|HB15.F":      "closed",
            "HB15.F|HB15.G":      "closed",
            "HB15.G|HB15.Tie11":  "open",
            "HB15.C|HB15.C1":     "closed",
            "HB15.C1|HB15.C2":    "closed",
            "HB15.C2|HB15.Tie12": "open",
            "HB15.D|HB15.D1":     "closed",
            "HB15.E|HB15.E1":     "closed",
            "HB15.E1|HB15.E2":    "closed",
            "HB15.E2|HB15.E3":    "closed",
            "HB15.E3|HB15.Tie13": "open",
        },
    },
}

# ---------------------------------------------------------------------------
# Cross-feeder tie edges
# These are the REAL topology connections between feeders.
# Each entry is (node_on_feeder_A, node_on_feeder_B, component_code).
# They are normally-open — BFS only traverses them if their state is "closed".
# The tie switch lives on the edge; both endpoint nodes are already in their
# respective feeder graphs.
# ---------------------------------------------------------------------------
cross_ties = [
    # HB11 ←→ HB12
    ("HB11.Tie2",  "HB12.D",      "disc"),   # HB11 lateral tail → HB12 trunk mid

    # HB12 ←→ HB13
    ("HB12.Tie3",  "HB13.E",      "disc"),   # HB12 trunk tail → HB13 trunk mid
    ("HB12.Tie4",  "HB13.D3",     "disc"),   # HB12 lateral tail → HB13 lateral mid

    # HB13 ←→ HB14
    ("HB13.Tie5",  "HB14.D",      "disc"),   # HB13 trunk tail → HB14 trunk mid
    ("HB13.Tie6",  "HB14.B2",     "disc"),   # HB13 lateral tail → HB14 lateral mid
    ("HB13.Tie7",  "HB14.C",      "disc"),   # HB13 branch tail → HB14 trunk node

    # HB14 ←→ HB15
    ("HB14.Tie8",  "HB15.F",      "disc"),   # HB14 trunk tail → HB15 trunk mid
    ("HB14.Tie9",  "HB15.D1",     "disc"),   # HB14 lateral tail → HB15 branch node
    ("HB14.Tie10", "HB15.C1",     "disc"),   # HB14 lateral tail → HB15 lateral mid

    # HB15 ←→ HB11  (closes the ring)
    ("HB15.Tie11", "HB11.Tie1",   "disc"),   # HB15 trunk tail → HB11 trunk tail
    ("HB15.Tie12", "HB14.Tie10",  "disc"),   # HB15 lateral ←→ HB14 lateral (second path)
    ("HB15.Tie13", "HB14.Tie9",   "disc"),   # HB15 branch ←→ HB14 lateral (second path)
]

# ---------------------------------------------------------------------------
# Merge everything into the single unified data structures the BFS
# modules and app.py consume.
# ---------------------------------------------------------------------------

# "feeder" is the legacy top-level dict.  We rebuild it from the per-feeder
# dicts so existing code that does feeder_graph.feeder["state"] still works.
feeder = {
    "Substation": "Hunterwood",
    "edges": [],
    "branch_edges": [],
    "component_triples": [],
    "state": {},
    # Normal source buses only — NOT tie endpoints.
    # BFS floods from these. Tie nodes are reachable only through open→closed switches.
    "source": {
        "HB11.Bus": True,
        "HB12.Bus": True,
        "HB13.Bus": True,
        "HB14.Bus": True,
        "HB15.Bus": True,
    },
}

for fname, fdata in feeders.items():
    feeder["edges"].extend(fdata["edges"])
    feeder["branch_edges"].extend(fdata["branch_edges"])
    feeder["component_triples"].extend(fdata["component_triples"])
    feeder["state"].update(fdata["state"])

# Add cross-tie edges and their states (all normally open)
cross_tie_edges = [(u, v) for u, v, _ in cross_ties]
for u, v, code in cross_ties:
    feeder["component_triples"].append((u, v, code))
    eid = "|".join(sorted([u, v]))
    feeder["state"][eid] = "closed"

# ---------------------------------------------------------------------------
# NetworkX graph — unified across all feeders
# ---------------------------------------------------------------------------
import networkx as nx

G = nx.Graph()
G.add_edges_from(feeder["edges"])
G.add_edges_from(feeder["branch_edges"])
G.add_edges_from(cross_tie_edges)

neighbor_dict = {n: list(G.neighbors(n)) for n in G.nodes()}

total_nodes = list(G.nodes())
total_nodes_set = set(total_nodes)


def canon_edge_id(u: str, v: str) -> str:
    return "|".join(sorted([u, v]))


def build_components_by_eid():
    d = {}
    for u, v, code in feeder["component_triples"]:
        eid = canon_edge_id(u, v)
        if eid in d:
            raise ValueError(f"Duplicate component assignment for edge {eid}")
        d[eid] = code
    return d


components_by_eid = build_components_by_eid()

# ---------------------------------------------------------------------------
# SVG layout positions
# Each feeder gets its own horizontal row.
# Main trunk runs left→right starting at x=1.
# Branches drop down from their tap node.
#
# Layout grid:  x = column along trunk,  y = row (negative = lower on screen)
#   HB11  y =  0
#   HB12  y = -4
#   HB13  y = -8
#   HB14  y = -12
#   HB15  y = -16
# Branch nodes offset in x from their tap point, same y as the tap.
# ---------------------------------------------------------------------------

ROW = {
    "HB11": 0,
    "HB12": -4,
    "HB13": -8,
    "HB14": -12,
    "HB15": -16,
}

# Trunk x-positions for each feeder (manually assigned for clarity)
TRUNK_X = {
    # HB11
    "HB11.Bus":  1, "HB11.A": 2, "HB11.B": 3, "HB11.C": 4,
    "HB11.D":    5, "HB11.E": 6, "HB11.F": 7, "HB11.G": 8, "HB11.Tie1": 9,

    # HB12
    "HB12.Bus":  1, "HB12.A": 2, "HB12.B": 3, "HB12.C": 4,
    "HB12.D":    5, "HB12.E": 6, "HB12.F": 7, "HB12.Tie3": 8,

    # HB13
    "HB13.Bus":  1, "HB13.A": 2, "HB13.B": 3, "HB13.C": 4,
    "HB13.D":    5, "HB13.E": 6, "HB13.F": 7, "HB13.G": 8,
    "HB13.H":    9, "HB13.Tie5": 10,

    # HB14
    "HB14.Bus":  1, "HB14.A": 2, "HB14.B": 3, "HB14.C": 4,
    "HB14.D":    5, "HB14.E": 6, "HB14.F": 7, "HB14.Tie8": 8,

    # HB15
    "HB15.Bus":  1, "HB15.A": 2, "HB15.B": 3, "HB15.C": 4,
    "HB15.D":    5, "HB15.E": 6, "HB15.F": 7, "HB15.G": 8, "HB15.Tie11": 9,
}

# Branch x-positions (offset to the right of their tap node)
BRANCH_X = {
    # HB11 lateral off E
    "HB11.E1": 7,  "HB11.E2": 8,  "HB11.E3": 9,
    "HB11.E4": 10, "HB11.E5": 11, "HB11.Tie2": 12,

    # HB12 lateral off C
    "HB12.C1": 5,  "HB12.C2": 6,  "HB12.C3": 7,  "HB12.Tie4": 8,

    # HB13 lateral1 off D
    "HB13.D1": 6,  "HB13.D2": 7,  "HB13.D3": 8,
    "HB13.D4": 9,  "HB13.Tie6": 10,
    # HB13 lateral2 off G
    "HB13.G1": 9,  "HB13.G2": 10, "HB13.Tie7": 11,

    # HB14 lateral1 off B
    "HB14.B1": 4,  "HB14.B2": 5,  "HB14.B3": 6,  "HB14.Tie9": 7,
    # HB14 lateral2 off D
    "HB14.D1": 6,  "HB14.D2": 7,  "HB14.Tie10": 8,

    # HB15 lateral1 off C
    "HB15.C1": 5,  "HB15.C2": 6,  "HB15.Tie12": 7,
    # HB15 stub off D
    "HB15.D1": 6,
    # HB15 lateral2 off E
    "HB15.E1": 7,  "HB15.E2": 8,  "HB15.E3": 9,  "HB15.Tie13": 10,
}

# Branch y-offsets below their feeder row (trunk y = ROW[feeder])
BRANCH_Y_OFFSET = {
    # HB11 — lateral drops 1 below trunk row
    "HB11.E1": -1, "HB11.E2": -1, "HB11.E3": -1,
    "HB11.E4": -1, "HB11.E5": -1, "HB11.Tie2": -1,

    # HB12
    "HB12.C1": -1, "HB12.C2": -1, "HB12.C3": -1, "HB12.Tie4": -1,

    # HB13 lateral1
    "HB13.D1": -1, "HB13.D2": -1, "HB13.D3": -1,
    "HB13.D4": -1, "HB13.Tie6": -1,
    # HB13 lateral2 — drops 2 (so it doesn't overlap lateral1)
    "HB13.G1": -2, "HB13.G2": -2, "HB13.Tie7": -2,

    # HB14 lateral1
    "HB14.B1": -1, "HB14.B2": -1, "HB14.B3": -1, "HB14.Tie9": -1,
    # HB14 lateral2 — drops 2
    "HB14.D1": -2, "HB14.D2": -2, "HB14.Tie10": -2,

    # HB15
    "HB15.C1": -1, "HB15.C2": -1, "HB15.Tie12": -1,
    "HB15.D1": -1,
    "HB15.E1": -2, "HB15.E2": -2, "HB15.E3": -2, "HB15.Tie13": -2,
}

pos = {}

# Place trunk nodes
for node, x in TRUNK_X.items():
    feeder_prefix = node.split(".")[0]
    y = ROW[feeder_prefix]
    pos[node] = (x, y)

# Place branch nodes
for node, x in BRANCH_X.items():
    feeder_prefix = node.split(".")[0]
    base_y = ROW[feeder_prefix]
    dy = BRANCH_Y_OFFSET.get(node, -1)
    pos[node] = (x, base_y + dy)
