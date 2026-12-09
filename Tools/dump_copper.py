"""Dump the copper of the TinyFan2350 board for Simulation/power_paths.py.

Run with KiCad's Python after a board change:
    "C:\Program Files\KiCad\10.0\bin\python.exe" Tools\dump_copper.py

Writes Simulation/copper.json: every track, via, pad and zone fill with its net, in millimetres.
The zones are refilled in memory first, so the dump never holds a stale fill. The board file is not changed.
"""
import json
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
BOARD_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "KiCad" / "Tiny Fan RP2350.kicad_pcb"
OUTPUT_PATH = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "Simulation" / "copper.json"
COPPER_LAYERS = {pcbnew.F_Cu: "F.Cu", pcbnew.B_Cu: "B.Cu"}


def mm(value):
    return round(pcbnew.ToMM(value), 4)


def xy(point):
    return [mm(point.x), mm(point.y)]


def chain_points(chain):
    return [xy(chain.CPoint(index)) for index in range(chain.PointCount())]


def main():
    board = pcbnew.LoadBoard(str(BOARD_PATH))
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())

    segments, vias = [], []
    for track in board.GetTracks():
        if track.GetClass() == "PCB_VIA":
            vias.append({
                "net": track.GetNetname(), "at": xy(track.GetPosition()),
                "diameter": mm(track.GetWidth(pcbnew.F_Cu)), "drill": mm(track.GetDrillValue()),
            })
        elif track.GetClass() == "PCB_TRACK":
            segments.append({
                "net": track.GetNetname(), "layer": COPPER_LAYERS[track.GetLayer()],
                "start": xy(track.GetStart()), "end": xy(track.GetEnd()), "width": mm(track.GetWidth()),
            })
        else:
            raise SystemExit("Arc tracks are not handled: " + track.GetClass())

    pads, holes = [], []
    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            drill = mm(pad.GetDrillSize().x)
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                holes.append({"at": xy(pad.GetPosition()), "diameter": drill})
                continue
            layers = [name for layer, name in COPPER_LAYERS.items() if pad.IsOnLayer(layer)]
            outline = pcbnew.SHAPE_POLY_SET()
            pad.TransformShapeToPolygon(outline, pcbnew.F_Cu if "F.Cu" in layers else pcbnew.B_Cu, 0, 5000, pcbnew.ERROR_INSIDE)
            pads.append({
                "pad": "%s.%s" % (footprint.GetReference(), pad.GetNumber()), "net": pad.GetNetname(),
                "at": xy(pad.GetPosition()), "layers": layers, "outline": chain_points(outline.Outline(0)),
                "through": pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH, "drill": drill,
            })

    zones = []
    for zone in board.Zones():
        for layer, name in COPPER_LAYERS.items():
            if not zone.IsOnLayer(layer):
                continue
            fill = zone.GetFilledPolysList(layer)
            for index in range(fill.OutlineCount()):
                zones.append({
                    "net": zone.GetNetname(), "layer": name, "outline": chain_points(fill.Outline(index)),
                    "holes": [chain_points(fill.Hole(index, hole)) for hole in range(fill.HoleCount(index))],
                })

    box = board.GetBoardEdgesBoundingBox()
    data = {
        "board": BOARD_PATH.name,
        "bounds": [mm(box.GetLeft()), mm(box.GetTop()), mm(box.GetRight()), mm(box.GetBottom())],
        "segments": segments, "vias": vias, "pads": pads, "holes": holes, "zones": zones,
    }
    OUTPUT_PATH.write_text(json.dumps(data), encoding="utf-8")
    print("wrote %s: %d tracks, %d vias, %d pads, %d zone outlines" % (OUTPUT_PATH, len(segments), len(vias), len(pads), len(zones)))


if __name__ == "__main__":
    main()
