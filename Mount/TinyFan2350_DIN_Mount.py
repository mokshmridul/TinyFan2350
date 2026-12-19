"""TinyFan2350 v1.4 DIN rail mount (3D printed tray).

Holds the TinyFan2350 v1.4 PCB (80 x 75 mm) on a 35 mm DIN rail with ONE "DIN Rail Clip (Heat Insert Version)"
by Maxstupo: https://www.printables.com/model/537942-din-rail-clip-heat-insert-version
(the clip itself is CC BY-NC-SA and is not part of this repository - print it from Printables).

The clip runs across the rail under the middle of the board, its fixed hook towards the edge with the USB-C
socket and the two power terminals. On a horizontal rail that edge is at the top and the board takes 82 mm of
rail length.

Run with CadQuery 2.x:
    python TinyFan2350_DIN_Mount.py
It writes TinyFan2350_DIN_Mount.step and TinyFan2350_DIN_Mount.stl next to this script.

Coordinates (mm): X/Y = PCB outline seen from the top, origin at the PCB's lower-left corner
(Y = 75 is the USB-C / power-input edge, X = 80 is the fan-connector edge). Z = 0 is the underside
of the mount, the face the DIN clip is screwed to. The rail runs along X.

GPL-3.0, part of TinyFan2350.
"""
from pathlib import Path

import cadquery as cq

# ----------------------------------------------------------------------------
# Parameters (mm)
# ----------------------------------------------------------------------------
# PCB
BOARD_LENGTH = 80.0             # X
BOARD_WIDTH = 75.0              # Y
BOARD_CORNER_RADIUS = 3.5
BOARD_HOLE_INSET = 3.5          # M3 mounting holes, from each board edge (73 x 68 mm pattern)

# Tray
EDGE_MARGIN = 1.0               # the tray is this much larger than the PCB all round: the board's holes are only
                                # 3.5 mm from its edges, and this margin is what gives the inserts a 2.15 mm wall.
                                # 0 = flush with the PCB (the wall is then 1.4 mm)
PLATE_THICKNESS = 3.0
RIM_WIDTH = 5.0                 # solid frame left around the vent windows, measured from the PCB edge
WINDOW_END_MARGIN = 12.0        # windows start this far in from the two edges across the rail (room for the standoffs)
CENTRE_RIB_WIDTH = 6.0          # rib along the rail at mid width
WINDOW_CORNER_RADIUS = 2.0

# Standoffs for the PCB (M3 heat-set inserts, the same M3 x D4.6 x L4.0 type the DIN clip uses)
STANDOFF_HEIGHT = 7.0           # PCB underside above the plate. The board has no parts underneath; the longest
                                # leads are the pins of the screw terminals, 3.5 mm
STANDOFF_DIAMETER = 8.5
STANDOFF_BASE_FLARE = 1.5       # 45 degree cone at the foot of each standoff
INSERT_HOLE_DIAMETER = 4.2      # for M3 x D4.6 x L4.0 inserts; use 4.3 for 4.8 mm OD inserts
INSERT_HOLE_DEPTH = 7.0         # the whole standoff: an M3x8 with a washer under its head still fits
INSERT_LEAD_IN = 0.4            # chamfer at the hole mouth
INSERT_RECESS_DIAMETER = 5.6    # pocket in the top of each standoff. The insert is pressed in until it is flush
INSERT_RECESS_DEPTH = 0.4       # with the pocket's floor, so it stays below the PCB and only plastic touches the
                                # board: next to FAN5 the board has +5V and ground copper where a flush insert
                                # would press, with only solder mask in between. 0 = no pocket

# DIN clip (measured from din_clip_heat_insert.stl)
CLIP_LENGTH = 60.0              # across the rail (Y)
CLIP_WIDTH = 18.0               # along the rail (X)
CLIP_HOLE_FROM_HOOK_END = 5.0   # first M3 insert, measured from the fixed-hook end of the clip
CLIP_HOLE_SPACING = 51.0        # between the two M3 inserts
CLIP_RAIL_CENTRE_FROM_HOOK_END = 27.3   # middle of the 35 mm rail seat (fixed hook face at 9.8 mm)
CLIP_SLIDER_START = 9.3         # print-in-place latch + spring zone on the clip's flat face ...
CLIP_SLIDER_END = 52.0          # ... measured from the hook end
CLIP_SLIDER_WIDTH = 12.0
SLIDER_RELIEF_DEPTH = 0.4       # shallow pocket so the latch slides freely (0 = flat underside)

# Clip position: the rail centre line sits under the middle of the board, hook end towards Y = 75 (USB-C edge)
CLIP_HOOK_END_Y = BOARD_WIDTH / 2 + CLIP_RAIL_CENTRE_FROM_HOOK_END
CLIP_CENTRE_X = BOARD_LENGTH / 2

