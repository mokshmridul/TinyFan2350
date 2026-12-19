"""DC model of the TinyFan2350 power copper (board v1.4, final layout): voltage at every port, loss and current density.

The copper of the board (tracks, pads, vias and the filled zones, from copper.json) is cut into square
cells. Neighbouring cells of one net are joined by the sheet resistance of the copper, the two layers by
the barrels of the vias and by the soldered pins of the through-hole parts. Fuses, jumper caps, connector
contacts and MOSFETs are single resistors between pads; every load is an ideal current sink between the
supply pin and the return pin of its connector. Both inputs are ideal sources at the screw terminals.

    python power_paths.py              all cases, writes power_paths_results.txt and the pictures
    python power_paths.py 0.05         the same on a 0.05 mm grid (slow, to check the 0.1 mm result);
                                       writes power_paths_results_0.05mm.txt and no pictures
    python power_paths.py v1.4-cases   the loads of release v1.4's cases on this copper, to compare the
                                       two layouts; writes power_paths_results_v1.4_cases.txt, no pictures

Needs numpy, scipy, pillow and matplotlib; pyamg makes it fast and is used when it is installed.
copper.json is written by Tools/dump_copper.py from the KiCad board.

None of this is a measurement. Copper is taken as 35 um (1 oz) at 20 C; a finished board has 30 - 40 um,
and copper at 60 C has 16 % more resistance.
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage, sparse
from scipy.sparse.linalg import spsolve

try:
    import pyamg
except ImportError:
    pyamg = None

HERE = Path(__file__).resolve().parent
OLD_LOADS = "v1.4-cases" in sys.argv[1:]                     # the loads of release v1.4 instead of CASES
GRID_ARGUMENTS = [argument for argument in sys.argv[1:] if argument != "v1.4-cases"]
GRID = float(GRID_ARGUMENTS[0]) if GRID_ARGUMENTS else 0.1   # mm per cell
SUPERSAMPLE = 4 if GRID >= 0.1 else 2                         # drawing resolution per cell
COPPER_UM = 35.0
PLATING_UM = 20.0
BOARD_THICKNESS_MM = 1.6
RESISTIVITY = 1.72e-8                                         # ohm metre, copper at 20 C
SHEET_OHMS = RESISTIVITY / (COPPER_UM * 1e-6)                 # ohm per square
TIE_SIEMENS = 2.0e5                                           # a pad with a soldered pin is one node

# Contact and part resistances (typical values from data sheets, not measured)
TERMINAL_OHMS = 0.0015          # screw terminal, wire to pin
JUMPER_OHMS = 0.015             # jumper cap on two header pins
XH_CONTACT_OHMS = 0.010         # JST-XH contact
MOSFET_OHMS = 0.032             # AO3400A at 4.5 V gate drive, the data sheet's maximum
FUSE_OHMS = {"F1": 0.012, "F2": 0.012}      # Bourns SF-1206F500-2 (5 A), typical, cold
FUSE_7A_OHMS = 0.0075                       # SF-1206F700-2 (7 A), for the cases that load an input above 3.75 A

FANS = {
    1: {"plug": "J5", "mode": "J6", "volt": "J7", "fet": "Q1"},
    2: {"plug": "J10", "mode": "J9", "volt": "J8", "fet": "Q2"},
    3: {"plug": "J13", "mode": "J12", "volt": "J11", "fet": "Q3"},
    4: {"plug": "J16", "mode": "J15", "volt": "J14", "fet": "Q4"},
    5: {"plug": "J19", "mode": "J18", "volt": "J17", "fet": "Q5"},
}
LED_PORTS = {
    "ARGB1": {"plug": "J22", "volt": "J21", "plus": "1", "minus": "3"},
    "ARGB2": {"plug": "J23", "volt": "J24", "plus": "1", "minus": "3"},
}
RGB_PORT = {"plug": "J20", "volt": "J29", "fets": {"2": "Q8", "3": "Q7", "4": "Q6"}}

data = json.loads((HERE / "copper.json").read_text(encoding="utf-8"))
PADS = {pad["pad"]: pad for pad in data["pads"]}
X_MIN, Y_MIN, X_MAX, Y_MAX = data["bounds"]
ORIGIN_X, ORIGIN_Y = X_MIN - 0.5, Y_MIN - 0.5
COLUMNS = int(round((X_MAX - X_MIN + 1.0) / GRID))
ROWS = int(round((Y_MAX - Y_MIN + 1.0) / GRID))


# ---------------------------------------------------------------------------------------------
# Copper as cells
# ---------------------------------------------------------------------------------------------
def to_pixels(point):
    scale = SUPERSAMPLE / GRID
    return ((point[0] - ORIGIN_X) * scale, (point[1] - ORIGIN_Y) * scale)


def cells_of(draw_function):
    canvas = Image.new("1", (COLUMNS * SUPERSAMPLE, ROWS * SUPERSAMPLE), 0)
    draw_function(ImageDraw.Draw(canvas))
    array = np.asarray(canvas, dtype=np.float32)
    return array.reshape(ROWS, SUPERSAMPLE, COLUMNS, SUPERSAMPLE).mean(axis=(1, 3)) >= 0.5


def draw_disc(draw, centre, diameter, fill=1):
    x, y = to_pixels(centre)
    radius = diameter * SUPERSAMPLE / GRID / 2
    draw.ellipse([x - radius, y - radius, x + radius, y + radius], fill=fill)


def draw_net(draw, net, layer):
    for zone in data["zones"]:
        if zone["net"] == net and zone["layer"] == layer:
            draw.polygon([to_pixels(point) for point in zone["outline"]], fill=1)
            for hole in zone["holes"]:
                draw.polygon([to_pixels(point) for point in hole], fill=0)
    for segment in data["segments"]:
        if segment["net"] == net and segment["layer"] == layer:
            width = segment["width"] * SUPERSAMPLE / GRID
            draw.line([to_pixels(segment["start"]), to_pixels(segment["end"])], fill=1, width=max(1, int(round(width))))
            draw_disc(draw, segment["start"], segment["width"])
            draw_disc(draw, segment["end"], segment["width"])
    for pad in data["pads"]:
        if pad["net"] == net and layer in pad["layers"]:
            draw.polygon([to_pixels(point) for point in pad["outline"]], fill=1)
    for via in data["vias"]:
        if via["net"] == net:
            draw_disc(draw, via["at"], via["diameter"])
    # a drilled hole is not copper
    for pad in data["pads"]:
        if pad["through"]:
            draw_disc(draw, pad["at"], pad["drill"], fill=0)
    for via in data["vias"]:
        draw_disc(draw, via["at"], via["drill"], fill=0)
    for hole in data["holes"]:
        draw_disc(draw, hole["at"], hole["diameter"], fill=0)


def barrel_ohms(drill_mm):
    area = math.pi * drill_mm * 1e-3 * PLATING_UM * 1e-6
    return RESISTIVITY * BOARD_THICKNESS_MM * 1e-3 / area


def pad_labels(layer):
    """For every cell the number of the pad or via whose copper covers its centre (0 = none)."""
    canvas = Image.new("I", (COLUMNS * SUPERSAMPLE, ROWS * SUPERSAMPLE), 0)
    draw = ImageDraw.Draw(canvas)
    for number, pad in enumerate(data["pads"], start=1):
        if layer in pad["layers"]:
            draw.polygon([to_pixels(point) for point in pad["outline"]], fill=number)
    for number, via in enumerate(data["vias"], start=len(data["pads"]) + 1):
        draw_disc(draw, via["at"], via["diameter"], fill=number)
    middle = SUPERSAMPLE // 2
    return np.asarray(canvas, dtype=np.int64)[middle::SUPERSAMPLE, middle::SUPERSAMPLE]


LABELS = {layer: pad_labels(layer) for layer in ("F.Cu", "B.Cu")}
PAD_NUMBER = {pad["pad"]: number for number, pad in enumerate(data["pads"], start=1)}


class Model:
    """All cells of the listed nets. A cell is a node; the cells under one pad or via are the same node."""

    def __init__(self, nets):
        self.nets = list(nets)
        self.masks, self.index = {}, {}
        count = 0
        for net in self.nets:
            for layer in ("F.Cu", "B.Cu"):
                mask = cells_of(lambda draw: draw_net(draw, net, layer))
                numbers = np.full(mask.shape, -1, dtype=np.int64)
                numbers[mask] = np.arange(count, count + int(mask.sum()))
                count += int(mask.sum())
                self.masks[net, layer], self.index[net, layer] = mask, numbers
        self.cell_count = count
        self.parent = np.arange(count + len(data["pads"]) + 2 * len(data["vias"]))
        self.pad_node, self.barrels = {}, []
        extra = count
        # a pad is one node; with a soldered pin in it, the same node on both layers
        for pad in data["pads"]:
            if pad["net"] in self.nets:
                for layer in pad["layers"]:
                    cells = self.index[pad["net"], layer][(LABELS[layer] == PAD_NUMBER[pad["pad"]]) & self.masks[pad["net"], layer]]
                    self.parent[cells] = extra
                self.pad_node[pad["pad"]] = extra
                extra += 1
        # a via: its pad on each layer is one node, the barrel joins the two
        for number, via in enumerate(data["vias"], start=len(data["pads"]) + 1):
            if via["net"] in self.nets:
                ends = []
                for layer in ("F.Cu", "B.Cu"):
                    cells = self.index[via["net"], layer][(LABELS[layer] == number) & self.masks[via["net"], layer]]
                    self.parent[cells] = extra
                    ends.append(extra)
                    extra += 1
                self.barrels.append((ends[0], ends[1], 1.0 / barrel_ohms(via["drill"])))
        self.parent = self.parent[:extra]
        used = np.unique(self.parent)
        compact = np.full(extra, -1, dtype=np.int64)
        compact[used] = np.arange(len(used))
        self.node = compact[self.parent]            # cell or pad number -> row of the matrix
        self.size = len(used)

    def node_of(self, name):
        if name not in self.pad_node:
            raise SystemExit("Pad %s is not on one of the nets %s" % (name, self.nets))
        return int(self.node[self.pad_node[name]])

    def solve(self, resistors, loads, supplies):
        """resistors: (pad, pad, ohms); loads: (pad plus, pad minus, amps); supplies: (pad plus, pad minus, volts).
        Returns the voltage of every matrix row; use volts_at() and node_of() to read it."""
        first, second, siemens = [], [], []
        for numbers in self.index.values():
            for a, b in ((numbers[:, :-1], numbers[:, 1:]), (numbers[:-1, :], numbers[1:, :])):
                joined = (a >= 0) & (b >= 0)
                first.append(self.node[a[joined]])
                second.append(self.node[b[joined]])
                siemens.append(np.full(int(joined.sum()), 1.0 / SHEET_OHMS))
        lumped = [(self.node[a], self.node[b], g) for a, b, g in self.barrels]
        lumped += [(self.node_of(a), self.node_of(b), 1.0 / ohms) for a, b, ohms in resistors]
        first.append(np.array([a for a, _, _ in lumped], dtype=np.int64))
        second.append(np.array([b for _, b, _ in lumped], dtype=np.int64))
        siemens.append(np.array([g for _, _, g in lumped]))
        first, second, siemens = np.concatenate(first), np.concatenate(second), np.concatenate(siemens)
        keep = first != second                       # two cells under one pad are the same node
        first, second, siemens = first[keep], second[keep], siemens[keep]
        matrix = sparse.coo_matrix(
            (np.concatenate([-siemens, -siemens, siemens, siemens]),
             (np.concatenate([first, second, first, second]), np.concatenate([second, first, first, second]))),
            shape=(self.size, self.size),
        ).tocsr()
        right = np.zeros(self.size)
        for plus, minus, amps in loads:
            right[self.node_of(plus)] -= amps
            right[self.node_of(minus)] += amps
        volts = np.zeros(self.size)
        fixed = np.zeros(self.size, dtype=bool)
        for plus, minus, value in supplies:
            volts[self.node_of(plus)], volts[self.node_of(minus)] = value, 0.0
            fixed[self.node_of(plus)] = fixed[self.node_of(minus)] = True
        # copper that no pad of a supply reaches would leave the matrix singular: tie it weakly to 0 V
        free = ~fixed
        reduced = matrix[free][:, free] + sparse.identity(int(free.sum()), format="csr") * 1e-9
        known = right[free] - matrix[free][:, fixed] @ volts[fixed]
        if pyamg is not None:
            solver = pyamg.smoothed_aggregation_solver(reduced, max_coarse=500)
            residuals = []
            volts[free] = solver.solve(known, tol=1e-11, maxiter=300, accel="cg", residuals=residuals)
            self.residual = residuals[-1] / max(residuals[0], 1e-30)
        else:
            volts[free] = spsolve(reduced.tocsc(), known)
            self.residual = 0.0
        self.supply_amps = {plus: float((matrix[self.node_of(plus)] @ volts)[0]) for plus, _, _ in supplies}
        return volts

    def field(self, volts, net, layer):
        numbers = self.index[net, layer]
        return np.where(numbers >= 0, volts[self.node[np.clip(numbers, 0, None)]], np.nan)

    def sheet_current(self, volts, net, layer):
        """Current per millimetre of copper width in every cell, A/mm."""
        field = self.field(volts, net, layer)
        across = np.zeros(field.shape)
        down = np.zeros(field.shape)
        step_x = np.nan_to_num(field[:, :-1] - field[:, 1:]) / SHEET_OHMS / GRID
        step_y = np.nan_to_num(field[:-1, :] - field[1:, :]) / SHEET_OHMS / GRID
        across[:, :-1] += step_x / 2
        across[:, 1:] += step_x / 2
        down[:-1, :] += step_y / 2
        down[1:, :] += step_y / 2
        return np.where(np.isnan(field), 0.0, np.hypot(across, down))

    def loss(self, volts, net):
        """Watts turned into heat in the copper of one net."""
        total = 0.0
        for layer in ("F.Cu", "B.Cu"):
            field = self.field(volts, net, layer)
            for a, b in ((field[:, :-1], field[:, 1:]), (field[:-1, :], field[1:, :])):
                total += float(np.nansum((a - b) ** 2)) / SHEET_OHMS
        return total


# ---------------------------------------------------------------------------------------------
# The board as a circuit
# ---------------------------------------------------------------------------------------------
def net_of(pad):
    return PADS[pad]["net"]


def build_case(fans, leds, rgb, vin=24.0, v5=5.0, fuse_ohms=None):
    """fans: {number: (amps, "VIN" or "5V", "4P" or "2P")}; leds: {"ARGB1": (amps, "VIN" or "5V")};
    rgb: (amps on each of the three channels, "VIN" or "5V") or None; fuse_ohms: both fuses, when the case
    needs larger fuses than the parts list has."""
    resistors = [("F1.2", "F1.1", fuse_ohms or FUSE_OHMS["F1"]), ("F2.2", "F2.1", fuse_ohms or FUSE_OHMS["F2"])]
    loads, ports = [], []
    for number, (amps, rail, mode) in fans.items():
        part = FANS[number]
        resistors.append((part["volt"] + (".3" if rail == "VIN" else ".1"), part["volt"] + ".2", JUMPER_OHMS))
        if mode == "4P":
            resistors.append((part["mode"] + ".2", part["mode"] + ".1", JUMPER_OHMS))
        else:
            resistors.append((part["mode"] + ".2", part["mode"] + ".3", JUMPER_OHMS))
            resistors.append((part["fet"] + ".3", part["fet"] + ".2", MOSFET_OHMS))
        loads.append((part["plug"] + ".1", part["plug"] + ".2", amps))
        ports.append({"name": "FAN%d" % number, "rail": rail, "amps": amps, "plus": part["plug"] + ".1",
                      "minus": [part["plug"] + ".2"], "note": mode})
    for name, (amps, rail) in leds.items():
        part = LED_PORTS[name]
        resistors.append((part["volt"] + (".3" if rail == "VIN" else ".1"), part["volt"] + ".2", JUMPER_OHMS))
        loads.append((part["plug"] + "." + part["plus"], part["plug"] + "." + part["minus"], amps))
        ports.append({"name": name, "rail": rail, "amps": amps, "plus": part["plug"] + "." + part["plus"],
                      "minus": [part["plug"] + "." + part["minus"]], "note": ""})
    if rgb:
        amps, rail = rgb
        resistors.append((RGB_PORT["volt"] + (".3" if rail == "VIN" else ".1"), RGB_PORT["volt"] + ".2", JUMPER_OHMS))
        for pin, fet in RGB_PORT["fets"].items():
            resistors.append((fet + ".3", fet + ".2", MOSFET_OHMS))
            loads.append((RGB_PORT["plug"] + ".1", RGB_PORT["plug"] + "." + pin, amps))
        ports.append({"name": "RGB", "rail": rail, "amps": 3 * amps, "plus": RGB_PORT["plug"] + ".1",
                      "minus": [RGB_PORT["plug"] + "." + pin for pin in RGB_PORT["fets"]], "note": "3 channels"})
    supplies = [("J25.1", "J25.2", vin), ("J26.2", "J26.1", v5)]
    used = {pad for a, b, _ in resistors for pad in (a, b)} | {pad for a, b, _ in loads for pad in (a, b)}
    used |= {"J25.1", "J25.2", "J26.2", "J26.1"}
    nets = sorted({net_of(pad) for pad in used})
    return nets, resistors, loads, supplies, ports


CASES = {
    "typical": {
        "what": "five 0.2 A fans on 24 V (FAN1-3 as 4-pin, FAN4-5 switched), two 20-LED strips of 1.2 A on 5 V, RGB strip 3 x 0.5 A on 24 V",
        "fans": {1: (0.2, "VIN", "4P"), 2: (0.2, "VIN", "4P"), 3: (0.2, "VIN", "4P"), 4: (0.2, "VIN", "2P"), 5: (0.2, "VIN", "2P")},
        "leds": {"ARGB1": (1.2, "5V"), "ARGB2": (1.2, "5V")}, "rgb": (0.5, "VIN"),
    },
    "rail_limit": {
        "what": "both inputs at what a 7 A fuse allows: five 0.6 A fans and an RGB strip of 3 x 0.75 A on 24 V (5.25 A), two strips of 2.6 A on 5 V (5.2 A)",
        "fans": {number: (0.6, "VIN", "2P") for number in FANS},
        "leds": {"ARGB1": (2.6, "5V"), "ARGB2": (2.6, "5V")}, "rgb": (0.75, "VIN"), "fuse_ohms": FUSE_7A_OHMS,
    },
    "fans_on_5v": {
        "what": "everything on the 5 V input: five 0.5 A fans and two strips of 1.3 A (5.1 A)",
        "fans": {number: (0.5, "5V", "2P") for number in FANS},
        "leds": {"ARGB1": (1.3, "5V"), "ARGB2": (1.3, "5V")}, "rgb": None, "fuse_ohms": FUSE_7A_OHMS,
    },
    "fans_1a_12v": {
        "what": "five 1 A fans on a 12 V supply (5 A on VIN)",
        "fans": {number: (1.0, "VIN", "2P") for number in FANS},
        "leds": {}, "rgb": None, "vin": 12.0, "fuse_ohms": FUSE_7A_OHMS,
    },
}

# The loads that release v1.4 calculated on the first layout (its typical case is the one above). They only
# serve to compare the copper of the two layouts: all three exceed the limits that apply to the board.
V14_CASES = {
    "printed_limits_5v": {
        "what": "what the first layout's print allowed on 5 V: five 0.5 A fans and 3 A on each of the three LED ports, all on 5 V (11.5 A)",
        "fans": {number: (0.5, "5V", "2P") for number in FANS},
        "leds": {"ARGB1": (3.0, "5V"), "ARGB2": (3.0, "5V")}, "rgb": (1.0, "5V"),
    },
    "printed_limits_vin": {
        "what": "what the first layout's print allowed on VIN: five 1 A fans and 3 A on two LED ports, all on 12 V (11 A)",
        "fans": {number: (1.0, "VIN", "2P") for number in FANS},
        "leds": {"ARGB1": (3.0, "VIN"), "ARGB2": (3.0, "VIN")}, "rgb": None, "vin": 12.0,
    },
    "heavy_load": {
        "what": "every port busy: five 0.6 A fans on 24 V, two 1.6 A strips on 5 V, RGB strip 3 x 1 A on 24 V (6 A on VIN, 3.2 A on 5 V)",
        "fans": {number: (0.6, "VIN", "2P") for number in FANS},
        "leds": {"ARGB1": (1.6, "5V"), "ARGB2": (1.6, "5V")}, "rgb": (1.0, "VIN"),
    },
}


def region_report(model, volts, net, layer, threshold):
    """Places where more than `threshold` A flows per mm of copper width."""
    density = model.sheet_current(volts, net, layer)
    labels, found = ndimage.label(density > threshold)
    places = []
    for number in range(1, found + 1):
        cells = labels == number
        if cells.sum() * GRID * GRID < 0.05:
            continue
        peak = np.unravel_index(np.argmax(np.where(cells, density, 0)), density.shape)
        x = ORIGIN_X + (peak[1] + 0.5) * GRID
        y = ORIGIN_Y + (peak[0] + 0.5) * GRID
        nearest = min(data["pads"], key=lambda pad: math.hypot(pad["at"][0] - x, pad["at"][1] - y))
        places.append({
            "peak": float(density[peak]), "area": float(cells.sum() * GRID * GRID), "at": (x - X_MIN, y - Y_MIN),
            "near": nearest["pad"], "watts": float((density[cells] ** 2).sum() * SHEET_OHMS * GRID * GRID),
        })
    return sorted(places, key=lambda place: -place["peak"])


def picture(model, volts, nets, path, title, top=4.0):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(1, 2, figsize=(15, 7.4), dpi=110)
    extent = [ORIGIN_X - X_MIN, ORIGIN_X - X_MIN + COLUMNS * GRID, ORIGIN_Y - Y_MIN + ROWS * GRID, ORIGIN_Y - Y_MIN]
    for axis, layer in zip(axes, ("F.Cu", "B.Cu")):
        density = np.zeros((ROWS, COLUMNS))
        copper = np.zeros((ROWS, COLUMNS), dtype=bool)
        for net in nets:
            layer_density = model.sheet_current(volts, net, layer)
            density = np.maximum(density, layer_density)
            copper |= model.masks[net, layer]
        shown = np.ma.masked_where(~copper, density)
        axis.set_facecolor("#1b1b1d")
        drawn = axis.imshow(shown, extent=extent, cmap="turbo", vmin=0, vmax=top, interpolation="nearest")
        axis.set_title("%s, %s" % (title, "top copper" if layer == "F.Cu" else "bottom copper, seen from the top"), fontsize=10)
        axis.set_xlabel("mm from the left board edge")
        axis.set_ylabel("mm from the top board edge")
        figure.colorbar(drawn, ax=axis, shrink=0.8, label="A per mm of copper width")
    figure.tight_layout()
    figure.savefig(str(path), facecolor="white")
    plt.close(figure)


def main():
    started = time.time()
    lines = [
        "TinyFan2350 v1.4, final layout (release v1.41) - DC model of the power copper (power_paths.py)",
        "grid %.2f mm, %g um copper at 20 C (%.3f mohm per square), via barrels with %g um of plating" % (
            GRID, COPPER_UM, SHEET_OHMS * 1e3, PLATING_UM),
        "fuse %.0f mohm (5 A; %.1f mohm in the cases with 7 A fuses), jumper cap %.0f mohm, JST-XH contact %.0f mohm," % (
            FUSE_OHMS["F1"] * 1e3, FUSE_7A_OHMS * 1e3, JUMPER_OHMS * 1e3, XH_CONTACT_OHMS * 1e3),
        "MOSFET %.0f mohm, screw terminal %.1f mohm" % (MOSFET_OHMS * 1e3, TERMINAL_OHMS * 1e3),
        "Port voltage: between the supply pin and the return pin of the connector, less the connector's contacts,",
        "with exactly 24 V (12 V) and 5 V at the wires in the screw terminals.",
        "",
    ]
    if OLD_LOADS:
        lines[-1:] = [
            "The loads of the cases of release v1.4 (first layout), with the 12 mohm fuses of that calculation: only to",
            "compare the copper of the two layouts. All three exceed the limits that apply to the board.",
            "",
        ]
    for name, case in (V14_CASES if OLD_LOADS else CASES).items():
        vin, v5 = case.get("vin", 24.0), case.get("v5", 5.0)
        nets, resistors, loads, supplies, ports = build_case(
            case["fans"], case["leds"], case["rgb"], vin, v5, case.get("fuse_ohms"))
        model = Model(nets)
        volts = model.solve(resistors, loads, supplies)
        amps = {rail: sum(port["amps"] for port in ports if port["rail"] == rail) for rail in ("VIN", "5V")}
        lines.append("== %s: %s%s" % (name, case["what"], "; 7 A fuses" if case.get("fuse_ohms") else ""))
        lines.append("   VIN %.0f V: %.2f A, 5 V: %.2f A   (%d nets, %d cells, residual %.0e)" % (
            vin, amps["VIN"], amps["5V"], len(nets), model.cell_count, model.residual))
        for port in ports:
            high = volts[model.node_of(port["plus"])] - TERMINAL_OHMS * amps[port["rail"]] - XH_CONTACT_OHMS * port["amps"]
            share = port["amps"] / len(port["minus"])
            low = max(volts[model.node_of(pad)] for pad in port["minus"]) + XH_CONTACT_OHMS * share
            low += TERMINAL_OHMS * (amps["VIN"] + amps["5V"]) / 2      # the return shares the two ground screws
            lines.append("   %-6s %-3s %5.2f A  %7.3f V at the plug  (supply pin %.3f V, return pin %.3f V) %s" % (
                port["name"], port["rail"], port["amps"], high - low, volts[model.node_of(port["plus"])],
                max(volts[model.node_of(pad)] for pad in port["minus"]), port["note"]))
        copper_loss = {net: model.loss(volts, net) for net in nets}
        part_loss = {}
        for a, b, ohms in resistors:
            kind = "fuses" if a[0] == "F" else "MOSFETs" if a[0] == "Q" else "jumper caps"
            part_loss[kind] = part_loss.get(kind, 0.0) + (volts[model.node_of(a)] - volts[model.node_of(b)]) ** 2 / ohms
        lines.append("   heat in the copper: %.2f W (%s)" % (
            sum(copper_loss.values()),
            ", ".join("%s %.2f" % (net, watts) for net, watts in sorted(copper_loss.items(), key=lambda item: -item[1])[:4])))
        lines.append("   heat in the parts: " + ", ".join("%s %.2f W" % item for item in sorted(part_loss.items())))
        for net in ("+5V", "VIN", "GND"):
            for layer in ("F.Cu", "B.Cu"):
                if net not in nets:
                    continue
                for place in region_report(model, volts, net, layer, 3.0)[:5]:
                    lines.append("   over 3 A/mm: %s %s near %s at (%.1f, %.1f): peak %.1f A/mm, %.2f mm2, %.0f mW" % (
                        net, layer, place["near"], place["at"][0], place["at"][1], place["peak"], place["area"], place["watts"] * 1e3))
        lines.append("")
        if GRID == 0.1 and not OLD_LOADS:
            picture(model, volts, nets, HERE / ("power_paths_%s.png" % name), name)
        print("%s done after %.0f s" % (name, time.time() - started))
    suffix = ("_v1.4_cases" if OLD_LOADS else "") + ("" if GRID == 0.1 else "_%gmm" % GRID)
    (HERE / ("power_paths_results%s.txt" % suffix)).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
