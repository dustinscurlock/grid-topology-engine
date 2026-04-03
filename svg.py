# svg.py
# Multi-feeder SVG builder for Hunterwood substation.
#
# Layout: each feeder occupies its own horizontal row.
# Cross-feeder tie edges are drawn as dashed lines connecting the two rows.
# Feeder labels appear at the left margin of each trunk row.

import feeder_graph
import component_dictionary


def build_svg():
    fd = feeder_graph.feeder
    svg_pos = feeder_graph.pos

    # All edges to draw: per-feeder trunk + branch + cross-ties
    all_edges = fd["edges"] + fd["branch_edges"]
    cross_tie_edges = [(u, v) for u, v, _ in feeder_graph.cross_ties]

    comp_map = {}
    for u, v, code in fd["component_triples"]:
        comp_map[v] = code  # node → component code (for node coloring)

    S = 100   # pixels per grid unit
    pad = 60  # canvas padding

    comp_color = {
        "brk":  "red",
        "disc": "#39FF14",
        "rec":  "orange",
        "reg":  "purple",
        "fuse": "#FF9500",
    }

    xs = [x for x, y in svg_pos.values()]
    ys = [y for x, y in svg_pos.values()]
    minx, miny = min(xs), min(ys)
    maxx, maxy = max(xs), max(ys)

    W = (maxx - minx) * S + 2 * pad
    H = (maxy - miny) * S + 2 * pad

    def to_px(x, y):
        px = pad + (x - minx) * S
        py = pad + (maxy - y) * S
        return px, py

    pos_px = {name: to_px(x, y) for name, (x, y) in svg_pos.items()}

    def node_style(name):
        ctype = comp_map.get(name)
        if ctype:
            color = comp_color.get(ctype, "white")
            return color, ctype
        return "white", "wire"

    svg_parts = []
    svg_parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">'
    )
    svg_parts.append('<title>Hunterwood Substation — 5-Feeder Model</title>')
    svg_parts.append('<rect width="100%" height="100%" fill="black" />')

    svg_parts.append("""
<style>
  .edge {
    stroke: white;
    stroke-width: 3;
    stroke-linecap: round;
    stroke-linejoin: round;
    transition: filter 0.12s ease, stroke-width 0.12s ease;
    pointer-events: stroke;
  }
  .edge:hover {
    filter: drop-shadow(0px 0px 6px rgba(255,255,255,0.6));
    stroke-width: 7;
  }
  .edge.dead { stroke: #444; }

  /* Cross-feeder tie edges — thinner, dashed by default in normal-open state */
  .cross-tie {
    stroke: #888;
    stroke-width: 2;
    stroke-dasharray: 8 5;
    stroke-linecap: round;
    pointer-events: stroke;
    transition: filter 0.12s ease, stroke-width 0.12s ease;
  }
  .cross-tie:hover {
    stroke-width: 5;
    filter: drop-shadow(0px 0px 5px rgba(200,200,200,0.7));
  }
  .cross-tie.dead { stroke: #333; }

  .node.energized { opacity: 1.0; }
  .node.dead      { opacity: 0.25; }

  .feeder-label {
    fill: #aaa;
    font-family: monospace;
    font-size: 13px;
  }
</style>
""")

    # --- Feeder row labels ---
    feeder_names = ["HB11", "HB12", "HB13", "HB14", "HB15"]
    for fname in feeder_names:
        bus_node = f"{fname}.Bus"
        if bus_node in pos_px:
            bx, by = pos_px[bus_node]
            lx = bx - 48
            svg_parts.append(
                f'<text class="feeder-label" x="{lx}" y="{by + 4}">{fname}</text>'
            )

    # --- Normal feeder edges ---
    for u, v in all_edges:
        if u not in pos_px or v not in pos_px:
            continue
        x1, y1 = pos_px[u]
        x2, y2 = pos_px[v]
        edge_id = "|".join(sorted([u, v]))
        svg_parts.append(
            f'<line class="edge" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'data-edge="{edge_id}"/>'
        )

    # --- Cross-feeder tie edges (separate CSS class so they look distinct) ---
    for u, v in cross_tie_edges:
        if u not in pos_px or v not in pos_px:
            continue
        x1, y1 = pos_px[u]
        x2, y2 = pos_px[v]
        edge_id = "|".join(sorted([u, v]))
        svg_parts.append(
            f'<line class="edge cross-tie" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'data-edge="{edge_id}"/>'
        )

    # --- Nodes ---
    for name, (x, y) in pos_px.items():
        fill, dtype = node_style(name)
        svg_parts.append(
            f'<circle class="node" cx="{x}" cy="{y}" r="6" fill="{fill}" '
            f'id="{name}" data-type="{dtype}">'
            f'<title>Node: {name}&#10;Type: {dtype}</title></circle>'
        )

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)