# Raised spine over the clip, with the two clip screws (M3 x 6 or M3 x 8, socket or button head)
SPINE_HEIGHT = 2.0              # above the plate
SPINE_WIDTH = CLIP_WIDTH
SPINE_END_MARGIN = 2.0          # spine extends this far past each end of the clip
SPINE_GAP_TO_WINDOW = 2.0
CLIP_SCREW_CLEARANCE_DIAMETER = 3.4
CLIP_SCREW_HEAD_DIAMETER = 6.5  # counterbore
CLIP_SCREW_HEAD_DEPTH = 2.0     # leaves PLATE_THICKNESS + SPINE_HEIGHT - this = 3.0 mm under the head

# Orientation label, debossed into the spine and read from the thermistor side ("" = no label)
LABEL_TEXT = "< USB       LATCH >"
LABEL_HEIGHT = 4.0
LABEL_DEPTH = 0.4

# ----------------------------------------------------------------------------
# Derived values
# ----------------------------------------------------------------------------
BOARD_HOLES = [
    (BOARD_HOLE_INSET, BOARD_HOLE_INSET),
    (BOARD_LENGTH - BOARD_HOLE_INSET, BOARD_HOLE_INSET),
    (BOARD_HOLE_INSET, BOARD_WIDTH - BOARD_HOLE_INSET),
    (BOARD_LENGTH - BOARD_HOLE_INSET, BOARD_WIDTH - BOARD_HOLE_INSET),
]
CLIP_SCREWS = [
    (CLIP_CENTRE_X, CLIP_HOOK_END_Y - CLIP_HOLE_FROM_HOOK_END),
    (CLIP_CENTRE_X, CLIP_HOOK_END_Y - CLIP_HOLE_FROM_HOOK_END - CLIP_HOLE_SPACING),
]
SPINE_TOP_Z = PLATE_THICKNESS + SPINE_HEIGHT
STANDOFF_TOP_Z = PLATE_THICKNESS + STANDOFF_HEIGHT
INSERT_SEAT_Z = STANDOFF_TOP_Z - INSERT_RECESS_DEPTH      # where the top of a pressed-in insert ends up
SPINE_X_START = CLIP_CENTRE_X - SPINE_WIDTH / 2
SPINE_X_END = CLIP_CENTRE_X + SPINE_WIDTH / 2
SPINE_Y_START = CLIP_HOOK_END_Y - CLIP_LENGTH - SPINE_END_MARGIN
SPINE_Y_END = CLIP_HOOK_END_Y + SPINE_END_MARGIN
TRAY = (-EDGE_MARGIN, -EDGE_MARGIN, BOARD_LENGTH + EDGE_MARGIN, BOARD_WIDTH + EDGE_MARGIN)     # x0, y0, x1, y1
TRAY_CORNER_RADIUS = BOARD_CORNER_RADIUS + EDGE_MARGIN


def rounded_box(x_start, y_start, x_end, y_end, z_start, height, corner_radius):
    """Axis-aligned box with its vertical edges rounded."""
    box = (
        cq.Workplane("XY")
        .box(x_end - x_start, y_end - y_start, height, centered=False)
        .translate((x_start, y_start, z_start))
    )
    if corner_radius > 0:
        box = box.edges("|Z").fillet(corner_radius)
    return box


def cylinder(x, y, z_start, diameter, height):
    return cq.Workplane("XY").circle(diameter / 2).extrude(height).translate((x, y, z_start))


def cone(x, y, z_start, bottom_diameter, top_diameter, height):
    solid = cq.Solid.makeCone(bottom_diameter / 2, top_diameter / 2, height)
    return cq.Workplane("XY").add(solid).translate((x, y, z_start))


