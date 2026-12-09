"""Check the DIN rail mount against the board's 3D model.

    1. Export the board with its parts as STEP, origin at the board's lower-left corner:
       kicad-cli pcb export step --subst-models --user-origin 317.3x292.5mm -o board.step "KiCad/Tiny Fan RP2350.kicad_pcb"
    2. python Tools/check_mount_fit.py board.step          (needs CadQuery 2.x)

Prints how far the parts reach below the board, the smallest gap between them and the mount, and where the
board's four holes are against the mount's insert holes.
"""
import sys
from pathlib import Path

import cadquery as cq
from OCP.BRepExtrema import BRepExtrema_DistShapeShape

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Mount"))
import TinyFan2350_DIN_Mount as mount_design

BOARD_THICKNESS = 1.6


def main():
    board = cq.importers.importStep(sys.argv[1])
    solids = board.solids().vals()
    everything = cq.Compound.makeCompound(solids)
    box = everything.BoundingBox()
    print("board model: %d solids, x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f" % (
        len(solids), box.xmin, box.xmax, box.ymin, box.ymax, box.zmin, box.zmax))

    # the PCB itself: the solid that spans the whole outline
    pcb = max(solids, key=lambda solid: solid.BoundingBox().xlen * solid.BoundingBox().ylen)
    pcb_box = pcb.BoundingBox()
    print("PCB: %.2f x %.2f x %.2f mm, underside at z = %.2f" % (pcb_box.xlen, pcb_box.ylen, pcb_box.zlen, pcb_box.zmin))
    print("parts reach %.2f mm below the board's underside and %.2f mm above its top" % (
        pcb_box.zmin - box.zmin, box.zmax - pcb_box.zmax))

    # put the board on the standoffs and keep only what hangs below it: the leads
    lift = mount_design.STANDOFF_TOP_Z - pcb_box.zmin
    mount = mount_design.build_mount().val()
    under = cq.Workplane("XY").box(400, 400, 20, centered=(True, True, False)).translate((0, 0, pcb_box.zmin - 20.02)).val()
    leads = []
    for solid in solids:
        if solid is not pcb and solid.BoundingBox().zmin < pcb_box.zmin - 0.05:
            piece = solid.intersect(under)
            if piece.Volume() > 1e-6:
                leads.append(piece.moved(cq.Location(cq.Vector(0, 0, lift))))
    print("%d parts have leads below the board" % len(leads))

    smallest = None
    for piece in leads:
        measure = BRepExtrema_DistShapeShape(mount.wrapped, piece.wrapped)
        measure.Perform()
        if smallest is None or measure.Value() < smallest[0]:
            point = measure.PointOnShape2(1)
            smallest = (measure.Value(), (point.X(), point.Y(), point.Z()))
    print("smallest gap between a lead and the mount: %.2f mm, at x %.1f  y %.1f  z %.1f" % (smallest[0], *smallest[1]))
    spine_gap = min(
        piece.BoundingBox().zmin for piece in leads
        if piece.BoundingBox().xmax > mount_design.SPINE_X_START and piece.BoundingBox().xmin < mount_design.SPINE_X_END
        and piece.BoundingBox().ymax > mount_design.SPINE_Y_START and piece.BoundingBox().ymin < mount_design.SPINE_Y_END
    ) - mount_design.SPINE_TOP_Z
    print("lowest lead above the spine: %.2f mm above it" % spine_gap)

    # the board's mounting holes against the insert holes
    holes = []
    for face in pcb.Faces():
        if face.geomType() == "CYLINDER":
            face_box = face.BoundingBox()
            diameter = max(face_box.xlen, face_box.ylen)
            if 3.0 < diameter < 3.4 and face_box.zlen > BOARD_THICKNESS - 0.1:
                holes.append((round((face_box.xmin + face_box.xmax) / 2, 2), round((face_box.ymin + face_box.ymax) / 2, 2)))
    holes = sorted(set(holes))
    print("3.2 mm holes in the PCB at:", holes)
    print("insert holes in the mount at:", sorted(mount_design.BOARD_HOLES))
    worst = max(min(((hx - mx) ** 2 + (hy - my) ** 2) ** 0.5 for mx, my in mount_design.BOARD_HOLES) for hx, hy in holes)
    print("largest offset between a board hole and its insert: %.2f mm" % worst)

    # the PCB against the tray outline
    tray = mount_design.TRAY
    print("PCB outline x %.2f..%.2f  y %.2f..%.2f; tray x %.2f..%.2f  y %.2f..%.2f" % (
        pcb_box.xmin, pcb_box.xmax, pcb_box.ymin, pcb_box.ymax, tray[0], tray[2], tray[1], tray[3]))


if __name__ == "__main__":
    main()
