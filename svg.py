# svg.py
import feeder_graph

def build_svg():
    feeder = feeder_graph.feeder
    edges = feeder["edges"] + feeder["branch_edges"]

    components = feeder["component_triples"]
    comp_map = {y: z for x, y, z in components}

    svg_pos = feeder_graph.pos

    S = 120
    pad = 80

    comp_color = {
        "brk": "red",
        "disc": "#39FF14",
        "rec": "orange",
        "reg": "purple",
    }
    # scale drawing and canvas
    xs = [x for x, y in svg_pos.values()]
    ys = [y for x, y in svg_pos.values()]
    minx, miny = min(xs), min(ys)
    maxx, maxy = max(xs), max(ys)

    W = (maxx - minx) * S + 2 * pad
    H = (maxy - miny) * S + 2 * pad

    # pixel mapping
    pos_px = {}
    for name, (x, y) in svg_pos.items():
        px = pad + (x - minx) * S
        py = pad + (maxy - y) * S
        pos_px[name] = (px, py)

    def node_style(name):
        ctype = comp_map.get(name)
        if ctype:
            return comp_color.get(ctype), ctype
        return "white", "wire"

    svg_parts = []
    svg_parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">'
    )
    svg_parts.append('<title>Hunterwood B11 Feeder</title>')
    svg_parts.append('<rect width="100%" height="100%" fill="black" />')

    # Put node styling HERE too so it’s self-contained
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
    filter: drop-shadow(0px 0px 4px rgba(0,0,0,0.55));
    stroke-width: 7;
  }
  .edge.dead { stroke: #555; }

  /* Add these so nodes can be dimmed */
  .node.energized { opacity: 1.0; }
  .node.dead { opacity: 0.25; }
</style>
""")

    for u, v in edges:
        x1, y1 = pos_px[u]
        x2, y2 = pos_px[v]
        edge_id = "|".join(sorted([u, v]))
        svg_parts.append(
            f'<line class="edge" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
            f'data-edge="{edge_id}"/>'
        )

    for name, (x, y) in pos_px.items():
        fill, dtype = node_style(name)
        svg_parts.append(
            f'<circle class="node" cx="{x}" cy="{y}" r="6" fill="{fill}" '
            f'id="{name}" data-type="{dtype}">'
            f'<title>Node: {name} &#10;Component: {dtype}</title></circle>'
        )

    svg_parts.append("</svg>")
    return "\n".join(svg_parts)
