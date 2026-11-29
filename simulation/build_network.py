"""Build the Team 3 stadium exit network (Student 1 - SUMO assets).

Layout (all coordinates in metres, stadium centre at the origin; network
offset normalisation is disabled so the visual polygons share the same frame):

* Central stadium bowl (visual polygons only).
* Four parking lots P1-P4 between the stadium and the ring road.  Each lot has
  a two-lane internal aisle (vehicles depart here) and a two-lane exit
  connector that joins the ring road at its own priority junction.
* A two-way ring road (2 lanes per direction) around the stadium.
* Eight outward exit spokes R1-R8.  Each spoke has an approach edge, a
  signalised exit gate (fixed-time traffic light that meters throughput) and
  an exit edge that leaves the modelled area.

Every parking lot can reach every gate in both ring directions; routes are the
shortest-travel-time paths computed by sumolib on the generated network.

Gate green times come from ``gate_calibration.json`` (written by
``calibrate_gates.py``).  If that file is missing, an analytic first guess is
used and a warning is printed.

The reusable sumo-gui view settings (gui-settings.xml) are a static, committed
asset and are not regenerated here.

Outputs (all in ``simulation/``):
    stadium.nod.xml, stadium.edg.xml, stadium.tll.xml   netconvert sources
    network.net.xml                                     SUMO network (task-plan filename)
    stadium.add.xml                                     stadium/parking/gate visuals
    route_mapping.json                                  lot x gate edge paths + metadata
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path(__file__).resolve().parent
PROJECT = BASE.parent

NETWORK_VERSION = "stadium-4lot-8gate-v1"

# --------------------------------------------------------------------------
# Geometry assumptions (simplified, not surveyed)
# --------------------------------------------------------------------------
RING_RADIUS = 300.0          # ring road centre line
GATE_RADIUS = 450.0          # exit gate position (150 m queue storage on approach)
EXIT_RADIUS = 570.0          # end of modelled exit road

RING_SPEED = 13.89           # 50 km/h
RING_LANES = 2
APPROACH_SPEED = 8.33        # 30 km/h towards the gate
APPROACH_LANES = 1
EXIT_SPEED = 13.89
EXIT_LANES = 1
LOT_SPEED = 5.56             # 20 km/h inside / leaving the parking lot
LOT_LANES = 2

# Gate i sits at (i-1) * 45 degrees: R1 east, R2 north-east, ... R8 south-east.
COMPASS = ("East", "North-East", "North", "North-West",
           "West", "South-West", "South", "South-East")
GATES = {f"R{i}": (i - 1) * 45.0 for i in range(1, 9)}

# Parking lots sit between neighbouring gates, one per quadrant.
PARKING = {
    "P1": {"angle": 22.5, "label": "Parking P1 (East)"},
    "P2": {"angle": 112.5, "label": "Parking P2 (North)"},
    "P3": {"angle": 202.5, "label": "Parking P3 (West)"},
    "P4": {"angle": 292.5, "label": "Parking P4 (South)"},
}
LOT_INNER = 160.0            # radial start of the lot polygon
LOT_OUTER = 262.0            # radial end of the lot polygon (lot exit)
LOT_HALF_WIDTH = 55.0        # tangential half width
AISLE_START = 170.0          # vehicles depart at the start of the aisle

# Gate signal plan.  Throughput is metered by the green share of a fixed cycle.
GATE_CYCLE_S = 60.0
GATE_YELLOW_S = 3.0
CALIBRATION_FILE = BASE / "gate_calibration.json"

GATE_COLORS = {
    "R1": "230,25,75", "R2": "245,130,48", "R3": "255,200,25",
    "R4": "60,180,75", "R5": "70,240,240", "R6": "0,130,200",
    "R7": "145,30,180", "R8": "240,50,230",
}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def polar(radius: float, angle_deg: float) -> tuple[float, float]:
    a = math.radians(angle_deg)
    return radius * math.cos(a), radius * math.sin(a)


def local(angle_deg: float, radial: float, tangential: float) -> tuple[float, float]:
    """Point in a frame rotated so +radial points along ``angle_deg``."""
    a = math.radians(angle_deg)
    return (radial * math.cos(a) - tangential * math.sin(a),
            radial * math.sin(a) + tangential * math.cos(a))


def fmt(points) -> str:
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in points)


def ellipse(rx: float, ry: float, n: int = 72, cx: float = 0.0, cy: float = 0.0):
    return [(cx + rx * math.cos(2 * math.pi * k / n),
             cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def ring_nodes() -> list[tuple[str, float]]:
    nodes = [(f"j{r}", a) for r, a in GATES.items()]
    nodes += [(f"j{p}", spec["angle"]) for p, spec in PARKING.items()]
    return sorted(nodes, key=lambda item: item[1])


def load_gate_plan(route_capacity: dict[str, int], window_s: float) -> dict[str, dict]:
    """Return green time per gate from the calibration file (or a first guess)."""
    plan = {}
    calibration = {}
    if CALIBRATION_FILE.is_file():
        calibration = json.loads(CALIBRATION_FILE.read_text(encoding="utf-8"))["gates"]
    else:
        print("WARNING: gate_calibration.json not found - using analytic first "
              "guess (run calibrate_gates.py).", file=sys.stderr)
    cycles = window_s / GATE_CYCLE_S
    for route in GATES:
        if route in calibration:
            green = float(calibration[route]["green_s"])
        else:
            # Assume ~2 s saturation headway and ~2 s start-up loss per green.
            green = route_capacity[route] / cycles * 2.0 + 2.0 - GATE_YELLOW_S
        plan[route] = {"green_s": round(green, 1)}
    return plan


def write_tll(plan: dict[str, dict], path: Path) -> None:
    root = ET.Element("tlLogics")
    for route, spec in plan.items():
        green = spec["green_s"]
        red = GATE_CYCLE_S - green - GATE_YELLOW_S
        if red <= 0:
            raise ValueError(f"Gate {route}: green {green}s does not fit the cycle")
        logic = ET.SubElement(root, "tlLogic", id=f"gate_{route}", type="static",
                              programID="0", offset="0")
        for duration, state, name in ((green, "G", "open"), (GATE_YELLOW_S, "y", "closing"),
                                      (red, "r", "closed")):
            ET.SubElement(logic, "phase", duration=f"{duration:g}", state=state, name=name)
    ET.indent(root, space="    ")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


# --------------------------------------------------------------------------
# Network sources
# --------------------------------------------------------------------------
def build_sources(plan: dict[str, dict]) -> None:
    nodes = ET.Element("nodes")
    edges = ET.Element("edges")

    def node(nid, xy, kind="priority"):
        ET.SubElement(nodes, "node", id=nid, x=f"{xy[0]:.2f}", y=f"{xy[1]:.2f}", type=kind)

    def edge(eid, start, end, lanes, speed, priority, name, shape=None):
        attrs = {"id": eid, "from": start, "to": end, "numLanes": str(lanes),
                 "speed": f"{speed:.2f}", "priority": str(priority), "name": name}
        if shape:
            attrs["shape"] = fmt(shape)
        ET.SubElement(edges, "edge", attrs)

    # Ring road junctions and two-way arc edges.
    ring = ring_nodes()
    for nid, angle in ring:
        node(nid, polar(RING_RADIUS, angle))
    for k, (a_id, a_ang) in enumerate(ring):
        b_id, b_ang = ring[(k + 1) % len(ring)]
        if b_ang <= a_ang:
            b_ang += 360.0
        steps = max(2, int((b_ang - a_ang) / 5.0))
        arc = [polar(RING_RADIUS, a_ang + (b_ang - a_ang) * s / steps) for s in range(steps + 1)]
        edge(f"ring_{a_id}_{b_id}", a_id, b_id, RING_LANES, RING_SPEED, 3,
             "Ring road (counter-clockwise)", arc)
        edge(f"ring_{b_id}_{a_id}", b_id, a_id, RING_LANES, RING_SPEED, 3,
             "Ring road (clockwise)", list(reversed(arc)))

    # Exit spokes with signalised gates.
    for route, angle in GATES.items():
        node(f"gate_{route}", polar(GATE_RADIUS, angle), "traffic_light")
        node(f"exit_{route}", polar(EXIT_RADIUS, angle), "dead_end")
        edge(f"{route}_approach", f"j{route}", f"gate_{route}", APPROACH_LANES,
             APPROACH_SPEED, 2, f"Gate {route} approach")
        edge(f"{route}_exit", f"gate_{route}", f"exit_{route}", EXIT_LANES,
             EXIT_SPEED, 2, f"Gate {route} exit road")

    # Parking lots: aisle (departure edge) + exit connector to the ring.
    for lot, spec in PARKING.items():
        angle = spec["angle"]
        node(f"{lot}_start", polar(AISLE_START, angle), "dead_end")
        node(f"{lot}_gate", polar(LOT_OUTER, angle))
        edge(f"{lot}_aisle", f"{lot}_start", f"{lot}_gate", LOT_LANES, LOT_SPEED, 1,
             f"{spec['label']} aisle")
        edge(f"{lot}_exit", f"{lot}_gate", f"j{lot}", LOT_LANES, LOT_SPEED, 1,
             f"{spec['label']} exit")

    for root, name in ((nodes, "stadium.nod.xml"), (edges, "stadium.edg.xml")):
        ET.indent(root, space="    ")
        ET.ElementTree(root).write(BASE / name, encoding="utf-8", xml_declaration=True)
    write_tll(plan, BASE / "stadium.tll.xml")


def run_netconvert(tll_file: Path, output: Path) -> None:
    from sumolib import checkBinary

    subprocess.run([
        checkBinary("netconvert"),
        "--node-files", str(BASE / "stadium.nod.xml"),
        "--edge-files", str(BASE / "stadium.edg.xml"),
        "--tllogic-files", str(tll_file),
        "--output-file", str(output),
        "--offset.disable-normalization", "true",
        "--no-turnarounds", "true",
        "--junctions.corner-detail", "8",
        "--junctions.limit-turn-speed", "5.5",
        "--default.junctions.radius", "8",
        "--no-warnings", "false",
        "--verbose", "false",
    ], check=True)


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------
def compute_routes(net_file: Path) -> dict[str, dict[str, str]]:
    """Shortest-time path from every lot aisle to every gate exit edge."""
    import sumolib

    net = sumolib.net.readNet(str(net_file))
    routes: dict[str, dict[str, str]] = {}
    for route in GATES:
        routes[route] = {}
        target = net.getEdge(f"{route}_exit")
        for lot in PARKING:
            source = net.getEdge(f"{lot}_aisle")
            path, cost = net.getFastestPath(source, target, vClass="passenger")
            if not path:
                raise RuntimeError(f"No path from {lot} to gate {route}")
            routes[route][lot] = " ".join(e.getID() for e in path)
    return routes


# --------------------------------------------------------------------------
# Visual additional file
# --------------------------------------------------------------------------
def build_visuals(path: Path) -> None:
    root = ET.Element("additional")

    def poly(pid, shape, color, layer, fill=True, ptype="marking", line_width=None):
        attrs = {"id": pid, "type": ptype, "color": color, "fill": "1" if fill else "0",
                 "layer": str(layer), "shape": fmt(shape)}
        if line_width is not None:
            attrs["lineWidth"] = f"{line_width:g}"
        ET.SubElement(root, "poly", attrs)

    def poi(pid, xy, label, color, layer=20, width=1, height=1):
        ET.SubElement(root, "poi", id=pid, type=label, color=color, layer=str(layer),
                      x=f"{xy[0]:.2f}", y=f"{xy[1]:.2f}", width=str(width), height=str(height))

    root.append(ET.Comment(" Ground: grass inside the ring, plaza around the stadium "))
    poly("ground_inner", ellipse(RING_RADIUS - 8, RING_RADIUS - 8, 96), "196,224,180", -20,
         ptype="grass")
    poly("ground_outer", ellipse(EXIT_RADIUS + 40, EXIT_RADIUS + 40, 96), "226,232,218", -30,
         ptype="landuse")
    poly("plaza", ellipse(140, 118, 72), "214,210,200", -15, ptype="plaza")

    root.append(ET.Comment(" Stadium bowl, stands and pitch "))
    poly("stadium_roof", ellipse(126, 104, 72), "120,128,140", -10, ptype="stadium")
    poly("stadium_stands", ellipse(108, 87, 72), "70,78,92", -9, ptype="stands")
    poly("stadium_track", ellipse(78, 58, 72), "176,96,72", -8, ptype="track")
    pitch = [(-52.5, -34), (52.5, -34), (52.5, 34), (-52.5, 34)]
    poly("pitch", pitch, "46,139,64", -7, ptype="pitch")
    for k in range(0, 10, 2):  # mowing stripes
        x0 = -52.5 + k * 10.5
        poly(f"pitch_stripe_{k}", [(x0, -34), (x0 + 10.5, -34), (x0 + 10.5, 34), (x0, 34)],
             "56,155,74", -6, ptype="pitch")
    white = "255,255,255"
    poly("pitch_border", pitch + [pitch[0]], white, -5, fill=False, line_width=0.6)
    poly("pitch_halfway", [(0, -34), (0, 34)], white, -5, fill=False, line_width=0.6)
    circle = ellipse(9.15, 9.15, 36)
    poly("pitch_centre_circle", circle + [circle[0]], white, -5, fill=False, line_width=0.6)
    for side, sx in (("west", -1), ("east", 1)):
        box = [(sx * 52.5, -20.16), (sx * 36, -20.16), (sx * 36, 20.16), (sx * 52.5, 20.16)]
        poly(f"pitch_box_{side}", box, white, -5, fill=False, line_width=0.6)
        six = [(sx * 52.5, -9.16), (sx * 47, -9.16), (sx * 47, 9.16), (sx * 52.5, 9.16)]
        poly(f"pitch_six_{side}", six, white, -5, fill=False, line_width=0.6)
        goal = [(sx * 52.5, -3.66), (sx * 54.5, -3.66), (sx * 54.5, 3.66), (sx * 52.5, 3.66)]
        poly(f"pitch_goal_{side}", goal, white, -5, fill=False, line_width=0.6)
    poi("label_stadium", (0, -70), "STADIUM (30,000 seats)", "20,20,20", width=2, height=2)

    root.append(ET.Comment(" Parking lots with stall markings "))
    for lot, spec in PARKING.items():
        a = spec["angle"]
        corners = [local(a, LOT_INNER, -LOT_HALF_WIDTH), local(a, LOT_OUTER, -LOT_HALF_WIDTH),
                   local(a, LOT_OUTER, LOT_HALF_WIDTH), local(a, LOT_INNER, LOT_HALF_WIDTH)]
        poly(f"{lot}_surface", corners, "88,92,98", -4, ptype="parking")
        poly(f"{lot}_kerb", corners + [corners[0]], "235,235,235", -3, fill=False,
             line_width=1.2)
        # Stall rows (comb-shaped polylines) on both sides of the central aisle.
        rows = [(9.0, 14.5), (26.0, 31.5), (31.5, 37.0), (48.5, 54.0)]
        stall = 2.7
        radial_start, radial_end = LOT_INNER + 6.0, LOT_OUTER - 10.0
        n_stalls = int((radial_end - radial_start) / stall)
        for sign in (-1, 1):
            for idx, (near, far) in enumerate(rows):
                pts = []
                for s in range(n_stalls + 1):
                    r = radial_start + s * stall
                    base = local(a, r, sign * near)
                    tip = local(a, r, sign * far)
                    pts += [base, tip, base]
                poly(f"{lot}_stalls_{'L' if sign < 0 else 'R'}{idx}", pts, white, -2,
                     fill=False, line_width=0.25)
        poi(f"label_{lot}", local(a, (LOT_INNER + LOT_OUTER) / 2, 0.0), spec["label"], "0,60,160")

    root.append(ET.Comment(" Exit gates: booth + barrier markers and labels "))
    for i, (route, angle) in enumerate(GATES.items()):
        gx, gy = polar(GATE_RADIUS, angle)
        booth = [local(angle, GATE_RADIUS - 4, 6.5), local(angle, GATE_RADIUS + 4, 6.5),
                 local(angle, GATE_RADIUS + 4, 12.5), local(angle, GATE_RADIUS - 4, 12.5)]
        poly(f"gate_{route}_booth", booth, GATE_COLORS[route], 5, ptype="gate")
        bar = [local(angle, GATE_RADIUS + 1.5, -6), local(angle, GATE_RADIUS + 1.5, 6.5)]
        poly(f"gate_{route}_barrier", bar, "255,255,255", 6, fill=False, line_width=0.8)
        label_xy = local(angle, GATE_RADIUS + 10.0, 42.0)
        poi(f"label_gate_{route}", label_xy, f"GATE {route} ({COMPASS[i]})", GATE_COLORS[route],
            width=3, height=3)

    root.append(ET.Comment(" Ring road label "))
    poi("label_ring", polar(RING_RADIUS + 22, 157.5), "Ring road (two-way)", "60,60,60")

    ET.indent(root, space="    ")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def main() -> None:
    sys.path.insert(0, str(PROJECT))
    config = json.loads((PROJECT / "config" / "scenarios.json").read_text(encoding="utf-8"))
    plan = load_gate_plan(config["route_capacity"], config["departure_window_s"])

    build_sources(plan)
    net_file = BASE / "network.net.xml"
    run_netconvert(BASE / "stadium.tll.xml", net_file)
    routes = compute_routes(net_file)

    mapping = {
        "network_version": NETWORK_VERSION,
        "network_file": "network.net.xml",
        "origins": {lot: {"departure_edge": f"{lot}_aisle", "label": spec["label"]}
                    for lot, spec in PARKING.items()},
        "gates": {route: {"tls_id": f"gate_{route}", "approach_edge": f"{route}_approach",
                          "exit_edge": f"{route}_exit", "direction": COMPASS[i],
                          "color": GATE_COLORS[route], "green_s": plan[route]["green_s"],
                          "cycle_s": GATE_CYCLE_S, "yellow_s": GATE_YELLOW_S}
                  for i, route in enumerate(GATES)},
        "routes": routes,
    }
    (BASE / "route_mapping.json").write_text(json.dumps(mapping, indent=4), encoding="utf-8")

    build_visuals(BASE / "stadium.add.xml")

    print(f"Network {NETWORK_VERSION} written to {net_file.name}")
    for route in GATES:
        print(f"  {route}: green {plan[route]['green_s']} s / {GATE_CYCLE_S:g} s cycle")
    print(f"  {len(PARKING)} parking lots x {len(GATES)} gates = "
          f"{len(PARKING) * len(GATES)} routes written to route_mapping.json")


if __name__ == "__main__":
    main()
