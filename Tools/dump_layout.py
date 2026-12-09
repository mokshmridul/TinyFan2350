"""Dump the TinyFan2350 top-side layout (mm, origin at the board's top-left corner, Y down) for the illustrations."""
import json

import pcbnew

from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARD_PATH = str(HERE.parent / "KiCad" / "Tiny Fan RP2350.kicad_pcb")
OUTPUT_PATH = str(HERE / "layout.json")

board = pcbnew.LoadBoard(BOARD_PATH)
edges = board.GetBoardEdgesBoundingBox()
# the bounding box includes the width of the outline's line: take the middle of that line as the board edge
edge_line = max(drawing.GetWidth() for drawing in board.GetDrawings() if drawing.GetLayer() == pcbnew.Edge_Cuts)
ORIGIN_X = pcbnew.ToMM(edges.GetLeft() + edge_line // 2)
ORIGIN_Y = pcbnew.ToMM(edges.GetTop() + edge_line // 2)
BOARD_SIZE = [round(pcbnew.ToMM(edges.GetWidth() - edge_line), 3), round(pcbnew.ToMM(edges.GetHeight() - edge_line), 3)]


def xy(point):
    return [round(pcbnew.ToMM(point.x) - ORIGIN_X, 3), round(pcbnew.ToMM(point.y) - ORIGIN_Y, 3)]


def box(bounding_box):
    return [
        round(pcbnew.ToMM(bounding_box.GetLeft()) - ORIGIN_X, 3),
        round(pcbnew.ToMM(bounding_box.GetTop()) - ORIGIN_Y, 3),
        round(pcbnew.ToMM(bounding_box.GetRight()) - ORIGIN_X, 3),
        round(pcbnew.ToMM(bounding_box.GetBottom()) - ORIGIN_Y, 3),
    ]


def outline_box(footprint, layer):
    """Bounding box of a footprint's drawn shapes on one layer, without the width of the lines."""
    merged = None
    for item in footprint.GraphicalItems():
        if item.GetLayer() == layer and item.GetClass() == "PCB_SHAPE":
            item_box = item.GetBoundingBox()
            item_box.Inflate(-item.GetWidth() // 2)
            if merged is None:
                merged = item_box
            else:
                merged.Merge(item_box)
    return merged


footprints = []
for footprint in board.GetFootprints():
    on_top = footprint.GetLayer() == pcbnew.F_Cu
    # the body outline: the fabrication layer, or the silkscreen for a footprint that has none (the screw terminals)
    body = outline_box(footprint, pcbnew.F_Fab if on_top else pcbnew.B_Fab)
    if body is None:
        body = outline_box(footprint, pcbnew.F_SilkS if on_top else pcbnew.B_SilkS)
    footprints.append(
        {
            "ref": footprint.GetReference(),
            "value": footprint.GetValue(),
            "package": str(footprint.GetFPID().GetLibItemName()),
            "top": on_top,
            "at": xy(footprint.GetPosition()),
            "rotation": footprint.GetOrientationDegrees(),
            "fab": box(body) if body is not None else None,
            "pads": [
                {
                    "number": pad.GetNumber(),
                    "at": xy(pad.GetPosition()),
                    "net": pad.GetNetname(),
                    "size": [round(pcbnew.ToMM(pad.GetSize(pcbnew.F_Cu).x), 2), round(pcbnew.ToMM(pad.GetSize(pcbnew.F_Cu).y), 2)],
                    "drill": round(pcbnew.ToMM(pad.GetDrillSize().x), 2),
                    "through": pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH,
                }
                for pad in footprint.Pads()
            ],
        }
    )

silk = []
for drawing in board.GetDrawings():
    if drawing.GetClass() == "PCB_TEXT" and drawing.GetLayer() == pcbnew.F_SilkS:
        text_box = drawing.GetBoundingBox()
        silk.append(
            {
                "text": drawing.GetText(),
                "at": xy(drawing.GetPosition()),
                "centre": xy(text_box.GetCenter()),
                "size": round(pcbnew.ToMM(drawing.GetTextSize().y), 2),
                "angle": drawing.GetTextAngleDegrees(),
                "knockout": bool(drawing.IsKnockout()) if hasattr(drawing, "IsKnockout") else False,
            }
        )

with open(OUTPUT_PATH, "w", encoding="utf-8") as handle:
    json.dump({"board": BOARD_SIZE, "footprints": footprints, "silk": silk}, handle, indent=1)

print("board %s mm, footprints: %d, silk texts: %d" % (BOARD_SIZE, len(footprints), len(silk)))
for footprint in sorted(footprints, key=lambda item: (item["ref"].rstrip("0123456789"), int("".join(c for c in item["ref"] if c.isdigit()) or 0))):
    if not footprint["pads"] or not footprint["pads"][0]["through"]:
        continue
    pads = " ".join("%s=%s" % (pad["number"], pad["net"].lstrip("/")) for pad in footprint["pads"][:4])
    print("%-5s %-42s rot %6.1f body %s pads %d: %s" % (
        footprint["ref"], footprint["package"][:42], footprint["rotation"], footprint["fab"], len(footprint["pads"]), pads))