def build_mount():
    # Base plate: the PCB's outline, grown by the edge margin
    mount = rounded_box(*TRAY, 0, PLATE_THICKNESS, TRAY_CORNER_RADIUS)

    # Vent windows: two on each side of the spine, split by the centre rib
    window_x_ranges = [
        (RIM_WIDTH, SPINE_X_START - SPINE_GAP_TO_WINDOW),
        (SPINE_X_END + SPINE_GAP_TO_WINDOW, BOARD_LENGTH - RIM_WIDTH),
    ]
    window_y_ranges = [
        (WINDOW_END_MARGIN, BOARD_WIDTH / 2 - CENTRE_RIB_WIDTH / 2),
        (BOARD_WIDTH / 2 + CENTRE_RIB_WIDTH / 2, BOARD_WIDTH - WINDOW_END_MARGIN),
    ]
    for x_start, x_end in window_x_ranges:
        for y_start, y_end in window_y_ranges:
            window = rounded_box(
                x_start, y_start, x_end, y_end, 0, PLATE_THICKNESS, WINDOW_CORNER_RADIUS
            )
            mount = mount.cut(window)

    # Raised spine over the clip
    spine = rounded_box(
        SPINE_X_START, SPINE_Y_START, SPINE_X_END, SPINE_Y_END,
        PLATE_THICKNESS, SPINE_HEIGHT, WINDOW_CORNER_RADIUS,
    )
    mount = mount.union(spine)

    # Standoffs with a flared foot
    for x, y in BOARD_HOLES:
        mount = mount.union(cylinder(x, y, PLATE_THICKNESS, STANDOFF_DIAMETER, STANDOFF_HEIGHT))
        mount = mount.union(
            cone(
                x, y, PLATE_THICKNESS,
                STANDOFF_DIAMETER + 2 * STANDOFF_BASE_FLARE, STANDOFF_DIAMETER, STANDOFF_BASE_FLARE,
            )
        )

    # Trim everything to the tray's outline so nothing sticks out past it
    envelope = rounded_box(*TRAY, 0, STANDOFF_TOP_Z, TRAY_CORNER_RADIUS)
    mount = mount.intersect(envelope)

    # Heat-set insert holes in the standoffs, each under a shallow pocket that keeps the insert off the PCB
    for x, y in BOARD_HOLES:
        mount = mount.cut(
            cylinder(x, y, STANDOFF_TOP_Z - INSERT_HOLE_DEPTH, INSERT_HOLE_DIAMETER, INSERT_HOLE_DEPTH)
        )
        if INSERT_RECESS_DEPTH > 0:
            mount = mount.cut(
                cylinder(x, y, INSERT_SEAT_Z, INSERT_RECESS_DIAMETER, INSERT_RECESS_DEPTH)
            )
        mount = mount.cut(
            cone(
                x, y, INSERT_SEAT_Z - INSERT_LEAD_IN,
                INSERT_HOLE_DIAMETER, INSERT_HOLE_DIAMETER + 2 * INSERT_LEAD_IN, INSERT_LEAD_IN,
            )
        )

    # Clip screws: clearance hole from the underside, counterbore for the head from the top
    for x, y in CLIP_SCREWS:
        mount = mount.cut(cylinder(x, y, 0, CLIP_SCREW_CLEARANCE_DIAMETER, SPINE_TOP_Z))
        mount = mount.cut(
            cylinder(
                x, y, SPINE_TOP_Z - CLIP_SCREW_HEAD_DEPTH,
                CLIP_SCREW_HEAD_DIAMETER, CLIP_SCREW_HEAD_DEPTH,
            )
        )

    # Relief under the clip's sliding latch and spring
    if SLIDER_RELIEF_DEPTH > 0:
        relief = rounded_box(
            CLIP_CENTRE_X - CLIP_SLIDER_WIDTH / 2,
            CLIP_HOOK_END_Y - CLIP_SLIDER_END,
            CLIP_CENTRE_X + CLIP_SLIDER_WIDTH / 2,
            CLIP_HOOK_END_Y - CLIP_SLIDER_START,
            0, SLIDER_RELIEF_DEPTH, 1.0,
        )
        mount = mount.cut(relief)

    # Orientation label between the two clip screws, along the spine
    if LABEL_TEXT:
        label_centre_y = (CLIP_SCREWS[0][1] + CLIP_SCREWS[1][1]) / 2
        label = (
            cq.Workplane("XY")
            .workplane(offset=SPINE_TOP_Z)
            .transformed(rotate=(0, 0, -90))
            .text(LABEL_TEXT, LABEL_HEIGHT, -LABEL_DEPTH, kind="bold", halign="center", valign="center")
            .translate((CLIP_CENTRE_X, label_centre_y, 0))
        )
        mount = mount.cut(label)

    return mount


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    step_path = folder / "TinyFan2350_DIN_Mount.step"
    stl_path = folder / "TinyFan2350_DIN_Mount.stl"

    mount = build_mount()
    solid = mount.val()
    box = solid.BoundingBox(tolerance=1e-5)   # measured before meshing, so the size is exact

    cq.exporters.export(mount, str(step_path))
    cq.exporters.export(mount, str(stl_path), tolerance=0.02, angularTolerance=0.1)
    print(f"wrote {step_path}")
    print(f"wrote {stl_path}")
    print(
        f"size {box.xlen:.2f} x {box.ylen:.2f} x {box.zlen:.2f} mm, "
        f"volume {solid.Volume() / 1000:.1f} cm3, solids {len(mount.solids().vals())}, valid {solid.isValid()}"
    )
    print(f"clip screws at {CLIP_SCREWS}, rail centre at Y = {BOARD_WIDTH / 2:.1f}")
    wall = min(BOARD_HOLE_INSET + EDGE_MARGIN, STANDOFF_DIAMETER / 2) - INSERT_HOLE_DIAMETER / 2
    print(f"thinnest wall around an insert hole: {wall:.2f} mm")
    rim = min(BOARD_HOLE_INSET + EDGE_MARGIN, STANDOFF_DIAMETER / 2) - INSERT_RECESS_DIAMETER / 2
    print(f"rim the PCB rests on: {rim:.2f} mm wide, the inserts sit {INSERT_RECESS_DEPTH:.1f} mm below the PCB")
